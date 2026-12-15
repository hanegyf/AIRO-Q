# O8 viability gate (DECISIONS.md D36) on Dev-core, ML seed 20261007. Writes results/v4/gate_O8_dev.json.
import json

import numpy as np
import pandas as pd
import yaml

from airo_qs.config import load_config
from airoq.evalx.matched import decisions_from_thresholds, tune_score_router
from airoq.evalx3.prep import prepare3
from airoq.experiments.o8_gate import choose_lams, decide3, decided_metrics, witnesses
from airoq.spv3.formula import build
from airoq.v4.ml4 import add_v4, fit_predict_plus4
from airoq.v4.soft import soft_matrix

SEED = 20261007
CANDS = ["F0", "F1", "F3", "F3a", "F4", "F6k2", "F7", "F14"]
cfg = load_config("versions/v3/configs/v3.yaml")
allc = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]
dev = add_v4(pd.read_csv("data/v4/dataset_default_aug4.csv.gz"))
tr, va, te = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
prep = prepare3(tr, va, te, cfg, SEED, 4)
V, T = prep["val"], prep["test"]
p4 = fit_predict_plus4(tr, va, te, SEED, 4)
sv, st = p4["val"] / V["cost"], p4["test"] / T["cost"]
thr = tune_score_router(sv, V["err_w"], V["cost"], [0.010])
ml_va, ml_te = decisions_from_thresholds(sv, thr)[0], decisions_from_thresholds(st, thr)[0]
out = {"seed": SEED, "ml_star": "CA5H+4", "eps": 0.010, "cands": {}}
for k in CANDS:
    c = allc[k]
    P = build(c["tree"], c["names"]).to_span_program(len(c["names"]))
    wp_v, wm_v = witnesses(P, soft_matrix(c, V["sig"], V["sig"]))
    wp_t, wm_t = witnesses(P, soft_matrix(c, V["sig"], T["sig"]))
    lams = choose_lams(wp_v, wm_v, ml_va, V["e_c"], V["cost"])
    if lams is None:
        out["cands"][k] = {"lams": None, "pass": False}
        continue
    m = decided_metrics(decide3(wp_t, wm_t, *lams), ml_te, T["e_c"], T["cost"])
    ok = 0.10 <= m["defer_rate"] <= 0.60 and m["sp_cost"] < m["ml_cost"] and m["sp_err"] <= m["ml_err"]
    out["cands"][k] = {"lams": list(lams), "test": m, "pass": bool(ok)}
    print(k, out["cands"][k], flush=True)
out["gate_pass"] = any(v["pass"] for v in out["cands"].values())
json.dump(out, open("results/v4/gate_O8_dev.json", "w"), indent=1)
print("O8 gate", out["gate_pass"], flush=True)
