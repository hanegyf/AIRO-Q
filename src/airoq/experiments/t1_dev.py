import argparse
import json
import numpy as np
import pandas as pd
import yaml
from scipy.optimize import nnls
from airo_qs.config import load_config
from airoq.evalx.matched import cost_at_targets, curve, decisions_from_thresholds, tune_score_router
from airoq.evalx3.prep import prepare3
from airoq.evalx3.routers import run_routers
from airoq.evalx3.run_cell import make_order
from airoq.spv3.formula import truth_table
from airoq.v4.ml4 import add_v4, fit_predict_plus4
from airoq.v4.soft import o1_scores

def run_seed(dev, cfg, cands, seed, n_jobs=1, return_z=False) -> dict:
    dev = add_v4(dev)
    tr, va, te = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    prep = prepare3(tr, va, te, cfg, seed, n_jobs)
    V, T = prep["val"], prep["test"]
    eps = sorted(cfg["experiments"]["eps_grid"])
    targets = list(cfg["v3"]["abs_targets"])
    order = make_order(T["mat_id"], T["e_c"], T["n_sites"], T["system"], "random", seed)
    tts = {k: truth_table(c["tree"], c["names"]) for k, c in cands.items()}
    out = run_routers(prep, cands, tts, eps, cfg["v3"]["eta"], order)

    def add(name, sv, st):
        thr = tune_score_router(sv, V["err_w"], V["cost"], eps)
        out[name] = (decisions_from_thresholds(st, thr), None)

    p4 = fit_predict_plus4(tr, va, te, seed, n_jobs)
    s4v, s4t = p4["val"] / V["cost"], p4["test"] / T["cost"]
    add("CA5H+4", s4v, s4t)

    Av = np.column_stack([V["sig"]["rp"], V["scores"]["CA5R+"], V["sig"]["m"], s4v])
    At = np.column_stack([T["sig"]["rp"], T["scores"]["CA5R+"], T["sig"]["m"], s4t])
    w = nnls(Av, V["e_c"] / V["cost"])[0]
    add("CA6+4", Av @ w, At @ w)

    for k, c in cands.items():
        add("O1:" + k, o1_scores(c, V["sig"], V["sig"]), o1_scores(c, V["sig"], T["sig"]))

    costs = {name: cost_at_targets(*curve(Z, T["e_c"], T["n_sites"], T["cost"]), targets).tolist() for name, (Z, extra) in out.items()}
    res = {"seed": seed, "targets": targets, "costs": costs}
    if return_z:
        res["Z"] = {name: np.asarray(Z, dtype=bool) for name, (Z, extra) in out.items()}
    return res

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--config", default="versions/v3/configs/v3.yaml")
    parser.add_argument("--cands", required=True)
    parser.add_argument("--seeds", nargs="+", type=int, default=[20261007, 20261008, 20261009, 20261010, 20261011])
    parser.add_argument("--out", required=True)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()

    cfg = load_config(args.config)
    dev = pd.read_csv(args.data)
    all_c = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]
    cands = {k: all_c[k] for k in args.cands.split(",")}

    res = [run_seed(dev, cfg, cands, s, args.jobs) for s in args.seeds]
    json.dump(res, open(args.out, "w"))
    print("Results saved to", args.out)

    # Print one line per router: name and the 5-seed mean cost at each target
    for name in res[0]["costs"]:
        means = [r["costs"][name] for r in res]
        print(f"{name}: {means}")

if __name__ == "__main__":
    main()