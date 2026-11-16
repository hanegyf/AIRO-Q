<objective>Edit src/airoq/experiments/report_v3.py: refuse to mix result files from different commits or datasets.</objective>
<files>src/airoq/experiments/report_v3.py (edit). Nothing else.</files>
<interface>
In final_report, before the evaluations:
    metas = {(r["commit"], r["data_sha"]) for cells in data.values() for rs in cells.values() for r in rs}
    if len(metas) != 1:
        raise RuntimeError(f"result files come from {len(metas)} different commits or datasets")
Nothing else changes.
</interface>
<tests>tests/test_v3_report.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_report.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
