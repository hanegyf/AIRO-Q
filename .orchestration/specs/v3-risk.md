<objective>Create src/airoq/evalx3/risk.py: risk-weighted cost of a router (cost plus a penalty for stream blocks that miss the error target), with a paired bootstrap over blocks.</objective>
<context>
A result dict res has "routers" (list of names), "eps" (ascending operating-point error levels, (K,)), "offset" (float), "berr" (R, K, B) unrouted error sums per stream block, "bcost" (R, K, B) routed cost sums per block, "batoms" (B,) atoms per block, "bcost_tot" (B,) cost of routing the whole block. A block misses a target t when its error offset + berr / batoms is above factor * t.
</context>
<files>src/airoq/evalx3/risk.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def op_index(eps, target) -> int:
    # index of the largest eps that is <= target * (1 + 1e-9); 0 if there is none

def risk_points(res, router, targets, factor, w=None) -> tuple:
    # w: block weights (B,), default ones. r = res["routers"].index(router). Returns (cost, miss), float arrays (len(targets),). For each target t: k = op_index(res["eps"], t)
    #   cost = (res["bcost"][r, k] @ w) / (res["bcost_tot"] @ w)
    #   miss = (((res["offset"] + res["berr"][r, k] / res["batoms"]) > factor * t) @ w) / w.sum()

def risk_metric(results, router, targets, lam, factor) -> np.ndarray:
    # mean over the results (seeds) of cost + lam * miss, shape (len(targets),)

def boot_risk(results, a, b, targets, lam, factor, n_boot, seed) -> np.ndarray:
    # paired block bootstrap of risk(a) - risk(b), shape (n_boot, len(targets)). B = len(results[0]["batoms"]); rng = np.random.default_rng(seed)
    # for each replicate: w = np.bincount(rng.integers(0, B, B), minlength=B).astype(float); the same w for every seed and both routers
    #   value = mean over seeds of [(cost_a + lam * miss_a) - (cost_b + lam * miss_b)] computed with risk_points(res, ., targets, factor, w)
```
</interface>
<tests>tests/test_v3_risk.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_risk.py -q</tests>
<constraints>numpy only. Convert arrays to float64 before products. Do not edit tests or any other file. Write the file with the relative path src/airoq/evalx3/risk.py inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 45 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed two tests (risk_points values and the bootstrap mean). Implement literally:
def risk_points(res, router, targets, factor, w=None):
    r = list(res["routers"]).index(router); eps = np.asarray(res["eps"], float)
    batoms = np.asarray(res["batoms"], float); tot = np.asarray(res["bcost_tot"], float)
    w = np.ones(len(batoms)) if w is None else np.asarray(w, float)
    cost, miss = [], []
    for t in targets:
        k = op_index(eps, t)
        blk = res["offset"] + np.asarray(res["berr"][r, k], float) / batoms
        cost.append((np.asarray(res["bcost"][r, k], float) @ w) / (tot @ w))
        miss.append(((blk > factor * t).astype(float) @ w) / w.sum())
    return np.array(cost), np.array(miss)
In boot_risk draw ONE weight vector per replicate and reuse it for every seed and for both routers; the replicate value is the mean over seeds. Create exactly one file inside the current directory; no scratch or test files.</retry_note>
