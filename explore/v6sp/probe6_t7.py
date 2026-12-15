# v6 probe 6 (development data only): T7-dev verdict of AND and WIT (CLF leaf, loso calibration) against the six v5 ML
# members, with the v5 decision rule (certified.verdict) and paired cluster bootstrap over base_id.
import json
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

sys.path[:0] = ["src", "versions/v1/airo-qs/src", "explore/v6sp"]
sys.argv += ["x", "y"][: max(0, 3 - len(sys.argv))]
import probe5 as P
from airoq.v5 import certified as C

DEV, OUT = sys.argv[1], sys.argv[2]
SEEDS = P.SEEDS


def member(fit, test, kind, mode, seed):
    thr, f = C.calibrate(kind, fit, seed, mode)
    (s,) = f([test])
    return s >= thr


def main():
    dev = pd.read_pickle(DEV).reset_index(drop=True)
    dev["critical"] = dev["critical"].astype(bool)
    fi = dev.index[dev["split"].isin(["train", "val"])].to_numpy()
    ti = dev.index[dev["split"] == "test"].to_numpy()
    fit, test = dev.loc[fi], dev.loc[ti]
    jobs = [(k, m, s) for k in C.KINDS for m in ("loso", "pooled") for s in SEEDS]
    ml = Parallel(n_jobs=4)(delayed(member)(fit, test, k, m, s) for k, m, s in jobs)
    sc = Parallel(n_jobs=4)(delayed(P.scores)(dev, fi, ti, s) for s in SEEDS)
    sp = {"AND": [], "WIT": []}
    for inner, s in sc:
        sp["AND"].append(P.r_and(test, s, P.fit_and(fit, inner)))
        p = P.best_rule(fit, inner, P.r_wit, P.grid_wit(fit, inner))
        sp["WIT"].append(P.r_wit(test, s, p))
    out = {}
    for name, rs in sp.items():
        a = np.mean([r.astype(float) for r in rs], axis=0)
        spo = {"miss": int(sum(C.outcome(r, test)["miss"] for r in rs)), "cost": float(np.mean([C.outcome(r, test)["cost"] for r in rs]))}
        mem = {}
        for k in C.KINDS:
            for m in ("loso", "pooled"):
                r = [ml[i] for i, j in enumerate(jobs) if j[0] == k and j[1] == m]
                b = C.boot_cost_diff(np.mean([x.astype(float) for x in r], axis=0), a, test, 10000, 778)
                mem[f"{k}-{m}"] = {**b, "miss_all_seeds": int(sum(C.outcome(x, test)["miss"] for x in r)),
                                   "cost": float(np.mean([C.outcome(x, test)["cost"] for x in r]))}
        v = C.verdict(spo, mem)
        out[name] = {"sp": spo, "members": mem, "verdict": v}
        print(name, spo, v)
        for k, m in mem.items():
            print(f"  {k:12s} cost {m['cost']:.4f} miss {m['miss_all_seeds']} ML-SP {m['mean']:+.4f} [{m['lo']:+.4f}, {m['hi']:+.4f}]")
    json.dump(out, open(OUT, "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
