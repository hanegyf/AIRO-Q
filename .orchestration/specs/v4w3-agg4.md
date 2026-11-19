<objective>Create src/airoq/v4/agg4.py: turn router decision matrices on test rows into the per-base result dict that the v3 statistics functions (curves, point_metrics, cell_table, boot_points) read, with an optional coupled-region (T5) error term.</objective>
<context>
The v3 statistics read a dict with these keys (shapes: R routers, K operating points, G test bases):
"area" str, "name" str, "seed" int, "routers" list of names, "targets" float array, "frac_targets" float array (empty here), "offset" 0.0,
"base_ids" (G,), "err" (R, K, G), "cost" (R, K, G), "cnt" (R, K, G), "atoms" (G,), "cost_tot" (G,), "e_tot" (G,), "nreg" (G,).
Per base g: err = sum over unrouted regions of E_c (+ coupled term), cost = sum over routed regions of quantum_cost + the extra charge of every region,
cnt = number of routed regions, atoms = sum of n_sites, cost_tot = sum of quantum_cost, e_tot = sum of E_c (+ sum of kappa of the base's pairs), nreg = number of regions.
Coupled term (T5): a pair (ii[p], jj[p]) adds kappa[p] to the err of the base of region ii[p] whenever not both ends are routed.
</context>
<files>src/airoq/v4/agg4.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def _sums(A, idx, G) -> np.ndarray:
    # A (K, N) float; return np.stack([np.bincount(idx, weights=row, minlength=G) for row in A])     shape (K, G)

def to_result(Z, extra, test, targets, area, seed, pairs=None, name="core") -> dict:
    # bases, bidx = np.unique(test["base_id"].to_numpy(), return_inverse=True); G = len(bases)
    # e = test["E_c"].to_numpy(float); c = test["quantum_cost"].to_numpy(float); n = test["n_sites"].to_numpy(float)
    # routers = list(Z); err, cost, cnt = [], [], []
    # for r in routers: z = np.asarray(Z[r], bool); x = 0.0 if extra.get(r) is None else np.asarray(extra[r], float)
    #     U = (~z) * e
    #     err_r = _sums(U, bidx, G)
    #     if pairs is not None: openp = ~(z[:, pairs["ii"]] & z[:, pairs["jj"]]); err_r = err_r + _sums(openp * pairs["kappa"], bidx[pairs["ii"]], G)
    #     err.append(err_r); cost.append(_sums(z * c + x, bidx, G)); cnt.append(_sums(z.astype(float), bidx, G))
    # e_tot = np.bincount(bidx, weights=e, minlength=G); if pairs is not None: e_tot = e_tot + np.bincount(bidx[pairs["ii"]], weights=pairs["kappa"], minlength=G)
    # return {"area": area, "name": name, "seed": int(seed), "routers": routers, "targets": np.asarray(targets, float), "frac_targets": np.array([], float), "offset": 0.0,
    #         "base_ids": bases, "err": np.stack(err), "cost": np.stack(cost), "cnt": np.stack(cnt), "atoms": np.bincount(bidx, weights=n, minlength=G),
    #         "cost_tot": np.bincount(bidx, weights=c, minlength=G), "e_tot": e_tot, "nreg": np.bincount(bidx, minlength=G).astype(float)}
```
extra is a dict router -> None or a (K, N) array of per-region read charges in quantum_cost units (missing keys mean None).
</interface>
<attempt_1_failure>
Attempt 1 failed with "IndentationError: unexpected indent" at `U = (~z) * e` (line 12): the comment lines of the interface were joined wrongly. The loop body is:
    for r in routers:
        z = np.asarray(Z[r], bool)
        x = 0.0 if extra.get(r) is None else np.asarray(extra[r], float)
        U = (~z) * e
        err_r = _sums(U, bidx, G)
        if pairs is not None:
            openp = ~(z[:, pairs["ii"]] & z[:, pairs["jj"]])
            err_r = err_r + _sums(openp * pairs["kappa"], bidx[pairs["ii"]], G)
        err.append(err_r)
        cost.append(_sums(z * c + x, bidx, G))
        cnt.append(_sums(z.astype(float), bidx, G))
</attempt_1_failure>
<tests>tests/test_v4_agg4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_agg4.py -q</tests>
<constraints>numpy only. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 45 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/v4/agg4.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
