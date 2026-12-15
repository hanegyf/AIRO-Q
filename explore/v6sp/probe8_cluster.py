# v7 probe 8 (development data only): a cheap cluster lower bound as the first certificate in an OR chain (idea 2).
# H - mu N = sum over bonds b of (h_b - mu N_b), with the on-site terms split over the bonds of each site, so for any mu
# E_0(N) >= mu N + sum_b min spec(h_b - mu N_b) (each bond: a 2-site Hubbard dimer, 16-dimensional Fock space). The bound
# is maximised over mu on a grid. A region is certified when E_uhf - bound + 1e-4 n <= 0.07 n.
import json
import sys
import time

import numpy as np
import pandas as pd

sys.path[:0] = ["src", "versions/v1/airo-qs/src"]
from airo_qs.config import load_config
from airo_qs.data.dataset import fragment_models

TAU = 0.07


def dimer_ops():
    # Fock basis of 4 modes (0 up, 1 up, 0 dn, 1 dn); Jordan-Wigner creation operators
    dim = 16
    a = []
    for k in range(4):
        m = np.zeros((dim, dim))
        for s in range(dim):
            if not (s >> k) & 1:
                sign = (-1) ** bin(s & ((1 << k) - 1)).count("1")
                m[s | (1 << k), s] = sign
        a.append(m)
    return a


A = dimer_ops()
NUM = [c @ c.T for c in A]


def dimer_min(t, e0, e1, u0, u1, mu0, mu1):
    # t hops between sites 0 and 1 for both spins; e, u are this bond's shares of the on-site terms
    H = np.zeros((16, 16))
    for s0, s1 in ((0, 1), (2, 3)):
        H += t * (A[s0] @ A[s1].T + A[s1] @ A[s0].T)
    H += (e0 - mu0) * (NUM[0] + NUM[2]) + (e1 - mu1) * (NUM[1] + NUM[3])  # mu is split over the bonds of each site, like eps
    H += u0 * NUM[0] @ NUM[2] + u1 * NUM[1] @ NUM[3]
    return np.linalg.eigvalsh(H)[0]


def cluster_bound(h, U, N):
    h, U = np.asarray(h, float), np.asarray(U, float)
    n = len(U)
    bonds = [(i, j) for i in range(n) for j in range(i + 1, n) if abs(h[i, j]) > 1e-12]
    deg = np.array([sum(1 for b in bonds if i in b) for i in range(n)])
    if (deg == 0).any():
        return -np.inf
    best = -np.inf
    for mu in np.linspace(-10, 10, 201):
        v = mu * N
        for i, j in bonds:
            v += dimer_min(h[i, j], h[i, i] / deg[i], h[j, j] / deg[j], U[i] / deg[i], U[j] / deg[j], mu / deg[i], mu / deg[j])
        best = max(best, v)
    return best


def main():
    dev = pd.read_pickle(sys.argv[1])
    nper = int(sys.argv[3])
    cfg = load_config("configs/default.yaml")
    rng = np.random.default_rng(8)
    pick = pd.concat([g.iloc[rng.permutation(len(g))[:nper]] for _, g in dev[dev["cert"]].groupby("n_sites")])
    rows = []
    t0 = time.time()
    for r in pick.itertuples():
        m = next(m for mid, f, m in fragment_models(cfg, int(r.base_id), r.system, r.prototype) if mid == r.mat_id and f == int(r.frag_id))
        t1 = time.time()
        lb = cluster_bound(m.h, m.U, m.N_el)
        rows.append({"n": m.n, "lb": lb, "t": time.time() - t1, "cert": (r.E_uhf - lb + 1e-4 * m.n) <= TAU * m.n,
                     "gap_site": (r.E_uhf - lb) / m.n, "sdp_gap_site": r.ub_site})
    R = pd.DataFrame(rows)
    R.to_csv(sys.argv[2], index=False)
    print(R.groupby("n").agg(cert_frac=("cert", "mean"), med_gap=("gap_site", "median"), med_sdp_gap=("sdp_gap_site", "median"), t=("t", "mean")))
    print("wall", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
