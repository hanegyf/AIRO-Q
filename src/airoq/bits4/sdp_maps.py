import numpy as np
import scipy.sparse as sp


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
