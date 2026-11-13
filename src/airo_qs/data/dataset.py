"""Reproducible dataset construction: structures -> fragments -> (UHF, ED) -> descriptors -> table.

The unit of data splitting is the *base structure* (``base_id``): every perturbed variant of a base structure (different
temperature / strain / vacancies) carries the same ``base_id`` and therefore never straddles train / validation / test.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from ..features.descriptors import one_body_features, struct_features, uhf_features
from ..simulation.exact import exact_ground
from ..simulation.mean_field import uhf_ground
from ..simulation.model import build_fragment_model
from .fragments import bond_graph, coordination, partition
from .structures import PROTOTYPES, REPS, apply_variant, build_pristine


def quantum_cost_columns(model, cfg) -> dict:
    """Modelled quantum cost of solving this fragment with a variational (HVA/VQE) circuit.

    qubits q = 2 n (Jordan-Wigner, one qubit per spin orbital).  lambda1 is the 1-norm of the Pauli coefficients of H
    (identity excluded), which bounds the shot noise of an energy estimate:  std <= lambda1 / sqrt(shots).
    Shots per energy evaluation = (lambda1 / eps_q)^2 with eps_q = precision_fraction * tolerance_per_site * n.
    Total circuit executions = shots * n_energy_evaluations.   (ASSUMPTIONS, see report)
    """
    n = model.n
    eps, U = np.diag(model.h), model.U
    z_coeff = np.abs(-eps / 2 - U / 4).sum() * 2                 # Z_{i,up}, Z_{i,dn} have equal coefficients
    zz = np.abs(U / 4).sum()                                     # Z_{i,up} Z_{i,dn}
    hop = 2.0 * sum(abs(model.h[i, j]) for i in range(n) for j in range(i + 1, n))  # XX+YY pairs, both spins
    lam1 = float(z_coeff + zz + hop)
    qc = cfg["quantum_cost"]
    eps_q = qc["precision_fraction"] * cfg["label"]["tolerance_per_site"] * n
    shots = (lam1 / eps_q) ** 2
    span = 0                                                     # Z-string length of the hopping terms (JW order: up block, dn block)
    for a, b, _, _ in model.bonds:
        span += 2 * (abs(a - b) - 1)
    return {"q": 2 * n, "lambda1": lam1, "shots_per_eval": shots, "quantum_cost": shots * qc["n_energy_evaluations"], "jw_span": span}


def _build_base(task):
    cfg, base_idx, system, proto, ext = task
    seed = cfg["seed"]
    d = cfg["data"]
    if ext is None:
        rng = np.random.default_rng([seed, base_idx])
        species = tuple(system.split("-"))
        reps = REPS[proto][int(rng.integers(len(REPS[proto])))]
        x_B = float(rng.uniform(*d["composition_range"]))
        swap = float(rng.uniform(0.0, d["swap_max"])) if PROTOTYPES[proto][2] else 0.0
        pristine, binfo = build_pristine(proto, species, x_B, reps, rng, swap)
        source = "generated"
    else:                                            # user-supplied structure (e.g. Materials Project / JARVIS CIF)
        pristine = ext
        syms0 = pristine.get_chemical_symbols()
        binfo = {"x_B": float(np.mean([s == sorted(set(syms0))[-1] for s in syms0])), "swap_frac": 0.0}
        source = "external"
    return _rows_from_pristine(cfg, base_idx, system, proto, pristine, binfo, source)


def _rows_from_pristine(cfg, base_idx, system, proto, pristine, binfo, source):
    seed = cfg["seed"]
    d = cfg["data"]
    bonds0 = bond_graph(pristine, cfg["model"]["bond_cutoff_factor"])
    cn_ideal = coordination(len(pristine), bonds0)
    rows = []
    size_probs = {int(k): v for k, v in d["fragment_sizes"].items()}
    for v in range(d["variants_per_base"]):
        rv = np.random.default_rng([seed, base_idx, 1000 + v])
        atoms, kept, vinfo = apply_variant(pristine, rv, cfg)
        bonds = bond_graph(atoms, cfg["model"]["bond_cutoff_factor"])
        cn = coordination(len(atoms), bonds)
        syms = atoms.get_chemical_symbols()
        nbr_sp = [[] for _ in atoms]
        dist = {}
        for a, b, r in bonds:
            nbr_sp[a].append(syms[b])
            nbr_sp[b].append(syms[a])
            dist[(a, b)] = r
        frags, ncov = partition(atoms, bonds, rv, size_probs, d["min_fragment_size"])
        ctx = {**vinfo, "swap_frac": binfo["swap_frac"]}
        for fi, members in enumerate(frags):
            loc = {m: k for k, m in enumerate(members)}
            pair = {(loc[a], loc[b]): r for (a, b), r in dist.items() if a in loc and b in loc}
            pair = {(min(a, b), max(a, b)): r for (a, b), r in pair.items()}
            model = build_fragment_model([syms[m] for m in members], pair, cfg["model"])
            t0 = time.perf_counter()
            ed = exact_ground(model, cfg["solver"]["max_spin_imbalance"])
            t_ed = time.perf_counter() - t0
            uhf = uhf_ground(model, cfg["solver"], np.random.default_rng([seed, base_idx, 1000 + v, fi]))
            row = {
                "mat_id": f"b{base_idx:04d}v{v}", "base_id": base_idx, "system": system, "prototype": proto,
                "frag_id": fi, "n_atoms_material": len(atoms), "n_atoms_covered": ncov, "source": source,
                "x_B": binfo["x_B"],
                "N_el": model.N_el, "E_ed": ed["E"], "E_uhf": uhf["E"],
                "sector_ed": str(ed["sector"]), "sector_uhf": str(uhf["sector"]),
                "uhf_iters": uhf["iters"], "uhf_flops": uhf["flops_proxy"], "uhf_time": uhf["time"], "ed_time": t_ed,
                "uhf_converged": int(uhf["converged"]),
            }
            row.update(struct_features(model, members, cn, cn_ideal, kept, nbr_sp, ctx))
            row.update(one_body_features(model))
            row.update(uhf_features(uhf, model.n))
            row.update(quantum_cost_columns(model, cfg))
            rows.append(row)
    return rows


def build_dataset(cfg: dict, n_jobs: int = 2, verbose: bool = True) -> pd.DataFrame:
    d = cfg["data"]
    systems = list(d["systems"])
    rng = np.random.default_rng(cfg["seed"])
    tasks = []
    for b in range(d["n_base"]):
        system = systems[b % len(systems)]                           # balanced over chemical systems
        protos = d["systems"][system]
        proto = protos[int(rng.integers(len(protos)))]
        tasks.append((cfg, b, system, proto, None))
    t0 = time.time()
    out = Parallel(n_jobs=n_jobs, verbose=10 if verbose else 0)(delayed(_build_base)(t) for t in tasks)
    df = pd.DataFrame([r for rows in out for r in rows])
    df["E_c"] = (df["E_uhf"] - df["E_ed"]).clip(lower=0.0)          # exact value is >= 0 (variational); clip rounding noise
    df["E_c_raw"] = df["E_uhf"] - df["E_ed"]
    df["E_c_site"] = df["E_c"] / df["n_sites"]
    if verbose:
        print(f"built {len(df)} fragments from {df['mat_id'].nunique()} materials in {time.time() - t0:.0f}s")
    return df


def add_labels_and_splits(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Criticality label and train/val/test split by base structure (no leakage between variants)."""
    df = df.copy()
    df["critical"] = (df["E_c_site"] > cfg["label"]["tolerance_per_site"]).astype(int)
    rng = np.random.default_rng(cfg["seed"] + 1)
    bases = np.array(sorted(df["base_id"].unique()))
    perm = rng.permutation(bases)
    n = len(perm)
    n_tr, n_va = int(round(cfg["split"]["train"] * n)), int(round(cfg["split"]["val"] * n))
    split = {int(b): "train" for b in perm[:n_tr]}
    split.update({int(b): "val" for b in perm[n_tr:n_tr + n_va]})
    split.update({int(b): "test" for b in perm[n_tr + n_va:]})
    df["split"] = df["base_id"].map(split)
    return df


def save_dataset(df: pd.DataFrame, path: str | Path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, compression="gzip")


def load_dataset(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path)


def fragment_models(cfg: dict, base_idx: int, system: str, proto: str):
    """Regenerate the fragment Hamiltonian models of one base structure (same random streams as ``_build_base``).

    Yields (mat_id, frag_id, FragmentModel).  Used by the quantum-solver calibration, which needs the Hamiltonian
    itself (the dataset stores only features and energies).  A unit test checks that exact energies agree with the dataset.
    """
    seed, d = cfg["seed"], cfg["data"]
    species = tuple(system.split("-"))
    rng = np.random.default_rng([seed, base_idx])
    reps = REPS[proto][int(rng.integers(len(REPS[proto])))]
    x_B = float(rng.uniform(*d["composition_range"]))
    swap = float(rng.uniform(0.0, d["swap_max"])) if PROTOTYPES[proto][2] else 0.0
    pristine, _ = build_pristine(proto, species, x_B, reps, rng, swap)
    size_probs = {int(k): v for k, v in d["fragment_sizes"].items()}
    for v in range(d["variants_per_base"]):
        rv = np.random.default_rng([seed, base_idx, 1000 + v])
        atoms, kept, vinfo = apply_variant(pristine, rv, cfg)
        bonds = bond_graph(atoms, cfg["model"]["bond_cutoff_factor"])
        syms = atoms.get_chemical_symbols()
        dist = {(a, b): r for a, b, r in bonds}
        frags, _ = partition(atoms, bonds, rv, size_probs, d["min_fragment_size"])
        for fi, members in enumerate(frags):
            loc = {m: k for k, m in enumerate(members)}
            pair = {(loc[a], loc[b]): r for (a, b), r in dist.items() if a in loc and b in loc}
            pair = {(min(a, b), max(a, b)): r for (a, b), r in pair.items()}
            yield f"b{base_idx:04d}v{v}", fi, build_fragment_model([syms[m] for m in members], pair, cfg["model"])


def fragment_layout(cfg: dict, base_idx: int, system: str, proto: str, variant: int):
    """Atoms, bonds and fragment membership of ONE variant (same random streams as ``_build_base``); used for figures."""
    seed, d = cfg["seed"], cfg["data"]
    rng = np.random.default_rng([seed, base_idx])
    reps = REPS[proto][int(rng.integers(len(REPS[proto])))]
    x_B = float(rng.uniform(*d["composition_range"]))
    swap = float(rng.uniform(0.0, d["swap_max"])) if PROTOTYPES[proto][2] else 0.0
    pristine, _ = build_pristine(proto, tuple(system.split("-")), x_B, reps, rng, swap)
    size_probs = {int(k): v for k, v in d["fragment_sizes"].items()}
    rv = np.random.default_rng([seed, base_idx, 1000 + variant])
    atoms, kept, vinfo = apply_variant(pristine, rv, cfg)
    bonds = bond_graph(atoms, cfg["model"]["bond_cutoff_factor"])
    frags, _ = partition(atoms, bonds, rv, size_probs, d["min_fragment_size"])
    return atoms, bonds, frags
