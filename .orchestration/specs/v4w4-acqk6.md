<objective>Edit src/airoq/t4/acq4.py: the Krylov tier features of CA-ACQ4 gain k6 (every SP signal is also an ML feature, D52).</objective>
<context>Current line 10 of src/airoq/t4/acq4.py:
`TIER_FEATS = {"krylov": ["k_gain", "k_sigma2"], "sdp": ["ub7"], "qpe": ["p0", "gap_clip"]}`</context>
<files>src/airoq/t4/acq4.py (edit only line 10). Nothing else.</files>
<interface>Line 10 becomes exactly:
`TIER_FEATS = {"krylov": ["k_gain", "k_sigma2", "k6"], "sdp": ["ub7"], "qpe": ["p0", "gap_clip"]}`
Change nothing else.</interface>
<tests>tests/test_v4_acq4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_acq4.py -q</tests>
<constraints>Do not edit tests or any other file.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/t4/acq4.py inside your current directory. Never use a path that starts with /home. Create NO other file: no notes, no CHANGES.md, no test_import.py, no scripts. Make the one edit, run the acceptance command once, and finish.</paths>
<stop_conditions>If line 10 is not as shown, stop and explain.</stop_conditions>
