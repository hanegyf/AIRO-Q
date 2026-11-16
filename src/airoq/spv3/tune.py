import numpy as np

from airo_qs.evaluation.protocol import select
from airoq.spv3.lazy import read_cost


def _sig(cand, sig, b):
    return np.asarray(sig[cand["bits"][b]["signal"]], float)


def grid(cand, sig, n_a=61):
    names = cand["names"]
    p = [b for b in names if cand["bits"][b]["kind"] == "primary"][0]
    others = [b for b in names if b != p]
    axes = [np.concatenate([np.quantile(_sig(cand, sig, p), np.linspace(0, 1, n_a)), [np.inf]])]
    for b in others:
        spec = cand["bits"][b]
        if spec["kind"] == "ratio":
            axes.append(np.array(spec["ratios"], float))
        else:
            axes.append(np.concatenate([np.quantile(_sig(cand, sig, b), spec["q"]), [spec["off"]]]))
    flat = [x.ravel() for x in np.meshgrid(*axes, indexing="ij")]
    cols = {p: flat[0]}
    for b, x in zip(others, flat[1:]):
        cols[b] = flat[0] * x if cand["bits"][b]["kind"] == "ratio" else x
    return np.stack([cols[b] for b in names], axis=1).astype(float)


def pattern(cand, sig, C, lam=1.0):
    k = 0
    for j, b in enumerate(cand["names"]):
        s = 1.0 if cand["bits"][b]["kind"] == "side" else lam
        k = k + ((_sig(cand, sig, b)[None, :] >= C[:, j:j + 1] * s).astype(np.int64) << j)
    return k


def tune(cand, tt, sig, err_w, cost_w, eps_grid, price=None, n_a=61, chunk=500):
    tt = np.asarray(tt, bool)
    err_w = np.asarray(err_w, float)
    cost_w = np.asarray(cost_w, float)
    C = grid(cand, sig, n_a)
    err, cost = [], []
    for i in range(0, len(C), chunk):
        k = pattern(cand, sig, C[i:i + chunk])
        Z = tt[k]
        c = np.array([cost_w[z].sum() for z in Z])
        if price is not None:
            c = c + read_cost(cand, tt, k, price).sum(axis=1)
        err.append(np.array([err_w[~z].sum() for z in Z]))
        cost.append(c)
    err, cost = np.concatenate(err), np.concatenate(cost)
    return np.array([C[select(err, cost, "eps", e)] for e in eps_grid], dtype=float)


def decide(cand, tt, sig, thr, lam=1.0):
    return np.asarray(tt, bool)[pattern(cand, sig, np.asarray(thr, float)[None, :], lam)[0]]


def charge(cand, tt, sig, thr, price, lam=1.0):
    return read_cost(cand, np.asarray(tt, bool), pattern(cand, sig, np.asarray(thr, float)[None, :], lam)[0], price)
