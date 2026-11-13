<objective>Create src/airoq/evalx/matched.py: matched-error cost curves and the paired cluster bootstrap.</objective>
<context>
Existing functions you must call (do not reimplement, do not edit):
```python
from airo_qs.evaluation.protocol import score_curve, select, interp_cost_at_error
from airo_qs.evaluation.metrics import cluster_bootstrap_weights

score_curve(score, err_w, cost_w, feasible) -> (err, cost, thr)
# all "route regions with score >= thr[i]" operating points; err[i], cost[i] are the error and cost of point i; thr[0] is inf (route nothing)
select(err, cost, mode, value) -> int
# mode "eps": index of the cheapest point with err <= value (lowest-error point if none)
interp_cost_at_error(err, cost, target) -> float
# cost at a target error by linear interpolation; NaN if target is outside the reachable range
cluster_bootstrap_weights(groups, n_boot, seed) -> np.ndarray  # shape (n_boot, N), float32 multiplicities
```
Terms: a routing z is a bool array (N,), True = routed. Z is a stack of K routings, shape (K, N).
</context>
<files>src/airoq/evalx/matched.py (create). Nothing else. Work only inside the current directory with relative paths. A previous attempt was rejected only because it left a scratch file in the repository root: create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
def tune_score_router(score_val, err_w, cost_w, eps_grid) -> np.ndarray:
    # e, c, t = score_curve(score_val, err_w, cost_w, np.ones(N, bool))
    # for each eps in eps_grid: i = select(e, c, "eps", eps); take t[i]
    # returns float array of thresholds, shape (len(eps_grid),)

def decisions_from_thresholds(score, thr) -> np.ndarray:
    # bool array (K, N): Z[k, i] = score[i] >= thr[k]

def curve(Z, e_c, n_sites, cost, w=None) -> tuple[np.ndarray, np.ndarray]:
    # w: optional weights (N,), default all ones. For each k:
    # err[k] = sum(w * e_c * (not Z[k])) / sum(w * n_sites)
    # cost_frac[k] = sum(w * cost * Z[k]) / sum(w * cost)
    # returns (err, cost_frac), each float64 shape (K,)

def cost_at_targets(err, cost_frac, targets) -> np.ndarray:
    # for each target: v = interp_cost_at_error(np.asarray(err), np.asarray(cost_frac), target); if v is NaN use 1.0
    # returns float64 array shape (len(targets),)

def paired_bootstrap(Z_a, Z_b, e_c, n_sites, cost, groups, targets, n_boot=1000, seed=777) -> dict:
    # W = cluster_bootstrap_weights(groups, n_boot, seed)
    # for each replicate b: cost_a[b] = cost_at_targets(*curve(Z_a, e_c, n_sites, cost, w=W[b]), targets), same for cost_b with Z_b
    # rel = (cost_a - cost_b) / cost_b
    # returns {"cost_a": (n_boot, T) array, "cost_b": (n_boot, T) array, "rel": (n_boot, T) array}

def summarize(rel) -> dict:
    # {"mean": np.nanmean(rel, axis=0), "lo": np.nanpercentile(rel, 2.5, axis=0), "hi": np.nanpercentile(rel, 97.5, axis=0)}
```
Convert inputs with np.asarray(..., dtype=float) (Z with dtype=bool, W rows to float64). In `curve`, compute all K rows with matrix products, not a Python loop over regions.
</interface>
<tests>tests/test_matched.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_matched.py -q</tests>
<constraints>No new dependencies (numpy only). No refactors. Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 90 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
