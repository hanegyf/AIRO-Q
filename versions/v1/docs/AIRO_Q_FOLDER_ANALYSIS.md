# AIRO_Q folder: what is in it and what the results say

Written 2026-11-12. Basis: the folder tree, all documentation, the configuration, the result and table files (headers and key values), and the structure of every source, test and experiment file (module docstrings, function and class names). I did not execute the code or the tests, and I did not read every function body. All numbers below come from the repository's own documents and result files.

## 1. Summary

1. The folder holds two unrelated generations of work.
   - `airo-qs/` (October 2026) is a rigorous research prototype: a verified span-program router, a leakage-free benchmark, a simulated quantum circuit and cost model, experiments, figures and a report. About 2,900 lines of source, 680 of tests and 2,070 of experiment code.
   - `demo/` plus the top-level `DEMO_SUMMARY.md` and `CONRAD_DEMO_GUIDE.md` (December 2025) is the earlier Conrad Challenge demo. Its code package (`airo_q/`) is not in the folder, and its figures are hardcoded numbers.
2. The `airo-qs` result is negative on the central claim. The span-program router beats naive routers but does not beat machine learning alone on quantum cost at matched error. The span program computes the routing rule exactly, so it adds no accuracy by construction. No quantum advantage is claimed or possible in the benchmark.
3. The feature in the project description that says "runtime feedback to improve function thresholds" is not implemented anywhere in `airo-qs`. Thresholds are tuned once on a validation set.

## 2. Layout map

| Path | What it is | Size | Carry into a clean workspace? |
|---|---|---|---|
| `airo-qs/src/airo_qs/` | the package: span program, quantum circuits, data, simulation, routing, evaluation | 28 non-empty files | no (the thing to rebuild); keep as read-only reference elsewhere |
| `airo-qs/tests/` | 5 test files for the package | 676 lines | no |
| `airo-qs/experiments/` | scripts that build the dataset, run experiments, make tables, figures, notebooks | 9 files | no |
| `airo-qs/configs/default.yaml` | every parameter and seed | 4 KB | spec material only |
| `airo-qs/docs/` | DESIGN.md, MATH_SPEC.md, BENCHMARK_REPORT.md | 80 KB | yes, as `spec/` |
| `airo-qs/results/default/` | raw results (CSV, JSON), `tables/`, `coarse_grid_run/` | 1.3 MB | no; headline numbers are in section 4 |
| `airo-qs/figures/default/` | figures 1 to 8 (plus 3b) | 9 PNG, 1.8 MB | no |
| `airo-qs/notebooks/` | 3 executed notebooks | 2.6 MB | no |
| `airo-qs/data/processed/dataset_default.csv.gz` | the region dataset: 15,816 rows, 63 columns | 3.9 MB | no |
| `airo-qs/.venv/` | Python 3.14 virtual environment | 999 MB | never |
| `airo-qs.tar.gz` | snapshot of `airo-qs/` without `.venv`; same file list (names compared, contents not byte-compared) | 7.9 MB | no |
| `README.md`, `BENCHMARK_REPORT.md`, `MATH_SPEC.md` (top level) | copies of the `airo-qs` documents (same sizes as the `docs/` copies) | | no (duplicates) |
| `demo/` | December 2025 demo script, plot script, 7 PNG charts, an ASE optimizer log | | no |
| `DEMO_SUMMARY.md`, `CONRAD_DEMO_GUIDE.md` | video scripts and claims for the 2025 Conrad demo | | no |
| `Forms/` | Conrad Challenge Lean Canvas activation invoices (US$0.00); the 2026 one is invoice INV-11857 dated 26 Oct 2026, entry ID 16116, category Aerospace and Aviation | | no |
| `Video/` | Conrad presentation media: narration `.m4a` files, screen recordings, rocket and quantum-computer clips, logo images, `References.pdf` | 593 MB | no |
| `._*` files, `.DS_Store` | macOS metadata stubs. Note that `run_demo.py`, `setup.py`, `requirements.txt`, `final_verification.py`, `test_fix.py`, `FINAL_STATUS.md`, `LICENSE` and the `airo_q/` package exist only as these 4 KB stubs; the real files are missing | | no |

## 3. File by file: `airo-qs`

### 3.1 Span program (`src/airo_qs/span_program/`)

| File | Lines | What it does |
|---|---|---|
| `core.py` | 191 | The `SpanProgram` class: target vector, tagged input vectors, acceptance test (is the target in the span of the available vectors), positive and negative witnesses, witness sizes W+, W- and W = sqrt(W+ W-) |
| `formula.py` | 203 | Read-once AND/OR formulas: Boolean evaluation, the composition rules that build a span program from a formula, closed-form witness sizes, and `or_of_copies` (the program for OR of M regions) |
| `routing_function.py` | 79 | The routing rule f = I or P or (C and (S or D or U)), its formula tree, its span program, its truth table, and the no-ML ablation f' = I or (C and (S or D)) |
| `weights.py` | 70 | Optimizes positive leaf weights to minimize witness size; this takes W from sqrt(10) to sqrt(6) |
| `adversary.py` | 63 | Computes the general adversary bound Adv-plus-minus of a Boolean function by semidefinite programming (cvxpy); the lower bound on quantum queries |
| `classical.py` | 137 | Classical complexity measures by brute force: decision-tree depth, certificate complexity, sensitivity, block sensitivity, optimal adaptive expected cost |
| `threshold.py` | 38 | Span programs for "k of n" vote functions (not read-once); used for the 2-of-6 vote control |

### 3.2 Quantum (`src/airo_qs/quantum/`)

| File | Lines | What it does |
|---|---|---|
| `walk.py` | 198 | The quantum span-program algorithm in Qiskit: walk operator (reflection about the kernel times reflection about the available vectors), phase-estimation circuit, exact acceptance probability from statevector and from the dense matrix. The reflection is a dense unitary here, which is why one run has depth 34,126 |
| `hva.py` | 218 | The fragment solver: Jordan-Wigner Hamiltonian, Hamiltonian-variational ansatz, COBYLA optimizer, exact simulation inside the spin sector, validated against Qiskit circuits |
| `resources.py` | 60 | Transpiles to {cx, rz, sx, x} and counts qubits, depth and two-qubit gates; repetition arithmetic for the error probabilities |
| `hw_model.py` | 48 | Regressions that predict transpiled depth and CX count from circuit features |
| `noise_model.py` | 58 | First-order global depolarizing noise model and the break-even two-qubit error rate p* |

### 3.3 Data and simulation

| File | Lines | What it does |
|---|---|---|
| `data/structures.py` | 131 | Generates crystal structures (fcc, bcc, hcp, B2, L1_2, L1_0) with chemistry, vacancies, strain, thermal displacement, antisite swaps; loader for user-supplied CIF/POSCAR files (never exercised on database files) |
| `data/fragments.py` | 81 | Bond graph and greedy partition into disjoint fragments of 3 to 6 atoms (the routing regions) |
| `data/elements.py` | 48 | Element properties from ASE reference data and `mendeleev` |
| `data/dataset.py` | 201 | Builds the dataset (structures, fragments, UHF, exact diagonalization, descriptors), assigns the critical label and splits by base structure, adds modelled quantum cost columns |
| `simulation/model.py` | 67 | The one-orbital-per-atom Hubbard-type fragment Hamiltonian |
| `simulation/mean_field.py` | 117 | Unrestricted Hartree-Fock: the cheap classical solver |
| `simulation/exact.py` | 90 | Exact diagonalization in fixed spin sectors: the ground truth |
| `features/descriptors.py` | 78 | Structure-only and UHF-based region descriptors |
| `models/ml.py` | 57 | Random-forest criticality model with calibrated probability, tree-disagreement uncertainty, and an energy regression head |
| `config.py` | 30 | Loads `configs/default.yaml` and project paths |

### 3.4 Routing and evaluation

| File | Lines | What it does |
|---|---|---|
| `routing/routers.py` | 148 | Builds the six signals behind the six bits, takes the truth table from span-program acceptance, enumerates every threshold combination, picks operating points, and holds the fixed-rule baseline |
| `routing/resource_aware.py` | 61 | Exact 0-1 knapsack under qubit, depth and budget limits (the resource-aware router D-RA) |
| `evaluation/protocol.py` | 352 | The shared experiment protocol: splits, the `Router` classes (A zero, B1 fixed rule, B2 best single descriptor, C/C+ ML-only, D Boolean/span-program, D-RA knapsack, oracle), operating-point selection, bootstrap curves |
| `evaluation/metrics.py` | 59 | Classification metrics, simulation error, quantum cost, cluster bootstrap over base structures |

### 3.5 Experiments (`experiments/`)

| File | Lines | What it does |
|---|---|---|
| `build_dataset.py` | 60 | Stage 3 of `run_all.sh`: builds the 15,816-region dataset (255 s on 2 cores) |
| `calibrate_quantum.py` | 114 | Runs the VQE solver on 48 stratified fragments; writes `vqe_calibration.csv`, `hva_resources.csv` |
| `fit_hw_model.py` | 35 | Fits the depth and CX regressions; writes `hw_fit.json` |
| `quantum_queries.py` | 161 | H6: query counts of the phase-estimation algorithm, SDP bound, circuit versus matrix agreement |
| `quantum_crossover.py` | 76 | Query counts of OR_M of f for larger M; finds the first M where quantum beats classical |
| `run_experiments.py` | 526 | Experiments 1 to 6 (correctness, main 5-seed comparison, leave-one-system-out, condition shift, robustness, hardware limits) |
| `summarize_results.py` | 305 | Builds the tables and applies the mechanical hypothesis verdict rule |
| `make_figures.py` | 512 | Figures 1 to 8 and their CSV twins |
| `make_notebooks.py` | 283 | Builds and executes the three walkthrough notebooks |
| `../run_all.sh`, `../Makefile` | | One-command reproduction (about 2 to 3 hours on 2 cores, resumable; `--quick` about 10 minutes) |

### 3.6 Tests (`tests/`)

| File | Lines | What it checks |
|---|---|---|
| `test_span_program.py` | 221 | Span program equals f on all 64 inputs; witnesses valid; witness sizes minimal against an independent convex solver; invariance under change of basis; OR_M scaling; adversary bound; classical measures |
| `test_quantum.py` | 123 | Walk matrix orthogonal; circuit equals matrix for every input; the algorithm touches the input only through the oracle; query counts; spectral bounds; circuit simulation equals matrix reference |
| `test_routing.py` | 129 | Score frontier, selection modes, knapsack equals brute force, Boolean router enumeration, truth tables from span programs, metrics by hand, bootstrap resamples whole base structures |
| `test_simulation.py` | 95 | Hubbard dimer against the analytic answer, UHF exactness and variational property, Jordan-Wigner spectrum equals ED in every sector, fast simulator equals Qiskit, VQE is variational |
| `test_data.py` | 108 | Element properties, fcc coordination of 12, composition, fragment partition, parameter formulas, no base structure shared between splits, stored energies reproducible |

### 3.7 Results (`results/default/`)

| File | Contents |
|---|---|
| `dataset_summary.json` | 15,816 fragments, 1,500 materials, 500 base structures, critical fraction 32.7%, UHF converged on 98.1% |
| `exp1_routing_correctness.json` | 0 mismatches on 64 inputs x 3 functions and on 205,608 dataset rows; unweighted W+ = 2, W- = 5, W = sqrt(10) |
| `exp2_scores.csv`, `exp2_operating_points.csv` | AUROC per seed and indicator; 945 rows of every router's operating points (confusion counts, error, cost, qubits, CX, depth) per seed |
| `exp4_bootstrap.json` | Bootstrap results: cost at matched error, paired relative differences, FNR at equal budget |
| `exp5_loso.csv`, `exp5_loso_summary.json` | Leave-one-chemical-system-out: cost fraction per held-out system, router and target |
| `exp5_shift.csv`, `exp5_shift_summary.json` | Train at low temperature or low vacancy density, test at high |
| `exp6_robustness.csv`, `exp6_hardware.csv`, `exp6_quantum_noise.csv`, `exp6_break_even.json` | Threshold shifts and feature noise; qubit and depth limits; depolarizing noise; recovered fraction and break-even error rate |
| `hva_resources.csv`, `hw_fit.json` | 64 transpiled circuits; regressions (CX exact, R-squared 1.0; depth R-squared 0.995) |
| `vqe_calibration.csv` | VQE versus exact and UHF energies on the calibration fragments |
| `quantum_queries.json`, `quantum_crossover.json` | Query-model results: SDP bound 2.4495, 14 versus 6 queries for one region, crossover at M = 6 |
| `hypothesis_verdicts.json`, `tables/hypothesis_verdicts.md` | The mechanical verdicts for H1 to H6 |
| `tables/*.csv` | One CSV per report table and per figure (`fig*.csv`) |
| `coarse_grid_run/` | The first full run with a coarse 6-level grid for the ML bit, kept for disclosure after a post-hoc grid refinement |

### 3.8 Documents

`docs/DESIGN.md` is the pre-experiment design (problem, benchmark choice, hypotheses H1 to H6, failure criteria, and four recorded deviations). `docs/MATH_SPEC.md` has 13 sections, from the routing problem and span-program definitions through witnesses, optimal weights, the quantum algorithm, the benchmark physics, the cost model and statistics, to references. `docs/BENCHMARK_REPORT.md` is the full report (sections 0 to 11).

## 4. What the analysis found

### 4.1 The method

Material, cut into regions (3 to 6 atoms each). Cheap solver: UHF mean-field. Reference: exact diagonalization of the same model. Region error: correlation energy E_c = E_UHF - E_ED, in model-eV. A region is critical when E_c per atom exceeds 0.07. Six threshold bits per region (I instability, P ML probability, C correlation strength, S strain, D defects, U ML uncertainty) feed f = I or P or (C and (S or D or U)). A span program with t = (1,0) and six 2-dimensional columns accepts exactly when f is true.

### 4.2 Headline results (test data, 5 seeds)

Classical-only error is 0.0541 model-eV per atom. Cost is the share of the quantum cost of routing every region, at test error 0.010.

| Router | Cost fraction at error 0.010 |
|---|---|
| Oracle (cannot be built) | 0.517 |
| D-RA (span-program gate plus knapsack) | 0.537 |
| Knapsack without the span-program gate | 0.534 |
| ML-only with UHF output (C+) | 0.566 |
| D, AIRO-QS (span program) | 0.571 |
| ML-only, structure features (C) | 0.581 |
| Best single physical descriptor (B2) | 0.589 |
| D without the ML bits | 0.634 |

### 4.3 Hypothesis verdicts

| Hypothesis | Verdict |
|---|---|
| H1: D costs less than ML-only at matched error | Not supported (cheaper at 1 of 4 targets, costlier at 2). Supported against the single descriptor B2 (cheaper at 4 of 4, by 3 to 10%) and against D without ML (10 to 14%) |
| H2: lower miss rate at equal budget | Not supported against ML-only (D's FNR at the main operating point is 3.2% versus 0.5%); supported against B2 and D without ML |
| H3: generalizes better to unseen systems | Supported against structure-only ML (cheaper by about 8%); not supported against ML with UHF output |
| H4: resource-aware routing beats threshold routing | Supported (3 to 11% cheaper), but the knapsack without the span-program gate does as well, so the gain is not due to the span program |
| H5: span program equals f | Supported exactly: 0 mismatches on 64 inputs and 205,608 rows. It adds no accuracy beyond f |
| H6: query model | Theory plus exact simulation: witness size W = sqrt(6) = Adv-plus-minus, optimal. 14 quantum queries versus 6 classical reads for one region; quantum wins only for M of 6 regions or more (30 versus 36 queries), and only if bits are readable coherently at unit cost |

### 4.4 The quantum solver is the weak link

A 3-layer variational circuit recovers 47% of the missing correlation energy with no noise (54% for 3 to 4 atoms, 37% for 6). Routed with D, test error is 0.034 with that solver, versus 0.0115 for an exact solver. A two-qubit error rate of about 1e-4 cancels the benefit (error 0.066, worse than classical-only 0.054). Median 342 CX gates per routed circuit.

### 4.5 Stated limits (from the report)

Reduced model with assumed parameters; no database structure was ever used (the sandbox blocked Materials Project, JARVIS and OQMD); ground truth is exact diagonalization of the same model; cost model rests on assumptions; the routing function f is a design choice, and a 2-of-6 vote performed the same; one post-hoc grid refinement (disclosed, both runs kept); robustness and hardware experiments use one ML seed; the efficient reflection for large formulas and the search for all critical regions are theory only; no hardware run.

## 5. Discrepancies and gaps to know about

1. **The 2025 demo claims do not match the benchmark.** `DEMO_SUMMARY.md` and `CONRAD_DEMO_GUIDE.md` state results such as "95% accuracy", "85 to 88% accuracy at 70% of the cost", "10 to 100x faster" and "quantum advantage". In `demo/visualize_results.py` these are hardcoded lists (for example `accuracies = [0.92, 0.78, 0.88, 0.75]`), and `demo/airo_q_demo.py` imports an `airo_q` package that is not in the folder, so the demo cannot run as it stands. None of those figures appear in the `airo-qs` results, whose own conclusion is no quantum advantage and no wall-clock saving. Anything shown to judges should follow the `airo-qs` findings.
2. **Runtime feedback is missing.** A search of `src/`, `experiments/`, `configs/` and the design and math documents finds no online or adaptive threshold update. Thresholds are exhaustive-search tuned once on validation data (`routing/routers.py`, `evaluation/protocol.py`).
3. **The span program does nothing a truth table cannot.** By construction (H5) and by the ablation (2-of-6 vote and the no-gate knapsack match or beat it), the span program's contributions are the certified query-complexity accounting, the witnesses as certificates, and a route to a quantum evaluation circuit.
4. **Quantum parts are partly simulated or theory only.** The walk circuit is simulated noiselessly; the efficient reflection is theory only; the VQE solver is simulated on 48 fragments.
5. **Environment mismatch.** `.venv` is Python 3.14; the pinned `requirements.txt` and the report say Python 3.13.16. Neither affects the results already produced.
6. **Duplicates.** The three main documents exist in two places; `airo-qs.tar.gz` duplicates the directory.

## 6. What "fully implemented AIRO-Q (with the span programs)" could mean

The span program, routers, benchmark and quantum circuits already exist in `airo-qs`. A rebuild therefore needs a target that is not "the same thing again". Candidate targets, in the order the documents themselves suggest (report section 8):

1. Runtime-feedback threshold adaptation: an online update of the six thresholds from observed quantum-versus-classical outcomes, with a test showing it beats the fixed validation-tuned thresholds under condition shift.
2. Real structure input: exercise the CIF/POSCAR loader on real files and report what changes.
3. Region-coupling handling: overlap or embedding corrections between fragments instead of disjoint fragments.
4. A fragment solver whose recovered fraction is high enough to matter (the current one recovers 47%).
5. The efficient formula-based reflection for the walk circuit, replacing the dense unitary (depth 34,126).

Items 1 and 5 are the two most directly tied to the project's description and to "span programs"; items 2 to 4 need data or physics beyond the current reduced model.

## 7. Recommended seed for the clean Fable workspace

Start with a new directory and `git init`. Include only:
- `spec/MATH_SPEC.md`, `spec/DESIGN.md`, `spec/BENCHMARK_REPORT.md`, and this document (specifications and findings, no code);
- the orchestration rules, the two subagent definitions, the worker script and the benchmark script from `fable_setup_kit/`.

Leave out all code, results, figures, notebooks, the dataset, `.venv`, `Video/`, `Forms/`, and the 2025 demo. If a rebuilt component needs the original as an oracle (for example to compare a new span-program implementation with the verified one), keep `airo-qs/` outside the workspace and give the orchestrator its path as a read-only comparison source rather than copying it in.
