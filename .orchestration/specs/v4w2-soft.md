<objective>Create src/airoq/v4/soft.py: empirical-CDF soft bits for a v3 candidate formula and its O1 amplitude routing scores.</objective>
<context>
A candidate is a dict from configs/v3_candidates.yaml: cand["names"] (list of bit names), cand["tree"] (nested lists, e.g. ["or", "A", ["and", "B", ["or", "Q", "I"]]]), cand["bits"][name]["signal"] (the key of the signal array in a signal dict). Every bit is "signal >= threshold", so its soft value is the empirical CDF of its signal.
Existing functions to import:
```python
from airoq.spv3.formula import build                 # build(tree, names) -> formula object with .to_span_program(n_vars) -> SpanProgram
from airoq.spv4.amplitude import amplitude_scores    # amplitude_scores(P, X) -> (rows,) scores; X (rows, n_vars) in [0, 1]
```
</context>
<files>src/airoq/v4/soft.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def ecdf_apply(ref, x) -> np.ndarray:
    # ref = np.asarray(ref, float); r = np.sort(ref[np.isfinite(ref)])      (non-finite reference values are excluded)
    # x = np.asarray(x, float)
    # if r.size == 0: return np.where(x == np.inf, 1.0, 0.0)
    # out = np.searchsorted(r, np.nan_to_num(x, nan=-np.inf), side="right") / len(r)
    # return np.where(x == np.inf, 1.0, np.where(np.isnan(x) | (x == -np.inf), 0.0, out))

def soft_matrix(cand, sig_ref, sig) -> np.ndarray:
    # columns j = 0 .. len(cand["names"]) - 1: s = cand["bits"][name]["signal"]; X[:, j] = ecdf_apply(sig_ref[s], sig[s])
    # return np.column_stack(columns)

def o1_scores(cand, sig_ref, sig) -> np.ndarray:
    # P = build(cand["tree"], cand["names"]).to_span_program(len(cand["names"]))
    # return amplitude_scores(P, soft_matrix(cand, sig_ref, sig))
```
Use the ecdf_apply body exactly as given.
</interface>
<attempt_1_failure>
Attempt 1 failed in test_ecdf_apply: `ecdf_apply(np.array([1.0, -np.inf, np.inf]), np.array([1.0]))` must be [1.0]; the reference set must drop non-finite values before sorting (the spec of attempt 1 was wrong here; the body above is the corrected one).
</attempt_1_failure>
<tests>tests/test_v4_soft.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_soft.py -q</tests>
<constraints>numpy only plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 40 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/v4/soft.py; never write test_import.py, test_*.py or any helper. Creating or leaving any file other than src/airoq/v4/soft.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
