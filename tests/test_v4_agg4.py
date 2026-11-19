import numpy as np
import pandas as pd

from airoq.evalx3.stats_points import curves, point_metrics
from airoq.v4.agg4 import to_result


def frame():
    return pd.DataFrame({"base_id": [5, 5, 7, 9], "mat_id": ["a", "a", "b", "c"], "frag_id": [0, 1, 0, 0],
                         "E_c": [1.0, 2.0, 3.0, 4.0], "n_sites": [3, 4, 5, 3], "quantum_cost": [10.0, 20.0, 30.0, 40.0]})


def test_additive_result_matches_direct_curve():
    te = frame()
    Z = {"A": np.array([[False] * 4, [True, False, True, False], [True] * 4]), "B": np.array([[False] * 4, [False, True, False, True], [True] * 4])}
    extra = {"A": np.full((3, 4), 0.5), "B": None}
    res = to_result(Z, extra, te, [0.3, 0.6], "T1", 20261007)
    assert res["routers"] == ["A", "B"] and res["err"].shape == (2, 3, 3) and list(res["base_ids"]) == [5, 7, 9]
    err, cost, frac = curves(res)
    assert np.allclose(err[0], [10 / 15, 6 / 15, 0.0]) and np.allclose(cost[0], [2 / 100, 42 / 100, 102 / 100])
    assert np.allclose(err[1], [10 / 15, 4 / 15, 0.0]) and np.allclose(frac[1], [0.0, 0.5, 1.0])
    m, void = point_metrics(res)
    assert m.shape == (2, 2) and not void.any()
    assert res["area"] == "T1" and res["seed"] == 20261007 and res["offset"] == 0.0 and res["frac_targets"].size == 0


def test_coupled_result_adds_open_pair_kappa():
    te = frame()
    pairs = {"ii": np.array([0, 1]), "jj": np.array([1, 2]), "kappa": np.array([0.5, 0.25])}
    Z = {"A": np.array([[False] * 4, [True, True, False, False]])}
    res = to_result(Z, {"A": None}, te, [0.3], "T5", 1, pairs=pairs)
    err, _, _ = curves(res)
    # all open: 10 + 0.75; route 0, 1: 7 + 0.25 (pair 1-2 open); per atom over 15 sites
    assert np.allclose(err[0], [10.75 / 15, 7.25 / 15])
    assert np.isclose(np.asarray(res["e_tot"]).sum(), 10.75)
