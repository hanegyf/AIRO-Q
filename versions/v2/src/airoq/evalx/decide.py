import numpy as np
from scipy.optimize import nnls
from airoq.evalx.build import ROUTER_SCORES
from airoq.evalx.matched import tune_score_router, decisions_from_thresholds
from airoq.feedback.stream import material_groups, stream_order, route_stream
from airoq.spstar.function import bits, decide
from airoq.spstar.tune import tune
from airoq.evalx.ablation import ablation_decisions
from airoq.suite.knapsack import knapsack_decisions

def all_decisions(prep, eps_grid, eta, stream_seed, with_knapsack=True):
    V, T = prep["val"], prep["test"]
    K = len(eps_grid)
    groups = material_groups(T["mat_id"])
    order = stream_order(len(groups), stream_seed)

    def score_pair(name, sv, st, gv, gt, feedback):
        thr = tune_score_router(sv, V["err_w"], V["cost"], eps_grid)
        out[name] = decisions_from_thresholds(st, thr)
        if feedback:
            thr_f = np.where(np.isfinite(thr), thr, 1.001 * sv.max())
            m0 = 20.0 * gv.mean()
            out[name + "-F"] = np.array([route_stream(lambda idx, lam, k=k: st[idx] >= thr_f[k] * lam,
                                                      gt, T["e_c"], T["n_sites"], groups, order, eps_grid[k], eta, m0) for k in range(K)])

    out = {}
    for name in ROUTER_SCORES:
        score_pair(name, V["scores"][name], T["scores"][name], V["g"].get(name), T["g"].get(name),
                   feedback=name.startswith("CA"))

    if with_knapsack:
        out["CA4"] = knapsack_decisions(V["g"]["CA2"], V["cost"], V["err_w"], T["g"]["CA2"], T["cost"], eps_grid, n_budgets=64, time_limit=20.0)

    rv, qv, iv = V["scores"]["CA5H"], V["scores"]["CA2"], V["i"]
    rt, qt, it = T["scores"]["CA5H"], T["scores"]["CA2"], T["i"]
    Av = np.column_stack([rv, qv, iv])
    At = np.column_stack([rt, qt, it])
    w = nnls(Av, V["e_c"] / V["cost"])[0]
    score_pair("CA6", Av @ w, At @ w, V["g"]["CA5H"], T["g"]["CA5H"], feedback=True)

    thr4 = tune(rv, qv, iv, V["err_w"], V["cost"], eps_grid)
    out["SP"] = np.array([decide(rt, qt, it, thr4[k]) for k in range(K)])
    thr4f = thr4.copy()
    thr4f[:, 0] = np.where(np.isfinite(thr4f[:, 0]), thr4f[:, 0], 1.001 * rv.max())
    thr4f[:, 1] = np.where(np.isfinite(thr4f[:, 1]), thr4f[:, 1], 1.001 * rv.max())
    m0 = 20.0 * V["g"]["CA5H"].mean()
    out["SP-F"] = np.array([route_stream(lambda idx, lam, k=k: decide(rt[idx], qt[idx], it[idx], thr4f[k], lam),
                                         T["g"]["CA5H"], T["e_c"], T["n_sites"], groups, order, eps_grid[k], eta, m0) for k in range(K)])

    out["ABL-mono"] = ablation_decisions([bits(rv, qv, iv, thr4[k]) for k in range(K)], [bits(rt, qt, it, thr4[k]) for k in range(K)],
                                          V["err_w"], V["cost"], eps_grid)
    return out