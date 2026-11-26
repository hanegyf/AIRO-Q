import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pytest

from airoq.bits4.sdp_maps import pair_list
from airoq.v5.sdp_sector import ground_sector, sdp_lower_bound_sector
from airoq.v5.sdp_t2 import sdp_lower_bound_t2, t2_blocks, t2_map


def jw_ops(K):
    # Jordan-Wigner annihilators on 2^K states; bit p of the basis index is the occupation of spin orbital p
    dim = 2 ** K
    ops = []
    for p in range(K):
        a = np.zeros((dim, dim))
        for s in range(dim):
            if s >> p & 1:
                a[s ^ (1 << p), s] = (-1.0) ** bin(s & ((1 << p) - 1)).count("1")
        ops.append(a)
    return ops


def occ(K):
    return np.array([[s >> p & 1 for p in range(K)] for s in range(2 ** K)])


def rdms(psi, a):
    K = len(a)
    ad = [x.conj().T for x in a]
    pairs = pair_list(K)
    g = np.array([[psi.conj() @ ad[p] @ a[r] @ psi for r in range(K)] for p in range(K)])
    D = np.array([[psi.conj() @ ad[p] @ ad[q] @ a[s] @ a[r] @ psi for (r, s) in pairs] for (p, q) in pairs])
    return D, g


def t2_direct(psi, a):
    K = len(a)
    ad = [x.conj().T for x in a]
    ops = [ad[i] @ ad[j] @ a[k] for (i, j) in pair_list(K) for k in range(K)]
    v = [o @ psi for o in ops]
    w = [o.conj().T @ psi for o in ops]
    # <A_r A+_c> = (A+_r psi)^H (A+_c psi), <A+_c A_r> = (A_c psi)^H (A_r psi)
    return np.array([[w[r].conj() @ w[c] + v[c].conj() @ v[r] for c in range(len(ops))] for r in range(len(ops))])


def t2_from_map(D, g, K):
    A, B, c = t2_map(K)
    M = K * (K - 1) // 2
    return (A @ D.reshape(-1) + B @ g.reshape(-1) + c).reshape(K * M, K * M)


def hubbard_fock(h, U, a):
    n = len(U)
    ad = [x.conj().T for x in a]
    H = sum(h[p, q] * ad[p + o] @ a[q + o] for p in range(n) for q in range(n) for o in (0, n))
    return H + sum(U[i] * ad[i] @ a[i] @ ad[i + n] @ a[i + n] for i in range(n))


def random_hubbard(n, rng):
    h = rng.normal(size=(n, n))
    return (h + h.T) / 2, rng.uniform(0.0, 4.0, size=n)


def sector_ground(h, U, N, a):
    n = len(U)
    nu, nd = ground_sector(n, N)
    o = occ(2 * n)
    sel = np.flatnonzero((o[:, :n].sum(1) == nu) & (o[:, n:].sum(1) == nd))
    H = hubbard_fock(h, U, a)
    w, V = np.linalg.eigh(H[np.ix_(sel, sel)])
    psi = np.zeros(len(H))
    psi[sel] = V[:, 0]
    return w[0], psi


def make_states(K, rng):
    a = jw_ops(K)
    o = occ(K)
    states = []
    for N in (2, 3):
        sel = np.flatnonzero(o.sum(1) == N)
        for cplx in (False, True):
            psi = np.zeros(2 ** K, complex)
            psi[sel] = rng.normal(size=len(sel)) + (1j * rng.normal(size=len(sel)) if cplx else 0.0)
            states.append(psi / np.linalg.norm(psi))
    n = K // 2
    h, U = random_hubbard(n, rng)
    states.append(sector_ground(h, U, n, a)[1].astype(complex))
    return a, states


@pytest.mark.parametrize("K", [4, 6])
def test_t2_map_matches_fock(K):
    rng = np.random.default_rng(K)
    a, states = make_states(K, rng)
    for psi in states:
        D, g = rdms(psi, a)
        assert np.max(np.abs(t2_from_map(D, g, K) - t2_direct(psi, a))) < 1e-10


@pytest.mark.parametrize("K", [4, 6])
def test_t2_exact_psd_and_blocks(K):
    rng = np.random.default_rng(10 + K)
    a, states = make_states(K, rng)
    n = K // 2
    blocks = t2_blocks(n)
    assert sorted(np.concatenate(blocks).tolist()) == list(range(K * K * (K - 1) // 2))
    for psi in states:
        D, g = rdms(psi, a)
        T = t2_from_map(D, g, K)
        assert np.min(np.linalg.eigvalsh((T + T.conj().T) / 2)) > -1e-9
    D, g = rdms(states[-1], a)  # the ED ground state has definite S_z, so T2 is block diagonal
    T = t2_from_map(D, g, K)
    mask = np.zeros(T.shape, bool)
    for b in blocks:
        mask[np.ix_(b, b)] = True
    assert np.max(np.abs(T[~mask])) < 1e-10


@pytest.mark.parametrize("n,seed", [(3, 0), (3, 1), (4, 2)])
def test_t2_bound_valid_and_tighter(n, seed):
    rng = np.random.default_rng(100 + seed)
    h, U = random_hubbard(n, rng)
    a = jw_ops(2 * n)
    e0 = sector_ground(h, U, n, a)[0]
    r2 = sdp_lower_bound_t2(h, U, n)
    rs = sdp_lower_bound_sector(h, U, n)
    assert r2["status"] in ("optimal", "optimal_inaccurate")  # T2 makes the optimum degenerate; Clarabel stops at the reduced 1e-6 tolerances
    assert r2["e_lb"] <= e0 + 1e-6
    assert r2["e_lb"] >= rs["e_lb"] - 1e-6
