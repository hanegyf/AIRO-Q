<objective>Create src/airoq/evalx/decide.py: the test-row routing decisions of every router (comparator suite, SP*, feedback versions, ablation) for one prepared seed.</objective>
<context>
`prep` is a dict with keys "val" and "test". Each is a dict D with: D["scores"][name], D["g"][name] (float arrays (N,)) for router names; D["i"], D["e_c"], D["n_sites"], D["cost"], D["err_w"] (float arrays (N,)); D["mat_id"] (array (N,)).
Existing functions to call (do not edit):
```python
from scipy.optimize import nnls                                     # nnls(A, b)[0] -> non-negative weights
from airoq.evalx.build import ROUTER_SCORES                          # tuple of router names, includes "CA2", "CA5H", "Oracle"
from airoq.evalx.matched import tune_score_router, decisions_from_thresholds
# tune_score_router(score_val, err_w, cost_w, eps_grid) -> thr (K,) (entries may be inf)
# decisions_from_thresholds(score, thr) -> bool (K, N)
from airoq.feedback.stream import material_groups, stream_order, route_stream
# material_groups(mat_ids) -> list of index arrays; stream_order(n_materials, seed) -> permutation
# route_stream(decide, g, e_c, n_sites, groups, order, eps, eta, m0) -> bool (N,); decide(idx, lam) -> bool array for rows idx
from airoq.spstar.function import bits, decide
# bits(r, q, i, thr, lam=1.0) -> bool (N, 4);  decide(r, q, i, thr, lam=1.0) -> bool (N,);  thr is a float array (4,)
from airoq.spstar.tune import tune                                   # tune(r, q, i, err_w, cost_w, eps_grid) -> float (K, 4)
from airoq.evalx.ablation import ablation_decisions                  # ablation_decisions(X_val_list, X_test_list, err_w, cost_w, eps_grid) -> bool (K, N)
from airoq.suite.knapsack import knapsack_decisions                  # knapsack_decisions(v_val, c_val, errw_val, v_test, c_test, eps_grid) -> bool (K, N)
```
</context>
<files>src/airoq/evalx/decide.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
def all_decisions(prep, eps_grid, eta, stream_seed, with_knapsack=True) -> dict:
    # V, T = prep["val"], prep["test"]; K = len(eps_grid)
    # groups = material_groups(T["mat_id"]); order = stream_order(len(groups), stream_seed)
    #
    # helper score_pair(name, sv, st, gv, gt, feedback): 
    #     thr = tune_score_router(sv, V["err_w"], V["cost"], eps_grid); out[name] = decisions_from_thresholds(st, thr)
    #     if feedback:
    #         thr_f = np.where(np.isfinite(thr), thr, 1.001 * sv.max()); m0 = 20.0 * gv.mean()
    #         out[name + "-F"] = np.array([route_stream(lambda idx, lam, k=k: st[idx] >= thr_f[k] * lam,
    #                                                   gt, T["e_c"], T["n_sites"], groups, order, eps_grid[k], eta, m0) for k in range(K)])
    #
    # 1. for name in ROUTER_SCORES: score_pair(name, V["scores"][name], T["scores"][name], V["g"].get(name), T["g"].get(name),
    #                                           feedback=name.startswith("CA"))
    # 2. if with_knapsack: out["CA4"] = knapsack_decisions(V["g"]["CA2"], V["cost"], V["err_w"], T["g"]["CA2"], T["cost"], eps_grid)
    # 3. rv, qv, iv = V["scores"]["CA5H"], V["scores"]["CA2"], V["i"]; rt, qt, it = the same three from T
    #    Av = np.column_stack([rv, qv, iv]); At = np.column_stack([rt, qt, it]); w = nnls(Av, V["e_c"] / V["cost"])[0]
    #    score_pair("CA6", Av @ w, At @ w, V["g"]["CA5H"], T["g"]["CA5H"], feedback=True)
    # 4. thr4 = tune(rv, qv, iv, V["err_w"], V["cost"], eps_grid)
    #    out["SP"] = np.array([decide(rt, qt, it, thr4[k]) for k in range(K)])
    #    thr4f = thr4.copy(); in columns 0 and 1 replace non-finite entries by 1.001 * rv.max(); m0 = 20.0 * V["g"]["CA5H"].mean()
    #    out["SP-F"] = np.array([route_stream(lambda idx, lam, k=k: decide(rt[idx], qt[idx], it[idx], thr4f[k], lam),
    #                                         T["g"]["CA5H"], T["e_c"], T["n_sites"], groups, order, eps_grid[k], eta, m0) for k in range(K)])
    # 5. out["ABL-mono"] = ablation_decisions([bits(rv, qv, iv, thr4[k]) for k in range(K)], [bits(rt, qt, it, thr4[k]) for k in range(K)],
    #                                         V["err_w"], V["cost"], eps_grid)
    # return out      (dict name -> bool array (K, N_test))
```
Note the `k=k` default argument in the lambdas: it is required so each operating point uses its own threshold.
</interface>
<tests>tests/test_decide.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_decide.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
