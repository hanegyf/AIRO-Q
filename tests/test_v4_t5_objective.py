import numpy as np
import pandas as pd

from airoq.t5.objective import coupled_curve, coupled_error, neighbours, pair_index, pair_kappa


def toy():
    regions = pd.DataFrame({"mat_id": ["m", "m", "m", "n"], "frag_id": [0, 1, 2, 0], "E_c": [1.0, 2.0, 3.0, 4.0],
                            "n_sites": [3, 4, 5, 3], "quantum_cost": [10.0, 20.0, 30.0, 40.0]})
    pairs = pd.DataFrame({"mat_id": ["m", "m"], "fi": [0, 1], "fj": [1, 2], "E_c_pair": [3.5, 4.0]})
    return regions, pairs


def test_index_and_kappa():
    r, p = toy()
    ii, jj = pair_index(r, p)
    assert ii.tolist() == [0, 1] and jj.tolist() == [1, 2]
    assert np.allclose(pair_kappa(r, p), [0.5, 0.0])
    assert neighbours(4, ii, jj) == [[1], [0, 2], [1], []]


def test_coupled_error_counts_kappa_unless_both_routed():
    r, p = toy()
    ii, jj = pair_index(r, p)
    k = np.array([0.5, 0.25])
    e, n = r["E_c"].to_numpy(), r["n_sites"].to_numpy(float)
    Z = np.array([[False] * 4, [True, True, False, False], [True, False, False, False], [True] * 4])
    err = coupled_error(Z, e, n, ii, jj, k)
    assert np.allclose(err * n.sum(), [10.75, 7.25, 9.75, 0.0])
    err2, cf = coupled_curve(Z, e, n, r["quantum_cost"].to_numpy(), ii, jj, k)
    assert np.allclose(err2, err) and np.allclose(cf, [0.0, 0.3, 0.1, 1.0])
