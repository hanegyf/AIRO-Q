import numpy as np

from bits_util import exact_all_sectors


def jw_annihilators(K):
    # a_p = Z x ... x Z x sigma_minus x I x ... x I on 2**K states, bit p of the state index = occupation of p
    Z = np.diag([1.0, -1.0])
    sm = np.array([[0.0, 1.0], [0.0, 0.0]])
    ops = []
    for p in range(K):
        mats = [Z] * p + [sm] + [np.eye(2)] * (K - p - 1)
        A = np.array([[1.0]])
        for m in mats:
            A = np.kron(A, m)
        ops.append(A)
    return ops


def fock_ground(h, U, N):
    # ground state with exactly N electrons; spin orbital i = (i, up), n + i = (i, down)
    n = len(U)
    K = 2 * n
    a = jw_annihilators(K)
    ad = [x.T for x in a]
    hs = np.kron(np.eye(2), h)
    H = sum(hs[p, q] * ad[p] @ a[q] for p in range(K) for q in range(K) if hs[p, q] != 0.0)
    H = H + sum(U[i] * ad[i] @ a[i] @ ad[n + i] @ a[n + i] for i in range(n))
    Nop = sum(ad[p] @ a[p] for p in range(K))
    keep = np.where(np.isclose(np.diag(Nop), N))[0]
    w, V = np.linalg.eigh(H[np.ix_(keep, keep)])
    psi = np.zeros(2 ** K)
    psi[keep] = V[:, 0]
    assert np.isclose(w[0], exact_all_sectors(h, U, N))
    return psi, a, ad, w[0]


def rdms(psi, a, ad):
    K = len(a)
    pairs = [(p, q) for p in range(K) for q in range(p + 1, K)]
    g = np.array([[psi @ ad[p] @ a[r] @ psi for r in range(K)] for p in range(K)])
    D = np.array([[psi @ ad[p] @ ad[q] @ a[s] @ a[r] @ psi for (r, s) in pairs] for (p, q) in pairs])
    Q = np.array([[psi @ a[q] @ a[p] @ ad[r] @ ad[s] @ psi for (r, s) in pairs] for (p, q) in pairs])
    idx = [(p, q) for p in range(K) for q in range(K)]
    G = np.array([[psi @ ad[q] @ a[p] @ ad[r] @ a[s] @ psi for (r, s) in idx] for (p, q) in idx])
    return g, D, Q, G
