import numpy as np

from airo_qs.evaluation.metrics import cluster_bootstrap_weights
from airo_qs.evaluation.protocol import interp_cost_at_error, score_curve, select


def tune_score_router(score_val, err_w, cost_w, eps_grid):
    score_val = np.asarray(score_val, dtype=float)
    e, c, t = score_curve(score_val, np.asarray(err_w, dtype=float), np.asarray(cost_w, dtype=float), np.ones(len(score_val), bool))
    return np.array([t[select(e, c, "eps", eps)] for eps in eps_grid], dtype=float)


def decisions_from_thresholds(score, thr):
    score = np.asarray(score, dtype=float)
    thr = np.asarray(thr, dtype=float)
    return score[None, :] >= thr[:, None]


def curve(Z, e_c, n_sites, cost, w=None):
    Z = np.asarray(Z, dtype=bool)
    e_c = np.asarray(e_c, dtype=float)
    n_sites = np.asarray(n_sites, dtype=float)
    cost = np.asarray(cost, dtype=float)
    w = np.ones(Z.shape[1]) if w is None else np.asarray(w, dtype=float)
    err = (~Z).astype(float) @ (w * e_c) / np.sum(w * n_sites)  # error mass of unrouted regions
    cost_frac = Z.astype(float) @ (w * cost) / np.sum(w * cost)
    return err, cost_frac


def cost_at_targets(err, cost_frac, targets):
    err = np.asarray(err)
    cost_frac = np.asarray(cost_frac)
    out = np.array([interp_cost_at_error(err, cost_frac, t) for t in targets], dtype=float)
    return np.where(np.isnan(out), 1.0, out)


def bootstrap_costs(Z, e_c, n_sites, cost, W, targets):
    # all replicates at once: (K, N) @ (N, B) gives (K, B) numerators
    Zb = np.asarray(Z, dtype=bool)
    err_num = (~Zb * e_c) @ W.T
    cost_num = (Zb * cost) @ W.T
    err = err_num / (W @ n_sites)
    cost_frac = cost_num / (W @ cost)
    return np.array([cost_at_targets(err[:, b], cost_frac[:, b], targets) for b in range(W.shape[0])])


def paired_bootstrap(Z_a, Z_b, e_c, n_sites, cost, groups, targets, n_boot=1000, seed=777):
    e_c = np.asarray(e_c, dtype=float)
    n_sites = np.asarray(n_sites, dtype=float)
    cost = np.asarray(cost, dtype=float)
    W = np.asarray(cluster_bootstrap_weights(groups, n_boot, seed), dtype=np.float64)
    cost_a = bootstrap_costs(Z_a, e_c, n_sites, cost, W, targets)
    cost_b = bootstrap_costs(Z_b, e_c, n_sites, cost, W, targets)
    return {"cost_a": cost_a, "cost_b": cost_b, "rel": (cost_a - cost_b) / cost_b}


def summarize(rel):
    return {"mean": np.nanmean(rel, axis=0), "lo": np.nanpercentile(rel, 2.5, axis=0), "hi": np.nanpercentile(rel, 97.5, axis=0)}
