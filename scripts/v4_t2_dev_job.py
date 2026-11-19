# T2 development data (ACCEPTANCE_V4 sections 7, 8): ML-k forward-selection path (k = 1 to 12) and ML-tree-b (b = 1 to 6),
# test costs at A4 and query counts. The span-program side comes from results/v4/o2_dev. One JSON file per ML seed (D32).
# usage: PYTHONPATH=src python scripts/v4_t2_dev_job.py <seed> [data.csv.gz] [outdir]
# Also saves the test decisions of every member to <outdir>/seed_<seed>_z.npz (held-out bootstrap, D51).
import json
import os
import sys

import numpy as np
import pandas as pd

from airoq.evalx.matched import cost_at_targets, curve, decisions_from_thresholds, tune_score_router
from airoq.evalx3.plus import fit_reg, predict_reg
from airoq.v4.mlk import forward_select, primitive_inputs
from airoq.v4.mltree import adv_count, fit_tree, tree_bits

EPS = [0.002, 0.003, 0.004, 0.006, 0.008, 0.010, 0.013, 0.016, 0.020, 0.025, 0.030, 0.036, 0.042, 0.0005, 0.001, 0.0015]
TARGETS = [0.005, 0.01, 0.02, 0.03]
EXCLUDE_T2 = {"p0", "gap_sec"}  # ED-derived probe outputs of the dropped oracle O5: not free primitive inputs (D40)

seed = int(sys.argv[1])
data = sys.argv[2] if len(sys.argv) > 2 else "data/v4/dataset_default_aug4.csv.gz"
outdir = sys.argv[3] if len(sys.argv) > 3 else "results/v4/t2_dev"
path = os.path.join(outdir, "seed_%d.json" % seed)
os.makedirs(outdir, exist_ok=True)
if os.path.exists(path) and os.path.exists(path[:-5] + "_z.npz"):
    sys.exit(0)
dev = pd.read_csv(data)
c_, n_ = dev["quantum_cost"].to_numpy(float), dev["n_sites"].to_numpy(float)
# the span-program bit signals (fixed ratios, no learned parameter) are ML inputs too, one query each, as the SP counts them (D48)
dev = dev.assign(sig_m=dev["m_mp2"] / c_, sig_i=dev["spin_contamination"] * n_ / c_, sig_g=dev["g_spread"] / c_, sig_c=dev["corr_index"] * n_ / c_, sig_tn=dev["t_ub"] / c_)
tr, va, te = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
cand = [c for c in primitive_inputs(dev) if c not in EXCLUDE_T2]
cv, ct = va["quantum_cost"].to_numpy(float), te["quantum_cost"].to_numpy(float)
err_w, cost_w = va["E_c"].to_numpy(float) / va["n_sites"].sum(), cv / cv.sum()


def test_costs(sv, st):
    thr = tune_score_router(sv, err_w, cost_w, EPS)
    Z = decisions_from_thresholds(st, thr)
    err, cf = curve(Z, te["E_c"].to_numpy(float), te["n_sites"].to_numpy(float), ct)
    return thr, err, cf, [float(v) for v in cost_at_targets(err, cf, TARGETS)], np.asarray(Z, dtype=bool)


ZS = {}
out = {"seed": seed, "targets": TARGETS, "n_candidates": len(cand), "mlk": [], "mltree": []}
for p in forward_select(tr, va, cand, 12, seed, 0.010):
    m = fit_reg(tr, p["feats"], "hgb", seed)
    _, _, _, costs, ZS["ML-k%d" % len(p["feats"])] = test_costs(predict_reg(m, va, p["feats"]) / cv, predict_reg(m, te, p["feats"]) / ct)
    out["mlk"].append({"k": len(p["feats"]), "feats": p["feats"], "val_cost": p["val_cost"], "costs": costs})
    print("k", len(p["feats"]), costs, flush=True)
for b in range(1, 7):
    m = fit_tree(tr, cand, b, seed)
    bits = tree_bits(m, cand)
    thr, err, cf, costs, ZS["ML-tree-b%d" % b] = test_costs(m.predict(va[cand].to_numpy(float)), m.predict(te[cand].to_numpy(float)))
    # quantum count at each target: Adv± of the tree's Boolean function at the operating threshold nearest the target error
    adv = []
    for t in TARGETS:
        k = int(np.argmin(np.abs(err - t)))
        adv.append(float(adv_count(m, cand, bits, thr[k])) if np.isfinite(thr[k]) else 0.0)
    inputs = sorted({f for f, _ in bits})
    out["mltree"].append({"b": len(bits), "bits": [[f, float(x)] for f, x in bits], "inputs": inputs, "costs": costs, "adv": adv})
    print("tree b", len(bits), costs, adv, flush=True)
np.savez_compressed(path[:-5] + "_z.npz", base_id=te["base_id"].to_numpy(), **ZS)
json.dump(out, open(path + ".tmp", "w"))
os.replace(path + ".tmp", path)
print("saved", path, flush=True)
