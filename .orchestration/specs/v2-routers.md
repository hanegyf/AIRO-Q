<objective>Create src/airoq/evalx3/routers.py: run every v3 router (ML score routers, a stacked score, formula candidates, feedback versions) on one prepared split and return the test decisions per operating point.</objective>
<context>
prep = {"val": V, "test": T}; V and T are dicts with "scores" (name -> array), "g" (name -> predicted energy array), "sig" (signal name -> array), "cost", "err_w", "e_c", "n_sites", "mat_id" (arrays, one entry per region).
cands: dict name -> candidate dict with keys "names", "tree", "bits" (bit name -> {"signal": s, "kind": "primary" | "ratio" | "side", ...}) and "order" (list, empty for most). tts: dict name -> acceptance table of that candidate.
Available, do not reimplement:
`from airoq.evalx.matched import tune_score_router, decisions_from_thresholds`
`tune_score_router(score_val, err_w, cost_w, eps_grid) -> thr (K,)`;  `decisions_from_thresholds(score, thr) -> bool (K, N)`
`from airoq.feedback.stream import material_groups, route_stream`
`material_groups(mat_ids) -> list of index arrays`;  `route_stream(decide_fn, g, e_c, n_sites, groups, order, eps, eta, m0) -> bool (N,)`  with decide_fn(idx, lam) -> bool array for rows idx
`from airoq.spv3.tune import tune, decide, charge`
`tune(cand, tt, sig, err_w, cost_w, eps_grid, price=None) -> thr (K, n_bits)`;  `decide(cand, tt, sig, thr_row, lam=1.0) -> bool (N,)`;  `charge(cand, tt, sig, thr_row, price, lam=1.0) -> float (N,)`
`from scipy.optimize import nnls`
</context>
<files>src/airoq/evalx3/routers.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from scipy.optimize import nnls
from airoq.evalx.matched import tune_score_router, decisions_from_thresholds
from airoq.feedback.stream import material_groups, route_stream
from airoq.spv3.tune import tune, decide, charge

SCORE_ROUTERS = ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A", "CA5H", "CA5R", "CA5H+", "CA5R+", "CAS", "CA-CONF", "Oracle")
UHF_FREE = ("CU1", "CA1", "CA3", "CAS")
G_KEY = {"r": "CA5H", "r3": "CA5H", "rp": "CA5H+", "rp3": "CA5H+", "rs": "CAS"}

def feedback_g(cand, P) -> np.ndarray:
    # predicted energy used by the feedback rule. s = signal of the bit whose kind is "primary"
    # return P["g"][G_KEY[s]] if s in G_KEY else P["sig"][s] * P["cost"]

def run_routers(prep, cands, tts, eps_grid, eta, order, fb=None, price=None) -> dict:
    # returns {router name: (Z, extra)}; Z bool (K, N_test); extra float (K, N_test) or None
    # V, T = prep["val"], prep["test"]; K = len(eps_grid); groups = material_groups(T["mat_id"]); fb = T["e_c"] if fb is None else fb
    # full = None if price is None else np.tile(price["test"]["uhf"], (K, 1))        charge when UHF is read on every region
    #
    # helper score_pair(name, sv, st, gv, gt, feedback, extra):
    #     thr = tune_score_router(sv, V["err_w"], V["cost"], eps_grid); out[name] = (decisions_from_thresholds(st, thr), extra)
    #     if feedback and price is None:
    #         thr_f = np.where(np.isfinite(thr), thr, 1.001 * sv.max()); m0 = 20.0 * gv.mean()
    #         Zf = np.array([route_stream(lambda idx, lam, k=k: st[idx] >= thr_f[k] * lam, gt, fb, T["n_sites"], groups, order, eps_grid[k], eta, m0) for k in range(K)])
    #         out[name + "-F"] = (Zf, None)
    #
    # 1. for name in SCORE_ROUTERS: score_pair(name, V["scores"][name], T["scores"][name], V["g"].get(name), T["g"].get(name),
    #        feedback=name.startswith("CA"), extra=None if name in UHF_FREE or name == "Oracle" else full)
    # 2. stacked score "CA6+": Av = np.column_stack([V["sig"]["rp"], V["scores"]["CA5R+"], V["sig"]["m"]]); At the same from T
    #        w = nnls(Av, V["e_c"] / V["cost"])[0]; score_pair("CA6+", Av @ w, At @ w, V["g"]["CA5H+"], T["g"]["CA5H+"], True, full)
    # 3. for name, cand in cands.items():  tt = tts[name]; lazy = len(cand["order"]) > 0
    #        if lazy and price is None: continue                       (lazy candidates only exist when signals are priced)
    #        thr = tune(cand, tt, V["sig"], V["err_w"], V["cost"], eps_grid, price=price["val"] if lazy else None)
    #        Z = np.array([decide(cand, tt, T["sig"], thr[k]) for k in range(K)])
    #        extra = np.array([charge(cand, tt, T["sig"], thr[k], price["test"]) for k in range(K)]) if lazy else full
    #        out[name] = (Z, extra)
    #        if price is None:                                          (feedback version)
    #            cols = [j for j, b in enumerate(cand["names"]) if cand["bits"][b]["kind"] in ("primary", "ratio")]
    #            p = signal of the primary bit; thr_f = thr.copy(); thr_f[:, cols] = np.where(np.isfinite(thr[:, cols]), thr[:, cols], 1.001 * V["sig"][p].max())
    #            gv, gt = feedback_g(cand, V), feedback_g(cand, T); m0 = 20.0 * gv.mean()
    #            Zf = np.array([route_stream(lambda idx, lam, k=k: decide(cand, tt, {s: a[idx] for s, a in T["sig"].items()}, thr_f[k], lam),
    #                                        gt, fb, T["n_sites"], groups, order, eps_grid[k], eta, m0) for k in range(K)])
    #            out[name + "-F"] = (Zf, None)
    # return out
```
</interface>
<tests>tests/test_v3_routers.py (exists, do not edit; it takes a few minutes). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_routers.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 75 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed with `KeyError: 'A'` at `V["sig"][p]`: p was a BIT NAME. V["sig"] is keyed by SIGNAL names. Define a helper
    def _primary_signal(cand): return next(cand["bits"][b]["signal"] for b in cand["names"] if cand["bits"][b]["kind"] == "primary")
and use `V["sig"][_primary_signal(cand)]` there, and `s = _primary_signal(cand)` inside feedback_g. Everything else stays as in the spec. Create exactly one file; no scratch or test files.</retry_note>
