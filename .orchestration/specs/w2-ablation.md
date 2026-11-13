<objective>Create src/airoq/evalx/ablation.py: attribution ablation, the validation-optimal monotone Boolean function of the SP* bits chosen by table lookup with no span program.</objective>
<context>
A Boolean function of n bits is a truth table: bool array of length 2**n, entry k is the output for the input whose bit j is (k >> j) & 1. A function is monotone if switching any input bit from 0 to 1 never switches the output from 1 to 0.
Existing function to call (do not edit):
```python
from airo_qs.evaluation.protocol import select
# select(err, cost, "eps", value) -> index of the cheapest point with err <= value (lowest-error point if none)
```
</context>
<files>src/airoq/evalx/ablation.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
def monotone_tables(n=4) -> np.ndarray:
    # all monotone truth tables of n bits as a bool array (M, 2**n); M = 6 for n=2, 20 for n=3, 168 for n=4
    # method: for every integer code in range(2 ** (2 ** n)): t[k] = (code >> k) & 1 for k in range(2**n);
    # keep t if for all k and all j in range(n): t[k] <= t[k | (1 << j)]. Cache the result per n in a module-level dict.

def pattern(X) -> np.ndarray:
    # X: bool or 0/1 array (N, n); returns int64 (N,): sum over j of X[:, j] << j

def best_monotone(X_val, err_w, cost_w, eps) -> np.ndarray:
    # T = monotone_tables(X_val.shape[1]); p = pattern(X_val); Zv = T[:, p]  (bool, shape (M, N))
    # err = (~Zv) @ err_w; cost = Zv @ cost_w; j = select(err, cost, "eps", eps); return T[j]
    # (return the truth table T[j], a bool array of length 2**n, NOT the index j; a previous attempt returned the index and failed)

def ablation_decisions(X_val_list, X_test_list, err_w, cost_w, eps_grid) -> np.ndarray:
    # X_val_list[k], X_test_list[k]: bit matrices (N_val, n) and (N_test, n) for operating point k
    # Z[k] = best_monotone(X_val_list[k], err_w, cost_w, eps_grid[k])[pattern(X_test_list[k])]
    # returns bool (len(eps_grid), N_test)
```
</interface>
<tests>tests/test_ablation.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_ablation.py -q</tests>
<constraints>numpy and the import above only. Do not edit tests or any other file. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 60 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
