<objective>Edit src/airoq/experiments/report_v3.py: complete the suite check and refuse an incomplete result set.</objective>
<files>src/airoq/experiments/report_v3.py (edit). Nothing else.</files>
<interface>
1. SUITE gets one more member, "CA6", placed after "CA6+" (17 names).
2. In missing_suite the extra names required for every area other than "X" become
       ("CA4",) + tuple(n + "-F" for n in SUITE if n.startswith("CA") and n != "CA-CONF")
   (for "X" it stays ("CA-ACQ",)).
3. New function
       def incomplete(data, champs, n_seeds=5) -> list:
           # list of strings: f"area {a} has no result files" for every a in champs that is not in data;
           # f"area {a} has no champions" for every a in data that is not in champs;
           # f"{a}/{c} has {len(rs)} seeds" for every area a, cell c of data whose list of results rs does not have n_seeds entries. Skip the area "S2-low" in the last rule.
4. final_report: when require_suite is True, also raise RuntimeError (naming the first entry) if incomplete(data, champs) is not empty.
Nothing else changes.
</interface>
<tests>tests/test_v3_report.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_report.py -q</tests>
<constraints>Edit only the file named in <files>. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, file ends with a newline. Use a relative path inside the current directory.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected: either the edit was not made in the file inside the current directory, or an extra file was created. Make the edit with the Edit tool on the one file named in <files>, using its relative path. Do not create ANY other file (no test_*.py, no *.md summaries). Then run only the acceptance command.</retry_note>
