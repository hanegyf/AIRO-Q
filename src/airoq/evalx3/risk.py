import numpy as np


def op_index(eps, target):
    ok = np.nonzero(np.asarray(eps, float) <= target * (1 + 1e-9))[0]
    return int(ok[-1]) if len(ok) else 0


def risk_points(res, router, targets, factor, w=None):
    r = list(res["routers"]).index(router)
    eps = np.asarray(res["eps"], float)
    batoms = np.asarray(res["batoms"], float)
    tot = np.asarray(res["bcost_tot"], float)
    w = np.ones(len(batoms)) if w is None else np.asarray(w, float)
    cost, miss = [], []
    for t in targets:
        k = op_index(eps, t)
        blk = res["offset"] + np.asarray(res["berr"][r, k], float) / batoms
        cost.append((np.asarray(res["bcost"][r, k], float) @ w) / (tot @ w))
        miss.append(((blk > factor * t).astype(float) @ w) / w.sum())
    return np.array(cost), np.array(miss)


def risk_metric(results, router, targets, lam, factor):
    vals = []
    for res in results:
        cost, miss = risk_points(res, router, targets, factor)
        vals.append(cost + lam * miss)
    return np.mean(vals, axis=0)


def boot_risk(results, a, b, targets, lam, factor, n_boot, seed):
    nb = len(results[0]["batoms"])
    rng = np.random.default_rng(seed)
    out = np.zeros((n_boot, len(targets)))
    for i in range(n_boot):
        w = np.bincount(rng.integers(0, nb, nb), minlength=nb).astype(float)
        diffs = []
        for res in results:
            ca, ma = risk_points(res, a, targets, factor, w)
            cb, mb = risk_points(res, b, targets, factor, w)
            diffs.append((ca + lam * ma) - (cb + lam * mb))
        out[i] = np.mean(diffs, axis=0)
    return out
