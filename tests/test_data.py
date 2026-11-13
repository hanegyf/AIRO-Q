"""Structures, bond graphs, fragments, descriptors, and dataset leakage checks."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from ase.build import bulk

from airo_qs.config import ROOT, load_config
from airo_qs.data.elements import element_props
from airo_qs.data.fragments import bond_graph, coordination, partition
from airo_qs.data.structures import PROTOTYPES, REPS, build_pristine
from airo_qs.features.descriptors import one_body_features
from airo_qs.simulation.model import FragmentModel, build_fragment_model

CFG = load_config("configs/default.yaml")
DATASET = ROOT / "data" / "processed" / "dataset_default.csv.gz"


def test_element_properties_are_physical():
    ni = element_props("Ni")
    assert ni["chi"] == pytest.approx(1.91, abs=1e-6) and ni["period"] == 4 and ni["ref_structure"] == "fcc"
    assert 2.3 < ni["nn_dist"] < 2.7                                   # Ni nearest-neighbour distance ~ 2.49 A
    assert element_props("Fe")["ref_structure"] == "bcc"


def test_fcc_bond_graph_has_coordination_twelve():
    atoms = bulk("Ni", "fcc", a=3.52, cubic=True).repeat((2, 2, 2))
    cn = coordination(len(atoms), bond_graph(atoms, CFG["model"]["bond_cutoff_factor"]))
    assert set(cn) == {12}


@pytest.mark.parametrize("proto", list(PROTOTYPES))
def test_pristine_structures_have_requested_composition(proto):
    rng = np.random.default_rng(0)
    system = {"A1": ("Ni", "Al"), "A2": ("Fe", "Cr"), "A3": ("Ti", "Al"), "B2": ("Ni", "Al"), "L12": ("Ni", "Al"), "L10": ("Ti", "Al")}[proto]
    atoms, info = build_pristine(proto, system, 0.3, REPS[proto][0], rng, 0.0)
    frac = np.mean([s == system[1] for s in atoms.get_chemical_symbols()])
    assert len(atoms) >= 16
    assert frac == pytest.approx(info["x_B"], abs=1e-9)             # reported composition is the real one
    if proto in ("A1", "A2", "A3"):                                  # random solid solutions: near the requested value
        assert abs(frac - 0.3) < 0.1


def test_partition_gives_disjoint_connected_fragments_of_allowed_size():
    atoms = bulk("Ni", "fcc", a=3.52, cubic=True).repeat((3, 3, 3))
    bonds = bond_graph(atoms, CFG["model"]["bond_cutoff_factor"])
    frags, n_cov = partition(atoms, bonds, np.random.default_rng(0), {3: 0.25, 4: 0.25, 5: 0.25, 6: 0.25}, 3)
    members = [m for f in frags for m in f]
    assert len(members) == len(set(members)) == n_cov                  # disjoint
    adj = {}
    for a, b, _ in bonds:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    for f in frags:
        assert 3 <= len(f) <= 6
        seen, stack = {f[0]}, [f[0]]
        while stack:                                                   # connectivity by bonds inside the fragment
            u = stack.pop()
            for v in adj[u] & set(f):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        assert seen == set(f)


def test_fragment_model_parameters_follow_the_documented_formulas():
    m = build_fragment_model(["Ni", "Al"], {(0, 1): 2.5}, CFG["model"])
    kappa = CFG["model"]["kappa"]
    assert m.h[0, 0] == pytest.approx(-kappa * element_props("Ni")["chi"])
    assert m.h[1, 1] == pytest.approx(-kappa * element_props("Al")["chi"])
    assert m.U[0] == pytest.approx(CFG["model"]["U0"]) and m.U[1] == pytest.approx(CFG["model"]["U0"] * CFG["model"]["U_sp_factor"])
    assert m.h[0, 1] < 0 and m.h[0, 1] == m.h[1, 0]


def test_one_body_features_scale_correctly():
    h = np.array([[0.0, -1.0], [-1.0, 0.0]])
    a = one_body_features(FragmentModel(["Ni", "Ni"], h, np.array([2.0, 2.0]), 2, []))
    b = one_body_features(FragmentModel(["Ni", "Ni"], h, np.array([4.0, 4.0]), 2, []))
    assert a["bandwidth"] == pytest.approx(2.0)                        # eigenvalues -1, +1
    assert a["U_over_W"] == pytest.approx(1.0) and b["U_over_W"] == pytest.approx(2.0)
    assert b["corr_index"] == pytest.approx(2.0)                       # half filling: weight 1
    far = one_body_features(FragmentModel(["Ni", "Ni"], h, np.array([4.0, 4.0]), 4, []))
    assert far["corr_index"] == pytest.approx(0.0)                     # full band: no correlation index


@pytest.mark.skipif(not DATASET.exists(), reason="dataset not built")
def test_dataset_splits_have_no_base_structure_leakage_and_labels_are_consistent():
    df = pd.read_csv(DATASET)
    sets = {s: set(df[df.split == s].base_id) for s in ("train", "val", "test")}
    assert not (sets["train"] & sets["val"]) and not (sets["train"] & sets["test"]) and not (sets["val"] & sets["test"])
    assert (df.E_c >= -1e-9).all()                                     # UHF energy is never below the exact energy
    assert ((df.E_c_site > CFG["label"]["tolerance_per_site"]).astype(int) == df.critical).all()
    assert df.groupby("mat_id").split.nunique().max() == 1             # all fragments of a material share a split


@pytest.mark.skipif(not DATASET.exists(), reason="dataset not built")
def test_regenerated_fragments_reproduce_stored_exact_energies():
    from airo_qs.data.dataset import fragment_models
    from airo_qs.simulation.exact import exact_ground
    df = pd.read_csv(DATASET)
    r = df[df.base_id == 5].iloc[0]
    count = 0
    for mat, fi, model in fragment_models(CFG, 5, r.system, r.prototype):
        row = df[(df.mat_id == mat) & (df.frag_id == fi)].iloc[0]
        assert exact_ground(model, 4)["E"] == pytest.approx(row.E_ed, abs=1e-9)
        count += 1
    assert count > 5
