import time
from functools import lru_cache

import cvxpy as cp
import numpy as np
import scipy.sparse as sp

from airoq.bits4.sdp_block import pair_blocks, spin_of, unit_blocks
from airoq.bits4.sdp_maps import d_entry, g_map, pair_list, q_map, trace_map


def ground_sector(n, N):
    # SU(2) symmetry: the ground multiplet always contains S_z = 0 (N even) or S_z = 1/2 (N odd), so this sector holds E_0
    nu = (N + 1) // 2
    return nu, N - nu


def spin_trace_map(K, n, sigma):
    # partial contraction over the second index restricted to spin sigma: sum_{q in sigma} D[(p,q),(r,q)]
    pairs = pair_list(K)
    M = len(pairs)
    pid = {pr: i for i, pr in enumerate(pairs)}
    rows, cols, vals = [], [], []
    for p in range(K):
        for r in range(K):
            for q in range(K):
                if spin_of(q, n) != sigma:
                    continue
                e = d_entry(p, q, r, q, pid, M)
                if e is not None:
                    rows.append(p * K + r)
                    cols.append(e[1])
                    vals.append(e[0])
    return sp.csr_matrix((vals, (rows, cols)), shape=(K * K, M * M))


@lru_cache(maxsize=1)
def _problem_sector(n, N):
    K = 2 * n
    nu, nd = ground_sector(n, N)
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
    cons = [cp.trace(g) == N, trace_map(K) @ xD == (N - 1) * xg]
    pb = pair_blocks(n)
    for idx in pb.values():
        idx = np.array(idx)
        cons += [D[np.ix_(idx, idx)] >> 0, Qs[np.ix_(idx, idx)] >> 0]
    keys = list(pb)
    for a in range(3):
        for b in range(a + 1, 3):
            cons.append(D[np.ix_(np.array(pb[keys[a]]), np.array(pb[keys[b]]))] == 0)
    cons += [Gs[np.ix_(np.array(idx), np.array(idx))] >> 0 for idx in unit_blocks(n).values()]
    u, d = np.arange(n), np.arange(n, K)
    for blk in (u, d):
        gb = g[np.ix_(blk, blk)]
        cons += [gb >> 0, np.eye(n) - gb >> 0]
    cons.append(g[np.ix_(u, d)] == 0)
    # sector constraints (new in v5): fixed N_up and N_down, and the spin-resolved contractions they imply
    cons += [cp.trace(g[np.ix_(u, u)]) == nu, cp.trace(g[np.ix_(d, d)]) == nd]
    for sigma, ns in ((1, nu), (-1, nd)):
        W = np.array([[ns - (1.0 if spin_of(p, n) == sigma else 0.0) for r in range(K)] for p in range(K)])
        cons.append(spin_trace_map(K, n, sigma) @ xD == cp.multiply(W.reshape(-1), xg))
    ku = [pid[(i, n + i)] for i in range(n)]
    energy = cp.sum(cp.multiply(hP, g)) + uP @ cp.hstack([D[k, k] for k in ku])
    return cp.Problem(cp.Minimize(energy), cons), hP, uP


def sdp_lower_bound_sector(h, U, N_el, solver="CLARABEL"):
    h, U = np.asarray(h, float), np.asarray(U, float)
    prob, hP, uP = _problem_sector(len(U), int(N_el))
    hP.value = np.kron(np.eye(2), h)
    uP.value = U
    t0 = time.perf_counter()
    kw = {"static_regularization_constant": 1e-6, "reduced_tol_gap_abs": 1e-6, "reduced_tol_gap_rel": 1e-6, "reduced_tol_feas": 1e-6} if solver == "CLARABEL" else {}
    prob.solve(solver=solver, **kw)
    return {"e_lb": float(prob.value), "status": prob.status, "time": time.perf_counter() - t0}
