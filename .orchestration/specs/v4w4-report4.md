<objective>Create src/airoq/v4/report4.py: the v4 held-out verdicts of T1 to T5 with the Holm correction, as a JSON-ready dict and a markdown table.</objective>
<context>
Functions you call (exist; do not reimplement):
```python
from airoq.evalx3.stats_area import final, holm
# holm(pvals: dict name -> p) -> dict name -> Holm-adjusted p
# final(v, p_adj) -> "VOID" | "WIN" | "LOSS" | "TIE"   (v is a verdict dict with keys void, claim, loss)
from airoq.v4.verdict4 import evaluate4, t2_points, t3_price
# evaluate4(cells, champion, cands, n_boot, boot_seed, k_cap=None) -> dict with keys champion, k, ml_star, cu_star, d, void, boot (ndarray),
#     champion_metric, ml_metric, oracle_metric, verdict (dict: points, wins, stat, lo, hi, p, point_lo (ndarray), point_hi (ndarray), sig_loss_points, claim, loss, void)
# t2_points(cells, champion, members, Q, n_boot, boot_seed) -> dict: won (list), p_point (list), wins, p_area, claim, loss
# t3_price(cells, champion, cands, n_boot, boot_seed) -> dict: ml_star, pi, pi_all, upper95, p, supported
```
"cells" is a dict cell_name -> list of result dicts.
</context>
<files>src/airoq/v4/report4.py (new). Nothing else.</files>
<interface>
```python
import numpy as np

from airoq.evalx3.stats_area import final, holm
from airoq.v4.verdict4 import evaluate4, t2_points, t3_price

def verdicts(data, champs, cands, Q, members_t2, n_boot, boot_seed) -> dict:
    ...

def markdown(rep) -> str:
    ...
```
verdicts. data maps a test name ("T1", "T2", "T4", "T5") to its cells; any of them may be missing. champs maps "T1" to "T5" to champion names.
- For t in ("T1", "T4", "T5") present in data: e = evaluate4(data[t], champs[t], cands, n_boot, boot_seed); v = e["verdict"];
  rep[t] = {"champion": e["champion"], "ml_star": e["ml_star"], "cu_star": e["cu_star"], "k": e["k"], "d": e["d"], "stat": v["stat"], "lo": v["lo"], "hi": v["hi"],
  "p": v["p"], "wins": v["wins"], "points": v["points"], "claim": v["claim"], "loss": v["loss"], "void": v["void"],
  "point_lo": np.asarray(v["point_lo"]).tolist(), "point_hi": np.asarray(v["point_hi"]).tolist(), "champion_metric": e["champion_metric"], "ml_metric": e["ml_metric"]}.
- If "T2" in data: rep["T2"] = dict(t2_points(data["T2"], champs["T2"], members_t2, Q, n_boot, boot_seed), champion=champs["T2"]).
- If "T3" in champs and "T1" in data: rep["T3"] = dict(t3_price(data["T1"], champs["T3"], cands, n_boot, boot_seed), champion=champs["T3"]).
- Holm family: the tests that claim: T1/T4/T5 with rep[t]["claim"] (p = rep[t]["p"]), T2 with claim (p = p_area), T3 with supported (p = p).
  adj = holm(family); rep["holm"] = adj; every test gets rep[t]["p_holm"] = adj.get(t) (None when not in the family).
- Status: T1/T4/T5: final({"void": rep[t]["void"], "claim": rep[t]["claim"], "loss": rep[t]["loss"]}, adj.get(t, 1.0));
  T2: "WIN" if claim and adj["T2"] < 0.05, else "LOSS" if loss, else "TIE"; T3: "SUPPORTED" if supported and adj["T3"] < 0.05, else "NOT SUPPORTED".
  Store it as rep[t]["status"]. Convert every value to plain Python types (float, int, bool, list, str, None) so that json.dumps(rep) works. Return rep.
markdown(rep): a markdown table with header "| test | champion | comparator | status | statistic | p | p (Holm) |" and one row per test key other than "holm":
comparator = ml_star (or "-"); statistic = stat for T1/T4/T5, "wins/4" for T2 (f"{wins}/4"), pi for T3; numbers with 4 decimals; "-" for missing values. Return the string.
</interface>
<tests>tests/test_v4_report4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_report4.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Style: spaces around operators and after commas; no section-header comments.</constraints>
<paths>Create the file at the RELATIVE path src/airoq/v4/report4.py inside your current directory. Never use a path that starts with /home: a file written to the main tree is invisible to the tests and fails the task. Create NO other file: no notes, no CHANGES.md, no test_import.py, no scripts.</paths>
<attempt2>Attempt 1 failed: `assert rep["T4"]["status"] == "LOSS" and rep["T4"]["points"] == 8 and rep["T4"]["p_holm"] is None` gave p_holm 0.0249, because it put every test into the Holm family. Only claiming tests enter the family:
```python
family = {}
for t in ("T1", "T4", "T5"):
    if t in rep and rep[t]["claim"]:
        family[t] = rep[t]["p"]
if "T2" in rep and rep["T2"]["claim"]:
    family["T2"] = rep["T2"]["p_area"]
if "T3" in rep and rep["T3"]["supported"]:
    family["T3"] = rep["T3"]["p"]
adj = holm(family)
```
Then rep[t]["p_holm"] = adj.get(t) (None for a test not in the family). Write the file only at the relative path src/airoq/v4/report4.py.</attempt2>
<stop_conditions>If an imported function does not behave as described, stop and explain; do not improvise.</stop_conditions>
