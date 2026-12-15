import numpy as np
import pandas as pd
import yaml
import json
import os
import argparse

from airoq.certified import direct_features
from airoq.evalx3.plus import fit_reg, oof_predict, predict_reg
from airoq.evalx.matched import cost_at_targets, curve, decisions_from_thresholds, tune_score_router
from airoq.spv3.formula import build
from airoq.spv4.amplitude import amplitude_scores
from airoq.spv4.learned import fit_geometry, witness_W
from airoq.v4.soft import soft_matrix

O2_CANDS = ["F0", "F1", "F3", "F3a", "F4", "F6k2", "F7", "F14"]
EPS = [0.002, 0.003, 0.004, 0.006, 0.008, 0.010, 0.013, 0.016, 0.020, 0.025, 0.030, 0.036, 0.042, 0.0005, 0.001, 0.0015]
TARGETS = [0.005, 0.01, 0.02, 0.03]

def part_signals(part, base, rf):
    c = part["quantum_cost"].to_numpy(float)
    n = part["n_sites"].to_numpy(float)
    base, rf = np.asarray(base, float), np.asarray(rf, float)
    return {"r": base / c, "q": rf / c, "u": np.abs(base - rf) / c, "i": part["spin_contamination"].to_numpy(float) * n / c,
            "m": part["m_mp2"].to_numpy(float) / c, "g": part["g_spread"].to_numpy(float) / c, "c": part["corr_index"].to_numpy(float) * n / c, "tn": part["t_ub"].to_numpy(float) / c}

def run_o2_seed(dev, cands, seed, lams=(0.0, 0.001, 0.01, 0.1, 1.0), n_fit=2000, maxiter=300):
    tr, va, te = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    feats = direct_features()
    mh, mr = fit_reg(tr, feats, "hgb", seed), fit_reg(tr, feats, "rf", seed)
    S_tr = part_signals(tr, oof_predict(tr, feats, "hgb", seed), oof_predict(tr, feats, "rf", seed))
    S_va = part_signals(va, predict_reg(mh, va, feats), predict_reg(mr, va, feats))
    S_te = part_signals(te, predict_reg(mh, te, feats), predict_reg(mr, te, feats))
    y = tr["E_c"].to_numpy(float) / tr["quantum_cost"].to_numpy(float)
    fit = np.random.default_rng(seed).choice(len(tr), min(n_fit, len(tr)), replace=False)
    err_w = va["E_c"].to_numpy(float) / va["n_sites"].sum()
    cost_w = va["quantum_cost"].to_numpy(float) / va["quantum_cost"].sum()
    rows = []
    for k, cand in cands.items():
        P0 = build(cand["tree"], cand["names"]).to_span_program(len(cand["names"]))
        X_tr, X_va, X_te = (soft_matrix(cand, S_tr, S) for S in (S_tr, S_va, S_te))
        for lam in lams:
            P = fit_geometry(P0, X_tr[fit], y[fit], lam, maxiter)
            thr = tune_score_router(amplitude_scores(P, X_va), err_w, cost_w, EPS)
            Z = decisions_from_thresholds(amplitude_scores(P, X_te), thr)
            costs = cost_at_targets(*curve(Z, te["E_c"].to_numpy(float), te["n_sites"].to_numpy(float), te["quantum_cost"].to_numpy(float)), TARGETS)
            rows.append({"cand": k, "lam": float(lam), "costs": [float(v) for v in costs], "W": float(witness_W(P.A, P.t, P.var, P.val, P.n_vars))})
    return {"seed": seed, "targets": TARGETS, "rows": rows}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--seeds", nargs="+", type=int, default=range(20261007, 20261012))
    parser.add_argument("--outdir", default="results/v4/o2_dev")
    args = parser.parse_args()

    cands = {k: yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"][k] for k in O2_CANDS}
    dev = pd.read_csv(args.data)

    os.makedirs(args.outdir, exist_ok=True)
    for seed in args.seeds:
        path = os.path.join(args.outdir, f"seed_{seed}.json")
        if os.path.exists(path):
            continue
        result = run_o2_seed(dev, cands, seed)
        with open(path + ".tmp", "w") as f:
            json.dump(result, f)
        os.replace(path + ".tmp", path)
        print("seed", seed, "saved", flush=True)

if __name__ == "__main__":
    main()