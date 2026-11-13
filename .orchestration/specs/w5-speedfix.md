<objective>Edit src/airoq/experiments/speed_report.py so that Parts B and C of ACCEPTANCE amendment 1 (spec/ACCEPTANCE.md section 10) are reported completely and without bias.</objective>
<context>Read the current file first, and src/airoq/evalx/decide.py (how CA6 is built: weights w = nnls(Av, e_c / cost)[0] on validation, thresholds from tune_score_router), src/airoq/experiments/run_eval.py (file_sha256). The test file tests/test_speed_report.py was rewritten for the new structure (do not edit it). Keep physics_decisions and the data handling in main; change what is listed.</context>
<files>src/airoq/experiments/speed_report.py (edit). Nothing else. Create NO other file anywhere, not even a scratch script.</files>
<interface>
```python
LABELS = ("SP", "SP-F", "ML", "CU", "PHYS")                         # reported routers; ML -> ml_name, CU -> cu_name
SOLVER_REFERENCE = {"cheap_solver": 354.0 / 15816, "exact_solver": 110.0 / 15816}   # seconds per region, reference dataset build (spec/BENCHMARK_REPORT.md 3.1)
MODELS_READ: as now, but "CA5R" and "CA5R-F" read ("rf_direct",) timed with their own forest (fit_direct(train, "rf", seed, n_jobs))

def n_signals(name) -> int:           # 3 if name starts with "SP" or "CA6"; 2 if name == "PHYS"; else 1
def model_size(name) -> dict:
    # {"tuned_parameters": p, "trees": t}; p: SP 4, PHYS 2, names starting with "CA6" 4, every other router 1; plus 1 if the name ends with "-F"
    # t = sum over MODELS_READ[name] of {"hgb": 600, "rf_all": 600, "rf_struct": 600, "rf_direct": 300}
def lazy_stack_reads(terms, bounds, thr) -> float:
    # terms (N, 3): the weighted signal values in reading order; bounds (3,): the largest possible value of each term; thr: routing threshold on the sum
    # read terms left to right; after n reads with partial sum s the decision is settled if s >= thr or s + sum(bounds[n:]) < thr;
    # reads = the first such n (n starts at 0, so a row can need 0 reads; if never settled, 3); return the mean over rows

def seed_measures(train, val, test, cfg, seed, ml_name, cu_name, n_jobs=1, n_boot=1000) -> dict:
    # keys: "reads", "time", "size", "subsets", "boot", "costs"
    # "reads": one row per k in EPS_INDEX: {"eps", "order" (lazy order of SP at thr4[k], list), "routers": {label: {...}}} for the five LABELS, with
    #     routed_fraction = mean of Z[name][k]; signals = n_signals(name);
    #     classical = SP and SP-F: lazy_reads of the test bits at the static thresholds thr4[k] in the validation-best order;
    #                 a name starting with "CA6": lazy_stack_reads(test terms w * (r, q, i), bounds = w * validation maxima of (r, q, i), CA6 threshold for eps k);
    #                 PHYS: 1 + mean(test i < a_k) (read i first, read c only if the i bit is off; physics_decisions must also return or expose its chosen (a, b));
    #                 every other router: 1.0
    #     quantum_ideal = quantum_reads(routed_fraction, 1); quantum_realistic = quantum_reads(routed_fraction, 2 * signals);
    #     break_even_ideal = break_even_fraction(classical, 1); break_even_realistic = break_even_fraction(classical, 2 * signals)
    # "time": as now plus "rf_direct" and "solver_reference": SOLVER_REFERENCE; run every timing inside `with threadpoolctl.threadpool_limits(1):`
    # "size": {label: model_size(name)}
    # "subsets": {subset label: {"n": int, "routers": {name: [unrouted share, routed cost share] for EVERY name in Z}}} at eps index 5
    # "boot": {subset label: np.ndarray (n_boot,)} = bootstrap replicates of (unrouted share of SP-F minus unrouted share of ML); NOT summarised here
    # "costs": cost at the four absolute targets for the five LABELS

def aggregate(per_seed, ml_name, cu_name) -> dict:
    # means over seeds as now (reads rows and nested dicts), without "boot" in the result; adds "ml_star", "cu_star", "n_seeds";
    # for each subset: d = mean over seeds of the "boot" arrays (replicate by replicate), then "diff_mean" = nanmean(d), "diff_lo" / "diff_hi" = nanpercentile 2.5 / 97.5
    # "verdicts": {"B1 classical reads": verdict(mean over rows of SP-F classical, same for ML), "B2 quantum reads": verdict(mean quantum_realistic SP-F, same for ML),
    #              "B3 wall clock": verdict(per_router["SP-F"], per_router[ml_name])}; everything JSON serialisable

def to_markdown(agg) -> str:
    # Part B: a reads table with one line per (eps, router label) and columns in words ("reads per region", "break-even routed fraction"); state that eps is in model-eV per atom,
    #   that SP-F read counts use the static thresholds, and that quantum counts assume coherent access to the signals and count compute plus uncompute;
    #   the wall clock table per router in microseconds, with the sentence that every router also needs the cheap solver output and the reference line
    #   "cheap solver X ms per region, exact solver Y ms per region"; a model size table ("tuned parameters", "trees"); the three verdicts, each naming SP-F and the ML router.
    # Part C: say that PHYS is an OR of two threshold bits evaluated directly; the cost table (label it as cost at matched error targets, not as an operating point);
    #   the subsets table for SP, SP-F, ML, CU, PHYS with the SP-F minus ML difference and its 95% interval.

def main(argv=None) -> None:
    # ml_name and cu_name from the report JSON ("ml_star", "cu_star"); raise RuntimeError if file_sha256(data path) != report["meta"]["sha256"]
    # (data path = the development dataset file for --test dev, else the --test file)
```
</interface>
<tests>Acceptance command (about 3 minutes):
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_speed_report.py -q</tests>
<constraints>No new packages to install (threadpoolctl is already installed as a scikit-learn dependency). Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
