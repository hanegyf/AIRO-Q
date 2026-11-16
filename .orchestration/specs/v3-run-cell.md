<objective>Create src/airoq/evalx3/run_cell.py: run all routers on one evaluation cell for one seed and aggregate the outcome per base structure and per stream block.</objective>
<context>
A cell is a dict with keys area, name, train, val, test (DataFrames), targets, offset, order ("random", "asc", "desc", "switch"), fb_scale, fb_noise, price (None or a float), eps_grid (None or list), eps_rel (None or list of fractions), frac_targets.
Available, do not reimplement:
`from airoq.evalx3.prep import prepare3`       `prepare3(train, val, test, cfg, seed, n_jobs=1) -> {"val": V, "test": T}`; V and T have arrays "e_c", "cost", "n_sites", "mat_id", "base_id", "system", "err_w" and dict "g"
`from airoq.evalx3.routers import run_routers` `run_routers(prep, cands, tts, eps_grid, eta, order, fb=None, price=None) -> {name: (Z bool (K, N), extra float (K, N) or None)}`; price = {"val": {"uhf": array}, "test": {"uhf": array}}
`from airoq.feedback.stream import material_groups, stream_order`   `material_groups(mat_ids) -> list of index arrays, materials in order of first appearance`;  `stream_order(n_materials, seed) -> permutation`
`from airoq.suite.knapsack import knapsack_decisions`   `knapsack_decisions(v_val, c_val, errw_val, v_test, c_test, eps_grid, n_budgets=16, time_limit=3.0) -> bool (K, N)`
cfg["experiments"]["eps_grid"] is a list; cfg["v3"] has "eta" and "block_materials".
</context>
<files>src/airoq/evalx3/run_cell.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airoq.evalx3.prep import prepare3
from airoq.evalx3.routers import run_routers
from airoq.feedback.stream import material_groups, stream_order
from airoq.suite.knapsack import knapsack_decisions

def eps_values(cell, cfg) -> list:
    # base = cell["eps_grid"] if cell["eps_grid"] is not None else cfg["experiments"]["eps_grid"]
    # e0v = cell["val"]["E_c"].sum() / cell["val"]["n_sites"].sum(); rel = [f * e0v for f in (cell["eps_rel"] or [])]
    # return sorted(float(x) for x in set(base) | set(rel) if x > 0)

def make_order(mat_ids, e_c, n_sites, system, kind, seed) -> np.ndarray:
    # order of the materials (positions into material_groups(mat_ids)).  groups = material_groups(mat_ids); M = len(groups)
    # "random": stream_order(M, seed)
    # per-material error density d[m] = e_c[groups[m]].sum() / n_sites[groups[m]].sum();  "asc": np.argsort(d, kind="stable");  "desc": the reverse of "asc"
    # "switch": per-system density = sum of e_c / sum of n_sites over the rows of each system; systems sorted ascending; low = the first half (len // 2 systems)
    #           perm = stream_order(M, seed); first the materials of perm whose system (system[groups[m][0]]) is in low, then the others, each part in perm order

def aggregate(Z, extra, e_c, cost, base_idx, G, block_idx, B) -> dict:
    # Z bool (K, N); extra float (K, N) or None; base_idx and block_idx int (N,). All results float32.
    # U = (~Z) * e_c;  C = Z * cost + (extra if extra is not None else 0.0)
    # "err": (K, G) sums of U per base;  "cost": (K, G) sums of C per base;  "cnt": (K, G) number of routed regions per base;  "berr": (K, B) sums of U per block;  "bcost": (K, B) sums of C per block
    # (one way: onehot = np.eye(G)[base_idx]  (N, G);  U @ onehot)

def run_cell(cell, cfg, cands, tts, seed, n_jobs=1, keep=None) -> dict:
    # eps = eps_values(cell, cfg); prep = prepare3(cell["train"], cell["val"], cell["test"], cfg, seed, n_jobs); V, T = prep["val"], prep["test"]; N = len(T["e_c"])
    # groups = material_groups(T["mat_id"]); order = make_order(T["mat_id"], T["e_c"], T["n_sites"], T["system"], cell["order"], seed)
    # fb = T["e_c"] * cell["fb_scale"] * (1.0 + cell["fb_noise"] * np.random.default_rng([seed, 12]).normal(size=N))
    # price = None if cell["price"] is None else {"val": {"uhf": cell["price"] * V["cost"]}, "test": {"uhf": cell["price"] * T["cost"]}}
    # out = run_routers(prep, cands, tts, eps, cfg["v3"]["eta"], order, fb, price)
    # if price is None: out["CA4"] = (knapsack_decisions(V["g"]["CA2"], V["cost"], V["err_w"], T["g"]["CA2"], T["cost"], eps, n_budgets=32, time_limit=5.0), None)
    # names = [n for n in out if keep is None or n in keep]   (if keep is given, in the order of keep)
    # bases, base_idx = np.unique(T["base_id"], return_inverse=True); G = len(bases)
    # block of a region = (position of its material in order) // cfg["v3"]["block_materials"]; B = number of blocks
    # agg = [aggregate(out[n][0], out[n][1], T["e_c"], T["cost"], base_idx, G, block_idx, B) for n in names]
    # return {"area": cell["area"], "name": cell["name"], "seed": seed, "routers": names, "eps": np.array(eps), "targets": np.array(cell["targets"], float),
    #         "frac_targets": np.array(cell["frac_targets"], float), "offset": float(cell["offset"]), "base_ids": bases,
    #         "err": np.stack([a["err"] for a in agg]), "cost": ..., "cnt": ..., "berr": ..., "bcost": ...,          each (R, K, G) or (R, K, B)
    #         "atoms": per-base sum of n_sites (G,), "cost_tot": per-base sum of cost, "e_tot": per-base sum of e_c, "nreg": per-base number of regions (int), "batoms": per-block sum of n_sites (B,), "bcost_tot": per-block sum of cost (B,)}
```
</interface>
<tests>tests/test_v3_run_cell.py (exists, do not edit; several minutes). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_run_cell.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 80 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed because the file was written outside the working directory, so the test could not import it. Write the file with the relative path src/airoq/evalx3/run_cell.py inside the current directory (check with `ls src/airoq/evalx3`). Create no other file; no scratch or test scripts.</retry_note>
