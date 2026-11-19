<objective>Edit src/airoq/experiments/t1_dev.py and src/airoq/experiments/t5_dev.py so that each runner can also return its test decision matrices (and, for T5, the test pair arrays), for the held-out bootstrap.</objective>
<context>
src/airoq/experiments/t1_dev.py, current lines 16 and 43 to 44:
```python
def run_seed(dev, cfg, cands, seed, n_jobs=1) -> dict:
    ...
    costs = {name: cost_at_targets(*curve(Z, T["e_c"], T["n_sites"], T["cost"]), targets).tolist() for name, (Z, extra) in out.items()}
    return {"seed": seed, "targets": targets, "costs": costs}
```
src/airoq/experiments/t5_dev.py, current line 25 and the final return (line 66); inside run_seed5 the dict Zs maps router name -> decision matrix and G["te"] is the test graph dict with keys "ii", "jj", "kappa", "nb":
```python
def run_seed5(regions, pairs, seed, rels=(0.10, 0.20, 0.40)):
    ...
    return {"seed": seed, "targets": targets, "costs": costs}
```
</context>
<files>src/airoq/experiments/t1_dev.py and src/airoq/experiments/t5_dev.py (edit only the lines named below). Nothing else.</files>
<interface>
In t1_dev.py:
- line 16 becomes: `def run_seed(dev, cfg, cands, seed, n_jobs=1, return_z=False) -> dict:`
- the final return becomes:
```python
    res = {"seed": seed, "targets": targets, "costs": costs}
    if return_z:
        res["Z"] = {name: np.asarray(Z, dtype=bool) for name, (Z, extra) in out.items()}
    return res
```
In t5_dev.py:
- the def line becomes: `def run_seed5(regions, pairs, seed, rels=(0.10, 0.20, 0.40), return_z=False):`
- the final return becomes:
```python
    res = {"seed": seed, "targets": targets, "costs": costs}
    if return_z:
        res["Z"] = {name: np.asarray(Z, dtype=bool) for name, Z in Zs.items()}
        res["test_pairs"] = {k: G["te"][k] for k in ("ii", "jj", "kappa")}
    return res
```
Change nothing else in either file.
</interface>
<tests>tests/test_v4_return_z.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_return_z.py tests/test_v4_t1_dev.py tests/test_v4_t5_dev.py -q</tests>
<constraints>Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Style: spaces around operators and after commas.</constraints>
<warning>Use the Edit tool ONLY on src/airoq/experiments/t1_dev.py and src/airoq/experiments/t5_dev.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<attempt2>Attempt 1 timed out because it edited /home/squid2010/Projects/airo-q-v2/src/... (the main tree) instead of the copy in your current directory, so the tests in your directory never saw the change. Edit ONLY the relative paths src/airoq/experiments/t1_dev.py and src/airoq/experiments/t5_dev.py; never use a path that starts with /home. The edits are four small replacements; make them, run the acceptance command once, and finish.</attempt2>
<stop_conditions>If a named line does not exist as shown, stop and explain; do not improvise.</stop_conditions>
