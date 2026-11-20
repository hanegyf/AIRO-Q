<objective>Edit src/airoq/t4/acq4.py: t4_signals also adds the raw bounds lb_raw, ub_raw, mid_raw (not divided by cost), and the CA-ACQ4 tier features include them (fairness, D55).</objective>
<context>Current lines of src/airoq/t4/acq4.py (only these change):
line 10: `TIER_FEATS = {"krylov": ["k_gain", "k_sigma2", "k6", "lb"], "sdp": ["ub7", "ub", "mid"], "qpe": ["p0", "gap_clip"]}`
line 20 (the last line of the return statement in t4_signals): `        lb=lb, ub=ub, mid=(lb + ub) / 2)`
In t4_signals, lb and ub are numpy arrays (bounds divided by the cost c) and c = df["quantum_cost"].to_numpy(float).</context>
<files>src/airoq/t4/acq4.py (edit only lines 10 and 20). Nothing else.</files>
<interface>
1. Line 10 becomes exactly:
`TIER_FEATS = {"krylov": ["k_gain", "k_sigma2", "k6", "lb", "lb_raw"], "sdp": ["ub7", "ub", "mid", "ub_raw", "mid_raw"], "qpe": ["p0", "gap_clip"]}`
2. Line 20 becomes exactly:
`        lb=lb, ub=ub, mid=(lb + ub) / 2, lb_raw=lb * c, ub_raw=ub * c, mid_raw=(lb + ub) * c / 2)`
Change nothing else.</interface>
<tests>tests/test_v4_acq4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_acq4.py -q</tests>
<constraints>Do not edit tests or any other file.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/t4/acq4.py inside your current directory. Never use a path that starts with /home. Create NO file at all: no test_import.py, no CHANGES.md, no notes, no scripts. Make the two edits, run the acceptance command once, and finish.</paths>
<stop_conditions>If the lines shown do not exist as shown, stop and explain.</stop_conditions>
