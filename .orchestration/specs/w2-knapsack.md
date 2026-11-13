<objective>Create src/airoq/suite/knapsack.py: comparator CA4, exact knapsack on predicted error against cost with a validation-tuned budget fraction.</objective>
<context>
Existing functions to call (do not edit):
```python
from airo_qs.routing.resource_aware import solve_knapsack
# solve_knapsack(value, cost, budget, allowed, time_limit=20.0) -> array (N,) of 0/1 or bool: the regions to route,
# maximising sum(value[routed]) subject to sum(cost[routed]) <= budget; allowed is a bool array (N,)
from airo_qs.evaluation.protocol import select
# select(err, cost, "eps", value) -> index of the cheapest point with err <= value (lowest-error point if none)
```
</context>
<files>src/airoq/suite/knapsack.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
def knapsack_decisions(v_val, c_val, errw_val, v_test, c_test, eps_grid, n_budgets=16, time_limit=3.0) -> np.ndarray:
    # v_*: predicted error (value) per region; c_*: cost per region; errw_val: true error weight per validation region
    # fracs = np.linspace(0.0, 1.0, n_budgets + 1)
    # for each j: zv = np.asarray(solve_knapsack(v_val, c_val, fracs[j] * c_val.sum() * (1 + 1e-9), np.ones(len(v_val), bool), time_limit), dtype=bool)
    #             err[j] = errw_val[~zv].sum(); cost[j] = c_val[zv].sum()
    # for each eps in eps_grid: j = select(err, cost, "eps", eps)
    #             Z[k] = np.asarray(solve_knapsack(v_test, c_test, fracs[j] * c_test.sum() * (1 + 1e-9), np.ones(len(v_test), bool), time_limit), dtype=bool)
    #             (cache the test solution per j in a dict so each j is solved once)
    # returns bool array (len(eps_grid), len(v_test))
```
Convert all inputs with np.asarray(..., dtype=float) first. Keep the factor (1 + 1e-9) on both budgets: without it rounding makes the solver drop one region at fraction 1.0 (this failed a previous attempt: `assert Z[0].all()`).
</interface>
<tests>tests/test_knapsack.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_knapsack.py -q</tests>
<constraints>numpy and the imports above only. Do not edit tests or any other file. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 40 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
