"""Resource-aware routing as a constrained optimisation problem.

Decision variable  z_i in {0,1}  (1 = solve region i on the quantum device).  With region cost c_i (modelled quantum
cost), predicted correlation energy v_i = E_c,i (estimate from the ML regression head), qubits q_i and circuit depth d_i:

    minimise   J(z) = lambda_q * sum_i c_i z_i  +  lambda_c * sum_i C_c,i  +  lambda_e * sum_i v_i (1 - z_i)
    subject to  sum_i v_i (1 - z_i) <= eps * N_atoms          (predicted simulation-error budget)
                z_i <= g_i * 1[q_i <= Q_max] * 1[d_i <= D_max]  (gate g_i from the span program; hardware limits)

The classical cost sum_i C_c,i is the same for every z (the cheap solver is run on every region, quantum regions also
use it for initial states and diagnostics), so it drops out of the optimisation.  Moving the error budget to the
objective (Lagrangian) gives the equivalent 0-1 knapsack: maximise sum_i v_i z_i subject to sum_i c_i z_i <= B, which is
solved exactly here with a MILP (HiGHS).  Sweeping the budget B traces the Pareto frontier of error vs quantum cost.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def solve_knapsack(value: np.ndarray, cost: np.ndarray, budget: float, allowed: np.ndarray, time_limit: float = 20.0) -> np.ndarray:
    """Exact 0-1 knapsack over the allowed items: max sum v z  s.t. sum c z <= budget."""
    value = np.asarray(value, float)
    cost = np.asarray(cost, float)
    allowed = np.asarray(allowed, bool)
    idx = np.flatnonzero(allowed & (value > 0))
    z = np.zeros(len(value), dtype=bool)
    if idx.size == 0 or budget <= 0:
        return z
    v, c = value[idx], cost[idx]
    if c.sum() <= budget:
        z[idx] = True
        return z
    scale = c.max()
    res = milp(
        c=-v,
        constraints=LinearConstraint((c / scale)[None, :], -np.inf, budget / scale),
        integrality=np.ones(len(idx)),
        bounds=Bounds(0, 1),
        options={"time_limit": time_limit, "mip_rel_gap": 1e-4},
    )
    if res.x is None:                               # fall back to greedy by value density
        order = np.argsort(-(v / c))
        run = np.cumsum(c[order])
        z[idx[order[run <= budget]]] = True
        return z
    z[idx[res.x > 0.5]] = True
    return z


def frontier(value, cost, allowed, budgets) -> list[np.ndarray]:
    return [solve_knapsack(value, cost, b, allowed) for b in budgets]


def hardware_feasible(q: np.ndarray, depth: np.ndarray, Q_max: float | None, D_max: float | None) -> np.ndarray:
    ok = np.ones(len(q), dtype=bool)
    if Q_max is not None:
        ok &= q <= Q_max
    if D_max is not None:
        ok &= depth <= D_max
    return ok
