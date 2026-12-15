# O10 gate (ACCEPTANCE_V4 section 11): ML* depends on k > W(f) primitive inputs, k = inputs with nonzero permutation importance on validation.
# k is measured on the base HGB model of CA5H+ (direct features), which every CA5H+-family ML* contains, so it is a lower bound on ML*'s inputs.
# usage: PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_o10_gate.py [seeds...]
import json
import sys

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from airoq.evalx3.plus import fit_reg
from airoq.certified import direct_features

seeds = [int(s) for s in sys.argv[1:]] or [20261007]
dev = pd.read_csv("data/v4/dataset_default_aug4.csv.gz")
tr, va = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val"))
feats = direct_features()
out = {"feats": feats, "seeds": {}}
for seed in seeds:
    m = fit_reg(tr, feats, "hgb", seed)
    pi = permutation_importance(m, va[feats].to_numpy(float), va["E_c"].to_numpy(float), n_repeats=5, random_state=seed, n_jobs=4)
    k = int((pi.importances_mean > 0).sum())
    out["seeds"][seed] = {"k_nonzero": k, "importance": dict(zip(feats, np.round(pi.importances_mean, 6).tolist()))}
    print("seed", seed, "inputs with nonzero importance", k, "of", len(feats), flush=True)
out["k_min"] = min(v["k_nonzero"] for v in out["seeds"].values())
json.dump(out, open("results/v4/gate_O10_dev.json", "w"), indent=1)
print("saved results/v4/gate_O10_dev.json k_min", out["k_min"])
