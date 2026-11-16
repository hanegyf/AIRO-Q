<objective>Create src/airoq/evalx3/stats_area.py: area-level comparison of a champion router with the strongest ML router (parameter counts, comparator choice, win rule, Holm correction).</objective>
<context>
Router names: a formula candidate is a key of the dict cands (cands[name] has "class" in {"sp", "hybrid", "ml"} and "names", its list of bits); every other name is a score router ("CA5H", "CU1", "CA6+", "CA4", "Oracle", ...). A name ending in "-F" is the feedback version of the name without that suffix (its base).
A table is a dict with "metric" float (R, P) (lower is better) and "void" bool (P,).
</context>
<files>src/airoq/evalx3/stats_area.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def _base(name):
    # name without a trailing "-F"

def n_params(name, cands) -> int:
    # tuned parameters: len(cands[base]["names"]) for a formula candidate; 4 for base "CA6+"; 1 for every other base; plus 1 if the name ends in "-F"

def is_ml(name, cands) -> bool:
    # cost-aware ML router: base in cands -> cands[base]["class"] == "ml"; otherwise base.startswith("CA")

def members(names, cands, cls) -> list:
    # the names (in order) whose base is in cands with class cls

def combine(tables, mode) -> tuple:
    # (metric, void). "concat": np.hstack of the metrics and np.concatenate of the voids.
    # "mean": per point, the mean of the metrics over the tables where that point is not void (plain mean if it is void in all); void = void in every table

def score(metric, void) -> np.ndarray:
    # (R,): over the non-void points, the mean of metric[:, p] / np.median(metric[:, p])

def best(names, metric, void, allowed) -> str:
    # the name in allowed with the lowest score (rows of metric follow names)

def verdict(d, m_b, boot, void) -> dict:
    # d (P,) champion minus comparator; m_b (P,) comparator metric; boot (B, P) bootstrap replicates of d; void bool (P,)
    # nv = ~void; points = int(nv.sum()); wins = int((d[nv] < 0).sum())
    # stat = float(np.mean(d[nv] / m_b[nv])); sb = (boot[:, nv] / m_b[nv]).mean(axis=1); lo, hi = np.percentile(sb, [2.5, 97.5])
    # p = min(1.0, max(2 * min(np.mean(sb >= 0), np.mean(sb <= 0)), 1 / (len(sb) + 1)))
    # point_lo, point_hi = np.percentile(boot, 2.5, axis=0), np.percentile(boot, 97.5, axis=0); sig_loss_points = int((point_lo[nv] > 0).sum())
    # claim = bool(wins * 2 > points and sig_loss_points == 0 and stat < 0); loss = bool(lo > 0); is_void = bool(points * 2 < len(void))
    # return {"points": points, "wins": wins, "stat": stat, "lo": float(lo), "hi": float(hi), "p": float(p), "point_lo": point_lo, "point_hi": point_hi,
    #         "sig_loss_points": sig_loss_points, "claim": claim, "loss": loss, "void": is_void}
    # if points == 0: stat, lo, hi = 0.0 and p = 1.0, claim False, loss False, void True

def holm(pvals) -> dict:
    # Holm step-down adjusted p-values for a dict name -> p: sort ascending; adjusted_i = min(1, max over j <= i of (m - j) * p_j) with j counted from 0 and m = len(pvals)

def final(v, p_adj) -> str:
    # "VOID" if v["void"]; else "WIN" if v["claim"] and p_adj <= 0.05; else "LOSS" if v["loss"]; else "TIE"
```
</interface>
<tests>tests/test_v3_stats_area.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_stats_area.py -q</tests>
<constraints>numpy only. Return plain Python bool, int and float where the interface says so. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 75 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed because the file was written outside the working directory, so the test could not import it. Write the file with the relative path src/airoq/evalx3/stats_area.py inside the current directory (check with `ls src/airoq/evalx3`). Create no other file.</retry_note>
