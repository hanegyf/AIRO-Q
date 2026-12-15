# v6 probe 3 (development data only): span-program compositions of the certificate with an ML leaf, 5 seeds, bootstrap.
# T6-dev: outer leave-one-system-out (calibration sees only the 9 other systems). T7-dev: train+val -> test.
# Routing functions (route = 1 sends the region to the quantum solver):
#   SP-C       = NOT C
#   ML         = M                                  (M = [ML score >= zero-miss threshold])
#   SP-AND     = AND(NOT C, OR(K, M))               certificate as a hard veto on the ML route
#   SP-AND-d   = AND(NOT C, OR(K, M, [ub > tau+d])) a skip also needs ub <= tau+d, so a missed region has E_c/n <= tau+d
#   SP-COND    = AND(NOT C, OR(K, M_u))             M_u fitted and calibrated on the uncertified rows only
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
DELTAS = [0.005, 0.01, 0.02]
DEV, OUT = sys.argv[1], sys.argv[2]
JOBS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
NBOOT = 2000


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def unc(df):
    return df[~df["cert"] & ~df["kcert"]]


def job(dev, fit_rows, test_rows, kind, mode, seed, cond):
    tr = dev.loc[fit_rows]
    te = dev.loc[test_rows]
    if cond:
        tr, te = unc(tr), unc(te)
    if mode == "pooled" and tr["split"].isin(["val"]).sum() == 0:
        return None
    thr, f = C.calibrate(kind, tr, seed, mode)
    (s,) = f([te])
    return te.index.to_numpy(), float(thr), np.asarray(s, float)


def compose(dev, ml_route, cond_route=None):
    cert = dev["cert"].to_numpy(bool)
    k = dev["kcert"].to_numpy(bool)
    ub = dev["ub_site"].to_numpy(float)
    out = {"ML": ml_route, "SP-AND": ~cert & (k | ml_route)}
    for d in DELTAS:
        out[f"SP-AND-{d}"] = ~cert & (k | ml_route | (ub > TAU + d))
    return out


def evaluate(dev, test_idx, tasks, raw):
    # assemble routings per (kind, mode, seed) over the test rows
    test = dev.loc[test_idx]
    pos = {ix: p for p, ix in enumerate(test_idx)}
    sp = test["route_sp"].to_numpy(bool)
    routes = {}
    for key, parts in tasks.items():
        r = np.zeros(len(test), bool)
        cond = key[3]
        if cond:
            r[:] = sp  # uncertified rows not scored keep the SP-C decision only for kcert/cert rows
            r[~test["cert"].to_numpy() & ~test["kcert"].to_numpy()] = False
        for p in parts:
            got = raw[p]
            if got is None:
                r = None
                break
            ix, thr, s = got
            r[[pos[i] for i in ix]] = s >= thr
        if r is None:
            continue
        name, kind, mode, _ = key[0], key[1], key[2], key[3]
        if cond:
            routes[("SP-COND", kind, mode)] = routes.get(("SP-COND", kind, mode), []) + [r]
        else:
            for k, v in compose(test, r).items():
                routes[(k, kind, mode)] = routes.get((k, kind, mode), []) + [v]
    res = {"SP-C": {"cost": C.outcome(sp, test)["cost"], "miss": C.outcome(sp, test)["miss"]},
           "oracle": C.outcome(test["critical"].to_numpy(bool), test)["cost"]}
    for (name, kind, mode), rs in routes.items():
        outs = [C.outcome(r, test) for r in rs]
        a = np.mean([r.astype(float) for r in rs], axis=0)
        b = C.boot_cost_diff(a, sp, test, NBOOT, 778)
        res[f"{name}|{kind}-{mode}"] = {"cost": float(np.mean([o["cost"] for o in outs])), "miss_seeds": [o["miss"] for o in outs],
                                        "max_miss": float(max(o["max_miss"] for o in outs)), "vs_spc": b}
    return res, routes


def main():
    dev = pd.read_pickle(DEV).reset_index(drop=True)
    dev["critical"] = dev["critical"].astype(bool)
    systems = list(pd.unique(dev["system"]))
    out = {}
    for test_name in ["T7-dev", "T6-dev"]:
        if test_name == "T7-dev":
            folds = [(dev.index[dev["split"].isin(["train", "val"])], dev.index[dev["split"] == "test"])]
        else:
            folds = [(dev.index[dev["system"] != j], dev.index[dev["system"] == j]) for j in systems]
        test_idx = np.concatenate([f[1] for f in folds]) if test_name == "T6-dev" else folds[0][1]
        test_idx = np.sort(test_idx)
        tasks, plist = {}, []
        for kind in C.KINDS:
            for mode in ("loso", "pooled"):
                for seed in SEEDS:
                    for cond in (False, True):
                        if cond and kind != "clf":
                            continue
                        key = ("x", kind, mode, cond, seed)
                        tasks[key] = []
                        for fi, (a, b) in enumerate(folds):
                            p = (test_name, fi, kind, mode, seed, cond)
                            tasks[key].append(p)
                            plist.append((p, a, b))
        log(f"{test_name}: {len(plist)} jobs")
        got = Parallel(n_jobs=JOBS)(delayed(job)(dev, a, b, p[2], p[3], p[4], p[5]) for p, a, b in plist)
        raw = {p: g for (p, _, _), g in zip(plist, got)}
        # merge seeds: evaluate() groups by (kind, mode, cond)
        t2 = {}
        for key, parts in tasks.items():
            t2[(key[0], key[1], key[2], key[3], key[4])] = parts
        res, _ = evaluate(dev, test_idx, {(k[0], k[1], k[2], k[3]) + (k[4],): v for k, v in t2.items()}, raw)
        out[test_name] = res
        for k, v in res.items():
            if isinstance(v, dict) and "vs_spc" in v:
                b = v["vs_spc"]
                log(f"{test_name} {k:28s} cost {v['cost']:.4f} miss {v['miss_seeds']} maxmiss {v['max_miss']:.3f} diff {b['mean']:+.4f} [{b['lo']:+.4f}, {b['hi']:+.4f}]")
            else:
                log(f"{test_name} {k} {v}")
        json.dump(out, open(OUT, "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
