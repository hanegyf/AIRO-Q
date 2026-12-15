# v6 probe 4 (development data only): lazy evaluation of the span program OR(K, R, NOT C).
# K (Krylov lower bound) and R (a cheap ML leaf without SDP inputs) are read first; the SDP certificate C is computed
# only when both are 0. A 1-certificate of "route" (K = 1 or R = 1) needs no SDP solve. Routing more is always safe,
# so R can only add quantum cost (on regions that C would have certified), never a miss.
import json
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

sys.path.insert(0, "src")
sys.path.insert(0, "versions/v1/airo-qs/src")
from airoq.v5 import certified as C

DEV, OUT = sys.argv[1], sys.argv[2]
SDP_COLS = {"ub_site", "ub"}


def main():
    dev = pd.read_pickle(DEV).reset_index(drop=True)
    dev["critical"] = dev["critical"].astype(bool)
    feats = [f for f in C.features() if f not in SDP_COLS]
    t = dev["sdp_time"].fillna(0).to_numpy() + dev["sec_time"].fillna(0).to_numpy()
    s = np.zeros(len(dev))
    for j in pd.unique(dev["system"]):
        tr, te = dev["system"] != j, dev["system"] == j
        m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_features=0.8, random_state=20261007)
        m.fit(dev.loc[tr, feats].to_numpy(float), dev.loc[tr, "critical"].to_numpy(int))
        s[te.to_numpy()] = m.predict_proba(dev.loc[te, feats].to_numpy(float))[:, 1]
    k = dev["kcert"].to_numpy(bool)
    cert = dev["cert"].to_numpy(bool)
    c = dev["quantum_cost"].to_numpy(float)
    base_t = t[~k].sum()  # SP-C with K read first
    base_cost = c[~cert].sum() / c.sum()
    rows = []
    for h in [1.01, 0.999, 0.995, 0.99, 0.98, 0.95, 0.9, 0.8]:
        r = (s >= h) & ~k
        added = c[r & cert].sum() / c.sum()
        saved = t[r].sum() / base_t
        rows.append({"h": h, "pre_routed_frac": float(r.mean()), "sdp_time_saved": float(saved), "cost_added": float(added),
                     "cost": float(base_cost + added), "misses": int((dev["critical"].to_numpy() & ~(k | r | ~cert)).sum())})
        print(rows[-1], flush=True)
    json.dump({"base_sdp_cpu_h": float(base_t / 3600), "all_sdp_cpu_h": float(t.sum() / 3600), "rows": rows}, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
