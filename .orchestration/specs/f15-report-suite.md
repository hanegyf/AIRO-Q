<objective>Edit src/airoq/experiments/report_v3.py: refuse a final report when a member of the comparator suite is missing from a result file.</objective>
<files>src/airoq/experiments/report_v3.py (edit). Nothing else.</files>
<interface>
1. Module constant:
       SUITE = ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A", "CA5H", "CA5R", "CA5H+", "CA5R+", "CAS", "CA-CONF", "CA6+", "CA-MAT", "Oracle")
2. def missing_suite(data) -> list:
       # list of (area, cell, seed, name) for every result r of data[area][cell] and every required name that is not in r["routers"].
       # required = SUITE plus ("CA-ACQ",) when area == "X", plus ("CA4", "CA5H+-F", "CA6+-F", "CA-MAT-F") for every other area. Skip the area "S2-low" (it repeats S2).
3. final_report gets a keyword parameter require_suite=False (after n_jobs). When it is True and missing_suite(data) is not empty, raise RuntimeError naming the first missing entry.
4. main calls final_report with require_suite=True.
Nothing else changes.
</interface>
<tests>tests/test_v3_report.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_report.py -q</tests>
<constraints>Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed: the test could not import SUITE, so the edit was not made in the file inside the working directory. Edit src/airoq/experiments/report_v3.py with a relative path inside the current directory and add the constant SUITE, the function missing_suite and the require_suite parameter exactly as specified. Create no other file.</retry_note>
