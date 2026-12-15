# SDP lower bounds on the ground energy: PQG maps, full 2-RDM SDP, spin-block SDP and spin-sector SDP (certificate C).
# Structure refactor (2026-12-15): this module joins 4 small modules. The code of each module follows unchanged,
# under a header with its old path. Only the import lines moved to the top; imports between these modules were removed.

import time
from functools import lru_cache

import numpy as np
import scipy.sparse as sp
import cvxpy as cp


# ----- from src/airoq/bits4/sdp_maps.py (was module airoq.bits4.sdp_maps) -----
def pair_list(K):
    return [(p, q) for p in range(K) for q in range(p + 1, K)]


def d_entry(a, b, c, d, pid, M):
    if a == b or c == d:
        return None
    sign = (1.0 if a < b else -1.0) * (1.0 if c < d else -1.0)
    return sign, pid[(min(a, b), max(a, b))] * M + pid[(min(c, d), max(c, d))]


def dl(i, j):
    return 1.0 if i == j else 0.0


def csr(vals, rows, cols, shape):
    return sp.csr_matrix((vals, (rows, cols)), shape=shape)


def q_map(K):
    pairs = pair_list(K)
    M = len(pairs)
    cq = np.zeros(M * M)
    ra, rb, cb, vb = [], [], [], []
    for I, (p, q) in enumerate(pairs):
        for J, (r, s) in enumerate(pairs):
            row = I * M + J
            cq[row] = dl(p, r) * dl(q, s) - dl(p, s) * dl(q, r)
            ra.append(row)
            for col, val in ((q * K + s, -dl(p, r)), (p * K + s, dl(q, r)), (q * K + r, dl(p, s)), (p * K + r, -dl(q, s))):
                if val != 0.0:
                    rb.append(row)
                    cb.append(col)
                    vb.append(val)
    Aq = csr(np.ones(len(ra)), ra, ra, (M * M, M * M))
    return Aq, csr(vb, rb, cb, (M * M, K * K)), cq


def g_map(K):
    pairs = pair_list(K)
    M = len(pairs)
    pid = {pr: i for i, pr in enumerate(pairs)}
    ra, ca, va, rb, cb, vb = [], [], [], [], [], []
    for p in range(K):
        for q in range(K):
            for r in range(K):
                for s in range(K):
                    row = (p * K + q) * K * K + (r * K + s)
                    if p == r:
                        rb.append(row)
                        cb.append(q * K + s)
                        vb.append(1.0)
                    e = d_entry(q, r, s, p, pid, M)
                    if e is not None:
                        ra.append(row)
                        ca.append(e[1])
                        va.append(-e[0])
    return csr(va, ra, ca, (K ** 4, M * M)), csr(vb, rb, cb, (K ** 4, K * K))


def trace_map(K):
    pairs = pair_list(K)
    M = len(pairs)
    pid = {pr: i for i, pr in enumerate(pairs)}
    rows, cols, vals = [], [], []
    for p in range(K):
        for r in range(K):
            for q in range(K):
                e = d_entry(p, q, r, q, pid, M)
                if e is not None:
                    rows.append(p * K + r)
                    cols.append(e[1])
                    vals.append(e[0])
    return csr(vals, rows, cols, (K * K, M * M))


# ----- from src/airoq/bits4/sdp_rdm.py (was module airoq.bits4.sdp_rdm) -----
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


# ----- from src/airoq/bits4/sdp_block.py (was module airoq.bits4.sdp_block) -----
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


# ----- from src/airoq/v5/sdp_sector.py (was module airoq.v5.sdp_sector) -----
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
