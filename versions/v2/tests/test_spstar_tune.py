import numpy as np

from airoq.spstar.function import decide
from airoq.spstar.tune import RATIOS, candidates, tune


def make(n=400, seed=0):
    rng = np.random.default_rng(seed)
    e = rng.gamma(1.0, 0.2, n)
    cost = rng.uniform(1.0, 9.0, n)
    r = e * rng.uniform(0.7, 1.3, n) / cost
    q = e * rng.uniform(0.5, 1.5, n) / cost
    i = e * rng.uniform(0.2, 1.8, n) / cost
    return r, q, i, e / (4.0 * n), cost


def test_candidates_grid():
    r, q, i, _, _ = make()
    C = candidates(r, q, i, n_a=11, n_side=3)
    assert RATIOS == (1.0, 0.9, 0.8, 0.65, 0.5)
    assert C.shape == (12 * 5 * 4 * 4, 4)
    a_levels = np.unique(C[:, 0])
    np.testing.assert_allclose(a_levels[:-1], np.unique(np.quantile(r, np.linspace(0, 1, 11))))
    assert np.isinf(a_levels[-1])
    fin = np.isfinite(C[:, 0])
    assert np.all(C[fin, 1] <= C[fin, 0] + 1e-15)
    np.testing.assert_allclose(np.unique(C[:, 2])[:-1], np.quantile(q, [0.5, 0.7, 0.9]))
    np.testing.assert_allclose(np.unique(C[:, 3])[:-1], np.quantile(i, [0.5, 0.7, 0.9]))
    assert np.isinf(C[:, 2]).any() and np.isinf(C[:, 3]).any()


def test_tune_is_the_validation_optimum_of_the_grid():
    r, q, i, err_w, cost = make(seed=1)
    eps_grid = [0.0, 0.004, 0.012, 0.03, 5.0]
    thr = tune(r, q, i, err_w, cost, eps_grid, n_a=21, n_side=3)
    assert thr.shape == (5, 4)
    C = candidates(r, q, i, n_a=21, n_side=3)
    errs = np.array([err_w[~decide(r, q, i, c)].sum() for c in C])
    costs = np.array([cost[decide(r, q, i, c)].sum() for c in C])
    for eps, t in zip(eps_grid, thr):
        z = decide(r, q, i, t)
        ok = errs <= eps + 1e-15
        assert err_w[~z].sum() <= eps + 1e-15
        assert np.isclose(cost[z].sum(), costs[ok].min())
    assert not decide(r, q, i, thr[-1]).any()


def test_never_worse_than_single_score_on_validation():
    r, q, i, err_w, cost = make(seed=2)
    thr = tune(r, q, i, err_w, cost, [0.01], n_a=41, n_side=4)[0]
    z = decide(r, q, i, thr)
    single = min(cost[r >= a].sum() for a in np.quantile(r, np.linspace(0, 1, 41)) if err_w[~(r >= a)].sum() <= 0.01)
    assert cost[z].sum() <= single + 1e-9
