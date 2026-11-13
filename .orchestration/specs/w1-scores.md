<objective>Create src/airoq/suite/scores.py: the ranking scores of the ML comparator suite.</objective>
<context>
A `Split` object (already exists, do not edit) has these attributes:
- `split.df`: pandas DataFrame with columns `n_sites` (int) and `quantum_cost` (float), one row per region.
- `split.ml_s`: DataFrame with float columns `p`, `e_hat` (ML trained on structure features).
- `split.ml_a`: DataFrame with float columns `p`, `e_hat` (ML trained on all features).
- `split.cost_w`: numpy float array, equal to `split.df["quantum_cost"]`.
All have the same row order and length N. A larger score means "route this region first".
</context>
<files>src/airoq/suite/scores.py (create). Nothing else. The previous attempt was rejected only because it left a scratch file `test_import.py` in the repository root: create NO other file anywhere, not even a temporary one; to check your work run only the acceptance command.</files>
<interface>
```python
import numpy as np

SCORE_NAMES = ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A")

def is_cost_aware(name: str) -> bool:
    # True exactly for names starting with "CA"; raise KeyError if name not in SCORE_NAMES

def score(name: str, split) -> np.ndarray:
    # returns a new float64 array of shape (N,); raise KeyError if name not in SCORE_NAMES
```
Formulas, with n = n_sites as float, c = quantum_cost as float, all elementwise:
- CU1 = ml_s.p
- CU2 = ml_a.p
- CU3 = ml_a.e_hat * n
- CA1 = ml_s.e_hat * n / c
- CA2 = ml_a.e_hat * n / c
- CA3 = ml_s.p * ml_s.e_hat * n / c
- CA3A = ml_a.p * ml_a.e_hat * n / c
Use `.to_numpy(dtype=np.float64)` on columns. Do not modify the split.
</interface>
<tests>tests/test_scores.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_scores.py -q</tests>
<constraints>No new dependencies (numpy only). No refactors. Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 60 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
