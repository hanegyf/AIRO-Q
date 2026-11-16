<objective>Edit src/airoq/experiments/run_v3.py: refuse to reuse a result file from another commit or dataset, check every candidate formula against its span program, and hash both test files.</objective>
<files>src/airoq/experiments/run_v3.py (edit). Nothing else.</files>
<interface>
1. load_cands: `from airoq.spv3.formula import mismatches, truth_table`; after selecting the candidates, raise ValueError if any mismatches(c["tree"], c["names"]) != 0.
2. run_one: when the file exists:
       old = load_result(path)
       if any(str(old.get(k)) != str(v) for k, v in meta.items()):
           raise RuntimeError(f"{path} was produced by another commit or dataset")
       return path
3. main: data_sha is the sha256 hex digest of the bytes of the test file (args.test or args.dev) followed by the bytes of the test-large file when --test-large is given (one hash object, update twice).
Nothing else changes.
</interface>
<tests>tests/test_v3_run_v3.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_run_v3.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
