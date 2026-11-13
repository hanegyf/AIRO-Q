<objective>Create src/airoq/spstar/tune.py: exhaustive validation tuning of the four SP* thresholds.</objective>
<context>
Existing functions to call (do not edit):
```python
from airoq.spstar.function import bits, truth_table
# bits(r, q, i, thr, lam=1.0) -> bool (N, 4): columns [r >= thr[0], r >= thr[1], q >= thr[2], i >= thr[3]]
# truth_table() -> bool (16,): decision for bit pattern k = sum(bit_j << j)
from airo_qs.evaluation.protocol import select
# select(err, cost, "eps", value) -> index of the cheapest point with err <= value (lowest-error point if none)
```
r, q, i: float score arrays (N,) on validation rows. err_w (N,): error added if a region is NOT routed. cost_w (N,): cost paid if it IS routed.
</context>
<files>src/airoq/spstar/tune.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
RATIOS = (1.0, 0.9, 0.8, 0.65, 0.5)

def candidates(r, q, i, n_a=61, n_side=6) -> np.ndarray:
    # a_levels = np.concatenate([np.quantile(r, np.linspace(0, 1, n_a)), [np.inf]])        # n_a + 1 values
    # side = np.linspace(0.5, 0.9, n_side)
    # c_levels = np.concatenate([np.quantile(q, side), [np.inf]])                           # n_side + 1 values
    # d_levels = np.concatenate([np.quantile(i, side), [np.inf]])                           # n_side + 1 values
    # rows (a, a * ratio, c, d) for every a in a_levels, ratio in RATIOS, c in c_levels, d in d_levels
    # (inf * ratio stays inf). Returns float array of shape ((n_a + 1) * 5 * (n_side + 1) ** 2, 4)

def tune(r, q, i, err_w, cost_w, eps_grid, n_a=61, n_side=6, chunk=2000) -> np.ndarray:
    # C = candidates(r, q, i, n_a, n_side); tt = truth_table()
    # for each candidate row c: z = tt[pattern index of bits(r, q, i, c)];
    #     err[c] = err_w[~z].sum(); cost[c] = cost_w[z].sum()
    # implement the loop exactly like this (a previous attempt got the array shapes wrong):
    #     err = np.empty(len(C)); cost = np.empty(len(C))
    #     for s in range(0, len(C), chunk):
    #         Cc = C[s:s + chunk]                                   # (m, 4)
    #         A = r[None, :] >= Cc[:, 0:1]                          # (m, N) bool
    #         B = r[None, :] >= Cc[:, 1:2]
    #         Q = q[None, :] >= Cc[:, 2:3]
    #         I = i[None, :] >= Cc[:, 3:4]
    #         k = A.astype(np.int64) + 2 * B + 4 * Q + 8 * I        # (m, N) pattern index
    #         Z = tt[k]                                             # (m, N) bool
    #         err[s:s + chunk] = (~Z) @ err_w                       # (m,)
    #         cost[s:s + chunk] = Z @ cost_w                        # (m,)
    # for each eps in eps_grid: j = select(err, cost, "eps", eps); take C[j]
    # returns float array (len(eps_grid), 4)
```
</interface>
<tests>tests/test_spstar_tune.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_spstar_tune.py -q</tests>
<constraints>numpy and the imports above only. Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 60 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
