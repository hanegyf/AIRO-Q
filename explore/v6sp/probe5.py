# v6 probe 5 (development data only). One pass computes, per outer fold and seed, the out-of-system scores of the CLF
# leaf on the training rows (inner leave-one-system-out fits) and the scores on the test rows (fit on all training rows).
# Any routing rule is then calibrated on the inner out-of-system rows only (zero misses, largest skipped cost), and
# applied once to the test rows. Rules (all are AND(NOT C, OR(K, ...)) span programs):
#   AND     one ML leaf, threshold = lowest inner critical score (= certified.calibrate "loso")
#   SIZE    one ML leaf per region size n = 3, 4, 5 (OR of three leaves, each with its own threshold)
#   WIT     soft witness OR of the ML leaf and the bound leaf: route if exp(b (z1 - a1)) + exp(b (z2 - a2)) >= 1,
#           z1 = logit(score), z2 = ub_site / 0.01; b = inf is the Boolean OR(z1 > a1, z2 > a2)
#   LIN     linear control: route if z1 + w z2 >= a (a generic monotone combination of the same two inputs)
#   FB      AND with runtime feedback on the test system: regions arrive in a random order in 10 batches; a random 10%
#           of the regions that the program would skip are audited (routed); an audited critical region lowers the
#           threshold to below its score for the rest of the stream.
import json
import sys
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

sys.path.insert(0, "src")
sys.path.insert(0, "versions/v1/airo-qs/src")
from airoq.v5 import certified as C

TAU = 0.07
SEEDS = [20261007, 20261008, 20261009, 20261010, 20261011]
if __name__ == "__main__":
    DEV, OUT = sys.argv[1], sys.argv[2]
    JOBS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    NS = int(sys.argv[4]) if len(sys.argv) > 4 else 5


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def scores(dev, fit_idx, test_idx, seed):
    # same convention as certified.calibrate(mode="loso"): models are fitted on the train and val split rows only
    tr = dev.loc[fit_idx]
    fr = tr["split"].isin(["train", "val"]).to_numpy()
    inner = np.full(len(tr), np.nan)
    sysv = tr["system"].to_numpy()
    for j in pd.unique(sysv):
        own = sysv == j
        (s,) = C.fit_score("clf", tr[~own & fr], [tr[own]], seed)
        inner[own] = s
    (s,) = C.fit_score("clf", tr[fr], [dev.loc[test_idx]], seed)
    return inner, np.asarray(s, float)


def logit(p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


def base(df):
    return df["cert"].to_numpy(bool), df["kcert"].to_numpy(bool)


def r_and(df, s, thr):
    cert, k = base(df)
    return ~cert & (k | (s >= thr))


def fit_and(df, s):
    crit = df["critical"].to_numpy(bool)
    return float(s[crit].min())


def r_size(df, s, thr):
    cert, k = base(df)
    n = df["n_sites"].to_numpy()
    t = np.array([thr.get(int(v), -np.inf) for v in n])
    return ~cert & (k | (s >= t))


def fit_size(df, s):
    crit = df["critical"].to_numpy(bool)
    n = df["n_sites"].to_numpy()
    return {int(v): float(s[crit & (n == v)].min()) if (crit & (n == v)).any() else float(s[crit].min()) for v in np.unique(n)}


def r_wit(df, s, p):
    a1, a2, b = p
    cert, k = base(df)
    z1, z2 = logit(s), df["ub_site"].to_numpy() / 0.01
    if np.isinf(b):
        acc = (z1 >= a1) | (z2 > a2)
    else:
        acc = np.exp(np.clip(b * (z1 - a1), -60, 60)) + np.exp(np.clip(b * (z2 - a2), -60, 60)) >= 1.0
    return ~cert & (k | acc)


def r_lin(df, s, p):
    w, a = p
    cert, k = base(df)
    return ~cert & (k | (logit(s) + w * df["ub_site"].to_numpy() / 0.01 >= a))


def best_rule(df, s, fn, grid):
    crit = df["critical"].to_numpy(bool)
    c = df["quantum_cost"].to_numpy(float)
    best, bp = -1.0, None
    for p in grid:
        r = fn(df, s, p)
        if (crit & ~r).any():
            continue
        v = c[~r].sum()
        if v > best + 1e-9:
            best, bp = v, p
    return bp


def grid_wit(df, s):
    z1 = logit(s[df["critical"].to_numpy(bool)])
    lo = z1.min()
    a1s = lo + np.array([0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0])
    a2s = TAU / 0.01 + np.array([0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 100.0])
    return [(a1, a2, b) for b in [np.inf, 4.0, 2.0, 1.0] for a1 in a1s for a2 in a2s]


def grid_lin(df, s):
    crit = df["critical"].to_numpy(bool)
    out = []
    for w in [0.0, 0.25, 0.5, 1.0, 2.0]:
        v = logit(s[crit]) + w * df["ub_site"].to_numpy()[crit] / 0.01
        out.append((w, float(v.min())))
    return out


def feedback(df, s, thr, seed, eps=0.1, nb=10):
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(df))
    cert, k = base(df)
    crit = df["critical"].to_numpy(bool)
    routed = np.zeros(len(df), bool)
    t = thr
    for b in np.array_split(order, nb):
        r = ~cert[b] & (k[b] | (s[b] >= t))
        cand = ~cert[b] & ~r
        audit = cand & (rng.random(len(b)) < eps)
        r = r | audit
        routed[b] = r
        hit = audit & crit[b]
        if hit.any():
            t = min(t, float(s[b][hit].min()) - 1e-9)
    return routed


def apply_all(tr, inner, te, s, seed):
    out = {}
    out["AND"] = r_and(te, s, fit_and(tr, inner))
    out["SIZE"] = r_size(te, s, fit_size(tr, inner))
    p = best_rule(tr, inner, r_wit, grid_wit(tr, inner))
    out["WIT"] = r_wit(te, s, p) if p else out["AND"]
    pb = best_rule(tr, inner, r_wit, [g for g in grid_wit(tr, inner) if np.isinf(g[2])])
    out["WIT-bool"] = r_wit(te, s, pb) if pb else out["AND"]
    pl = best_rule(tr, inner, r_lin, grid_lin(tr, inner))
    out["LIN"] = r_lin(te, s, pl) if pl else out["AND"]
    out["FB"] = feedback(te, s, fit_and(tr, inner), seed)
    out["ML"] = s >= fit_and(tr, inner)
    return out, {"wit": p, "witb": pb, "lin": pl}


def run(dev, folds, seeds):
    tasks = [(fi, sd) for sd in seeds for fi in range(len(folds))]
    got = Parallel(n_jobs=JOBS)(delayed(scores)(dev, folds[fi][0], folds[fi][1], sd) for fi, sd in tasks)
    test_idx = np.sort(np.concatenate([f[1] for f in folds]))
    pos = pd.Series(np.arange(len(test_idx)), index=test_idx)
    routes, params = {}, []
    for (fi, sd), (inner, s) in zip(tasks, got):
        tr, te = dev.loc[folds[fi][0]], dev.loc[folds[fi][1]]
        rs, pr = apply_all(tr, inner, te, s, sd)
        params.append({"fold": fi, "seed": sd, **{k: (list(map(float, v)) if v else None) for k, v in pr.items()}})
        for k, r in rs.items():
            arr = routes.setdefault(k, {}).setdefault(sd, np.zeros(len(test_idx), bool))
            arr[pos[folds[fi][1]].to_numpy()] = r
    test = dev.loc[test_idx]
    sp = test["route_sp"].to_numpy(bool)
    res = {"SP-C": C.outcome(sp, test), "oracle": C.outcome(test["critical"].to_numpy(bool), test)["cost"]}
    ml = np.mean([routes["ML"][sd].astype(float) for sd in seeds], axis=0)
    for k, per in routes.items():
        outs = [C.outcome(per[sd], test) for sd in seeds]
        a = np.mean([per[sd].astype(float) for sd in seeds], axis=0)
        res[k] = {"cost": float(np.mean([o["cost"] for o in outs])), "miss_seeds": [o["miss"] for o in outs],
                  "max_miss": float(max(o["max_miss"] for o in outs)), "vs_spc": C.boot_cost_diff(a, sp, test, 2000, 778),
                  "vs_ml": C.boot_cost_diff(a, ml, test, 2000, 778)}
    return res, params


def main():
    dev = pd.read_pickle(DEV).reset_index(drop=True)
    dev["critical"] = dev["critical"].astype(bool)
    systems = list(pd.unique(dev["system"]))
    seeds = SEEDS[:NS]
    out = {}
    tests = {"T7-dev": [(dev.index[dev["split"].isin(["train", "val"])].to_numpy(), dev.index[dev["split"] == "test"].to_numpy())],
             "T6-dev": [(dev.index[dev["system"] != j].to_numpy(), dev.index[dev["system"] == j].to_numpy()) for j in systems]}
    for name, folds in tests.items():
        res, params = run(dev, folds, seeds)
        out[name] = {"results": res, "params": params}
        for k, v in res.items():
            if isinstance(v, dict) and "vs_spc" in v:
                a, b = v["vs_spc"], v["vs_ml"]
                log(f"{name} {k:9s} cost {v['cost']:.4f} miss {v['miss_seeds']} max {v['max_miss']:.3f} vsSPC {a['mean']:+.4f} [{a['lo']:+.4f},{a['hi']:+.4f}] vsML {b['mean']:+.4f} [{b['lo']:+.4f},{b['hi']:+.4f}]")
            else:
                log(f"{name} {k} {v}")
        json.dump(out, open(OUT, "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
