import time
from functools import lru_cache

import cvxpy as cp
import numpy as np

from airoq.bits4.sdp_maps import g_map, pair_list, q_map, trace_map


def spin_of(p, n):
    return 1 if p < n else -1


def pair_blocks(n):
    pairs = pair_list(2 * n)
    return {s: [i for i, (p, q) in enumerate(pairs) if spin_of(p, n) + spin_of(q, n) == s] for s in (2, 0, -2)}


def unit_blocks(n):
    K = 2 * n
    return {s: [p * K + q for p in range(K) for q in range(K) if spin_of(p, n) - spin_of(q, n) == s] for s in (2, 0, -2)}


@lru_cache(maxsize=1)
def _problem_block(n, N):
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
    Qs = cp.reshape(Aq @ xD + Bq @ xg + cq, (M, M), order="C")
    Qs = (Qs + Qs.T) / 2
    Ag, Bg = g_map(K)
    Gs = cp.reshape(Ag @ xD + Bg @ xg, (K * K, K * K), order="C")
    Gs = (Gs + Gs.T) / 2
    At = trace_map(K)
    cons = [cp.trace(g) == N, At @ xD == (N - 1) * xg]
    pb = [np.array(idx) for idx in pair_blocks(n).values()]
    for idx in pb:
        cons += [D[np.ix_(idx, idx)] >> 0, Qs[np.ix_(idx, idx)] >> 0]  # each spin block is a smaller PSD cone
    for a in range(len(pb)):
        for b in range(a + 1, len(pb)):
            cons.append(D[np.ix_(pb[a], pb[b])] == 0)  # S_z conservation kills off-block entries
    cons += [Gs[np.ix_(np.array(idx), np.array(idx))] >> 0 for idx in unit_blocks(n).values()]
    u, d = np.arange(n), np.arange(n, K)
    for blk in (u, d):
        gb = g[np.ix_(blk, blk)]
        cons += [gb >> 0, np.eye(n) - gb >> 0]
    cons.append(g[np.ix_(u, d)] == 0)
    ku = [pid[(i, n + i)] for i in range(n)]
    energy = cp.sum(cp.multiply(hP, g)) + uP @ cp.hstack([D[k, k] for k in ku])
    return cp.Problem(cp.Minimize(energy), cons), hP, uP


def sdp_lower_bound_block(h, U, N_el, solver="CLARABEL"):
    h, U = np.asarray(h, float), np.asarray(U, float)
    prob, hP, uP = _problem_block(len(U), int(N_el))
    hP.value = np.kron(np.eye(2), h)
    uP.value = U
    t0 = time.perf_counter()
    kw = {"static_regularization_constant": 1e-6, "reduced_tol_gap_abs": 1e-6, "reduced_tol_gap_rel": 1e-6, "reduced_tol_feas": 1e-6} if solver == "CLARABEL" else {}  # redundant equalities make the KKT system near-singular
    prob.solve(solver=solver, **kw)
    return {"e_lb": float(prob.value), "status": prob.status, "time": time.perf_counter() - t0}
