<objective>Edit src/airoq/evalx3/routers.py: the conformal score router CA-CONF gets no feedback version (its score can be negative, and a threshold multiplier then moves the wrong way).</objective>
<files>src/airoq/evalx3/routers.py (edit). Nothing else.</files>
<interface>
In run_routers, in the loop over SCORE_ROUTERS, the argument `feedback=name.startswith("CA")` becomes `feedback=name.startswith("CA") and name != "CA-CONF"`. Nothing else changes.
</interface>
<tests>tests/test_v3_routers.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_routers.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
