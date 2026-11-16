# AIRO-Q v3 goal

Status: DRAFT for user approval (wave 0, 2026-11-15). Replaces spec/GOAL.md for the v3 run; spec/GOAL.md and the v2 result stay untouched.

## 1. Question

Does any span-program router, or a hybrid that uses one, beat the strongest equally informed cost-aware ML router in any area? Each area gets a pre-registered test, a technical verdict (WIN, TIE, LOSS or VOID) and a business recommendation. A documented negative result in an area is a valid outcome.

## 2. What v2 settled, and what v3 therefore tests

- v2 (docs/FINAL_REPORT.md): on in-distribution data with plentiful labels and free signals, SP-F lost to ML* (CA5H) by 0.08 to 0.27 cost points at every target; both were within 0.006 to 0.009 of the oracle ranking.
- Structural fact: an ML router with the same bits, enough capacity and enough labels can learn any function a span program computes. A span program can therefore differ only where one of these fails or where something other than routing accuracy is priced: few labels, expensive bits, guarantees, out-of-range data, coherent quantum access.
- v3 tests exactly those conditions (scenarios S1 to S16 and candidate functions F1 to F15 in spec/V3_CANDIDATES.md). S1 repeats the v2 condition on fresh data as the baseline.

## 3. Roles in every comparison

- SP champion: one router per area whose every decision is the output of a frozen Boolean function of bits, realised as a span program and checked against an independent truth table on all inputs.
- Hybrid champion: one router per area that combines an ML ranking with a span-program part (for example F15: route if ML or V, skip only if T).
- ML*_area: the strongest cost-aware ML router with the same inputs and labels (rule in section 4).
- CU: the cost-unaware routers CU1 to CU3, reported in every table, never the judge.
- Oracle ranking: true E_c / cost, not realisable, the floor.

## 4. Comparator rule (applies to every area)

1. Same inputs. Every bit or signal a champion may read is given to every ML comparator as a feature (the continuous signal and the bit). A signal that carries a charge (VQE bit V, priced signals in area X) is charged to an ML router at the same price whenever it reads it.
2. Same labels. ML comparators get the same training rows, the same validation rows and the same feedback stream (same order, same revealed labels, same noise or bias) as the champion.
3. Same tuning freedom. A comparator matched against a champion with K tuned parameters may have at most K validation-tuned parameters. Models fitted on training rows do not count, for either side.
4. Same mechanisms. If the champion uses feedback, conformal calibration, per-stratum multipliers, lazy acquisition or a material-level screen, the suite contains an ML member with the matching mechanism (suite list in spec/ACCEPTANCE_V3.md section 4).
5. ML*_area(K) = the cost-aware suite member with at most K tuned parameters that has the best mean of the area's metric over the area's evaluation points on the held-out run (5 seeds). It is determined mechanically after the run, so a champion can never be matched against a weaker member by choice. The strongest cost-unaware member is found the same way and reported beside it.
6. Members can be added before the freeze (logged in DECISIONS.md). None can be removed. Nothing changes after the freeze.

## 5. Comparator rule per scenario

| scenario | inputs and labels both sides get | ML*_area is chosen among |
|---|---|---|
| S1 fresh core set | all features, all bits, full development labels | all cost-aware members, static and feedback |
| S2 label scarcity | the same subsample of training and validation base structures at each fraction | all cost-aware members refitted on the subsample |
| S3 cold start | 9 systems of labels, the new system only through the feedback stream | static and feedback members, fitted on the 9 systems |
| S4 prototype out | all other prototypes; the new one only through feedback | as S3 |
| S5 size shift | 3 to 6 atom labels only; 7 to 8 atom rows only through feedback | as S3; size is a feature |
| S6 temperature and vacancy shift | rows with T <= 600 K and vacancies <= 2% | as S3 |
| S7 few routed regions, tight errors | as S1 | as S1; the budget-mode and eps-mode tuners are the same for both sides |
| S8 missing or noisy UHF features | the same corrupted features at test time; the corruption levels are known at tuning time to neither side | as S1, plus members fitted without UHF features |
| S9 VQE solver and noise | the same residual-error model; the noise level p is known to both sides at tuning time | as S1, tuned on the S9 objective |
| S10 coupled regions | neighbour features and pair costs | as S1 plus members with neighbour features and a pair-aware greedy member |
| S11 stream order | the same stream order | feedback members |
| S12 noisy or biased feedback | the same corrupted feedback labels | feedback members |
| S13 depth-based cost | the new cost column at test time; tuned on the old cost | as S1, ranked with the test-time cost |
| S14 hardware limits | the same feasibility mask | as S1, restricted to feasible regions |
| S15 single system | rows of that system only | all cost-aware members refitted on that system |
| S16 leakage audit | not a comparison | none |
| X expensive bits | the same price list for signal reads | cost-sensitive feature acquisition members |
| R risk | the same targets and penalty | all members, conformal members included |
| Q query model | the same routed set | the best lazy classical read policy of ML*_area |

## 6. Outcome rule

- Win, tie, loss and void are defined in spec/ACCEPTANCE_V3.md section 6. Criteria, comparators, targets, grids, seeds and tolerances are never changed after held-out data exists.
- Every win gets an attribution line: bits, function, feedback rule, or span-program mechanism, decided by the table-lookup ablation (the same function evaluated by plain lookup with no span program) and by removing one ingredient at a time.
- The exact-diagonalisation oracle is cheaper than UHF in this benchmark, and the quantum cost is a model. Dollar figures are projections and are labelled so.

## 7. Fixed from v2 unless wave 0 records a reason

ED oracle (D1), UHF cheap solver, `quantum_cost_columns` cost model, cluster bootstrap over `base_id`, 5 ML seeds (20261007 to 20261011). No reason to change any of them was found in wave 0.
