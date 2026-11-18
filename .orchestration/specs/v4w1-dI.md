<objective>Create src/airoq/v4/delta_i.py: rank-based partial correlation of a signal with a residual, controlling for one variable, and a table with a cluster bootstrap over base_id.</objective>
<context>src/airoq/v4/__init__.py exists (empty). Use scipy.stats.rankdata(x, method="average") for ranks.</context>
<files>src/airoq/v4/delta_i.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
import pandas as pd
from scipy.stats import rankdata

def partial_spearman(x, y, z) -> float:
    # rx, ry, rz = rankdata of each (as float arrays)
    # X = np.column_stack([np.ones(len(rz)), rz])
    # ex = rx - X @ np.linalg.lstsq(X, rx, rcond=None)[0]; ey likewise for ry
    # if ex.std() < 1e-12 or ey.std() < 1e-12: return 0.0
    # return float(np.corrcoef(ex, ey)[0, 1])

def delta_i(df, signal_cols, resid_col, control_col, n_boot=1000, seed=778) -> list:
    # rows = []
    # for col in signal_cols:
    #     d = df[["base_id", col, resid_col, control_col]].dropna().reset_index(drop=True)
    #     point = partial_spearman(d[col], d[resid_col], d[control_col])
    #     rng = np.random.default_rng(seed); groups = d.groupby("base_id").indices (dict base -> row index array); bases = list(groups)
    #     reps = []
    #     for _ in range(n_boot):
    #         pick = rng.choice(len(bases), len(bases), replace=True)
    #         idx = np.concatenate([groups[bases[i]] for i in pick])
    #         reps.append(partial_spearman(d[col].to_numpy()[idx], d[resid_col].to_numpy()[idx], d[control_col].to_numpy()[idx]))
    #     lo, hi = np.percentile(reps, [2.5, 97.5])
    #     rows.append({"signal": col, "delta_i": float(point), "lo": float(lo), "hi": float(hi), "n": int(len(d))})
    # return rows
```
</interface>
<tests>tests/test_v4_delta_i.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_delta_i.py -q</tests>
<constraints>numpy and scipy only (plus the imports named above). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/v4/delta_i.py (attempt 1 left test_implementation.py and failed for that reason alone) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
