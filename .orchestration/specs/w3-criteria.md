<objective>Create src/airoq/evalx/criteria.py: the pre-registered success criteria computed from saved runs.</objective>
<context>
A `run` is a dict: run["Z"][name] is a bool array (K, N) of routing decisions of router `name`; run["e_c"], run["n_sites"], run["cost"] are float arrays (N,); run["base_id"] is an array (N,) of group labels. `runs` is a list of runs (one per seed) of the same setting.
Existing functions to call (do not edit):
```python
from airoq.evalx.matched import curve, cost_at_targets, paired_bootstrap, summarize
# curve(Z, e_c, n_sites, cost) -> (err (K,), cost_frac (K,))
# cost_at_targets(err, cost_frac, targets) -> float (T,)
# paired_bootstrap(Z_a, Z_b, e_c, n_sites, cost, groups, targets, n_boot=1000, seed=777) -> {"rel": float (n_boot, T), ...}
# summarize(rel) -> {"mean": (T,), "lo": (T,), "hi": (T,)}     (95% interval of the relative cost difference a minus b)
```
Lower cost is better. A relative difference below zero favours router a.
</context>
<files>src/airoq/evalx/criteria.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
TARGETS = (0.005, 0.010, 0.020, 0.030)
REL_TARGETS = (0.10, 0.20, 0.40)

def abs_targets(run, rel=None) -> np.ndarray:
    # rel is None: np.array(TARGETS). Otherwise: np.array(rel) * run["e_c"].sum() / run["n_sites"].sum()

def point_costs(run, targets) -> dict:
    # {name: cost_at_targets(*curve(Z, run["e_c"], run["n_sites"], run["cost"]), targets) for name, Z in run["Z"].items()}

def mean_costs(runs, rel=None) -> dict:
    # {name: mean over runs of point_costs(run, abs_targets(run, rel))[name]}   (array (T,))

def strongest(costs, prefix) -> str:
    # among names in costs that start with prefix, the one with the lowest np.mean(costs[name])

def paired_rel(runs, a, b, rel=None, n_boot=1000, seed=777) -> np.ndarray:
    # mean over runs of paired_bootstrap(run["Z"][a], run["Z"][b], run["e_c"], run["n_sites"], run["cost"], run["base_id"],
    #                                    abs_targets(run, rel), n_boot, seed)["rel"]          -> array (n_boot, T)

def criterion_1(cost_sp, cost_ml) -> dict:
    # d = cost_sp - cost_ml; wins = int((d < 0).sum())
    # passed = wins == len(d) or (wins == len(d) - 1 and float(d.max()) <= 0.010)
    # return {"pass": bool(passed), "wins": wins, "diff": d.tolist()}

def criterion_2(rel) -> dict:
    # s = summarize(rel); sig_sp = int((s["hi"] < 0).sum()); sig_ml = int((s["lo"] > 0).sum())
    # return {"pass": bool(sig_sp >= 2 and sig_ml == 0), "sig_sp": sig_sp, "sig_ml": sig_ml,
    #         "mean": s["mean"].tolist(), "lo": s["lo"].tolist(), "hi": s["hi"].tolist()}

def criterion_3(cells_sp, cells_ml, rel) -> dict:
    # cells_*: float arrays (n_test_sets, T) of costs; rel: (n_boot, T) relative differences
    # wins = int((cells_sp < cells_ml).sum()); losses = int((cells_sp > cells_ml).sum()); s = summarize(rel)
    # return {"pass": bool(wins >= losses and not (s["lo"] > 0).any()), "wins": wins, "losses": losses,
    #         "mean": s["mean"].tolist(), "lo": s["lo"].tolist(), "hi": s["hi"].tolist()}
```
The "pass" values must be Python bool (use bool(...)), counts Python int.
</interface>
<tests>tests/test_criteria.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_criteria.py -q</tests>
<constraints>numpy and the imports above only. Do not edit tests or any other file. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
