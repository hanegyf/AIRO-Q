<objective>Edit src/airoq/evalx3/stats_area.py: rank routers by the plain mean of the point metrics, and require a Holm-adjusted p-value strictly below 0.05 for a win.</objective>
<files>src/airoq/evalx3/stats_area.py (edit). Nothing else.</files>
<interface>
1. score(metric, void): return metric[:, ~void].mean(axis=1)        (plain mean over the non-void points; no division by a median)
2. final(v, p_adj): the WIN condition becomes `v["claim"] and p_adj < 0.05`.
Nothing else changes.
</interface>
<tests>tests/test_v3_stats_area.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_stats_area.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
