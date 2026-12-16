# v7 held-out evaluation driver (spec/ACCEPTANCE_V7.md): every v7 router and comparator on HO7-new, calibrated on dev.
# usage: PYTHONPATH=src:versions/v1/airo-qs/src OMP_NUM_THREADS=1 python3 scripts/v7_eval.py --dev DEV.pkl --out DIR [--dry-run]
# --dry-run evaluates on the dev test split (fit = dev train+val rows) to check the code; it reads no held-out row.
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

sys.path[:0] = ["src", "versions/v1/airo-qs/src", "scripts"]
import v5_eval as E
import v7_dev as V
import v7_lib as L

HO = ("data/heldout/v7/ho_new_aug4.csv.gz", "data/heldout/v7/sec_ho_new.csv")


def load_ho7(core, sec):
    ho = E.load_ho(core, sec)
    t = pd.read_csv(sec, usecols=E.KEYS + ["sec_time"]).dropna(subset=E.KEYS).drop_duplicates(E.KEYS)
    t["mat_id"] = "h" + t["mat_id"].astype(str)
    t["frag_id"] = t["frag_id"].astype(int)
    ho = ho.merge(t, on=E.KEYS, how="left", validate="m:1")
    keys = set(zip(t["mat_id"], t["frag_id"]))
    ho = ho[[k in keys for k in zip(ho["mat_id"], ho["frag_id"].astype(int))]].reset_index(drop=True)  # scope: a bound was attempted
    ho["pqg_time"] = 0.0  # the held-out pipeline solves only the sector SDP (never looser than PQG) on every region
    ho["critical"] = ho["critical"].astype(bool)
    return ho


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", default="/tmp/claude-0/w/dev.pkl")
    ap.add_argument("--out", default="results/v7/eval_ho")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    dev = pd.read_pickle(a.dev).reset_index(drop=True)
    dev["critical"] = dev["critical"].astype(bool)
    if a.dry_run:
        fit, test = dev[dev["split"] != "test"], dev[dev["split"] == "test"].reset_index(drop=True)
    else:
        fit, test = dev, load_ho7(*HO)
        E.assert_disjoint(dev, test)
        assert not set(dev["system"]) & set(test["system"]), "held-out systems must be new"
    print(f"fit {len(fit)} rows, test {len(test)} regions, {test['system'].nunique()} systems", flush=True)
    got = Parallel(n_jobs=a.jobs)(delayed(V.fold_job)(fit, test, s) for s in V.SEEDS)
    routes, scores = {}, {}
    for o in got:
        for grp in ("ml", "sp"):
            for k, v in o[grp].items():
                routes.setdefault(k, []).append(v)
        for k, v in o["score"].items():
            scores.setdefault(k, []).append(v)
    routes["SP-C"] = [test["route_sp"].to_numpy(bool)] * len(V.SEEDS)
    routes["oracle"] = [test["critical"].to_numpy(bool)] * len(V.SEEDS)
    routes["all-quantum"] = [np.ones(len(test), bool)] * len(V.SEEDS)
    rep = {("DRY RUN dev test" if a.dry_run else "HO7-new"): L.metrics_table(test, routes, scores, primary="ind-pooled")}
    json.dump(L.clean(rep), open(os.path.join(a.out, "verdicts.json"), "w"), indent=1)
    open(os.path.join(a.out, "verdicts.md"), "w").write(L.markdown(rep))
    pd.to_pickle({"routes": routes, "keys": test[E.KEYS]}, os.path.join(a.out, "routes.pkl"))
    print(L.markdown(rep))


if __name__ == "__main__":
    main()
