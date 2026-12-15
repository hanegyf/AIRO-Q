# v6 span-program probe 1 (development data only): outer leave-one-system-out over the 10 dev systems, as T6-dev.
# Each candidate is calibrated on the 9 other systems only, with the zero-miss rule, then applied to the held-out system.
import json
import sys
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier

sys.path.insert(0, "src")
sys.path.insert(0, "versions/v1/airo-qs/src")
from airoq.v5 import certified as C

TAU = 0.07
SEED = 20261007
DEV = sys.argv[1]
OUT = sys.argv[2]
JOBS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
DGRID = np.round(np.arange(0.0, 0.0405, 0.0025), 4)  # slack on the SDP upper bound per site
GGRID = np.round(np.arange(0.0, 0.0705, 0.0025), 4)  # ceiling on the Krylov lower bound per site


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def skip_2b(df, dl, g):
    # monotone two-certificate rule: skip when the upper bound is within slack dl of tau and the lower bound is below g
    return df["cert"].to_numpy() | ((df["ub_site"].to_numpy() <= TAU + dl) & (df["lb_site"].to_numpy() <= g))


def fit_2b(train):
    # choose (dl, g) with zero misses on the training systems and the largest skipped cost
    crit = train["critical"].to_numpy(bool)
    c = train["quantum_cost"].to_numpy(float)
    best = (0.0, 0.0, -1.0)
    for dl in DGRID:
        for g in GGRID:
            s = skip_2b(train, dl, g)
            if (s & crit).any():
                continue
            v = c[s].sum()
            if v > best[2] + 1e-12:
                best = (dl, g, v)
    return best[0], best[1]


def fit_2b_loso(train):
    # nested: for each inner system, fit on the other 8 and record the slack it allows; keep the most conservative pair
    pairs = []
    for j in pd.unique(train["system"]):
        tr = train[train["system"] != j]
        pairs.append(fit_2b(tr))
    # a pair must be zero-miss on every inner held-out system as well: pick the largest-saving pair among the grid points
    # that are zero-miss on the full training set and no looser than the tightest inner choice
    dl = min(p[0] for p in pairs)
    g = min(p[1] for p in pairs)
    crit = train["critical"].to_numpy(bool)
    while (skip_2b(train, dl, g) & crit).any() and (dl > 0 or g > 0):
        dl, g = max(dl - 0.0025, 0.0), max(g - 0.0025, 0.0)
    return dl, g


def mono_fit_score(train, test, cols, mono, seed):
    m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, monotonic_cst=mono, random_state=seed)
    w = np.where(train["critical"].to_numpy(bool), 10.0, 1.0)
    m.fit(train[cols].to_numpy(float), train["critical"].to_numpy(int), sample_weight=w)
    return m, m.predict_proba(test[cols].to_numpy(float))[:, 1]


def mono_loso(train, test, cols, mono, seed):
    # same calibration as certified.calibrate(mode="loso"), on uncertified rows only
    thr = np.inf
    for j in pd.unique(train["system"]):
        own = train["system"] == j
        _, s = mono_fit_score(train[~own], train[own], cols, mono, seed)
        cr = train.loc[own, "critical"].to_numpy(bool)
        if cr.any():
            thr = min(thr, s[cr].min())
    _, s = mono_fit_score(train, test, cols, mono, seed)
    return thr, s


def fold(dev, j):
    tr = dev[dev["system"] != j]
    te = dev[dev["system"] == j]
    out = {"system": j, "idx": te.index.to_numpy()}
    out["2b"] = fit_2b(tr)
    out["2b_loso"] = fit_2b_loso(tr)
    tru = tr[~tr["cert"] & ~tr["kcert"]]
    teu = te[~te["cert"] & ~te["kcert"]]
    out["unc_idx"] = teu.index.to_numpy()
    out["mono2"] = mono_loso(tru, teu, ["ub_site", "lb_site"], [1, 1], SEED)
    phys = ["ub_site", "lb_site", "U_over_W", "m_mp2", "k_gain", "n_sites"]
    out["mono6"] = mono_loso(tru, teu, phys, [1, 1, 1, 1, 1, 0], SEED)
    for kind in ("clf", "reg"):
        thr, f = C.calibrate(kind, tr, SEED, "loso")
        (s,) = f([te])
        out["ml_" + kind] = (thr, s)
    return out


def main():
    dev = pd.read_pickle(DEV).reset_index(drop=True)
    dev["critical"] = dev["critical"].astype(bool)
    systems = list(pd.unique(dev["system"]))
    log(f"{len(dev)} regions, {len(systems)} systems")
    folds = Parallel(n_jobs=JOBS)(delayed(fold)(dev, j) for j in systems)
    n = len(dev)
    route = {k: np.zeros(n, bool) for k in ["sp_c", "sp_2b", "sp_2b_loso", "mono2", "mono6", "ml_clf", "ml_reg", "hyb_clf", "hyb_reg", "hyb_mono2"]}
    params = {}
    sp = dev["route_sp"].to_numpy(bool)
    for f in folds:
        i, ui, te = f["idx"], f["unc_idx"], dev.loc[f["idx"]]
        route["sp_c"][i] = sp[i]
        route["sp_2b"][i] = ~skip_2b(te, *f["2b"])
        route["sp_2b_loso"][i] = ~skip_2b(te, *f["2b_loso"])
        kc = dev.loc[i, "kcert"].to_numpy(bool)
        route["mono2"][i] = kc  # kcert regions are routed by every hybrid; certified regions skip
        route["mono6"][i] = kc
        thr, s = f["mono2"]
        route["mono2"][ui] = s >= thr
        thr, s = f["mono6"]
        route["mono6"][ui] = s >= thr
        for kind in ("clf", "reg"):
            thr, s = f["ml_" + kind]
            r = s >= thr
            route["ml_" + kind][i] = r
            route["hyb_" + kind][i] = r & sp[i]  # AND(NOT C, ML): the certificate vetoes every ML route it can prove safe
        route["hyb_mono2"][i] = route["mono2"][i]
        params[f["system"]] = {"2b": f["2b"], "2b_loso": f["2b_loso"], "mono2_thr": float(f["mono2"][0]), "mono6_thr": float(f["mono6"][0])}
    res = {}
    for k, r in route.items():
        o = C.outcome(r, dev)
        per = {j: int((dev["critical"] & ~pd.Series(r) & (dev["system"] == j)).sum()) for j in systems}
        o["miss_by_system"] = {j: v for j, v in per.items() if v}
        res[k] = o
        log(f"{k:12s} cost {o['cost']:.4f} miss {o['miss']} {o['miss_by_system']}")
    res["oracle"] = C.outcome(dev["critical"].to_numpy(bool), dev)
    json.dump({"results": res, "params": {k: {a: (list(map(float, b)) if isinstance(b, tuple) else b) for a, b in v.items()} for k, v in params.items()}},
              open(OUT, "w"), indent=1, default=float)
    np.savez_compressed(OUT.replace(".json", "_routes.npz"), **route)


if __name__ == "__main__":
    main()
