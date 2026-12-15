import argparse
import json
import os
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
from airoq.t4.acq4 import acq_select, reads_of, t4_signals
from airoq.t4.charges import tier_charges
from airoq.v4.ml4 import V4_FEATS, add_v4, fit_predict_plus4

TARGETS4 = [0.010, 0.020]
PRICES = ["P_lo", "P_mid", "P_hi"]


def run_seed4(dev, cfg, cands, seed, n_jobs=1, return_z=False) -> dict:
    dev = add_v4(t4_signals(dev))
    tr, va, te = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    prep = prepare3(tr, va, te, cfg, seed, n_jobs)
    V, T = prep["val"], prep["test"]
    for P, d in ((V, va), (T, te)):
        for k in ("k6", "ub7", "lb", "ub", "mid"):  # T4 and bound signals must be in sig before run_routers (D54)
            P["sig"][k] = d[k].to_numpy(float)
    eps = sorted(cfg["experiments"]["eps_grid"])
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

    pa = fit_predict_plus4(tr, va, te, seed, n_jobs, feats4=V4_FEATS + ["k6", "ub7", "lb", "ub", "mid", "lb_raw", "ub_raw", "mid_raw"])
    add("CA-ALL4", pa["val"] / V["cost"], pa["test"] / T["cost"])

    route = {name: cost_at_targets(*curve(Z, T["e_c"], T["n_sites"], T["cost"]), TARGETS4).tolist() for name, (Z, extra) in out.items()}
    tot = te["quantum_cost"].sum()
    cache = {}  # shared across prices so the tier fits are reused
    costs, acq, reads, zacq = {}, {}, {}, {}
    for price in PRICES:
        tiers, sv, st = acq_select(tr, va, te, seed, tier_charges(va, price), n_jobs, cache)
        thr = tune_score_router(sv, V["err_w"], V["cost"], eps)
        Za = decisions_from_thresholds(st, thr)
        r = dict(route)
        r["CA-ACQ4"] = cost_at_targets(*curve(Za, T["e_c"], T["n_sites"], T["cost"]), TARGETS4).tolist()
        rd = {name: reads_of(name) for name in r}
        rd["CA-ACQ4"] = ["uhf", "mp2"] + tiers
        ch = tier_charges(te, price)
        costs[price] = {name: [v + sum(ch[t].sum() for t in rd[name]) / tot for v in r[name]] for name in r}
        acq[price], reads[price], zacq[price] = tiers, rd, np.asarray(Za, dtype=bool)

    res = {"seed": seed, "targets": TARGETS4, "prices": PRICES, "route_costs": route, "costs": costs, "acq": acq, "reads": reads}
    if return_z:
        res["Z"] = {name: np.asarray(Z, dtype=bool) for name, (Z, extra) in out.items()}
        res["Z_acq"] = zacq
    return res


def load_dev4(data_path, sdp_path):
    dev = pd.read_csv(data_path)
    dev = dev.drop(columns=[c for c in ("e_sdp", "sdp_status") if c in dev.columns])  # augment4 leaves empty placeholders
    sdp = pd.read_csv(sdp_path)
    dev = dev.merge(sdp[["mat_id", "frag_id", "e_sdp", "sdp_status"]], on=["mat_id", "frag_id"], how="left")
    if dev["e_sdp"].isna().any():
        raise RuntimeError("missing e_sdp values after merging the sdp file")
    bad = dev["sdp_status"] != "optimal"
    dev.loc[bad, "e_sdp"] = dev.loc[bad, "E_uhf"] - 70000 * dev.loc[bad, "n_sites"]  # D47: such rows never certify
    return dev


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/v4/dataset_default_aug4.csv.gz")
    parser.add_argument("--sdp", default="data/v4/sdp_dev_full.csv")
    parser.add_argument("--seeds", nargs="+", type=int, default=[20261007, 20261008, 20261009, 20261010, 20261011])
    parser.add_argument("--outdir", default="results/v4/t4_dev")
    parser.add_argument("--cands", default="versions/v4/configs/v4_candidates.yaml")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()

    cfg = load_config("versions/v3/configs/v3.yaml")
    dev = load_dev4(args.data, args.sdp)
    all_c = yaml.safe_load(open(args.cands))["candidates"]
    cands = {k: all_c[k] for k in ("T4a", "T4b", "T4c")}

    os.makedirs(args.outdir, exist_ok=True)
    for s in args.seeds:
        path = os.path.join(args.outdir, f"seed_{s}.json")
        if os.path.exists(path):
            continue
        res = run_seed4(dev, cfg, cands, s, args.jobs)
        with open(path + ".tmp", "w") as f:
            json.dump(res, f)
        os.replace(path + ".tmp", path)
        print("saved", path)


if __name__ == "__main__":
    main()
