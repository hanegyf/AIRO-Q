<objective>Edit src/airoq/evalx3/cells_core.py: bound the S6 test rows from above as pre-registered.</objective>
<files>src/airoq/evalx3/cells_core.py (edit). Nothing else.</files>
<interface>
In cells_s6 the test selection becomes
    te = test[(test["T"] >= 1200) & (test["T"] <= 1500) & (test["vac_frac"] >= 0.04) & (test["vac_frac"] <= 0.06)]
Nothing else changes.
</interface>
<tests>tests/test_v3_cells_core.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_cells_core.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
