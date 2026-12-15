import numpy as np

from airo_qs.evaluation.protocol import interp_cost_at_error

def curves(res, w=None):
    f = lambda k: np.asarray(res[k], dtype=np.float64)
    w = np.ones(f("atoms").shape[0]) if w is None else np.asarray(w, dtype=np.float64)
    err = res["offset"] + (f("err") @ w) / (f("atoms") @ w)
    cost = (f("cost") @ w) / (f("cost_tot") @ w)
    frac = (f("cnt") @ w) / (f("nreg") @ w)
    return err, cost, frac

def point_metrics(res, w=None):
    err, cost, frac = curves(res, w)
    w = np.ones(len(res["atoms"])) if w is None else np.asarray(w, dtype=np.float64)
    e0 = res["offset"] + (np.asarray(res["e_tot"], dtype=np.float64) @ w) / (np.asarray(res["atoms"], dtype=np.float64) @ w)
    targets, fracs = list(res["targets"]), list(res["frac_targets"])
    raw = np.empty((err.shape[0], len(targets) + len(fracs)))
    for r in range(err.shape[0]):
        raw[r, :len(targets)] = [interp_cost_at_error(err[r], cost[r], t) for t in targets]
        raw[r, len(targets):] = [interp_cost_at_error(frac[r], err[r], f) for f in fracs]
    void = np.zeros(raw.shape[1], dtype=bool)
    if "err_min" in res:
        void[:len(targets)] = np.asarray(targets, dtype=float) < float(res["err_min"]) - 1e-12
    elif "Oracle" in res["routers"]:
        void[:len(targets)] = np.isnan(raw[list(res["routers"]).index("Oracle"), :len(targets)])
    m = raw.copy()
    m[:, :len(targets)] = np.where(np.isnan(raw[:, :len(targets)]), 1.0, raw[:, :len(targets)])
    m[:, len(targets):] = np.where(np.isnan(raw[:, len(targets):]), e0, raw[:, len(targets):])
    return m, void

def cell_table(results, min_bases=30):
    pms = [point_metrics(res) for res in results]
    per_seed = np.stack([m for m, _ in pms])
    void = np.logical_or.reduce([v for _, v in pms])
    if len(results[0]["atoms"]) < min_bases:
        void = np.ones_like(void, dtype=bool)
    return {"routers": list(results[0]["routers"]), "per_seed": per_seed, "metric": per_seed.mean(axis=0), "void": void}

def boot_weights(G, n_boot, seed):
    rng = np.random.default_rng(seed)
    return np.stack([np.bincount(rng.integers(0, G, G), minlength=G) for _ in range(n_boot)]).astype(np.float64)

def boot_points(results, a, b, W):
    ia, ib = list(results[0]["routers"]).index(a), list(results[0]["routers"]).index(b)
    out = np.empty((len(W), len(results[0]["targets"]) + len(results[0]["frac_targets"])))
    for i, w in enumerate(W):
        ms = [point_metrics(res, w)[0] for res in results]
        out[i] = np.mean([m[ia] - m[ib] for m in ms], axis=0)
    return out
