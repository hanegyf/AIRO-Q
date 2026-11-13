"""Exact diagonalisation (ED) of the fragment Hamiltonian in fixed (N_up, N_down) sectors.

ED is the *high-fidelity reference*: it returns what an ideal, noise-free quantum solver (phase estimation or a converged
VQE) would return.  Fermion signs follow the standard ordering convention (orbital index order within each spin).
"""
from __future__ import annotations

from functools import lru_cache
from itertools import combinations

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import eigsh

from .model import FragmentModel


@lru_cache(maxsize=None)
def spin_operators(n: int, k: int):
    """Determinant list, occupation matrix and sparse operators c+_i c_j for k same-spin particles on n orbitals."""
    dets = [sum(1 << i for i in c) for c in combinations(range(n), k)]
    index = {d: i for i, d in enumerate(dets)}
    dim = len(dets)
    occ = np.array([[(d >> i) & 1 for i in range(n)] for d in dets], dtype=float).reshape(dim, n)
    ops = {}
    for i in range(n):
        ops[(i, i)] = sp.diags(occ[:, i]).tocsr()
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            rows, cols, vals = [], [], []
            for col, d in enumerate(dets):
                if (d >> j) & 1 and not (d >> i) & 1:
                    s1 = -1.0 if bin(d & ((1 << j) - 1)).count("1") & 1 else 1.0      # c_j
                    d2 = d ^ (1 << j)
                    s2 = -1.0 if bin(d2 & ((1 << i) - 1)).count("1") & 1 else 1.0     # c+_i
                    rows.append(index[d2 | (1 << i)])
                    cols.append(col)
                    vals.append(s1 * s2)
            ops[(i, j)] = sp.csr_matrix((vals, (rows, cols)), shape=(dim, dim))
    return dets, occ, ops


def sector_hamiltonian(h: np.ndarray, U: np.ndarray, Na: int, Nb: int) -> sp.csr_matrix:
    n = len(U)
    _, occ_a, ops_a = spin_operators(n, Na)
    _, occ_b, ops_b = spin_operators(n, Nb)
    da, db = occ_a.shape[0], occ_b.shape[0]
    Ha = sp.csr_matrix((da, da))
    Hb = sp.csr_matrix((db, db))
    for (i, j), op in ops_a.items():
        if h[i, j] != 0.0:
            Ha = Ha + h[i, j] * op
    for (i, j), op in ops_b.items():
        if h[i, j] != 0.0:
            Hb = Hb + h[i, j] * op
    Udiag = ((occ_a * U[None, :]) @ occ_b.T).ravel()
    return sp.kron(Ha, sp.identity(db), format="csr") + sp.kron(sp.identity(da), Hb, format="csr") + sp.diags(Udiag)


def sector_ground_energy(h, U, Na, Nb) -> float:
    H = sector_hamiltonian(h, U, Na, Nb)
    dim = H.shape[0]
    if dim == 1:
        return float(H[0, 0])
    if dim <= 900:
        return float(np.linalg.eigvalsh(H.toarray())[0])
    return float(eigsh(H, k=1, which="SA", return_eigenvectors=False)[0])


def sectors(N_el: int, n: int, max_imbalance: int):
    out = []
    for Na in range((N_el + 1) // 2, min(n, N_el) + 1):
        Nb = N_el - Na
        if 0 <= Nb <= n and Na - Nb <= max_imbalance:
            out.append((Na, Nb))
    return out


def exact_ground(model: FragmentModel, max_imbalance: int = 4) -> dict:
    """Lowest energy over all spin sectors with the model's electron number."""
    best = (np.inf, None)
    per = {}
    for Na, Nb in sectors(model.N_el, model.n, max_imbalance):
        e = sector_ground_energy(model.h, model.U, Na, Nb)
        per[(Na, Nb)] = e
        if e < best[0]:
            best = (e, (Na, Nb))
    return {"E": best[0], "sector": best[1], "per_sector": per}
