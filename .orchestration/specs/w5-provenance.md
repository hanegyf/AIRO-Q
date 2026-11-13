<objective>Edit src/airoq/experiments/run_eval.py and src/airoq/experiments/final_report.py so that outputs carry their provenance, datasets cannot be mixed, the report checks completeness, and the feedback comparator and the attribution statement are reported.</objective>
<context>Read both files first; keep everything that is not listed below unchanged. The tests were extended: tests/test_run_eval.py and tests/test_final_report.py (do not edit them).</context>
<files>src/airoq/experiments/run_eval.py and src/airoq/experiments/final_report.py (edit). Nothing else. Create NO other file anywhere, not even a scratch script.</files>
<interface>
run_eval.py
```python
def file_sha256(path) -> str:            # hex SHA-256 of the file's bytes (hashlib, read in chunks)

def save_run(run, path, meta=None) -> None:
    # as now, plus: for each key, value in (meta or {}).items(): store an array named "meta__" + key holding str(value)

def load_run(path) -> dict:
    # as now, plus out["meta"] = {key: str(value)} for the stored "meta__" arrays ({} when there are none); "meta__" keys must not appear at the top level

def existing_ok(path, sha256) -> bool:
    # False if the file does not exist; True if load_run(path)["meta"].get("sha256") == sha256;
    # otherwise raise RuntimeError naming the file (it was produced from a different or unknown dataset)

main():
    # --out becomes required (no default)
    # data_path = the development dataset file when args.test == "dev", else args.test; sha = file_sha256(data_path)
    # meta = {"test": args.test, "sha256": sha, "n_test": str(len(test)), "commit": output of `git rev-parse HEAD` in ROOT (subprocess; "unknown" on any error)}
    # a task is skipped only when existing_ok(path, sha) is True; pass meta through _task to save_run
```
final_report.py
```python
def check_complete(results, n_settings=13, n_seeds=5) -> None:
    # raise ValueError (with a clear message) if len(results) != n_settings, or any setting has a number of runs != n_seeds,
    # or the set of run.get("meta", {}).get("sha256") over all runs has more than one element

def evaluate(results, n_boot=1000) -> dict:
    # as now, plus:
    # fb = the name with the lowest np.mean(mc[name]) among names that start with "CA" and end with "-F"
    # "fb_star": fb
    # "criterion_3_vs_fb": the same structure as "criterion_3", computed against fb instead of ml (factor the existing code into a helper c3_for(other))
    # "sp_vs_fb": pair(fb)
    # "meta": results["indist"][0].get("meta", {})

def to_markdown(report) -> str:
    # as now, plus: a line near the top with the provenance (test file, "sha256", commit, number of test regions) from report["meta"];
    # a section "## <SP> against the strongest feedback comparator (<fb_star>)" with criterion 1, 2 and 3 lines for that comparison;
    # a section "## Attribution (criterion 4)" stating in plain words that any difference between SP* and a comparator comes from the routing
    # function and its bits and not from the span-program mechanism, and giving the cost difference between SP (static) and ABL-mono from report["ablation"].

main(argv=None):
    # new arguments --n-settings (int, default 13) and --n-seeds (int, default 5); call check_complete(results, args.n_settings, args.n_seeds) before evaluate
```
</interface>
<tests>Acceptance command (about 3 minutes):
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_run_eval.py tests/test_final_report.py -q</tests>
<constraints>No new dependencies (hashlib and subprocess are standard library). Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
