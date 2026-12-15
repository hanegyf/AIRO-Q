# v6 evaluation driver (versions/v6/spec/ACCEPTANCE_V6.md): WIT (primary) and AND (secondary) against the six v5 ML members on T6.
# usage: PYTHONPATH=src:versions/v1/airo-qs/src OMP_NUM_THREADS=1 python3 versions/v6/scripts/v6_eval.py --ho DATA --sec SEC --out DIR
#        --dry-run evaluates on the dev test split in place of the held-out data (code check only).
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

sys.path[:0] = ["src", "versions/v1/airo-qs/src", "scripts"]
import v5_eval as E
from airoq import certified as C

SEEDS = E.SEEDS
NBOOT = 10000
BOOT_SEED = 778
TAU = 0.07


def _probe5():
    saved = sys.argv
    sys.argv = ["probe5", "x", "y"]
    import probe5 as P
    sys.argv = saved
    return P


P = _probe5()


def leaf_scores(fit, test, seed):
    # inner leave-one-system-out scores of the fit rows, then the full-fit score of the test rows (fit rows = dev train+val)
    inner = np.full(len(fit), np.nan)
    sysv = fit["system"].to_numpy()
    for j in pd.unique(sysv):
        own = sysv == j
        (s,) = C.fit_score("clf", fit[~own], [fit[own]], seed)
        inner[own] = s
    (s,) = C.fit_score("clf", fit, [test], seed)
    return inner, np.asarray(s, float)


def sp_routes(fit, test, seed):
    inner, s = leaf_scores(fit, test, seed)
    out = {"AND": P.r_and(test, s, P.fit_and(fit, inner)), "ML-leaf": s >= P.fit_and(fit, inner)}
    p = P.best_rule(fit, inner, P.r_wit, P.grid_wit(fit, inner))
    out["WIT"] = P.r_wit(test, s, p)
    pb = P.best_rule(fit, inner, P.r_wit, [g for g in P.grid_wit(fit, inner) if np.isinf(g[2])])
    out["WIT-bool"] = P.r_wit(test, s, pb)
    pl = P.best_rule(fit, inner, P.r_lin, P.grid_lin(fit, inner))
    out["LIN"] = P.r_lin(test, s, pl)
    return out, {"wit": list(map(float, p)), "witb": list(map(float, pb)), "lin": list(map(float, pl))}


def compare(rs, members, test):
    a = np.mean([r.astype(float) for r in rs], axis=0)
    outs = [C.outcome(r, test) for r in rs]
    sp = {"cost": float(np.mean([o["cost"] for o in outs])), "miss": int(sum(o["miss"] for o in outs)),
          "miss_seeds": [o["miss"] for o in outs], "max_miss": float(max(o["max_miss"] for o in outs))}
    mem = {}
    for name, m in members.items():
        b = C.boot_cost_diff(np.mean([r.astype(float) for r in m["routed"]], axis=0), a, test, NBOOT, BOOT_SEED)
        mo = [C.outcome(r, test) for r in m["routed"]]
        mem[name] = {**b, "cost": float(np.mean([o["cost"] for o in mo])), "miss_all_seeds": int(sum(o["miss"] for o in mo)),
                     "miss_seeds": [o["miss"] for o in mo]}
    return sp, mem, C.verdict(sp, mem)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ho", default="data/v5_heldout_unread/ho_new_aug4.csv.gz")
    ap.add_argument("--sec", default="data/v5_heldout_unread/sec_ho_new.csv")
    ap.add_argument("--out", default="results/v6/eval_ho")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    dev = E.load_dev(E.DEV_PATHS)
    dev["critical"] = dev["critical"].astype(bool)
    if a.dry_run:
        fit = dev[dev["split"] == "train"].reset_index(drop=True)
        test = dev[dev["split"] == "test"].reset_index(drop=True)
    else:
        fit = dev[dev["split"].isin(["train", "val"])].reset_index(drop=True)
        ho = E.load_ho(a.ho, a.sec)
        keys = pd.read_csv(a.sec, usecols=E.KEYS).dropna()
        keys = set(zip("h" + keys["mat_id"].astype(str), keys["frag_id"].astype(int)))
        ho = ho[[k in keys for k in zip(ho["mat_id"], ho["frag_id"].astype(int))]].reset_index(drop=True)  # scope: a bound was attempted
        E.assert_disjoint(dev, ho)
        ho["critical"] = ho["critical"].astype(bool)
        test = ho
    print(f"fit {len(fit)} rows, test {len(test)} regions, {int(test['critical'].sum())} critical, {test['system'].nunique()} systems", flush=True)
    # v5 ML members: the pooled mode needs val rows, which the fit frame keeps (train+val, or train only in the dry run)
    mlfit = dev[dev["split"].isin(["train", "val"])] if not a.dry_run else dev[dev["split"].isin(["train", "val"])]
    res = E.run_test(mlfit, test, SEEDS, a.jobs)
    members = {k: {"routed": v["routed"]} for k, v in res["members"].items()}
    got = Parallel(n_jobs=a.jobs)(delayed(sp_routes)(fit, test, s) for s in SEEDS)
    routes = {k: [g[0][k] for g in got] for k in got[0][0]}
    report = {"n": len(test), "n_critical": int(test["critical"].sum()), "n_bases": int(test["base_id"].nunique()),
              "systems": sorted(test["system"].unique().tolist()), "params": [g[1] for g in got], "routers": {}}
    sp = test["route_sp"].to_numpy(bool)
    routes["SP-C"] = [sp] * len(SEEDS)
    for name in ["WIT", "AND", "WIT-bool", "LIN", "ML-leaf", "SP-C"]:
        s, m, v = compare(routes[name], members, test)
        report["routers"][name] = {"sp": s, "members": m, "verdict": v}
    report["oracle"] = C.outcome(test["critical"].to_numpy(bool), test)["cost"]
    report["sp_c_cert_frac"] = float(test["cert"].mean())
    json.dump(E._clean(report), open(os.path.join(a.out, "verdicts.json"), "w"), indent=1)
    lines = [f"# v6 verdicts ({'DRY RUN on dev' if a.dry_run else 'HO5-new'})", "",
             f"{report['n']} regions, {report['n_critical']} critical, {report['n_bases']} bases, systems {report['systems']}; oracle cost {report['oracle']:.4f}.", ""]
    for name, r in report["routers"].items():
        s, v = r["sp"], r["verdict"]
        lines.append(f"## {name}: {v['status']} ({v['reason']}); cost {s['cost']:.4f}, misses {s['miss_seeds']}, max missed {s['max_miss']:.4f}")
        lines.append("")
        lines.append("| ML member | cost | misses (seeds) | ML minus router [95%] |")
        lines.append("|---|---|---|---|")
        for k, m in r["members"].items():
            lines.append(f"| {k} | {m['cost']:.4f} | {m['miss_seeds']} | {m['mean']:+.4f} [{m['lo']:+.4f}, {m['hi']:+.4f}] |")
        lines.append("")
    open(os.path.join(a.out, "verdicts.md"), "w").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
