<objective>Edit src/airoq/v4/verdict4.py: a tolerance in the T2 rival test, and T3 picks ML* at the test's error point.</objective>
<context>Current lines of src/airoq/v4/verdict4.py (only these change):
line 77: `        rivals = [m for m in members if Q[m][p] <= Q[champion][p]]`
lines 57 to 64: the whole function t3_price, which starts `def t3_price(cells, champion, cands, n_boot, boot_seed, point=1, bound=0.015) -> dict:` and calls evaluate4.
tables4, boot_d and is_ml4 are defined earlier in the same file.</context>
<files>src/airoq/v4/verdict4.py (edit only what is named below). Nothing else.</files>
<interface>
1. Line 77 becomes `        rivals = [m for m in members if Q[m][p] <= Q[champion][p] + 1e-6]  # Adv± comes from an SDP (D52)`
2. Replace the whole t3_price function by exactly:
```python
def t3_price(cells, champion, cands, n_boot, boot_seed, point=1, bound=0.015) -> dict:
    names, metric, void = tables4(cells)
    pool = [n for n in names if is_ml4(n, cands)]
    ml_star = min(pool, key=lambda n: metric[names.index(n), point])  # strongest uncapped member at the test's point (D52)
    m = metric[names.index(ml_star)]
    d = metric[names.index(champion)] - m
    rel = boot_d(cells, champion, ml_star, n_boot, boot_seed)[:, point] / m[point]
    pi = d[point] / m[point]
    upper = float(np.percentile(rel, 95))
    p = max(float(np.mean(rel >= bound)), 1 / (n_boot + 1))
    return {"ml_star": ml_star, "pi": float(pi), "pi_all": (d / m).tolist(), "upper95": upper, "p": p, "supported": bool(upper <= bound)}
```
Change nothing else.</interface>
<tests>tests/test_v4_verdict4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_verdict4.py tests/test_v4_report4.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/v4/verdict4.py inside your current directory. Never use a path that starts with /home. Create NO other file: no notes, no CHANGES.md, no test_import.py, no scripts.</paths>
<stop_conditions>If the lines shown do not exist as shown, stop and explain.</stop_conditions>
