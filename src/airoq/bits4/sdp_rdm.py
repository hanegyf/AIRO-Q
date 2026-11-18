import time
from functools import lru_cache

import cvxpy as cp
import numpy as np

from airoq.bits4.sdp_maps import g_map, pair_list, q_map, trace_map


@lru_cache(maxsize=None)
def _problem(n, N):
    K = 2 * n
    pairs = pair_list(K)
    M = len(pairs)
    pid = {pr: i for i, pr in enumerate(pairs)}
    D = cp.Variable((M, M), symmetric=True)
    g = cp.Variable((K, K), symmetric=True)
    hP = cp.Parameter((K, K))
    uP = cp.Parameter(n)
    xD = cp.vec(D, order="C")
    xg = cp.vec(g, order="C")
    Aq, Bq, cq = q_map(K)
    Q = cp.reshape(Aq @ xD + Bq @ xg + cq, (M, M), order="C")
    Ag, Bg = g_map(K)
    G = cp.reshape(Ag @ xD + Bg @ xg, (K * K, K * K), order="C")
    At = trace_map(K)
    cons = [D >> 0, (Q + Q.T) / 2 >> 0, (G + G.T) / 2 >> 0, g >> 0, np.eye(K) - g >> 0, cp.trace(g) == N, At @ xD == (N - 1) * xg]
    ku = [pid[(i, n + i)] for i in range(n)]
    energy = cp.sum(cp.multiply(hP, g)) + uP @ cp.hstack([D[k, k] for k in ku])
    return cp.Problem(cp.Minimize(energy), cons), hP, uP


def sdp_lower_bound(h, U, N_el, solver="CLARABEL"):
    h, U = np.asarray(h, float), np.asarray(U, float)
    prob, hP, uP = _problem(len(U), int(N_el))
    hP.value = np.kron(np.eye(2), h)
    uP.value = U
    t0 = time.perf_counter()
    kw = {"static_regularization_constant": 1e-6, "reduced_tol_gap_abs": 1e-6, "reduced_tol_gap_rel": 1e-6, "reduced_tol_feas": 1e-6} if solver == "CLARABEL" else {}  # redundant equalities make the KKT system near-singular
    prob.solve(solver=solver, **kw)
    return {"e_lb": float(prob.value), "status": prob.status, "time": time.perf_counter() - t0}
