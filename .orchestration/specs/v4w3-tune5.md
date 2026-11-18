<objective>Create src/airoq/t5/tune5.py: validation tuning of T5 routers against the coupled error (one score threshold, or the two thresholds of the O4 region-graph rules).</objective>
<context>
Existing function to import:
```python
from airoq.t5.objective import coupled_curve   # coupled_curve(Z, e_c, n_sites, cost, ii, jj, kappa) -> (err (K,), cost_frac (K,)) for a bool decision matrix Z (K, N)
```
A route_fn has the signature route_fn(s, nb, theta_a, theta_b) -> bool array (N,) (for example region_graph_route or cluster_route); nb is a list of neighbour lists.
Selection rule for each target eps: among candidate operating points with err <= eps + 1e-15 take the one with the lowest cost (ties: the lower err, then the first); if none, take the point with the lowest err.
</context>
<files>src/airoq/t5/tune5.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def select_eps(err, cost, eps_grid) -> np.ndarray:
    # for each eps: ok = np.flatnonzero(err <= eps + 1e-15); idx = ok[np.lexsort((err[ok], cost[ok]))[0]] if ok.size else int(np.argmin(err))
    # return np.array of the chosen indices (int)

def tune_score5(s, e_c, n_sites, cost, ii, jj, kappa, eps_grid, n_q=200) -> np.ndarray:
    # s = np.asarray(s, float); thr = np.concatenate([np.unique(np.quantile(s, np.linspace(0, 1, n_q))), [np.inf]])
    # Z = s[None, :] >= thr[:, None]; err, cf = coupled_curve(Z, e_c, n_sites, cost, ii, jj, kappa)
    # return thr[select_eps(err, cf, eps_grid)]

def tune_two5(route_fn, s, nb, e_c, n_sites, cost, ii, jj, kappa, eps_grid, n_q=25) -> np.ndarray:
    # s = np.asarray(s, float); q = np.concatenate([np.unique(np.quantile(s, np.linspace(0, 1, n_q))), [np.inf]])
    # P = np.array([(a, b) for a in q for b in q if b <= a])     (theta_a >= theta_b)
    # Z = np.array([route_fn(s, nb, a, b) for a, b in P]); err, cf = coupled_curve(Z, e_c, n_sites, cost, ii, jj, kappa)
    # return P[select_eps(err, cf, eps_grid)]      shape (K, 2)

def apply_two5(route_fn, s, nb, params) -> np.ndarray:
    # return np.array([route_fn(np.asarray(s, float), nb, a, b) for a, b in params], dtype=bool)
```
</interface>
<tests>tests/test_v4_tune5.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_tune5.py -q</tests>
<constraints>numpy only plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 60 lines.</constraints>
<warning>Attempt 1 failed only because it left test_my_implementation.py. Use the Write and Edit tools ONLY on src/airoq/t5/tune5.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
