import numpy as np

from airo_qs.routing.resource_aware import solve_knapsack
from airoq.suite.knapsack import knapsack_decisions


def make(n, seed):
    rng = np.random.default_rng(seed)
    e = rng.gamma(1.0, 0.2, n) + 1e-3
    c = rng.uniform(1.0, 9.0, n)
    v = e * rng.uniform(0.7, 1.3, n)
    return v, c, e / (4.0 * n)


def test_shape_limits_and_monotone_cost():
    vv, cv, ev = make(120, 0)
    vt, ct, _ = make(90, 1)
    eps_grid = [0.0, 0.005, 0.02, 0.04, 9.0]
    Z = knapsack_decisions(vv, cv, ev, vt, ct, eps_grid, n_budgets=10, time_limit=5.0)
    assert Z.dtype == bool and Z.shape == (5, 90)
    assert Z[0].all() and not Z[-1].any()
    costs = Z @ ct
    assert np.all(np.diff(costs) <= 1e-9)


def test_matches_direct_solves():
    vv, cv, ev = make(100, 2)
    vt, ct, _ = make(80, 3)
    fracs = np.linspace(0.0, 1.0, 9)
    ok = np.ones(100, bool)
    val = [np.asarray(solve_knapsack(vv, cv, f * cv.sum(), ok, 5.0), bool) for f in fracs]
    err = np.array([ev[~z].sum() for z in val])
    cost = np.array([cv[z].sum() for z in val])
    eps = 0.02
    feas = np.flatnonzero(err <= eps + 1e-15)
    j = feas[np.argmin(cost[feas])]
    expect = np.asarray(solve_knapsack(vt, ct, fracs[j] * ct.sum(), np.ones(80, bool), 5.0), bool)
    Z = knapsack_decisions(vv, cv, ev, vt, ct, [eps], n_budgets=8, time_limit=5.0)
    assert np.isclose(Z[0] @ ct, expect @ ct)
    assert Z[0] @ ct <= fracs[j] * ct.sum() + 1e-9
