import numpy as np

from airo_qs.evaluation.protocol import select
from airoq.spstar.function import truth_table

RATIOS = (1.0, 0.9, 0.8, 0.65, 0.5)


def candidates(r, q, i, n_a=61, n_side=6):
    a_levels = np.concatenate([np.quantile(r, np.linspace(0, 1, n_a)), [np.inf]])
    side = np.linspace(0.5, 0.9, n_side)
    c_levels = np.concatenate([np.quantile(q, side), [np.inf]])
    d_levels = np.concatenate([np.quantile(i, side), [np.inf]])
    a, ratio, c, d = np.meshgrid(a_levels, np.array(RATIOS), c_levels, d_levels, indexing="ij")
    return np.stack([a.ravel(), (a * ratio).ravel(), c.ravel(), d.ravel()], axis=1)


def tune(r, q, i, err_w, cost_w, eps_grid, n_a=61, n_side=6, chunk=2000):
    r, q, i = np.asarray(r, float), np.asarray(q, float), np.asarray(i, float)
    err_w, cost_w = np.asarray(err_w, float), np.asarray(cost_w, float)
    C = candidates(r, q, i, n_a, n_side)
    tt = truth_table()
    err = np.empty(len(C))
    cost = np.empty(len(C))
    for s in range(0, len(C), chunk):
        Cc = C[s:s + chunk]  # (m, 4)
        A = r[None, :] >= Cc[:, 0:1]  # (m, N) bool
        B = r[None, :] >= Cc[:, 1:2]
        Q = q[None, :] >= Cc[:, 2:3]
        I = i[None, :] >= Cc[:, 3:4]
        k = A.astype(np.int64) + 2 * B + 4 * Q + 8 * I  # (m, N) pattern index
        Z = tt[k]  # (m, N) bool
        err[s:s + chunk] = (~Z) @ err_w  # (m,)
        cost[s:s + chunk] = Z @ cost_w  # (m,)
    return np.array([C[select(err, cost, "eps", eps)] for eps in eps_grid], dtype=float)
