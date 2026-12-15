# prototype: non-ML span programs on dev (val tune, test score), no ML fitting
import json, glob, numpy as np, pandas as pd
from airo_qs.config import load_config
from airoq.evalx.matched import cost_at_targets, curve
from airoq.experiments.t4_dev import load_dev4
from airoq.spv3.formula import truth_table
from airoq.spv3.tune import tune, decide
from airoq.t4.acq4 import t4_signals
d = t4_signals(load_dev4("data/v4/dataset_default_aug4_t4in.csv.gz", "data/v4/sdp_dev_full.csv"))
EPS = sorted(load_config("versions/v3/configs/v3.yaml")["experiments"]["eps_grid"])
A4 = [0.005, 0.010, 0.020, 0.030]
va, te = (d[d["split"] == s].reset_index(drop=True) for s in ("val", "test"))
def sig(x):
    c, n = x["quantum_cost"].to_numpy(float), x["n_sites"].to_numpy(float)
    lb = np.clip(x["E_uhf"] - x["e_k"], 0, None); ub = np.clip(x["E_uhf"] - x["e_sdp"], 0, None)
    return {"ub": ub / c, "mid": (lb + ub) / 2 / c, "lb": lb / c, "m": x["m_mp2"].to_numpy(float) / c, "i": x["spin_contamination"].to_numpy(float) * n / c,
            "k6": x["k6"].to_numpy(float), "ub7": x["ub7"].to_numpy(float), "chi": x["chi_mean"].to_numpy(float), "deg": x["mean_degree"].to_numpy(float),
            "gap": (ub - lb) / c, "ubs": ub / n}
SV, ST = sig(va), sig(te)
ew = va["E_c"].to_numpy(float) / va["n_sites"].sum(); cv = va["quantum_cost"].to_numpy(float)
T1 = [json.load(open(f)) for f in sorted(glob.glob("results/v4/t1_dev/seed_*.json"))]
ref = np.mean([r["costs"]["CA5H+4"] for r in T1], axis=0)
P = lambda s: {"signal": s, "kind": "primary"}
S = lambda s, off=np.inf, q=(0.5, 0.7, 0.8, 0.9, 0.95): {"signal": s, "kind": "side", "q": list(q), "off": off}
C = {
 "B1 [UB]": (["A"], "A", {"A": P("ub")}),
 "B2 [MID]": (["A"], "A", {"A": P("mid")}),
 "B3 or(K, UB)": (["K", "A"], ["or", "K", "A"], {"A": P("ub"), "K": S("k6")}),
 "B4 and(U, UB)": (["U", "A"], ["and", "U", "A"], {"A": P("ub"), "U": S("ub7", -np.inf, (0.05, 0.1, 0.2, 0.3, 0.5))}),
 "B5 or(K, and(U, MID))": (["K", "U", "A"], ["or", "K", ["and", "U", "A"]], {"A": P("mid"), "K": S("k6"), "U": S("ub7", -np.inf, (0.05, 0.1, 0.2, 0.3, 0.5))}),
 "B6 or(A, and(B, M))": (["A", "B", "M"], ["or", "A", ["and", "B", "M"]], {"A": P("ub"), "B": S("ub", -np.inf, (0.2, 0.4, 0.6, 0.8)), "M": S("m")}),
 "B7 or(A, and(B, or(M, I)))": (["A", "B", "M", "I"], ["or", "A", ["and", "B", ["or", "M", "I"]]], {"A": P("ub"), "B": S("ub", -np.inf, (0.2, 0.4, 0.6, 0.8)), "M": S("m"), "I": S("i")}),
 "B8 or(A, and(B, G))": (["A", "B", "G"], ["or", "A", ["and", "B", "G"]], {"A": P("ub"), "B": S("ub", -np.inf, (0.2, 0.4, 0.6, 0.8)), "G": S("gap")}),
 "B9 or(A, and(B, X))": (["A", "B", "X"], ["or", "A", ["and", "B", "X"]], {"A": P("mid"), "B": S("mid", -np.inf, (0.2, 0.4, 0.6, 0.8)), "X": S("chi")}),
}
out = {}
for k, (names, tree, bits) in [kv for kv in C.items() if kv[0][:2] in ("B1", "B2", "B6", "B7", "B8", "B9")]:
    cand = {"class": "sp", "names": names, "tree": tree if isinstance(tree, list) else tree, "bits": bits, "order": []}
    if not isinstance(tree, list):
        cand["tree"] = tree
    tt = truth_table(cand["tree"], names)
    thr = tune(cand, tt, SV, ew, cv, EPS)
    Z = np.array([decide(cand, tt, ST, thr[j]) for j in range(len(thr))])
    c = np.array(cost_at_targets(*curve(Z, te["E_c"].to_numpy(float), te["n_sites"].to_numpy(float), te["quantum_cost"].to_numpy(float)), A4))
    out[k] = (c.round(4).tolist(), round(100 * float(np.mean(c / ref - 1)), 2), round(100 * float(c[1] / ref[1] - 1), 2))
    print("%-28s" % k, out[k], flush=True)
