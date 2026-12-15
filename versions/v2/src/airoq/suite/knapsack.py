import numpy as np

from airo_qs.evaluation.protocol import select
from airo_qs.routing.resource_aware import solve_knapsack


def knapsack_decisions(v_val, c_val, errw_val, v_test, c_test, eps_grid, n_budgets=16, time_limit=3.0) -> np.ndarray:
    v_val, c_val, errw_val = (np.asarray(a, dtype=float) for a in (v_val, c_val, errw_val))
    v_test, c_test = np.asarray(v_test, dtype=float), np.asarray(c_test, dtype=float)
    fracs = np.linspace(0.0, 1.0, n_budgets + 1)
    ok_val, ok_test = np.ones(len(v_val), bool), np.ones(len(v_test), bool)
    err, cost = np.zeros(len(fracs)), np.zeros(len(fracs))
    for j, f in enumerate(fracs):
        zv = np.asarray(solve_knapsack(v_val, c_val, f * c_val.sum() * (1 + 1e-9), ok_val, time_limit), dtype=bool)
        err[j], cost[j] = errw_val[~zv].sum(), c_val[zv].sum()
    cache = {}
    Z = np.zeros((len(eps_grid), len(v_test)), dtype=bool)
    for k, eps in enumerate(eps_grid):
        j = select(err, cost, "eps", eps)
        if j not in cache:  # each budget fraction is solved once on the test split
            budget = fracs[j] * c_test.sum() * (1 + 1e-9)
            cache[j] = np.asarray(solve_knapsack(v_test, c_test, budget, ok_test, time_limit), dtype=bool)
        Z[k] = cache[j]
    return Z
