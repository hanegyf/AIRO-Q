import time
from functools import lru_cache

import cvxpy as cp
import numpy as np
import scipy.sparse as sp

from airoq.bits4.sdp_block import spin_of
from airoq.bits4.sdp_maps import d_entry, pair_list
from airoq.v5.sdp_sector import _problem_sector


def t2_map(K):
    # T2[(ij,k),(lm,n)] = <a+_i a+_j a_k a+_n a_m a_l> + <a+_n a_m a_l a+_i a+_j a_k>; normal ordering cancels the 3-body terms and leaves
    # d_kn D(ij;lm) - d_li D(nj;km) + d_lj D(ni;km) + d_mi D(nj;kl) - d_mj D(ni;kl) + (d_li d_mj - d_lj d_mi) g[n,k]
    pairs = pair_list(K)
    M = len(pairs)
    pid = {pr: i for i, pr in enumerate(pairs)}
    KM = K * M
    c = np.zeros(KM * KM)
    ra, ca, va, rb, cb, vb = [], [], [], [], [], []
    for I, (i, j) in enumerate(pairs):
        for k in range(K):
            R = I * K + k
            for J, (l, m) in enumerate(pairs):
                for n in range(K):
                    row = R * KM + J * K + n
                    terms = []
                    if k == n:
                        terms.append((1.0, (i, j, l, m)))
                    if l == i:
                        terms.append((-1.0, (n, j, k, m)))
                    if l == j:
                        terms.append((1.0, (n, i, k, m)))
                    if m == i:
                        terms.append((1.0, (n, j, k, l)))
                    if m == j:
                        terms.append((-1.0, (n, i, k, l)))
                    for coef, idx in terms:
                        e = d_entry(*idx, pid, M)
                        if e is not None:
                            ra.append(row)
                            ca.append(e[1])
                            va.append(coef * e[0])
                    w = float(l == i and m == j) - float(l == j and m == i)  # with i<j, l<m only the first can be nonzero
                    if w != 0.0:
                        rb.append(row)
                        cb.append(n * K + k)
                        vb.append(w)
    A = sp.csr_matrix((va, (ra, ca)), shape=(KM * KM, M * M))
    B = sp.csr_matrix((vb, (rb, cb)), shape=(KM * KM, K * K))
    return A, B, c


def t2_blocks(n):
    # row (ij,k) carries S_z = s_i + s_j - s_k (in units of 1/2); T2 does not couple different values for an S_z eigenstate
    K = 2 * n
    pairs = pair_list(K)
    sz = np.array([spin_of(i, n) + spin_of(j, n) - spin_of(k, n) for (i, j) in pairs for k in range(K)])
    return [np.flatnonzero(sz == s) for s in (3, 1, -1, -3) if np.any(sz == s)]


@lru_cache(maxsize=1)
def _problem_t2(n, N):
    K = 2 * n
    M = K * (K - 1) // 2
    base, hP, uP = _problem_sector(n, N)
    D = next(v for v in base.variables() if v.shape == (M, M))
    g = next(v for v in base.variables() if v.shape == (K, K))
    xD = cp.vec(D, order="C")
    xg = cp.vec(g, order="C")
    A, B, c = t2_map(K)
    KM = K * M
    cons = list(base.constraints)
    for idx in t2_blocks(n):
        b = len(idx)
        rows = (idx[:, None] * KM + idx[None, :]).ravel()  # only the block's entries enter the problem, keeping compile time small
        Tb = cp.reshape(A[rows] @ xD + B[rows] @ xg + c[rows], (b, b), order="C")
        cons.append((Tb + Tb.T) / 2 >> 0)
    return cp.Problem(base.objective, cons), hP, uP


def sdp_lower_bound_t2(h, U, N_el, solver="CLARABEL"):
    h, U = np.asarray(h, float), np.asarray(U, float)
    prob, hP, uP = _problem_t2(len(U), int(N_el))
    hP.value = np.kron(np.eye(2), h)
    uP.value = U
    t0 = time.perf_counter()
    kw = {"static_regularization_constant": 1e-6, "reduced_tol_gap_abs": 1e-6, "reduced_tol_gap_rel": 1e-6, "reduced_tol_feas": 1e-6} if solver == "CLARABEL" else {}
    prob.solve(solver=solver, **kw)
    return {"e_lb": float(prob.value), "status": prob.status, "time": time.perf_counter() - t0}
