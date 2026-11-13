<objective>Create src/airoq/experiments/speed_report.py: the Part B (speed) and Part C (hard subsets) report of ACCEPTANCE amendment 1.</objective>
<context>
Existing functions (read their files; do not edit them):
```python
from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airo_qs.evaluation.protocol import fit_ml, make_split, select        # fit_ml(train, cfg, seed, n_jobs) -> (m_s, m_a); m.predict(df) -> DataFrame with "u"
from airo_qs.evaluation.metrics import cluster_bootstrap_weights          # (groups, n_boot, seed) -> (n_boot, N)
from airoq.suite.direct import fit_direct, predict_energy
from airoq.evalx.build import prepare                                      # prep["val"], prep["test"]: "scores", "g", "i", "e_c", "n_sites", "cost", "err_w", "base_id"
from airoq.evalx.decide import all_decisions                               # (prep, eps_grid, eta, stream_seed, with_knapsack) -> {name: bool (K, N)}
from airoq.evalx.criteria import point_costs, abs_targets
from airoq.spstar.function import bits, decide
from airoq.spstar.tune import tune
from airoq.evalx.speed import best_order, lazy_reads, quantum_reads, break_even_fraction, verdict, subset_masks, subset_shares
from airoq.experiments.run_eval import ETA
```
SP* signals: r = scores["CA5H"], q = scores["CA2"], i = D["i"]. The physics-only span program uses two bits, [i >= a] OR [c >= b], with c = corr_index * n_sites / cost.
</context>
<files>src/airoq/experiments/speed_report.py (create). Nothing else. Create NO other file anywhere, not even a scratch script.</files>
<interface>
```python
EPS_INDEX = (3, 5, 8, 10)          # positions in cfg["experiments"]["eps_grid"]: 0.006, 0.010, 0.020, 0.030
MODELS_READ = {"SP": ("hgb", "rf_all"), "SP-F": ("hgb", "rf_all"), "CA6": ("hgb", "rf_all"), "CA6-F": ("hgb", "rf_all"),
               "CA5H": ("hgb",), "CA5H-F": ("hgb",), "CA5R": ("rf_direct",), "CA5R-F": ("rf_direct",), "CA2": ("rf_all",), "CA2-F": ("rf_all",),
               "CA4": ("rf_all",), "CA1": ("rf_struct",), "CA1-F": ("rf_struct",), "CA3": ("rf_struct",), "CA3-F": ("rf_struct",),
               "CA3A": ("rf_all",), "CA3A-F": ("rf_all",), "CU1": ("rf_struct",), "CU2": ("rf_all",), "CU3": ("rf_all",), "PHYS": ()}

def physics_decisions(i_val, c_val, errw_val, cost_val, i_test, c_test, eps_grid, n_levels=31) -> np.ndarray:
    # grid: a in quantiles of i_val at np.linspace(0, 1, n_levels) plus inf; b likewise from c_val; all pairs (a, b)
    # validation Z = (i_val >= a) | (c_val >= b); err = (~Z) @ errw_val; cost = Z @ cost_val; per eps: j = select(err, cost, "eps", eps)
    # returns bool (len(eps_grid), N_test): (i_test >= a_j) | (c_test >= b_j)

def seed_measures(train, val, test, cfg, seed, ml_name, n_jobs=1, n_boot=1000) -> dict:
    # prep, Z (all_decisions with ETA, stream_seed=seed, with_knapsack=(ml_name == "CA4")), thr4 = tune(...) on validation
    # PHYS decisions from physics_decisions (c = corr_index * n_sites / cost from the val and test frames); add as Z["PHYS"]
    # "reads": one dict per k in EPS_INDEX: eps; routed_fraction = mean of Z["SP"][k]; read_all = 3;
    #     order = best_order(validation bits at thr4[k]) (stored as a list); lazy = lazy_reads(test bits at thr4[k], order);
    #     ml_reads = 3 if ml_name starts with "CA6" else 1; quantum_ideal = quantum_reads(routed_fraction, 1); quantum_realistic = quantum_reads(routed_fraction, 6);
    #     break_even_ideal = break_even_fraction(lazy, 1); break_even_realistic = break_even_fraction(lazy, 6)
    # "time": seconds per test region, best of 3 runs with time.perf_counter, models set to n_jobs = 1 before timing:
    #     hgb (predict_energy of the "hgb" direct model), rf_all (m_a.predict), rf_struct (m_s.predict), lookup_sp (decide at thr4[5]), threshold (r >= thr4[5][0]);
    #     per_router = {name: sum of the times of MODELS_READ[name] (rf_direct counts as rf_all) + (lookup_sp if name starts with "SP" else threshold)} for every name in Z
    # "subsets": masks = subset_masks(test, u) with u = m_a.predict(test)["u"]; k = 5 (the position of eps 0.010 in the 13-value eps grid; Z[name][5]); for each mask:
    #     n; "SP", "SP-F", "ML" (= Z[ml_name]), "PHYS": list [unrouted share, routed cost share] from subset_shares;
    #     diff_mean, diff_lo, diff_hi: mean and 2.5 / 97.5 percentiles over bootstrap replicates of
    #     (unrouted share of SP-F minus unrouted share of ML), weights W = cluster_bootstrap_weights(prep["test"]["base_id"], n_boot, 777)
    # "costs": {"SP", "SP-F", "ML", "PHYS"}: cost at the four absolute targets (point_costs on a run dict built from Z and prep["test"]), as lists
    # everything JSON serialisable (float, int, list, str)

def aggregate(per_seed, ml_name) -> dict:
    # mean over seeds of every number (reads rows by position, time, subsets, costs); "order" taken from the first seed; adds
    # "ml_star": ml_name, "n_seeds", and "verdicts": {"B1 reads (lazy classical)": verdict(mean lazy over rows, mean ml_reads over rows),
    #   "B2 reads (quantum, realistic)": verdict(mean quantum_realistic, mean ml_reads), "B3 wall clock": verdict(time per_router "SP-F", time per_router ml_name)}

def to_markdown(agg) -> str:
    # headings "## Part B: which router is faster" and "## Part C: hard subsets"; a table of the reads rows (columns named in words, including
    # "reads per region" and "break-even routed fraction"); a "wall clock" table per router in microseconds per region; the three verdict lines;
    # the costs table; the subsets table with the difference and its 95% interval; one sentence stating that coherent access to the signals is assumed for the quantum counts.

def main(argv=None) -> None:
    # argparse: --test (default "dev"), --report-json (path of the final_report JSON; ml_name = its "ml_star"), --out-json, --out-md, --seeds (5), --jobs (20), --n-boot (1000)
    # data handling as in run_eval.main (dev = non-test rows of the development file; test = its test rows, or the held-out file); writes both outputs
```
End with `if __name__ == "__main__": main()`.
</interface>
<tests>tests/test_speed_report.py (exists, do not edit). Acceptance command (about 2 minutes):
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_speed_report.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, short inline comments only where needed, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
