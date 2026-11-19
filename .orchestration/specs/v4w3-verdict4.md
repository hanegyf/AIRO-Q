<objective>Create src/airoq/v4/verdict4.py: the v4 verdict statistics (v3 rule with v4 parameter counting, the T2 point rule and the T3 price) over v3-format result dicts.</objective>
<context>
A result dict ("res") has keys routers (list of names), targets, frac_targets, offset, atoms, err, cost, cnt, cost_tot, e_tot, nreg.
"cells" is a dict cell_name -> list of res (one per seed, same bases). Existing functions you call (do not reimplement them):
```python
from airoq.evalx3.stats_points import cell_table, boot_weights, boot_points
# cell_table(results) -> {"routers": list, "metric": ndarray (R, P), "void": bool ndarray (P,), ...}
# boot_weights(G, n_boot, seed) -> ndarray (n_boot, G)
# boot_points(results, a, b, W) -> ndarray (n_boot, P): bootstrap replicates of metric(a) - metric(b)
from airoq.evalx3.stats_area import _base, best, verdict
# _base(name) -> name without a trailing "-F"
# best(names, metric, void, allowed) -> the name in allowed with the lowest mean metric over non-void points
# verdict(d, m_b, boot, void) -> dict with keys points, wins, stat, lo, hi, p, point_lo, point_hi, sig_loss_points, claim, loss, void
```
</context>
<files>src/airoq/v4/verdict4.py (new). Nothing else.</files>
<interface>
```python
import numpy as np

from airoq.evalx3.stats_points import cell_table, boot_weights, boot_points
from airoq.evalx3.stats_area import _base, best, verdict

STACKS = {"CA6", "CA6+", "CA6+4"}  # stacked routers count four tuned parameters (v3 D21)

def n_params4(name, cands) -> int:
    base = _base(name)
    k = len(cands[base]["names"]) if base in cands else (4 if base in STACKS else 1)
    return k + (1 if name.endswith("-F") else 0)

def is_ml4(name, cands) -> bool:
    base = _base(name)
    if base in cands:
        return cands[base]["class"] == "ml"
    return base.startswith("CA") or base.startswith("ML-")

def tables4(cells) -> tuple:
    # (names, metric (R, P_total), void (P_total,)): cell_table of each cell in sorted(cells) order, hstack-ed metric, concatenated void
    ...

def boot_d(cells, a, b, n_boot, boot_seed) -> np.ndarray:
    # np.hstack over c in sorted(cells) of boot_points(cells[c], a, b, boot_weights(len(cells[c][0]["atoms"]), n_boot, boot_seed))
    ...

def evaluate4(cells, champion, cands, n_boot, boot_seed, k_cap=None) -> dict:
    ...

def t3_price(cells, champion, cands, n_boot, boot_seed, point=1, bound=0.015) -> dict:
    ...

def t2_points(cells, champion, members, Q, n_boot, boot_seed, tau=0.005) -> dict:
    ...
```
evaluate4: names, metric, void = tables4(cells); k = n_params4(champion, cands) if k_cap is None else k_cap;
ml_star = best(names, metric, void, [n for n in names if is_ml4(n, cands) and n_params4(n, cands) <= k]);
cus = [n for n in names if n.startswith("CU")]; cu_star = best(names, metric, void, cus) if cus else None;
boot = boot_d(cells, champion, ml_star, n_boot, boot_seed); i, j = names.index(champion), names.index(ml_star); d = metric[i] - metric[j];
v = verdict(d, metric[j], boot, void). Return
{"champion": champion, "k": k, "ml_star": ml_star, "cu_star": cu_star, "d": d.tolist(), "void": void.tolist(), "verdict": v, "boot": boot,
 "champion_metric": metric[i].tolist(), "ml_metric": metric[j].tolist(), "oracle_metric": metric[names.index("Oracle")].tolist() if "Oracle" in names else None}.

t3_price: e = evaluate4(cells, champion, cands, n_boot, boot_seed, k_cap=10 ** 9); m = np.array(e["ml_metric"]);
rel = e["boot"][:, point] / m[point]; pi = e["d"][point] / m[point]; upper = float(np.percentile(rel, 95));
p = max(float(np.mean(rel >= bound)), 1 / (n_boot + 1)). Return
{"ml_star": e["ml_star"], "pi": float(pi), "pi_all": (np.array(e["d"]) / m).tolist(), "upper95": upper, "p": p, "supported": bool(upper <= bound)}.

t2_points: names, metric, void = tables4(cells); i = names.index(champion); P = metric.shape[1];
bd = {m: boot_d(cells, m, champion, n_boot, boot_seed) / metric[i] for m in members}  (relative cost excess of m over the champion, per replicate and point).
For each point p: rivals = [m for m in members if Q[m][p] <= Q[champion][p]]; reach = metric[i, p] < 1.0;
ok = all(metric[names.index(m), p] > (1 + tau) * metric[i, p] for m in rivals);
p_pt = max((max(float(np.mean(bd[m][:, p] <= tau)), 1 / (n_boot + 1)) for m in rivals), default=0.0);
cheaper = any(float(np.percentile(bd[m][:, p], 95)) < 0 for m in rivals); won = bool(reach and ok).
Collect lists won, p_point, cheaper over the points. wins = sum(won); p_area = max([q for q, w in zip(p_point, won) if w], default=1.0). Return
{"won": won, "p_point": p_point, "wins": int(wins), "p_area": float(p_area), "claim": bool(wins >= 3), "loss": bool(2 * sum(cheaper) > P)}.
</interface>
<tests>tests/test_v4_verdict4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_verdict4.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Style: spaces around operators and after commas; no section-header comments.</constraints>
<paths>Create the file at the RELATIVE path src/airoq/v4/verdict4.py inside your current directory. Never use a path that starts with /home: a file written to the main tree is invisible to the tests and fails the task. Create NO other file, not even a temporary script.</paths>
<attempt2>Attempt 1 wrote /home/squid2010/Projects/airo-q-v2/src/airoq/v4/verdict4.py (the main tree) and timed out, so the tests in your directory found no module. Write the file once, at the relative path src/airoq/v4/verdict4.py, then run the acceptance command.</attempt2>
<stop_conditions>If an imported function does not behave as described, stop and explain; do not improvise.</stop_conditions>
