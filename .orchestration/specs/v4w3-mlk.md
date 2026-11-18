<objective>Create src/airoq/v4/mlk.py: the ML-k comparator of test T2, an HGB regressor of E_c on k primitive inputs chosen by greedy forward selection on validation cost at a target error.</objective>
<context>
Existing functions to import:
```python
from airo_qs.evaluation.protocol import interp_cost_at_error, score_curve
# score_curve(score, err_w, cost_w, feasible) -> (err, cost, thr) arrays of all "route the top-k by score" points
# interp_cost_at_error(err, cost, target) -> float, NaN when the target cannot be reached
from airoq.evalx3.plus import fit_reg, predict_reg   # fit_reg(df, feats, "hgb", seed) -> model fitted on E_c; predict_reg(model, df, feats) -> predictions (clipped >= 1e-6)
```
Primitive inputs are stored region descriptors and physics quantities, never labels, identifiers or ED outputs.
</context>
<files>src/airoq/v4/mlk.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

EXCLUDE = {"mat_id", "base_id", "system", "prototype", "frag_id", "source", "split", "E_ed", "E_c", "E_c_raw", "E_c_site", "critical",
           "sector_ed", "sector_uhf", "ed_time", "uhf_time", "E_uhf_rerun", "E_uhf_rerun4", "e0_sector", "e_sdp", "sdp_time"}

def primitive_inputs(df) -> list:
    # return [c for c in df.columns if c not in EXCLUDE and np.issubdtype(df[c].dtype, np.number) and not c.startswith("v_")]

def cost_at_error(score, e_c, n_sites, cost, target) -> float:
    # e_c, n_sites, cost = (np.asarray(x, float) for x in (e_c, n_sites, cost))
    # err, c, _ = score_curve(np.asarray(score, float), e_c / n_sites.sum(), cost / cost.sum(), np.ones(len(e_c), bool))
    # v = interp_cost_at_error(err, c, target); return 1.0 if np.isnan(v) else float(v)

def forward_select(train, val, candidates, k_max, seed, target=0.010) -> list:
    # chosen = []; path = []
    # for step in range(k_max):
    #     best = None
    #     for f in candidates (in the given order), skipping f in chosen:
    #         feats = chosen + [f]; m = fit_reg(train, feats, "hgb", seed); p = predict_reg(m, val, feats)
    #         v = cost_at_error(p / val["quantum_cost"].to_numpy(float), val["E_c"], val["n_sites"], val["quantum_cost"], target)
    #         if best is None or v < best[1]: best = (f, v)
    #     chosen = chosen + [best[0]]; path.append({"feats": list(chosen), "val_cost": best[1]})
    # return path
```
</interface>
<tests>tests/test_v4_mlk.py (exists, do not edit; it imports tests/v4_small.py). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_mlk.py -q</tests>
<constraints>numpy plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 50 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/v4/mlk.py; never write test_import.py, test_*.py or any helper. Creating or leaving any file other than src/airoq/v4/mlk.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
