# Acceptance criteria (pre-registered)

Status: APPROVED by the user on 2026-11-13. Derived from spec/GOAL.md. After approval, nothing in sections 2 to 8 changes once held-out results exist; any change before the freeze is logged in STATE.md and DECISIONS.md.

## 1. Goal and user decisions

Verbatim goal: "a fully implemented AIRO-Q would mean having a span program that beats the machine learning model in efficiency (better predicts which regions get computed where)."

User decisions (final):
1. Comparator: SP* is tested against both cost-unaware and cost-aware ML routers, and every table reports both. Success is judged against the strongest cost-aware router.
2. Oracle: chosen by the orchestrator, frozen before any held-out data exists. Choice: exact diagonalisation of the fragment Hubbard model (DECISIONS.md D1). Gain attribution is function-level.
3. Outcome: a positive result is wanted; the search is broad, the criteria are never relaxed, a negative result is reported honestly with the best hybrid found, and the orchestrator escalates with evidence if stuck.
4. Fresh held-out data is generated only after the design freeze, and only after asking the user.

## 2. Metric

- Error of a routing z: sum of E_c over unrouted regions divided by total atoms (model-eV per atom). Cost: sum of `quantum_cost` over routed regions, as a fraction of routing everything.
- Headline metric: cost fraction at matched held-out error, at targets E in {0.005, 0.010, 0.020, 0.030}. Lower is better.
- Curve: each router is tuned on validation rows in eps mode for the 13 values of `eps_grid` in configs/default.yaml (0.002 to 0.042); the 13 frozen operating points are applied to held-out rows; cost at a target is read with the reference `interp_cost_at_error` unchanged (linear interpolation on the lower envelope).
- If a target is outside a router's reachable range (NaN), that router's cost at that target is set to 1.0.
- FNR, accuracy and regions routed are reported as diagnostics only.

## 3. Candidate SP*

One frozen routing function f over threshold bits, realised as a span program that accepts exactly when f = 1.
- Bits may be thresholds on any signal available before the expensive solver runs: structure features, UHF outputs, any ML output, region cost, and cost-aware scores.
- Thresholds, weights and feedback parameters are tuned on validation rows only. K_SP = the number of validation-tuned parameters, recorded at freeze.
- Exactness check (H5 style): span-program acceptance equals an independent Boolean implementation of f on all 2^n bit patterns (n <= 16) and on every dataset row, zero mismatches.
- SP* may use runtime feedback (section 5).

## 4. Comparator suite

All members get the same train rows, validation rows, eps grid and feedback protocol as SP*, and at most K_SP validation-tuned parameters. Models fitted on train rows do not count as tuned parameters, for either side.

Cost-unaware (reported in every table):
- CU1: rank by calibrated p, structure features (the previous "ML-only C").
- CU2: rank by calibrated p, all features including UHF outputs (C+).
- CU3: rank by predicted region error e_hat * n_sites, all features.

Cost-aware (reported in every table):
- CA1: rank by e_hat * n_sites / cost, structure features (the postmortem's winner).
- CA2: the same with the all-features model.
- CA3: rank by p * e_hat * n_sites / cost.
- CA4: exact knapsack on predicted error against cost (reference `solve_knapsack`, no span-program gate).
- CA5: direct regressor of region E_c (random forest and gradient boosting, all features plus cost), ranked by prediction / cost.
- CA6: stacked score: a linear or logistic stack of the same signals SP* uses, fitted on validation with at most K_SP parameters, ranked per unit cost.
- CA1-F to CA6-F: each of the above with runtime feedback (section 5).

New members may be added before the freeze (logged in DECISIONS.md); none may be removed.

ML* (headline comparator) = the cost-aware member with the lowest mean held-out cost fraction over the four targets (mean of 5 seeds). It is determined mechanically on the held-out run, so SP* cannot be matched against a weaker member by choice. The strongest cost-unaware member is defined the same way and reported beside it.

## 5. Runtime feedback protocol (same for SP* and every -F comparator)

- Held-out materials arrive as a stream in a fixed order (permutation of `mat_id` from the run seed).
- For each material the router decides all its regions with its current state; then the true E_c of the regions it routed in that material is revealed; then it may update its state. Unrouted regions reveal nothing.
- SP* may update thresholds and weights. A comparator may recalibrate or refit its score on the same kind of labels. The number of validation-tuned feedback hyper-parameters counts toward K_SP on both sides.
- Each eps operating point is one independent pass over the stream.

## 6. Oracle and data

- Oracle (true E_c): exact diagonalisation of the one-orbital Hubbard-type fragment Hamiltonian, all spin sectors with imbalance <= 4, reference `simulation/exact.py` unchanged. Cheap solver: reference UHF unchanged. Cost model: reference `quantum_cost_columns` unchanged. Frozen (DECISIONS.md D1).
- Development data: reference/airo-qs/data/processed/dataset_default.csv.gz. All design work uses it. Its test split is burned and supports no claim.
- Held-out data: one fresh build with configs/default.yaml and seed 20261113 (500 base structures x 3 variants, about 15,800 regions). Every held-out row is a test row. Models are fitted on development train rows and routers tuned on development validation rows.
- Freeze: before the build, DECISIONS.md records the git commit of the frozen design (SP*, suite, grids, protocol code). The held-out file is evaluated by that commit only, once.

## 7. Seeds and statistics

- ML seeds 20261007 to 20261011 (5 retrainings, each with router re-tuning), as in the reference protocol.
- Cluster bootstrap over held-out `base_id`, 1,000 replicates, bootstrap seed 777, paired between routers, averaged over the 5 seeds.
- Relative cost difference at a target = (cost SP* - cost ML*) / cost ML*; 95% percentile interval.
- Leave-one-system-out: for each of the 10 systems, fit and tune on development rows of the other 9, test on held-out rows of that system; targets are 0.10, 0.20, 0.40 of that system's all-classical held-out error (30 cells).
- Shift tests: temperature (fit and tune on development rows with T <= 700, test on held-out rows with T >= 1100) and vacancy (vac_frac <= 0.02 against >= 0.04); the same three relative targets (6 cells). Intervals by cluster bootstrap over the held-out base structures in each test.

## 8. Success criteria (all required)

1. Cost: SP* costs less than ML* at all four targets, or at three of four with the fourth within 0.010 cost fraction.
2. Significance: the paired 95% interval of the relative cost difference excludes zero in favour of SP* at two or more targets and lies entirely in favour of ML* at none.
3. Robustness: in leave-one-system-out and in each shift test, SP* has at least as many winning cells as losing cells against ML*, and at no relative target does the 95% interval of the mean relative difference lie entirely in favour of ML*.
4. Attribution: two ablations are run and reported: (a) the best monotone threshold function of the same bits found by direct search with no span-program structure, (b) a logistic stack of the same continuous signals. By user decision 2 the claim is function-level: the report states plainly that any gain comes from the routing function and its bits and not from the span-program mechanism, and says which ablation, if any, loses the advantage.
5. Review: opus-reviewer returns APPROVE on code and report in two consecutive waves.

Every criterion is reported with its number, interval, pass or fail, and the commit that produced it.

## 9. Budget and exits

- Wave budget: 6 waves after approval (plan in docs/ARCHITECTURE.md). The held-out run is in the last wave.
- Development gate before asking for the held-out build: on development data SP* is ahead of the strongest cost-aware member at three or more targets (5 seeds). The gate is a planning aid, not a criterion.
- Negative-result exit: if the budget ends and the gate has not been met, the best design is frozen anyway, the user is asked for the held-out build, the criteria are evaluated once, and the report is a documented negative result with the best hybrid found.
- Escalation: two consecutive waves without measurable progress (no reduction of the development gap between SP* and the strongest cost-aware member, and no infrastructure milestone) stop the work for a report to the user.
- Not allowed after held-out results exist: changing the oracle, suite, targets, grids, tolerance, seeds, or SP*.

## 10. Amendment 1 (2026-11-13, before any held-out data exists; requested by the user)

Sections 1 to 9 are unchanged and remain the test of the user's original definition (Part A). This amendment adds two pre-registered reports. They do not replace or soften criteria 1 to 5.

### Part B: which router is faster (decision cost), reported even when accuracy is equal
Measured on held-out rows, 5 seeds, at the operating points tuned for eps = 0.006, 0.010, 0.020, 0.030, for SP* (static and with feedback), ML*, the strongest cost-unaware router, and a physics-only span program (bits on spin contamination per cost and correlation index per cost, no ML).
- B1 Signal reads per region. A signal is one of r, q, i (ACCEPTANCE section 3, DECISIONS D8). Reported: read-all count; the expected reads of the best lazy classical policy (the learned adaptive read order: the order of r, q, i with the lowest validation expected reads, stopping when f is decided); the same lazy policy is credited to the ML router where it applies (a single-score router reads 1 signal).
- B2 Quantum read count for the same decisions: finding all K routed regions among M by amplitude-amplified search, (pi / 2) * sqrt(M * K) oracle calls, reported with 1 read per call (ideal) and with compute and uncompute of all three signals (6 reads per call). Reported with the routed fraction K / M and the break-even routed fraction below which the quantum count is lower than the lazy classical count. Coherent access to the signals is an assumption and is stated as such.
- B3 Wall-clock time per region, measured on this machine, single process: ML inference for each model a router needs, the decision step (threshold, table lookup), and for reference the cheap-solver and exact-solver time per region from the dataset build. A router's decision time includes the inference of every model whose output it reads.
- B4 Model size: number of validation-tuned parameters, number of fitted trees a router depends on.
- Verdict rule for "faster": stated per measure (B1, B2, B3) as SP* lower, equal (within 5%), or higher than ML*. No overall pass or fail is derived from Part B.

### Part C: accuracy on hard subsets and out of distribution
At the eps = 0.010 operating point, for each router: the share of the subset's correlation energy left unrouted and the share of the subset's cost routed, 5 seeds, with a paired cluster-bootstrap interval for SP* minus ML* on the unrouted share. Subsets are defined from features only, except C1 which is a labelled diagnostic:
- C1 label boundary: E_c per site within 20% of 0.07.
- C2 instability onset: spin contamination above 1e-6 and at most the median of the positive values.
- C3 correlation crossover: middle fifth of corr_index.
- C4 hardest circuits (trainability risk, the stand-in for barren plateaus in a benchmark whose quantum solver is a cost model): 12 qubits and top quartile of jw_span.
- C5 ML-flat region: lowest fifth of the all-features tree disagreement u.
Out-of-distribution accuracy is criterion 3 of Part A (leave-one-system-out, temperature and vacancy shift), unchanged; the report adds SP* against the strongest feedback comparator beside SP* against ML*.

Development-data values of all Part B and C quantities (one seed) are in DECISIONS.md D12.
