<objective>Create src/airoq/experiments/final_report.py: load the saved runs, evaluate the pre-registered criteria, write JSON and a markdown report.</objective>
<context>
Run files are named `<setting>__<seed>.npz` in one folder. Settings: "indist", several "loso_<system>", "shift_temperature", "shift_vacancy".
Existing functions to call (do not edit):
```python
from airoq.experiments.run_eval import load_run        # load_run(path) -> run dict {"Z": {name: bool (K, N)}, "e_c", "n_sites", "cost", "base_id"}
from airoq.evalx.criteria import REL_TARGETS, TARGETS, mean_costs, strongest, paired_rel, criterion_1, criterion_2, criterion_3
# mean_costs(runs, rel=None) -> {name: float array (T,)}   mean cost over seeds at absolute TARGETS (rel=None) or relative targets
# strongest(costs, prefix) -> name with the lowest mean cost among names starting with prefix
# paired_rel(runs, a, b, rel=None, n_boot=1000, seed=777) -> float (n_boot, T)
# criterion_1(cost_sp, cost_ml) -> dict;  criterion_2(rel) -> dict;  criterion_3(cells_sp, cells_ml, rel) -> dict; each has a bool "pass"
```
</context>
<files>src/airoq/experiments/final_report.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
SP = "SP-F"

def load_all(folder) -> dict:
    # for every *.npz in folder (sorted by file name): setting = file stem before "__"; append load_run(path) to result[setting]

def evaluate(results, n_boot=1000) -> dict:
    # ind = results["indist"]; mc = mean_costs(ind); ml = strongest(mc, "CA"); cu = strongest(mc, "CU")
    # loso = sorted(k for k in results if k.startswith("loso_")); shifts = ["shift_temperature", "shift_vacancy"]
    # lc = {k: mean_costs(results[k], REL_TARGETS) for k in loso + shifts}
    # c3 = {"loso": criterion_3(np.array([lc[k][SP] for k in loso]), np.array([lc[k][ml] for k in loso]),
    #                           np.mean([paired_rel(results[k], SP, ml, REL_TARGETS, n_boot) for k in loso], axis=0))}
    # for k in shifts: c3[k] = criterion_3(lc[k][SP][None, :], lc[k][ml][None, :], paired_rel(results[k], SP, ml, REL_TARGETS, n_boot))
    # c3["pass"] = bool(c3["loso"]["pass"] and c3["shift_temperature"]["pass"] and c3["shift_vacancy"]["pass"])
    # pair = lambda other: {"criterion_1": criterion_1(mc[SP], mc[other]), "criterion_2": criterion_2(paired_rel(ind, SP, other, None, n_boot))}
    # return {
    #   "sp": SP, "ml_star": ml, "cu_star": cu, "n_seeds": len(ind), "targets": list(TARGETS), "rel_targets": list(REL_TARGETS),
    #   "table_indist": {name: v.tolist() for name, v in mc.items()},
    #   "table_loso": {name: np.mean([lc[k][name] for k in loso], axis=0).tolist() for name in mc},
    #   "table_shift": {k: {name: lc[k][name].tolist() for name in mc} for k in shifts},
    #   "criterion_1": pair(ml)["criterion_1"], "criterion_2": pair(ml)["criterion_2"], "criterion_3": c3,
    #   "sp_vs_cu": pair(cu),
    #   "ablation": {name: {"cost": mc[name], as list, **pair(name)} for name in ("ABL-mono", "CA6", "CA6-F", "SP")},
    # }     (compute pair(ml) once; everything must be JSON serialisable: lists, float, int, bool, str)

def to_markdown(report) -> str:
    # a markdown text with: a line naming SP* (report["sp"]), "ML*" (report["ml_star"]) and the strongest cost-unaware router (report["cu_star"]);
    # a table with header "| router | 0.005 | 0.010 | 0.020 | 0.030 |" and one row per router of table_indist sorted by mean cost, values with 4 decimals;
    # the same kind of table for table_loso (header "| router | 0.10 | 0.20 | 0.40 |") and one per shift test;
    # lines "Criterion 1: PASS" or "Criterion 1: FAIL" followed by its numbers (wins, diff); the same for "Criterion 2" (mean, lo, hi per target),
    # "Criterion 3" (overall, then loso and each shift with wins, losses, mean, lo, hi); a section for sp_vs_cu and one for the ablation.

def main(argv=None) -> None:
    # argparse (parse argv): --dir (required), --out-json (required), --out-md (required), --n-boot (int, default 1000)
    # report = evaluate(load_all(args.dir), args.n_boot); write json.dump(report, indent=2) and to_markdown(report); print the markdown
```
End the file with `if __name__ == "__main__": main()`.
</interface>
A previous attempt failed in to_markdown with "TypeError: unsupported format string passed to list.__format__": the criterion values "diff", "mean", "lo", "hi" and the table rows are LISTS of floats. Never write f"{value:.4f}" on a list; define a helper `fmt = lambda xs: ", ".join(f"{x:.4f}" for x in xs)` and use it for every list, and " | ".join(f"{x:.4f}" for x in row) for table rows.
<tests>tests/test_final_report.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_final_report.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 130 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
