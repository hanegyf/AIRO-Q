<objective>Edit src/airoq/evalx3/run_cell.py: store the lowest error any routing can reach on the test rows.</objective>
<files>src/airoq/evalx3/run_cell.py (edit). Nothing else.</files>
<interface>
In run_cell, before `return res`, add:
    res["err_min"] = float(cell["offset"] + np.minimum(T["e_c"], 0.0).sum() / T["n_sites"].sum())
Nothing else changes.
</interface>
<tests>tests/test_v3_run_cell.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_run_cell.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
