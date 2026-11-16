<objective>Edit src/airoq/experiments/run_v3.py: always keep the ML-class candidates, hash the development file too, and refuse to run from a dirty working tree.</objective>
<files>src/airoq/experiments/run_v3.py (edit). Nothing else.</files>
<interface>
1. load_cands(path, only=None): when only is not None, keep every candidate whose name is in only OR whose "class" is "ml", in the order of the candidate file:
       cands = {k: c for k, c in cands.items() if k in only or c["class"] == "ml"}
2. Add a function
       def tree_is_clean() -> bool:
           return subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip() == ""
   and at the start of main, after parsing the arguments: `if not tree_is_clean(): raise SystemExit("working tree is not clean")`.
3. Add a function
       def files_sha(paths) -> str:
           h = hashlib.sha256()
           for p in paths:
               h.update(Path(p).read_bytes())
           return h.hexdigest()
   and in main: data_sha = files_sha([p for p in (args.dev, args.test, args.test_large) if p]).
Nothing else changes.
</interface>
<tests>tests/test_v3_run_v3.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_run_v3.py -q</tests>
<constraints>Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
