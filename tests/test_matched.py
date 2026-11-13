import numpy as np

from airo_qs.evaluation.metrics import cluster_bootstrap_weights
from airo_qs.evaluation.protocol import interp_cost_at_error
from airoq.evalx.matched import cost_at_targets, curve, decisions_from_thresholds, paired_bootstrap, summarize, tune_score_router


def make_data(n=60, seed=1):
    rng = np.random.default_rng(seed)
    e_c = rng.uniform(0.0, 0.6, n)
    n_sites = rng.integers(3, 7, n).astype(float)
    cost = rng.uniform(2e6, 2e7, n)
    groups = rng.integers(0, 12, n)
    return e_c, n_sites, cost, groups


def test_tune_matches_brute_force():
    e_c, n_sites, cost, _ = make_data()
    rng = np.random.default_rng(5)
    s = e_c / cost * rng.uniform(0.5, 1.5, len(e_c))
    err_w = e_c / n_sites.sum()
    eps_grid = [0.0, 0.005, 0.02, 0.05, 10.0]
    thr = tune_score_router(s, err_w, cost, eps_grid)
    assert thr.shape == (len(eps_grid),)
    cands = np.concatenate([[np.inf], np.unique(s)])
    for eps, t in zip(eps_grid, thr):
        z = s >= t
        best = min(cost[s >= c].sum() for c in cands if err_w[~(s >= c)].sum() <= eps + 1e-15)
        assert err_w[~z].sum() <= eps + 1e-15
        assert np.isclose(cost[z].sum(), best)
    assert np.isinf(thr[-1])


def test_decisions_from_thresholds():
    s = np.array([0.1, 0.5, 0.9])
    Z = decisions_from_thresholds(s, np.array([np.inf, 0.5, 0.0]))
    assert Z.dtype == bool and Z.shape == (3, 3)
    assert Z.tolist() == [[False, False, False], [False, True, True], [True, True, True]]


def test_curve_by_hand():
    e_c = np.array([1.0, 2.0, 3.0])
    n_sites = np.array([2.0, 2.0, 6.0])
    cost = np.array([1.0, 1.0, 2.0])
    Z = np.array([[False, False, False], [False, False, True], [True, True, True]])
    err, cf = curve(Z, e_c, n_sites, cost)
    np.testing.assert_allclose(err, [0.6, 0.3, 0.0])
    np.testing.assert_allclose(cf, [0.0, 0.5, 1.0])
    w = np.array([2.0, 0.0, 1.0])
    err, cf = curve(Z, e_c, n_sites, cost, w=w)
    np.testing.assert_allclose(err, [5.0 / 10.0, 2.0 / 10.0, 0.0])
    np.testing.assert_allclose(cf, [0.0, 0.5, 1.0])


def test_cost_at_targets_nan_rule():
    err = np.array([0.04, 0.02, 0.01])
    cf = np.array([0.1, 0.3, 0.5])
    out = cost_at_targets(err, cf, [0.005, 0.015, 0.02, 0.05])
    np.testing.assert_allclose(out, [1.0, 0.4, 0.3, 1.0])
    assert np.isclose(out[1], interp_cost_at_error(err, cf, 0.015))


def test_paired_bootstrap_against_slow_reference():
    e_c, n_sites, cost, groups = make_data(n=80, seed=3)
    rng = np.random.default_rng(9)
    sa = e_c / cost * rng.uniform(0.6, 1.4, len(e_c))
    sb = e_c * rng.uniform(0.6, 1.4, len(e_c))
    qs = np.linspace(1.0, 0.0, 9)
    Za = decisions_from_thresholds(sa, np.quantile(sa, qs))
    Zb = decisions_from_thresholds(sb, np.quantile(sb, qs))
    targets = [0.01, 0.02, 0.04]
    out = paired_bootstrap(Za, Zb, e_c, n_sites, cost, groups, targets, n_boot=40, seed=777)
    assert out["cost_a"].shape == (40, 3) and out["cost_b"].shape == (40, 3) and out["rel"].shape == (40, 3)
    W = cluster_bootstrap_weights(groups, 40, 777)
    for b in (0, 7, 39):
        ea, ca = curve(Za, e_c, n_sites, cost, w=W[b])
        eb, cb = curve(Zb, e_c, n_sites, cost, w=W[b])
        ra, rb = cost_at_targets(ea, ca, targets), cost_at_targets(eb, cb, targets)
        np.testing.assert_allclose(out["cost_a"][b], ra)
        np.testing.assert_allclose(out["cost_b"][b], rb)
        np.testing.assert_allclose(out["rel"][b], (ra - rb) / rb)
    same = paired_bootstrap(Za, Za, e_c, n_sites, cost, groups, targets, n_boot=10, seed=1)
    assert np.all(same["rel"] == 0.0)


def test_summarize():
    rel = np.arange(200, dtype=float).reshape(100, 2)
    s = summarize(rel)
    np.testing.assert_allclose(s["mean"], rel.mean(axis=0))
    np.testing.assert_allclose(s["lo"], np.percentile(rel, 2.5, axis=0))
    np.testing.assert_allclose(s["hi"], np.percentile(rel, 97.5, axis=0))
