# v7 development study (dev rows only): every earlier span-program design that could win under the v7 rules, against
# the industry-practice ML router (IND) and context ML routers, on total cost and many secondary metrics.
# usage: PYTHONPATH=src:versions/v1/airo-qs/src python3 explore/v7/v7_dev.py DEV.pkl OUTDIR [JOBS] [NSEEDS]
# Tests: T6-dev = outer leave-one-system-out over the 10 dev systems (the "new alloy" analog); T7-dev = train+val -> test.
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor, RandomForestClassifier

sys.path[:0] = ["src", "versions/v1/airo-qs/src", "explore/v7"]
from airoq.v5 import certified as C
from airoq.suite.direct import direct_features
import v7_lib as L

SEEDS = [20261007, 20261008, 20261009, 20261010, 20261011]


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def ind_model(kind, seed):
    # industry-practice members: tabular gradient boosting / random forest on cheap descriptors (no research bounds)
    if kind in ("ind", "ind-mp2"):
        return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_features=0.8, random_state=seed)
    if kind == "ind-rf":
        return RandomForestClassifier(n_estimators=300, min_samples_leaf=3, max_features="sqrt", random_state=seed, n_jobs=1)
    if kind == "ind-reg":
        return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_features=0.8, random_state=seed)
    raise KeyError(kind)


def ind_feats(kind):
    return direct_features() + (["m_mp2"] if kind == "ind-mp2" else [])


def ind_fit_score(kind, train, parts, seed):
    X = train[ind_feats(kind)].to_numpy(float)
    m = ind_model(kind, seed)
    if kind == "ind-reg":
        m.fit(X, train["E_c_site"].to_numpy(float))
        return [m.predict(p[ind_feats(kind)].to_numpy(float)) for p in parts]
    y = train["critical"].to_numpy(int)
    m.fit(X, y, sample_weight=np.where(y == 1, 10.0, 1.0))
    return [m.predict_proba(p[ind_feats(kind)].to_numpy(float))[:, 1] for p in parts]


def ind_member(kind, mode, fit, test, seed):
    # pooled: fit on train rows, threshold = lowest validation critical score (recall 1 on validation), as deployed in practice
    # loso: threshold = lowest out-of-system critical score over the fit systems, model refit on train+val
    sp = fit["split"]
    if mode == "pooled":
        s_val, s_te = ind_fit_score(kind, fit[sp == "train"], [fit[sp == "val"], test], seed)
        thr = C.thr_zero_miss(s_val, fit.loc[sp == "val", "critical"].to_numpy())
        return float(thr), s_te, s_val
    fr = fit[sp.isin(["train", "val"])]
    thr = np.inf
    for j in pd.unique(fr["system"]):
        own = fr["system"] == j
        (s,) = ind_fit_score(kind, fr[~own], [fr[own]], seed)
        thr = min(thr, C.thr_zero_miss(s, fr.loc[own, "critical"].to_numpy()))
    (s_te,) = ind_fit_score(kind, fr, [test], seed)
    return float(thr), s_te, None


def full_member(kind, mode, fit, test, seed):
    thr, f = C.calibrate(kind, fit, seed, mode)
    (s,) = f([test])
    return float(thr), np.asarray(s, float), None


def leaf(fit, test, seed):
    # SP leaf: v5 CLF on all research features; inner leave-one-system-out scores on the fit rows (train+val only)
    fr = fit[fit["split"].isin(["train", "val"])]
    inner = np.full(len(fr), np.nan)
    sysv = fr["system"].to_numpy()
    for j in pd.unique(sysv):
        own = sysv == j
        (s,) = C.fit_score("clf", fr[~own], [fr[own]], seed)
        inner[own] = s
    (s,) = C.fit_score("clf", fr, [test], seed)
    return fr.reset_index(drop=True), inner, np.asarray(s, float)


IND = [("ind", "pooled"), ("ind", "loso"), ("ind-rf", "pooled"), ("ind-reg", "pooled"), ("ind-mp2", "pooled")]
FULL = [(k, m) for k in C.KINDS for m in ("pooled", "loso")]


def fold_job(fit, test, seed):
    out = {"ml": {}, "score": {}}
    for k, m in IND:
        thr, s, _ = ind_member(k, m, fit, test, seed)
        out["ml"][f"{k}-{m}"] = s >= thr
        out["score"][f"{k}-{m}"] = s
    for k, m in FULL:
        if (k, m) == ("clf", "loso"):
            continue
        thr, s, _ = full_member(k, m, fit, test, seed)
        out["ml"][f"full-{k}-{m}"] = s >= thr
    fr, inner, s = leaf(fit, test, seed)
    out["ml"]["full-clf-loso"] = s >= L.fit_and(fr, inner)
    out["sp"] = L.sp_routes(fr, inner, test, s, seed, out["ml"]["ind-pooled"], out["ml"]["full-clf-pooled"])
    out["score"]["leaf"] = s
    return out


def run(dev, folds, seeds, jobs, cache):
    tasks = [(fi, sd) for sd in seeds for fi in range(len(folds))]
    todo = [t for t in tasks if not os.path.exists(cache(*t))]
    log(f"{len(tasks)} fold jobs, {len(todo)} to run")

    def job(fi, sd):
        o = fold_job(dev.loc[folds[fi][0]], dev.loc[folds[fi][1]].reset_index(drop=True), sd)
        pd.to_pickle(o, cache(fi, sd))
        return fi, sd

    for i in range(0, len(todo), jobs * 2):
        Parallel(n_jobs=jobs)(delayed(job)(fi, sd) for fi, sd in todo[i:i + jobs * 2])
        log(f"done {min(i + jobs * 2, len(todo))} of {len(todo)}")
    test_idx = np.concatenate([f[1] for f in folds])
    routes, scores = {}, {}
    for sd in seeds:
        parts = [pd.read_pickle(cache(fi, sd)) for fi in range(len(folds))]
        for grp in ("ml", "sp"):
            for k in parts[0][grp]:
                routes.setdefault(k, []).append(np.concatenate([p[grp][k] for p in parts]))
        for k in parts[0]["score"]:
            scores.setdefault(k, []).append(np.concatenate([p["score"][k] for p in parts]))
    test = dev.loc[test_idx].reset_index(drop=True)
    sp = test["route_sp"].to_numpy(bool)
    routes["SP-C"] = [sp] * len(seeds)
    routes["oracle"] = [test["critical"].to_numpy(bool)] * len(seeds)
    routes["all-quantum"] = [np.ones(len(test), bool)] * len(seeds)
    return test, routes, scores


def main():
    devp, outd = sys.argv[1], sys.argv[2]
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    ns = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    os.makedirs(outd + "/cache", exist_ok=True)
    dev = pd.read_pickle(devp).reset_index(drop=True)
    dev["critical"] = dev["critical"].astype(bool)
    systems = list(pd.unique(dev["system"]))
    tests = {"T7-dev": [(dev.index[dev["split"].isin(["train", "val"])].to_numpy(), dev.index[dev["split"] == "test"].to_numpy())],
             "T6-dev": [(dev.index[dev["system"] != j].to_numpy(), dev.index[dev["system"] == j].to_numpy()) for j in systems]}
    report = {}
    for name, folds in tests.items():
        test, routes, scores = run(dev, folds, SEEDS[:ns], jobs, lambda fi, sd, n=name: f"{outd}/cache/{n}_{fi}_{sd}.pkl")
        report[name] = L.metrics_table(test, routes, scores, primary="ind-pooled")
        json.dump(L.clean(report), open(f"{outd}/v7_dev.json", "w"), indent=1)
        open(f"{outd}/v7_dev.md", "w").write(L.markdown(report))
        log(f"{name} written")
    print(L.markdown(report))


if __name__ == "__main__":
    main()
