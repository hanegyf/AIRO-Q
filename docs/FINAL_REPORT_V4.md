# AIRO-Q v4: final report

Date 2026-11-21. Pre-registration: spec/GOAL_V4.md, spec/ACCEPTANCE_V4.md. Freeze: DECISIONS.md "## FREEZE v4" (commit f0fd7d7, tag v4-freeze, frozen code bd4b08e). Post-freeze changes: D58 (build script arguments), D59 (evaluation chain), D60 (SCS retry for one region). None of them changes a criterion, comparator, grid, seed, price or tolerance.

## Outcome

**Documented negative result.** No test gives a WIN, so the overall positive-result condition (GOAL_V4 section 6: at least one WIN after Holm) fails. The span-program router does not beat the strongest cost-aware ML router on fresh held-out data in any of the four efficiency tests.

T3 is SUPPORTED. The best exhaustively checkable span-program router (B6, physics and bound bits only, no ML score) costs 0.89% more than the strongest cost-aware ML router at error 0.010. The upper 95% bound is 0.99%, below the pre-registered 1.5% limit. This measures the price of verifiability. It is not a win.

## Held-out verdicts (HO4-core 32,026 regions / 1,000 bases; HO4-C 11,733 regions / 300 bases / 60,255 pairs)

5 ML seeds, paired cluster bootstrap over base_id, 10,000 replicates, seed 778. Statistic = mean relative cost difference over the test's points (positive = span program costs more).

| test | champion | comparator (ML*) | statistic | 95% interval | points won | status | Holm p |
|---|---|---|---|---|---|---|---|
| T1 | B1 (UB bit) | CA-ALL4 | +1.63% | 1.48% to 1.73% | 0 of 4 | LOSS | not in family |
| T2 | V1 | ML-1, ML-k, ML-tree | 0 of 4 points | - | 0 of 4 | LOSS | not in family |
| T3 | B6 | CA-ALL4 (uncapped) | π = +0.89% at error 0.010 | upper 0.99% | - | SUPPORTED | 0.0001 |
| T4 | B2 (MID bit) | CA-ACQ4 | +1.47% | 1.34% to 1.59% | 0 of 6 | LOSS | not in family |
| T5 | O4-cl | CA-NB4 | +6.71% | 5.33% to 8.18% | 0 of 3 | LOSS | not in family |

The strongest cost-unaware router (CU3) appears in results/v4/eval_ho/verdicts.json for T1 and T4. Success is judged only against the cost-aware ML*.

Per-point detail (cost fraction, champion against ML*):
- T1 at A4 = {0.005, 0.010, 0.020, 0.030}: 0.6025/0.5980, 0.4894/0.4840, 0.3218/0.3152, 0.1927/0.1879.
- T3 π at the four A4 targets: +0.97%, +0.89%, +2.75%, +2.59%. Only error 0.010 is pre-registered.
- T5 at R3: 0.8946/0.8856, 0.8055/0.7507, 0.5967/0.5337.
- T2: V1 needs 2.0 queries at every point. The ML side has 100 members (ML-k, ML-1:f, ML-tree), and the smallest query count among them is 1.0 (ML-1 on quantum_cost). Under the T2 point rule V1 wins none of the 4 points.

## Development expectation against held-out

| test | dev at the freeze | expectation | held-out |
|---|---|---|---|
| T1 | LOSS +1.74% | LOSS (about 90%) | LOSS +1.63% |
| T2 | LOSS 0/4 | LOSS or TIE | LOSS 0/4 |
| T3 | SUPPORTED π +1.13%, upper 1.42% | SUPPORTED about 35% (selection bias) | SUPPORTED π +0.89%, upper 0.99% |
| T4 | LOSS +1.57% | LOSS (about 85%) | LOSS +1.47% |
| T5 | LOSS +6.72% | LOSS | LOSS +6.71% |

The held-out numbers repeat the development numbers to within 0.25 percentage points. T3 came out better than on dev, so the 35% expectation was too pessimistic. The larger held-out set (twice the bases) also gives a narrower interval.

## Why the span programs lose

- Twelve of the 17 v4 programs read the ML score as a bit. They inherit the ML ranking and then lose resolution through thresholding: +1.3% to +3% (F6k3 +38%).
- Physics-only programs (no ML score) cost +4.6% to +13%. The bound programs B0 to B7 (Krylov LB, SDP UB, MID) are the best non-ML programs, at +1.5% to +2%. CA-ALL4 also receives every bound as a feature (fairness rule), and it combines them continuously.
- T4: the classical tiers cost about 1e-12 of a quantum solve, so the acquisition order adds almost nothing and T4 collapses towards T1 (GOAL_V4 E6).
- T5: the coupling-aware program O4-cl uses the O4 coupling share, which CA-NB4 also receives as a feature.

## Integrity checks

- Leakage: held-out ids relabelled (D57). The driver asserts disjoint mat_id and base_id sets, full column coverage, and that the T2 job has no duplicate regions. All passed.
- The test frame ids of the report match the runs (asserted in the report step).
- Pre-freeze suite: 332 tests passed (results/v4/pytest_prefreeze.log).
- SDP: 32,026 of 32,026 regions. 31,995 have status optimal. The other 31 are optimal_inaccurate and get no bound under the frozen loader rule (D60).

## Pending pre-registered items

- Attribution for the T3 SUPPORTED claim (ACCEPTANCE_V4 section 10): a table-lookup ablation and the removal of one ingredient at a time. Because a span program evaluates its Boolean function exactly, the lookup gives the same decisions by construction, so the gain belongs to the oracle information (the SDP bound) and the function, not to the span-program mechanism. The ingredient-removal numbers on held-out rows are not yet computed and need the user's approval.
- Near-duplicate regions (< 1e-6 in standardised feature space) between dev and held-out rows: not yet reported.
- Business sweeps: see docs/BUSINESS_SCORECARD_V4.md.

## Evidence

results/v4/eval_ho/ (verdicts.json, verdicts.md, report.log, run logs, per-seed pickles), results/v4/t2_ho/, results/v4/heldout_eval.log, data/v4/sdp_ho_core.csv, results/v4/build_ho_*.log, results/v4/eval_dev/ (frozen development verdicts).
