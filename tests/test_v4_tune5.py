import numpy as np

from airoq.spv4.region_graph import region_graph_route
from airoq.t5.objective import coupled_curve, neighbours
from airoq.t5.tune5 import apply_two5, select_eps, tune_score5, tune_two5


def chain(n=40, seed=0):
    rng = np.random.default_rng(seed)
    e = rng.uniform(0, 1, n)
    c = rng.uniform(1, 3, n)
    ns = np.full(n, 4.0)
    ii, jj = np.arange(n - 1), np.arange(1, n)
    k = rng.uniform(0, 0.3, n - 1)
    return e, c, ns, ii, jj, k


def test_select_eps():
    err = np.array([0.5, 0.3, 0.2, 0.1])
    cost = np.array([0.0, 0.2, 0.5, 0.9])
    assert select_eps(err, cost, [0.35, 0.2, 0.05]).tolist() == [1, 2, 3]


def test_tune_score5_meets_eps_on_the_tuning_rows():
    e, c, ns, ii, jj, k = chain()
    s = e / c
    eps = [0.05, 0.1, 0.2]
    thr = tune_score5(s, e, ns, c, ii, jj, k, eps)
    assert thr.shape == (3,)
    err, cf = coupled_curve(s[None, :] >= thr[:, None], e, ns, c, ii, jj, k)
    assert np.all(err <= np.array(eps) + 1e-12)
    assert np.all(np.diff(cf) <= 1e-12)


def test_tune_two5_and_apply():
    e, c, ns, ii, jj, k = chain()
    s = e / c
    nb = neighbours(len(e), ii, jj)
    eps = [0.05, 0.1, 0.2]
    P = tune_two5(region_graph_route, s, nb, e, ns, c, ii, jj, k, eps, n_q=15)
    assert P.shape == (3, 2) and np.all(P[:, 0] >= P[:, 1])
    Z = apply_two5(region_graph_route, s, nb, P)
    assert Z.shape == (3, len(e)) and Z.dtype == bool
    err, _ = coupled_curve(Z, e, ns, c, ii, jj, k)
    assert np.all(err <= np.array(eps) + 1e-12)
