<objective>Edit src/airoq/evalx3/stats_area.py: the stacked router CA6 has four tuned parameters, like CA6+.</objective>
<files>src/airoq/evalx3/stats_area.py (edit). Nothing else.</files>
<interface>
In n_params, the condition `base == "CA6+"` becomes `base in ("CA6", "CA6+")`. Nothing else changes.
</interface>
<tests>tests/test_v3_stats_area.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_stats_area.py -q</tests>
<constraints>Edit only the file named in <files>. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, file ends with a newline. Use a relative path inside the current directory.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected: either the edit was not made in the file inside the current directory, or an extra file was created. Make the edit with the Edit tool on the one file named in <files>, using its relative path. Do not create ANY other file (no test_*.py, no *.md summaries). Then run only the acceptance command.</retry_note>
