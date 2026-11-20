<objective>Edit src/airoq/experiments/t4_dev.py: CA-ALL4 also sees the raw bounds lb_raw, ub_raw, mid_raw (fairness, D55).</objective>
<context>Current line 48 of src/airoq/experiments/t4_dev.py:
`    pa = fit_predict_plus4(tr, va, te, seed, n_jobs, feats4=V4_FEATS + ["k6", "ub7", "lb", "ub", "mid"])`
t4_signals (called at the start of run_seed4) adds the columns lb_raw, ub_raw and mid_raw.</context>
<files>src/airoq/experiments/t4_dev.py (edit only line 48). Nothing else.</files>
<interface>Line 48 becomes exactly:
`    pa = fit_predict_plus4(tr, va, te, seed, n_jobs, feats4=V4_FEATS + ["k6", "ub7", "lb", "ub", "mid", "lb_raw", "ub_raw", "mid_raw"])`
Change nothing else.</interface>
<tests>tests/test_v4_t4_dev.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t4_dev.py -q
The test runs the T4 runner on a small data set and takes several minutes; run it once.</tests>
<constraints>Do not edit tests or any other file.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/experiments/t4_dev.py inside your current directory. Never use a path that starts with /home. Create NO file at all: no test_import.py, no CHANGES.md, no notes, no scripts. Make the one edit, run the acceptance command once, and finish.</paths>
<stop_conditions>If line 48 is not as shown, stop and explain.</stop_conditions>
