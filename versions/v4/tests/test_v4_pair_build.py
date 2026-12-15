import numpy as np
import pandas as pd

from airo_qs.config import load_config
from airo_qs.simulation.exact import exact_ground
from airoq.t5.pair_build import build_pairs, solve_pair
from airoq.t5.pairs import fragment_pairs

CFG = load_config("versions/v4/configs/v4_c4dev.yaml")


def test_solve_pair_fields():
    mat_id, fi, fj, pm = next(iter(fragment_pairs(CFG, 0, "Ni-Al", "A1", max_sites=7)))
    r = solve_pair(pm, CFG["solver"], np.random.default_rng(0))
    assert set(r) == {"n_sites", "N_el", "E_uhf", "E_ed", "E_c_pair", "t_pair"}
    assert r["n_sites"] == pm.n and r["N_el"] == pm.N_el
    assert np.isclose(r["E_ed"], exact_ground(pm, CFG["solver"]["max_spin_imbalance"])["E"])
    assert np.isclose(r["E_c_pair"], r["E_uhf"] - r["E_ed"]) and r["E_c_pair"] > -1e-9


def test_build_pairs_rows_and_determinism():
    df = pd.DataFrame({"base_id": [0, 0, 1], "system": ["Ni-Al", "Ni-Al", "Fe-Cr"], "prototype": ["A1", "A1", "A2"]})
    out = build_pairs(df, CFG, n_jobs=1, max_sites=7)
    n_ref = sum(1 for b, s, p in [(0, "Ni-Al", "A1"), (1, "Fe-Cr", "A2")] for _ in fragment_pairs(CFG, b, s, p, max_sites=7))
    assert len(out) == n_ref > 0
    assert list(out.columns) == ["mat_id", "fi", "fj", "n_sites", "N_el", "E_uhf", "E_ed", "E_c_pair", "t_pair"]
    assert (out["n_sites"] <= 7).all() and (out["fi"] < out["fj"]).all()
    again = build_pairs(df, CFG, n_jobs=1, max_sites=7)
    assert np.allclose(out["E_uhf"], again["E_uhf"]) and np.allclose(out["E_ed"], again["E_ed"])
