# T2 development data (ACCEPTANCE_V4 sections 7, 8): ML-k forward-selection path (k = 1 to 12) and ML-tree-b (b = 1 to 6),
# test costs at A4 and query counts. The span-program side comes from results/v4/o2_dev. One JSON file per ML seed (D32).
# usage: PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_t2_dev_job.py <seed> [data.csv.gz] [outdir] [heldout.csv.gz] [sdp.csv] [heldout_sdp.csv]
# Also saves the test decisions of every member to <outdir>/seed_<seed>_z.npz (held-out bootstrap, D51).
import json
import os
import sys

import numpy as np
import pandas as pd

from airo_qs.config import load_config
from airoq.evalx.matched import cost_at_targets, curve, decisions_from_thresholds, tune_score_router
from airoq.evalx3.plus import fit_reg, predict_reg
from airoq.experiments.t4_dev import load_dev4
from airoq.v4.mlk import forward_select, primitive_inputs
from airoq.v4.mltree import adv_count, fit_tree, tree_bits

EPS = sorted(load_config("versions/v3/configs/v3.yaml")["experiments"]["eps_grid"])  # the same grid as every other router (D52)
TARGETS = [0.005, 0.01, 0.02, 0.03]
EXCLUDE_T2 = {"p0", "gap_sec"}  # ED-derived probe outputs of the dropped oracle O5: not free primitive inputs (D40)
SIG_COLS = {"sig_m": ["m_mp2", "quantum_cost"], "sig_i": ["spin_contamination", "quantum_cost"], "sig_g": ["g_spread", "quantum_cost"],
            "sig_c": ["corr_index", "quantum_cost"], "sig_tn": ["t_ub", "quantum_cost"],  # a ratio bit reads 2 stored columns (D52)
            "sig_lb": ["E_uhf", "e_k", "quantum_cost"], "sig_ub": ["E_uhf", "e_sdp", "quantum_cost"], "sig_mid": ["E_uhf", "e_k", "e_sdp", "quantum_cost"],  # bound signals (D54)
            "raw_lb": ["E_uhf", "e_k"], "raw_ub": ["E_uhf", "e_sdp"], "raw_mid": ["E_uhf", "e_k", "e_sdp"]}  # raw bounds, not divided by c (D55)


def n_cols(feats):
    return len({c for f in feats for c in SIG_COLS.get(f, [f])} | {"quantum_cost"})  # the cost-aware score reads c (D55)

seed = int(sys.argv[1])
data = sys.argv[2] if len(sys.argv) > 2 else "data/v4/dataset_default_aug4_t4in.csv.gz"
sdp = sys.argv[5] if len(sys.argv) > 5 else "data/v4/sdp_dev_full.csv"
outdir = sys.argv[3] if len(sys.argv) > 3 else "results/v4/t2_dev"
SINGLE = os.environ.get("T2_SINGLE") == "1"  # ML-1:f family, one model per single input (D56)
path = os.path.join(outdir, ("seed_%d_single.json" if SINGLE else "seed_%d.json") % seed)
os.makedirs(outdir, exist_ok=True)
if os.path.exists(path) and os.path.exists(path[:-5] + "_z.npz"):
    sys.exit(0)
dev = load_dev4(data, sdp)  # e_sdp joined, so the SDP bound is an ML input like the SP's (D54)
if len(sys.argv) > 4:  # held-out mode (D52): fit and tune on Dev train and val only, every held-out row is a test row
    ho = load_dev4(sys.argv[4], sys.argv[6]).assign(split="test")
    ho = ho.assign(mat_id="h" + ho["mat_id"].astype(str), base_id=ho["base_id"] + 10 ** 6)  # same relabelling as v4_eval_job.relabel_ho (D57)
    dev = dev[dev["split"].isin(["train", "val"])]
    assert not set(dev["mat_id"]) & set(ho["mat_id"]) and not set(dev["base_id"]) & set(ho["base_id"]), "held-out ids overlap development"
    assert set(dev.columns) - {"split"} <= set(ho.columns), "held-out rows lack a development column"
    dev = pd.concat([dev, ho[list(dev.columns)]], ignore_index=True)
assert not dev.duplicated(["mat_id", "frag_id"]).any(), "duplicate regions after the SDP merge"
c_, n_ = dev["quantum_cost"].to_numpy(float), dev["n_sites"].to_numpy(float)
# the span-program bit signals (fixed ratios, no learned parameter) are ML inputs too (D48); each reads 2 stored columns (D52)
dev = dev.assign(sig_m=dev["m_mp2"] / c_, sig_i=dev["spin_contamination"] * n_ / c_, sig_g=dev["g_spread"] / c_, sig_c=dev["corr_index"] * n_ / c_, sig_tn=dev["t_ub"] / c_,
                 sig_lb=np.clip(dev["E_uhf"] - dev["e_k"], 0, None) / c_, sig_ub=np.clip(dev["E_uhf"] - dev["e_sdp"], 0, None) / c_)
dev = dev.assign(sig_mid=(dev["sig_lb"] + dev["sig_ub"]) / 2, raw_lb=dev["sig_lb"] * c_, raw_ub=dev["sig_ub"] * c_)
dev = dev.assign(raw_mid=(dev["raw_lb"] + dev["raw_ub"]) / 2)
tr, va, te = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
cand = [c for c in primitive_inputs(dev.select_dtypes(include="number")) if c not in EXCLUDE_T2]  # sdp_status is a string column
cv, ct = va["quantum_cost"].to_numpy(float), te["quantum_cost"].to_numpy(float)
err_w, cost_w = va["E_c"].to_numpy(float) / va["n_sites"].sum(), cv / cv.sum()


def test_costs(sv, st):
    thr = tune_score_router(sv, err_w, cost_w, EPS)
    Z = decisions_from_thresholds(st, thr)
    err, cf = curve(Z, te["E_c"].to_numpy(float), te["n_sites"].to_numpy(float), ct)
    err_v = curve(decisions_from_thresholds(sv, thr), va["E_c"].to_numpy(float), va["n_sites"].to_numpy(float), cv)[0]
    return thr, err_v, cf, [float(v) for v in cost_at_targets(err, cf, TARGETS)], np.asarray(Z, dtype=bool)


ZS = {}
if SINGLE:
    out = {"seed": seed, "targets": TARGETS, "ml1": []}
    for f in cand:
        m = fit_reg(tr, [f], "hgb", seed)
        _, _, _, costs, ZS["ML-1:" + f] = test_costs(predict_reg(m, va, [f]) / cv, predict_reg(m, te, [f]) / ct)
        out["ml1"].append({"f": f, "q": n_cols([f]), "costs": costs})
        print("ml1", f, costs, flush=True)
    np.savez_compressed(path[:-5] + "_z.npz", base_id=te["base_id"].to_numpy(), mat_id=te["mat_id"].to_numpy(), frag_id=te["frag_id"].to_numpy(), **ZS)
    json.dump(out, open(path + ".tmp", "w"))
    os.replace(path + ".tmp", path)
    sys.exit(0)
out = {"seed": seed, "targets": TARGETS, "n_candidates": len(cand), "mlk": [], "mltree": []}
for p in forward_select(tr, va, cand, 12, seed, 0.010):
    m = fit_reg(tr, p["feats"], "hgb", seed)
    _, _, _, costs, ZS["ML-k%d" % len(p["feats"])] = test_costs(predict_reg(m, va, p["feats"]) / cv, predict_reg(m, te, p["feats"]) / ct)
    out["mlk"].append({"k": len(p["feats"]), "q": n_cols(p["feats"]), "feats": p["feats"], "val_cost": p["val_cost"], "costs": costs})
    print("k", len(p["feats"]), costs, flush=True)
for b in range(1, 7):
    m = fit_tree(tr, cand, b, seed)
    bits = tree_bits(m, cand)
    thr, err, cf, costs, ZS["ML-tree-b%d" % b] = test_costs(m.predict(va[cand].to_numpy(float)), m.predict(te[cand].to_numpy(float)))
    # quantum count at each target: Adv± of the tree's Boolean function at the operating threshold whose validation error is nearest the target (D52)
    adv = []
    for t in TARGETS:
        k = int(np.argmin(np.abs(err - t)))
        adv.append(float(adv_count(m, cand, bits, thr[k])) if np.isfinite(thr[k]) else 0.0)
    inputs = sorted({f for f, _ in bits})
    q_mult = max([len(SIG_COLS[f]) if f in SIG_COLS else 1 for f in inputs], default=1)  # largest per-bit input count (D52, D54)
    out["mltree"].append({"b": len(bits), "bits": [[f, float(x)] for f, x in bits], "inputs": inputs, "q_mult": q_mult, "costs": costs, "adv": adv})
    print("tree b", len(bits), costs, adv, flush=True)
np.savez_compressed(path[:-5] + "_z.npz", base_id=te["base_id"].to_numpy(), mat_id=te["mat_id"].to_numpy(), frag_id=te["frag_id"].to_numpy(), **ZS)
json.dump(out, open(path + ".tmp", "w"))
os.replace(path + ".tmp", path)
print("saved", path, flush=True)
