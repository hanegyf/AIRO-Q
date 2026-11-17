<objective>Create src/airoq/experiments/audit_v3.py: run the leakage audit between the development rows and each test set, and write a test file without near-duplicates when any are found.</objective>
<files>src/airoq/experiments/audit_v3.py (create). Nothing else.</files>
<interface>
Available: `from airoq.evalx3.leakage import audit`  audit(dev, test, feats, tol=1e-6) -> dict with "n_test", "duplicates", "duplicate_share", "nearest_min", "shared_structures", "passed", "mask" (bool array over test rows)
`from airoq.suite.direct import direct_features` (list of feature columns); `from airo_qs.data.dataset import load_dataset, save_dataset` (load_dataset(path) -> DataFrame; save_dataset(df, path))

import argparse, json; from pathlib import Path

def run_audit(dev, tests, feats) -> list:
    # dev has a column "split". fit = dev[dev["split"].isin(["train", "val"])]
    # rows: first {"name": "train_vs_val", **audit(dev[dev["split"] == "train"], dev[dev["split"] == "val"], feats)}
    # then for each name, frame in tests.items(): {"name": name, **audit(fit, frame, feats)}
    # return the list (each dict still holds its "mask")

def summary(rows) -> list:
    # the rows without the key "mask" (plain Python values)

def main():
    # argparse: --dev (required), --tests (nargs="+", paths), --out-json (required), --dedup-dir (optional)
    # dev = load_dataset(args.dev); tests = {Path(p).name: load_dataset(p) for p in args.tests}; rows = run_audit(dev, tests, direct_features())
    # for each test row with duplicates > 0, if --dedup-dir is given: save_dataset(tests[name][~row["mask"]], Path(args.dedup_dir) / name)
    # json.dump(summary(rows), open(args.out_json, "w"), indent=1); print one line per row: name, n_test, duplicates, shared_structures, passed

if __name__ == "__main__":
    main()
</interface>
<tests>tests/test_v3_audit.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_audit.py -q</tests>
<constraints>Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed because the file was written outside the working directory, so the test could not import it. Write the file with the relative path src/airoq/experiments/audit_v3.py inside the current directory (check with `ls src/airoq/experiments`). Create no other file.</retry_note>
