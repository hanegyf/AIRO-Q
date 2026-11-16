# Acceptance criteria v3 (pre-registered)

Status: APPROVED by the user on 2026-11-15 as drafted, including areas X, R, Q and S2-low. Derived from spec/GOAL_V3.md. After approval nothing in sections 2 to 9 changes once any held-out row exists; a change before the freeze is logged in STATE.md and DECISIONS.md.

## 1. User decisions carried over

U1 to U4 of v2 stay in force (DECISIONS.md): both cost-aware and cost-unaware ML routers in every table, success judged against the strongest cost-aware one; ED oracle frozen (D1), function-level attribution; a positive result is wanted but criteria are never relaxed; the user is asked before every dataset build and before any job longer than 30 minutes.

## 2. Metrics

- Error of a routing: sum of E_c over unrouted regions divided by total atoms (model-eV per atom). Cost: sum of `quantum_cost` over routed regions plus every charge for bits read, as a fraction of routing everything.
- Default point metric: cost fraction at matched error (reference `interp_cost_at_error` on the router's frozen operating points). Lower is better. Budget-mode points (S7) use error at a fixed routed fraction; lower is better.
- Absolute targets A4 = {0.005, 0.010, 0.020, 0.030}; A2 = {0.010, 0.020}. Relative targets R3 = {0.10, 0.20, 0.40} of the all-classical error of the test rows.
- eps grid for tuning: the 13 values of configs/default.yaml plus 0.0005, 0.001 and 0.0015 (needed by S7), in a new configs/v3.yaml.
- Unreachable target: cost 1.0, as in v2. Void point: a point the oracle ranking cannot reach, or where the scenario leaves fewer than 30 test base structures; void points are reported and do not count.
- Charges: bit V costs `shots_per_eval` times the number of energy evaluations its VQE used, in `quantum_cost` units, for every region where it is read, for any router that reads it. Classical bits (T, M, G, K, ML scores) are free outside area X.

## 3. Candidates and champion selection

- Candidates: F1 to F15 (spec/V3_CANDIDATES.md), each static and, where it applies, with feedback. F1 to F14 are span-program candidates; F15 and any "ML ranking plus span-program clause" variant are hybrid candidates. Bits T, V, M, G, K are defined in the wave 1 specs; a certificate bit (T, V) must have zero violations on every development row or it is dropped.
- Exactness: span-program acceptance equals an independent truth table on all 2^n inputs and on every row, zero mismatches.
- Tuning: thresholds and feedback parameters on validation rows only. K = number of validation-tuned parameters, recorded per candidate.
- Selection rule: for each area, fit on development train rows, tune on development validation rows, score on development test rows (5 seeds) under that area's protocol. The SP champion is the span-program candidate with the lowest mean point metric over the area's evaluation points; the hybrid champion likewise among hybrids. Ties within 0.0005: fewer tuned parameters, then the lower F number. For S5 and S10 the selection uses the development builds Dev-L and Dev-C (section 7).
- Freeze: champions, suite, grids, seeds, code and report code are frozen in one commit, recorded in DECISIONS.md with the development expectation for every area, before any held-out row exists.

## 4. Comparator suite

- From v2, unchanged: CU1 to CU3; CA1, CA2, CA3, CA3A, CA4, CA5H, CA5R, CA6 and their feedback versions.
- New in v3 (wave 2): CA5H+ and CA5R+ (direct regressors with every new signal and bit as a feature); CA-CONF (split-conformal bound on r, matches F11); CA-ACQ (cost-sensitive feature acquisition cascade, matches F2, F13 and area X); CA-PSF (per-stratum feedback multipliers, matches F12); CA-MAT (material-level screen, matches F9); CA-NB (neighbour features and pair-aware greedy, S10 only).
- ML*_area(K): GOAL_V3 section 4. Each champion is compared with ML*_area(K of that champion).

## 5. Areas and evaluation points

| area | protocol | points |
|---|---|---|
| S1 | fresh core held-out set, static and feedback | A4 (4) |
| S2 | label fraction 1, 3, 10, 30, 100% of train and validation base structures (nested subsamples, subsample seed = ML seed) | 5 fractions x A2 (10) |
| S2-low | the 1, 3 and 10% fractions of S2 | 6 |
| S3 | leave one system out, 10 systems, new system seen only through feedback | R3, mean over systems (3); 30 cells reported |
| S4 | leave one prototype out, 6 prototypes | R3, mean over prototypes (3) |
| S5 | train 3 to 6 atoms, test 7 to 8 atoms (HO-L) | R3 (3) |
| S6 | train T <= 600 K and vac <= 0.02, test T in [1200, 1500] and vac in [0.04, 0.06] | R3 (3) |
| S7 | budget mode at routed region fraction 1, 2, 5%; eps mode at error 0.001, 0.002 | 5 |
| S8 | UHF features at test time: missing; Gaussian noise 0.5, 0.75, 1.0 training SD | 4 conditions x A2 (8) |
| S9 | routed regions keep the residual of an HVA L = 3 VQE energy; depolarising p = 0, 1e-5, 1e-4, 1e-3 through reference `quantum_region_error` | 4 levels x targets 0.60, 0.70, 0.85 of all-classical error (12) |
| S10 | coupled pairs of 3 to 4 atom regions (FEASIBILITY_V3 section 3) | R3 (3) |
| S11 | stream order: easy to hard, hard to easy (materials sorted by all-classical error per atom), abrupt switch (5 lowest-E_c systems, then the 5 highest) | 3 streams x A2 (6) |
| S12 | feedback labels: multiplicative noise SD 0.25, 0.5; bias x0.7, x1.3 | 4 conditions x A2 (8) |
| S13 | test-time cost = `shots_per_eval` x predicted depth (reference hw fit); tuned on the old cost | A4 (4) |
| S14 | only regions with q <= Q_max in {8, 10}, or depth <= the 0.5, 0.75 quantile, can be routed | 4 limits x targets floor + {0.2, 0.4} x (all-classical - floor) (8) |
| S15 | fit, tune and test inside one system: Ni-Co, Ti-V | 2 systems x R3 (6) |
| X | expensive bits: every signal read (UHF group, RF score, M, G, T) costs 0.5, 2 or 5% of the region's `quantum_cost`; V at its real charge; metric = total cost | 3 prices x A2 (6) |
| R | risk: risk-weighted cost = cost + penalty x miss rate on S1, S3 and S6; a miss = a block of 50 stream materials whose realised error exceeds 1.10 x target | targets of S1, S3, S6 (10) at the user's penalty, or at each penalty of the sweep |
| Q | query model on S7: quantum reads (v2 Part B2 formulas, coherent access assumed) against the best lazy classical policy of ML* | 5; verdict labelled "query model only" |
| S16 | audit, section 8 | pass or fail |

Every table also reports CU1 to CU3, the oracle ranking, and the appendix C technical statistics that apply.

## 6. Win rule

For a champion and ML*_area(K), per point d = metric(champion) - metric(ML*), mean of 5 seeds, paired cluster bootstrap over test `base_id`, 10,000 replicates, bootstrap seed 778.
- WIN, all three required: (a) d < 0 at a strict majority of the non-void points; (b) the area statistic (mean relative difference over non-void points) has a two-sided bootstrap p-value that passes Holm at family level 0.05 over all areas and champions that meet (a) and (c), which is the Holm-adjusted 95% interval lying entirely below zero; (c) at no non-void point does the unadjusted 95% interval of d lie entirely above zero.
- LOSS: the unadjusted 95% interval of the area statistic lies entirely above zero.
- VOID: fewer than half of the points are non-void. TIE: everything else.
- S2 and S2-low, and each penalty level of R, are separate members of the Holm family.
- Attribution for each WIN: table-lookup ablation (same function, no span program), and removal of one ingredient at a time (each new bit, the function form, the feedback rule). If the lookup ablation is identical the win is attributed to bits, function or feedback, not to the span-program mechanism.

## 7. Seeds and data

- ML seeds: 20261007 to 20261011 (5 retrainings with re-tuning). Stream order and subsamples derive from the ML seed.
- Development data: data/processed/dataset_default.csv.gz (seed 20261007) plus an augmentation pass that adds the new bit signals and the VQE energies. Extra development builds: Dev-L, 7 to 8 atoms, dataset seed 20261121; Dev-C, coupled pairs, dataset seed 20261122.
- Held-out builds (new seeds; 20261113 is spent and its file is not read): HO-core seed 20261201, default config, 1,000 base structures; HO-L seed 20261202, 7 to 8 atoms, 300 base structures; HO-C seed 20261203, coupled pairs, 300 base structures. Every held-out row is a test row; each file is evaluated once by the freeze commit.
- Sizes are confirmed with the user before each build (FEASIBILITY_V3).

## 8. S16 leakage audit (before the held-out evaluation is read)

Pass requires: no `base_id` or structure hash shared between train, validation and any test set; the share of test regions whose nearest training region in standardised feature space is closer than 1e-6 is reported per test set, and every area is also reported with those regions removed. If removing them changes a verdict, the verdict without them is the one reported.

## 9. Budget, exits, business parameters

- Wave budget: 8 waves after approval (W1 to W8 of the launch prompt). W7 and W8 are review fixes only.
- Escalation: two waves in a row without measurable progress stop the work for a report.
- Negative exit: at the end of W5, or when the budget ends, the best candidates are frozen as champions whatever the development numbers say, the held-out builds are requested, every area is evaluated once and gets its verdict. If no area is a WIN the result is a documented negative result. A scenario dropped for feasibility is reported as DROPPED with the reason.
- Business parameters: price per circuit execution, CPU cost per core-hour, penalty per target miss. Values from the user, or the sweep: price 1e-5, 1e-4, 1e-3 dollars; CPU 0.02, 0.05, 0.20 dollars per core-hour; penalty 0, 1e3, 1e4, 1e5 dollars per miss, with a sensitivity table. User decision 2026-11-15: use the sweep.
- Equivalence for recommendations: routers within 0.5% relative cost are called equivalent and the simpler one (fewer parameters, fewer dependencies) is recommended.
- Review: opus-reviewer APPROVE in two consecutive waves.
