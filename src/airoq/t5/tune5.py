import numpy as np

from airoq.t5.objective import coupled_curve


def select_eps(err, cost, eps_grid):
    err, cost = np.asarray(err), np.asarray(cost)
    out = []
    for eps in eps_grid:
        ok = np.flatnonzero(err <= eps + 1e-15)
        # lowest cost among feasible points, ties by lower err then first
        out.append(ok[np.lexsort((err[ok], cost[ok]))[0]] if ok.size else int(np.argmin(err)))
    return np.array(out, dtype=int)


def tune_score5(s, e_c, n_sites, cost, ii, jj, kappa, eps_grid, n_q=200):
    s = np.asarray(s, float)
    thr = np.concatenate([np.unique(np.quantile(s, np.linspace(0, 1, n_q))), [np.inf]])
    Z = s[None, :] >= thr[:, None]
    err, cf = coupled_curve(Z, e_c, n_sites, cost, ii, jj, kappa)
    return thr[select_eps(err, cf, eps_grid)]


def tune_two5(route_fn, s, nb, e_c, n_sites, cost, ii, jj, kappa, eps_grid, n_q=25):
    s = np.asarray(s, float)
    q = np.concatenate([np.unique(np.quantile(s, np.linspace(0, 1, n_q))), [np.inf]])
    P = np.array([(a, b) for a in q for b in q if b <= a])  # theta_a >= theta_b
    Z = np.array([route_fn(s, nb, a, b) for a, b in P])
    err, cf = coupled_curve(Z, e_c, n_sites, cost, ii, jj, kappa)
    return P[select_eps(err, cf, eps_grid)]


def apply_two5(route_fn, s, nb, params):
    return np.array([route_fn(np.asarray(s, float), nb, a, b) for a, b in params], dtype=bool)
