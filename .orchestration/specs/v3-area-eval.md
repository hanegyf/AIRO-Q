<objective>Create src/airoq/evalx3/area_eval.py: for one area, combine the cells, pick a champion, find the strongest ML comparator within the champion's parameter count, and apply the win rule with a paired bootstrap.</objective>
<context>
cells: dict cell name -> list of result dicts (one per seed). A result dict has "routers" (list of R names), arrays "err", "cost", "cnt" with first axis R, and other entries ("atoms" (G,), "e_tot", "cost_tot", "nreg", "offset", "targets", "frac_targets") that do not depend on the router.
Available, do not reimplement:
`from airoq.evalx3.stats_points import cell_table, boot_weights, boot_points`
`cell_table(results) -> {"routers": list, "metric": (R, P), "void": (P,), ...}`;  `boot_weights(G, n_boot, seed) -> (n_boot, G)`;  `boot_points(results, a, b, W) -> (n_boot, P)` differences a minus b
`from airoq.evalx3.stats_area import n_params, is_ml, members, combine, score, best, verdict`
`n_params(name, cands) -> int`;  `is_ml(name, cands) -> bool`;  `members(names, cands, cls) -> list`;  `combine(tables, mode) -> (metric, void)`;
`score(metric, void) -> (R,)` lower is better;  `best(names, metric, void, allowed) -> name`;  `verdict(d, m_b, boot, void) -> dict`
</context>
<files>src/airoq/evalx3/area_eval.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airoq.evalx3.stats_points import cell_table, boot_weights, boot_points
from airoq.evalx3.stats_area import n_params, is_ml, members, combine, score, best, verdict

def subset(res, names) -> dict:
    # copy of res restricted to the routers in names (in that order): "routers" = list(names); "err", "cost", "cnt" indexed on axis 0; every other entry is the same object

def tables(cells, mode) -> tuple:
    # (names, metric, void): names = routers of the first result; cells taken in sorted order of their names
    # metric, void = combine([cell_table(cells[c]) for c in sorted(cells)], mode)

def pick_champion(names, metric, void, cands, cls):
    # pool = members(names, cands, cls); None if pool is empty. s = score(metric, void)
    # among the pool members whose score is within 0.0005 of the lowest pool score, return the one with the fewest n_params; remaining ties: first in names order

def evaluate(cells, mode, champion, cands, n_boot, boot_seed) -> dict:
    # names, metric, void = tables(cells, mode); k = n_params(champion, cands)
    # ml_star = best(names, metric, void, [n for n in names if is_ml(n, cands) and n_params(n, cands) <= k])
    # cu_star = best(names, metric, void, [n for n in names if n.startswith("CU")])
    # per cell c in sorted order: rs = [subset(r, [champion, ml_star, "Oracle"]) for r in cells[c]]; W = boot_weights(len(rs[0]["atoms"]), n_boot, boot_seed)
    #     boots.append(boot_points(rs, champion, ml_star, W))
    # boot = np.hstack(boots) for mode "concat", np.mean(boots, axis=0) for mode "mean"
    # i, j = names.index(champion), names.index(ml_star); d = metric[i] - metric[j]; v = verdict(d, metric[j], boot, void)
    # return {"champion": champion, "k": k, "ml_star": ml_star, "cu_star": cu_star, "d": d.tolist(), "void": void.tolist(), "verdict": v,
    #         "champion_metric": metric[i].tolist(), "ml_metric": metric[j].tolist(), "cu_metric": metric[names.index(cu_star)].tolist(),
    #         "oracle_metric": metric[names.index("Oracle")].tolist()}
```
</interface>
<tests>tests/test_v3_area_eval.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_area_eval.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with the relative path src/airoq/evalx3/area_eval.py inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 55 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected ONLY because it created an extra file (test_area_eval.py). Use the Write tool for exactly one path: src/airoq/evalx3/area_eval.py. Do not create any test, scratch or demo file. The only command you may run is the acceptance command.</retry_note>
