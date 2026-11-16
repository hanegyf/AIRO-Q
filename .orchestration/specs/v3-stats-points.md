<objective>Create src/airoq/evalx3/stats_points.py: error-cost curves, point metrics and a paired bootstrap from the per-base sums of one evaluation cell.</objective>
<context>
A result dict res (one cell, one seed) has: "routers" (list of R names), "err" (R, K, G) unrouted error sums per base structure, "cost" (R, K, G) routed cost sums, "cnt" (R, K, G) routed region counts, "atoms" (G,), "cost_tot" (G,), "nreg" (G,), "e_tot" (G,), "offset" (float), "targets" (error targets), "frac_targets" (routed-fraction targets). K = operating points, G = base structures.
Available, do not reimplement: `from airo_qs.evaluation.protocol import interp_cost_at_error`
`interp_cost_at_error(x, y, target) -> float`  # lowest y reachable with x <= target, by linear interpolation along the curve; NaN when no point has x <= target
</context>
<files>src/airoq/evalx3/stats_points.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airo_qs.evaluation.protocol import interp_cost_at_error

def curves(res, w=None) -> tuple:
    # w: base weights (G,), default ones. Returns (err, cost, frac), each (R, K), float64:
    # err = res["offset"] + (res["err"] @ w) / (res["atoms"] @ w);  cost = (res["cost"] @ w) / (res["cost_tot"] @ w);  frac = (res["cnt"] @ w) / (res["nreg"] @ w)

def point_metrics(res, w=None) -> tuple:
    # returns (m, void): m float (R, P), void bool (P,), P = len(targets) + len(frac_targets); error-target points first.
    # error target t:      m[r, p] = interp_cost_at_error(err[r], cost[r], t), NaN replaced by 1.0            (cost at matched error)
    # fraction target f:   m[r, p] = interp_cost_at_error(frac[r], err[r], f), NaN replaced by e0             (error at matched routed fraction)
    #                      with e0 = res["offset"] + (res["e_tot"] @ w) / (res["atoms"] @ w)
    # void[p] for an error-target point is True when the value of the router named "Oracle" was NaN before the replacement (False if there is no "Oracle");
    # void[p] for a fraction point is always False

def cell_table(results) -> dict:
    # results: list of res, one per seed, same routers. per_seed = np.stack of the m arrays (S, R, P)
    # return {"routers": list(results[0]["routers"]), "per_seed": per_seed, "metric": per_seed.mean(axis=0), "void": logical OR of the void arrays over seeds}

def boot_weights(G, n_boot, seed) -> np.ndarray:
    # rng = np.random.default_rng(seed); float (n_boot, G): row b = np.bincount(rng.integers(0, G, G), minlength=G)

def boot_points(results, a, b, W) -> np.ndarray:
    # paired differences, float (n_boot, P): for each row w of W the mean over seeds of point_metrics(res, w)[0][index of a] - point_metrics(res, w)[0][index of b]
```
</interface>
<tests>tests/test_v3_stats_points.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_stats_points.py -q</tests>
<constraints>Only the imports above. Convert arrays to float64 before the matrix products. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 60 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed two tests.
1. boot_points indexed arrays with the router NAMES. a and b are names: use ia = results[0]["routers"].index(a), ib = results[0]["routers"].index(b). Implement literally:
       out = np.empty((len(W), P))
       for i, w in enumerate(W):
           out[i] = np.mean([point_metrics(res, w)[0][ia] - point_metrics(res, w)[0][ib] for res in results], axis=0)
   (average over SEEDS of the per-point difference; never average over points or routers).
2. point_metrics: build the raw values first with NaN kept (raw[r, p]); void for an error-target point = np.isnan(raw[index of "Oracle", p]) if "Oracle" is in res["routers"] else False; void for a fraction point is always False; only then replace NaN (1.0 for error-target columns, e0 for fraction columns). e0 = res["offset"] + (res["e_tot"] @ w) / (res["atoms"] @ w).
Create exactly one file inside the current directory; no scratch or test files.</retry_note>
