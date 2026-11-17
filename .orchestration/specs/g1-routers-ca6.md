<objective>Edit src/airoq/evalx3/routers.py: add the v2 stacked score router CA6 (and its feedback version) next to CA6+.</objective>
<files>src/airoq/evalx3/routers.py (edit). Nothing else.</files>
<interface>
In run_routers, directly after the line that calls score_pair("CA6+", ...), add:
    A6v = np.column_stack([V["scores"]["CA5H"], V["scores"]["CA2"], V["sig"]["i"]])
    A6t = np.column_stack([T["scores"]["CA5H"], T["scores"]["CA2"], T["sig"]["i"]])
    w6 = nnls(A6v, V["e_c"] / V["cost"])[0]
    score_pair("CA6", A6v @ w6, A6t @ w6, V["g"]["CA5H"], T["g"]["CA5H"], True, full)
(same call pattern as CA6+; `full` is the variable already passed to the CA6+ call as its last argument). Nothing else changes.
</interface>
<tests>tests/test_v3_routers.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_routers.py -q</tests>
<constraints>Edit only the file named in <files>. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, file ends with a newline. Use a relative path inside the current directory.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected: either the edit was not made in the file inside the current directory, or an extra file was created. Make the edit with the Edit tool on the one file named in <files>, using its relative path. Do not create ANY other file (no test_*.py, no *.md summaries). Then run only the acceptance command.</retry_note>
