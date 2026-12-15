# W1 viability gates on Dev-core with the v4 signals (ACCEPTANCE_V4 section 9). Each gate group is written to its own JSON file as soon as it is computed.
# usage: PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_gates_w1.py
import json
import os

import pandas as pd

from airoq.experiments.gates4a import run_gates_a
from airoq.experiments.gates4b import krylov_cert, probe_ratios, tier_gate

df = pd.read_csv("data/v4/dataset_default_aug4.csv.gz")
os.makedirs("results/v4", exist_ok=True)
if not os.path.exists("results/v4/gate_cert_probe_dev.json"):
    kc = krylov_cert(df)
    pr = {p: probe_ratios(df, p) for p in ("P_lo", "P_mid", "P_hi")}
    tg = tier_gate({k: v for k, v in pr["P_mid"].items() if k != "sdp"})  # SDP tier priced after the O7 sample (D31)
    out = {"O6_krylov_cert": kc, "probe_ratios": pr, "tier_gate_without_sdp": tg,
           "O6_gate": kc["coverage"] >= 0.20 and kc["violations"] == 0 and pr["P_mid"]["krylov"] <= 0.3,
           "O5_probe_ok": pr["P_mid"]["qpe"] <= 0.3}
    json.dump(out, open("results/v4/gate_cert_probe_dev.json", "w"), indent=1)
    print(json.dumps(out, indent=1), flush=True)
if not os.path.exists("results/v4/gate_dI_dev.json"):
    g = run_gates_a(df, seed=20261007, n_boot=1000, n_jobs=8)
    json.dump(g, open("results/v4/gate_dI_dev.json", "w"), indent=1)
    print(json.dumps(g, indent=1), flush=True)
