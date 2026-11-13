# How the existing code works (reference/airo-qs)

Read this before writing any code. It describes the existing, tested pipeline so Fable can reuse it instead of rewriting it. All paths are relative to `reference/airo-qs/`. Read-only; copy a module into `src/` before changing it.

## 1. The pipeline in one picture

structures -> fragments (3 to 6 atoms) -> model Hamiltonian per fragment -> two solvers (cheap UHF, exact ED) -> E_c = E_uhf - E_ed -> label critical if E_c/n_sites > 0.07 -> features -> ML (random forest) -> routers decide which fragments go to the expensive solver -> metrics (error, cost).

Plain English: every fragment is solved cheaply (mean-field, UHF). The exact answer (ED) is known for every fragment because the fragments are small. The "quantum" solver is simulated only through a cost model. The router's job is to spend a limited quantum budget on the fragments where the cheap answer is worst.

## 2. Modules and the functions that matter

| module | what it does | key names |
|---|---|---|
| `config.py` + `configs/default.yaml` | load config, output paths | `load_config`, `paths` |
| `data/structures.py`, `elements.py`, `fragments.py` | generate synthetic alloy structures (ASE), element properties, cut fragments | used through `data/dataset.py` |
| `data/dataset.py` | build, label, split, save, load the dataset | `build_dataset`, `add_labels_and_splits`, `load_dataset`, `quantum_cost_columns` |
| `simulation/model.py` | one-orbital-per-atom Hubbard-type Hamiltonian for a fragment | `FragmentModel` |
| `simulation/mean_field.py` | unrestricted Hartree-Fock (the cheap solver) | UHF with multiple guesses |
| `simulation/exact.py` | exact diagonalisation (reference) | ED over spin sectors |
| `features/descriptors.py` | structural, one-body and UHF features | `struct_features`, `one_body_features`, `uhf_features`, lists `STRUCT_FEATURES`, `ONE_BODY_FEATURES`, `UHF_FEATURES` |
| `models/ml.py` | random forests | `CriticalityModel(features, n_estimators, min_samples_leaf, seed).fit(df).predict(df)` returns `p` (calibrated probability), `u` (tree disagreement), `e_hat` (predicted E_c per site), `p_raw` |
| `span_program/core.py` | the span program object | `SpanProgram`, `.accepts(x)`, `.positive_witness`, `.negative_witness`, `.truth_table`, `all_inputs(n)` |
| `span_program/formula.py` | build a span program from an AND/OR formula tree | `Leaf`, `And`, `Or`, `.to_span_program` |
| `span_program/routing_function.py` | the old routing function f | `boolean_f`, `routing_span_program`, `routing_span_program_noml`, `pattern_index` |
| `span_program/threshold.py` | k-of-n threshold span programs | `threshold_span_program`, `threshold_truth_table` |
| `span_program/adversary.py` | SDP adversary lower bound on quantum queries | `adversary_bound`, `quantum_lower_bound` (needs cvxpy) |
| `span_program/classical.py` | classical complexity measures | `decision_tree_depth`, `certificate_complexity`, `sensitivity`, `block_sensitivity`, `optimal_expected_cost` |
| `span_program/weights.py` | optimise leaf weights (witness size) | `optimise_formula_weights`, `optimise_threshold_program` |
| `routing/routers.py` | indicator signals and the Boolean-router tuner | `SIGNALS`, `make_signals`, `BooleanRouter`, `candidate_levels`, `enumerate_boolean_router`, `fixed_rule_naive` |
| `routing/resource_aware.py` | knapsack allocation, hardware feasibility | `solve_knapsack`, `hardware_feasible` |
| `evaluation/protocol.py` | the fair-comparison protocol: split, router classes, bootstrap, interpolation | `fit_ml`, `make_split`, `Split`, `build_routers`, router classes (`ScoreRouter`, `BooleanFunctionRouter`, `KnapsackRouter`, `OracleRouter`, ...), `score_curve`, `select`, `bootstrap_curves`, `interp_cost_at_error`, `evaluate` |
| `evaluation/metrics.py` | classification metrics, bootstrap helpers | `classification_metrics`, `cluster_bootstrap_weights`, `ci` |
| `quantum/*` | VQE/HVA circuits, resource and noise models, QPE walk circuit for the span program | reference only for the router task |

## 3. Dataset (`data/processed/dataset_default.csv.gz`)
15,816 rows by 63 columns, one row per fragment. Splitting unit is `base_id` (a base structure and its three variants never straddle splits); `split` column takes train / val / test (about 55 / 20 / 25%).
- ids and context: `mat_id base_id system prototype frag_id source x_B N_el`
- targets: `E_ed E_uhf E_c E_c_raw E_c_site critical` (`critical` = E_c_site above 0.07)
- cost: `quantum_cost q lambda1 shots_per_eval jw_span` (modelled; `quantum_cost` is what routers pay)
- structure features: `n_sites n_bonds mean_degree n_triangles chi_* filling U_* t_* strain_* cn_* unlike_frac T sigma_T strain_h strain_s vac_frac swap_frac bandwidth U_over_W corr_index one_body_gap`
- UHF features (only known after the cheap solver ran): `spin_contamination uhf_gap uhf_iters uhf_flops uhf_converged sector_uhf`
- `hw_fit.json` plus `attach_hw_columns` adds circuit depth and CX counts.
A fresh dataset must be generated for the held-out test (see GOAL.md); a UHF + ED build takes about 2 to 3 hours on 2 cores.

## 4. The evaluation protocol (keep it)
1. ML is fitted on train rows only; isotonic calibration uses out-of-bag train predictions.
2. Every router is tuned on validation rows only, with the same objective ("eps mode": cheapest operating point with validation error <= eps; "budget mode": lowest error with cost <= B).
3. Test rows are used once on frozen operating points.
4. Reported: cost at matched error (interpolated along the router's own curve), five seeds (seed, seed+1, ...), cluster bootstrap over `base_id`, paired differences.

## 5. Running things
- Environment used for the reproduction: Python 3.10; pandas, numpy, scikit-learn, pyyaml, scipy, ase, joblib, pytest (pip, `--break-system-packages`). cvxpy, qiskit, matplotlib, networkx, mendeleev are needed only for the adversary bound, circuits, plots and original element data.
- `run_all.sh --quick` runs tests and the quantum-query studies. The full run is about 2 to 3 hours.
- Tests: `python3 -m pytest -q` from the repo root. Set `PYTHONDONTWRITEBYTECODE=1`. `quantum_crossover.py` must be run from `experiments/`.
- One-seed re-run of the router tuning: `learning/evidence/pm_analysis.py` (about 1 minute on 2 cores once the dataset is present).

## 6. Quirks worth knowing
- `exp2_operating_points.csv` stores no thresholds; recompute them by re-running the tuner.
- `FINE_P` (finer ML-probability grid) was added after the first full run; `coarse_grid_run/` holds the pre-refinement results.
- The exhaustive threshold search is over a quantile grid of the training signals plus "always 0" (inf) and, for C, "always 1" (-inf). With six bits and about 22 levels for P the search has roughly 4 x 10^5 combinations.
- Routers sort by the signals, so ties and lumpy grids make operating points jump (see postmortem 3.5).
- Units are "model-eV", not physical eV.
