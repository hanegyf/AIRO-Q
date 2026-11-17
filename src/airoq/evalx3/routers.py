import numpy as np
from scipy.optimize import nnls
from airoq.evalx.matched import tune_score_router, decisions_from_thresholds
from airoq.feedback.stream import material_groups, route_stream
from airoq.spv3.tune import tune, decide, charge

SCORE_ROUTERS = ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A", "CA5H", "CA5R", "CA5H+", "CA5R+", "CAS", "CA-CONF", "Oracle")
UHF_FREE = ("CU1", "CA1", "CA3", "CAS")
G_KEY = {"r": "CA5H", "r3": "CA5H", "rp": "CA5H+", "rp3": "CA5H+", "rs": "CAS"}

def feedback_g(cand, P):
    p = next(cand["bits"][b]["signal"] for b in cand["names"] if cand["bits"][b]["kind"] == "primary")
    return P["g"][G_KEY[p]] if p in G_KEY else P["sig"][p] * P["cost"]

def run_routers(prep, cands, tts, eps_grid, eta, order, fb=None, price=None):
    V, T = prep["val"], prep["test"]
    K = len(eps_grid)
    groups = material_groups(T["mat_id"])
    fb = T["e_c"] if fb is None else fb
    full = None if price is None else np.tile(price["test"]["uhf"], (K, 1))

    out = {}

    def score_pair(name, sv, st, gv, gt, feedback, extra):
        thr = tune_score_router(sv, V["err_w"], V["cost"], eps_grid)
        Z = decisions_from_thresholds(st, thr)
        out[name] = (Z, extra)
        if feedback and price is None:
            thr_f = np.where(np.isfinite(thr), thr, 1.001 * sv.max())
            m0 = 20.0 * gv.mean()
            Zf = np.array([route_stream(lambda idx, lam, k=k: st[idx] >= thr_f[k] * lam, gt, fb, T["n_sites"], groups, order, eps_grid[k], eta, m0) for k in range(K)])
            out[name + "-F"] = (Zf, None)

    for name in SCORE_ROUTERS:
        sv = V["scores"][name]
        st = T["scores"][name]
        gv = V["g"].get(name)
        gt = T["g"].get(name)
        feedback = name.startswith("CA") and name != "CA-CONF"
        extra = None if name in UHF_FREE or name == "Oracle" else full
        score_pair(name, sv, st, gv, gt, feedback, extra)

    Av = np.column_stack([V["sig"]["rp"], V["scores"]["CA5R+"], V["sig"]["m"]])
    At = np.column_stack([T["sig"]["rp"], T["scores"]["CA5R+"], T["sig"]["m"]])
    w = nnls(Av, V["e_c"] / V["cost"])[0]
    score_pair("CA6+", Av @ w, At @ w, V["g"]["CA5H+"], T["g"]["CA5H+"], True, full)
    A6v = np.column_stack([V["scores"]["CA5H"], V["scores"]["CA2"], V["sig"]["i"]])
    A6t = np.column_stack([T["scores"]["CA5H"], T["scores"]["CA2"], T["sig"]["i"]])
    w6 = nnls(A6v, V["e_c"] / V["cost"])[0]
    score_pair("CA6", A6v @ w6, A6t @ w6, V["g"]["CA5H"], T["g"]["CA5H"], True, full)

    for name, cand in cands.items():
        tt = tts[name]
        lazy = len(cand["order"]) > 0
        if lazy and price is None:
            continue
        thr = tune(cand, tt, V["sig"], V["err_w"], V["cost"], eps_grid, price=price["val"] if lazy else None)
        Z = np.array([decide(cand, tt, T["sig"], thr[k]) for k in range(K)])
        extra = np.array([charge(cand, tt, T["sig"], thr[k], price["test"]) for k in range(K)]) if lazy else full
        out[name] = (Z, extra)
        if price is None:  # feedback version
            cols = [j for j, b in enumerate(cand["names"]) if cand["bits"][b]["kind"] in ("primary", "ratio")]
            p = next(cand["bits"][b]["signal"] for b in cand["names"] if cand["bits"][b]["kind"] == "primary")
            thr_f = thr.copy()
            thr_f[:, cols] = np.where(np.isfinite(thr[:, cols]), thr[:, cols], 1.001 * V["sig"][p].max())
            gv, gt = feedback_g(cand, V), feedback_g(cand, T)
            m0 = 20.0 * gv.mean()
            Zf = np.array([route_stream(lambda idx, lam, k=k: decide(cand, tt, {s: a[idx] for s, a in T["sig"].items()}, thr_f[k], lam),
                                        gt, fb, T["n_sites"], groups, order, eps_grid[k], eta, m0) for k in range(K)])
            out[name + "-F"] = (Zf, None)

    return out
