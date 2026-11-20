<objective>Edit src/airoq/experiments/t4_dev.py: the span programs can read the bound signals lb, ub, mid, and CA-ALL4 sees them as features (D54).</objective>
<context>Current lines of src/airoq/experiments/t4_dev.py (only these change):
lines 28 and 29:
```python
        P["sig"]["k6"] = d["k6"].to_numpy(float)  # T4 signals must be in sig before run_routers
        P["sig"]["ub7"] = d["ub7"].to_numpy(float)
```
line 48: `    pa = fit_predict_plus4(tr, va, te, seed, n_jobs, feats4=V4_FEATS + ["k6", "ub7"])`
t4_signals (already called at the start of run_seed4) adds the columns k6, ub7, lb, ub and mid to the frame.</context>
<files>src/airoq/experiments/t4_dev.py (edit only lines 28, 29 and 48). Nothing else.</files>
<interface>
1. Lines 28 and 29 become exactly these two lines:
```python
        for k in ("k6", "ub7", "lb", "ub", "mid"):  # T4 and bound signals must be in sig before run_routers (D54)
            P["sig"][k] = d[k].to_numpy(float)
```
2. Line 48 becomes exactly:
`    pa = fit_predict_plus4(tr, va, te, seed, n_jobs, feats4=V4_FEATS + ["k6", "ub7", "lb", "ub", "mid"])`
Change nothing else.</interface>
<tests>tests/test_v4_t4_dev.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t4_dev.py tests/test_v4_t4_load.py -q
The first test runs the T4 runner on a small data set and takes several minutes; run it once.</tests>
<constraints>Do not edit tests or any other file.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/experiments/t4_dev.py inside your current directory. Never use a path that starts with /home. Create NO file at all: no test_import.py, no notes, no CHANGES.md, no scripts.</paths>
<attempt2>Attempt 1 was rejected because it created CHANGES.md. Do not create CHANGES.md, test_import.py or any other file. Make the two edits, run the acceptance command once, and finish.</attempt2>
<stop_conditions>If the lines shown do not exist as shown, stop and explain.</stop_conditions>
