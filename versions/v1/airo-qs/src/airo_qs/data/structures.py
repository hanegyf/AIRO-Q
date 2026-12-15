"""Generation of crystal structures (prototype + chemistry + defects + strain + temperature) and external-file loading.

Why generated structures?  Materials Project / JARVIS / OQMD are not reachable from the development sandbox (egress
policy), so the benchmark builds structures from standard crystal prototypes (Strukturbericht A1, A2, A3, B2, L1_2, L1_0)
whose volume per atom follows an additive rule from experimental elemental data in ASE (Vegard-type, by volume).
Real database structures can be dropped into ``data/external`` as CIF/POSCAR files and go through the same pipeline
(``load_external_structures``).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from ase import Atoms
from ase.io import read as ase_read

from .elements import element_props

# prototype: (unit-cell matrix at unit scale, fractional basis, roles per basis site or None for random alloys)
_R3 = np.sqrt(3.0)
PROTOTYPES = {
    "A1": (np.eye(3), [(0, 0, 0), (.5, .5, 0), (.5, 0, .5), (0, .5, .5)], None),
    "A2": (np.eye(3), [(0, 0, 0), (.5, .5, .5)], None),
    "A3": (np.array([[1, 0, 0], [-.5, _R3 / 2, 0], [0, 0, 1.60]]), [(1 / 3, 2 / 3, .25), (2 / 3, 1 / 3, .75)], None),
    "B2": (np.eye(3), [(0, 0, 0), (.5, .5, .5)], ["A", "B"]),
    "L12": (np.eye(3), [(0, 0, 0), (.5, .5, 0), (.5, 0, .5), (0, .5, .5)], ["B", "A", "A", "A"]),   # A3B
    "L10": (np.diag([1.0, 1.0, np.sqrt(2.0)]), [(0, 0, 0), (.5, .5, .5)], ["A", "B"]),
}
REPS = {
    "A1": [(2, 2, 2), (3, 2, 2), (2, 2, 3), (3, 3, 2)],
    "L12": [(2, 2, 2), (3, 2, 2), (2, 2, 3), (3, 3, 2)],
    "A2": [(3, 3, 3), (3, 3, 2), (4, 3, 3), (4, 4, 2)],
    "B2": [(3, 3, 3), (3, 3, 2), (4, 3, 3), (4, 4, 2)],
    "A3": [(3, 3, 3), (4, 3, 2), (3, 3, 2)],
    "L10": [(3, 3, 3), (4, 4, 2), (3, 3, 2)],
}


def _cell_volume(M):
    return abs(np.linalg.det(M))


def build_pristine(prototype: str, species: tuple[str, str], x_B: float, reps, rng: np.random.Generator, swap_frac: float):
    """Pristine supercell with chemistry assigned.  Returns (Atoms, info)."""
    cell0, basis, roles = PROTOTYPES[prototype]
    A, B = species
    nb = len(basis)
    nrep = int(np.prod(reps))
    pos_frac = []
    role_list = []
    for ix in range(reps[0]):
        for iy in range(reps[1]):
            for iz in range(reps[2]):
                for b, f in enumerate(basis):
                    pos_frac.append((np.array(f) + (ix, iy, iz)) / np.array(reps))
                    role_list.append(roles[b] if roles else None)
    N = nrep * nb
    symbols = np.empty(N, dtype=object)
    if roles is None:                              # random substitutional alloy with exact composition x_B
        nB = int(round(x_B * N))
        idx = rng.permutation(N)
        symbols[:] = A
        symbols[idx[:nB]] = B
    else:                                          # ordered compound, optional antisite swaps
        for i, r in enumerate(role_list):
            symbols[i] = A if r == "A" else B
        nswap = int(round(swap_frac * N / 2))
        a_idx = np.flatnonzero(symbols == A)
        b_idx = np.flatnonzero(symbols == B)
        nswap = min(nswap, len(a_idx), len(b_idx))
        if nswap:
            ia = rng.choice(a_idx, nswap, replace=False)
            ib = rng.choice(b_idx, nswap, replace=False)
            symbols[ia], symbols[ib] = B, A
    comp = {s: float(np.mean(symbols == s)) for s in (A, B)}
    v_atom = sum(comp[s] * element_props(s)["vol_atom"] for s in comp)           # additive volume rule
    scale = (v_atom * nb / _cell_volume(cell0)) ** (1 / 3)
    cell = (cell0 * scale) * np.array(reps)[:, None]
    atoms = Atoms(symbols=list(symbols), scaled_positions=np.array(pos_frac), cell=cell, pbc=True)
    info = {"prototype": prototype, "reps": tuple(reps), "x_B": comp[B], "swap_frac": float(swap_frac), "n_pristine": N}
    return atoms, info


def apply_variant(atoms: Atoms, rng: np.random.Generator, cfg: dict):
    """Strain + vacancies + thermal displacements.  Returns (Atoms, kept_original_indices, info)."""
    d = cfg["data"]
    N = len(atoms)
    T = float(rng.uniform(*d["T_range"]))
    eps_h = float(rng.uniform(-d["strain_max"], d["strain_max"]))
    eps_s = float(rng.uniform(0.0, d["strain_max"]))
    S = rng.normal(size=(3, 3))
    S = (S + S.T) / 2
    S -= np.trace(S) / 3 * np.eye(3)
    S = S / max(np.linalg.norm(S), 1e-12) * eps_s
    strain = eps_h * np.eye(3) / 3.0 * 3.0 + S                  # hydrostatic part eps_h per axis, plus traceless shear
    new = atoms.copy()
    new.set_cell(atoms.cell.array @ (np.eye(3) + strain), scale_atoms=True)
    v = float(rng.uniform(0.0, d["vacancy_max"]))
    nvac = int(round(v * N))
    keep = np.sort(rng.permutation(N)[nvac:]) if nvac else np.arange(N)
    new = new[keep]
    sigma = d["sigma_T_ref"] * np.sqrt(T / 300.0)
    new.positions = new.positions + rng.normal(0.0, sigma, size=new.positions.shape)
    info = {"T": T, "strain_h": eps_h, "strain_s": eps_s, "vac_frac": nvac / N, "sigma_T": float(sigma)}
    return new, keep, info


def load_external_structures(directory: str | Path, min_atoms: int = 32):
    """Read CIF / POSCAR / extxyz files (e.g. downloaded from Materials Project or JARVIS) as extra base structures.

    Only structures that contain exclusively elements with fcc/bcc/hcp reference data are used; small cells are repeated
    to at least ``min_atoms`` atoms.  Returns a list of (name, Atoms).
    """
    out = []
    p = Path(directory)
    if not p.exists():
        return out
    for f in sorted(p.iterdir()):
        if f.suffix.lower() not in {".cif", ".vasp", ".poscar", ".xyz", ".extxyz"} and f.name.upper() != "POSCAR":
            continue
        try:
            at = ase_read(str(f))
            for s in set(at.get_chemical_symbols()):
                element_props(s)
        except Exception:
            continue
        reps = [1, 1, 1]
        while len(at) * int(np.prod(reps)) < min_atoms:
            reps[int(np.argmin(reps))] += 1
        out.append((f.stem, at.repeat(tuple(reps))))
    return out
