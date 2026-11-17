# AIRO-Q v3 final report

**Result: documented negative result.** No span-program router, and no hybrid that uses one, beats the strongest equally informed cost-aware ML router in any area. No area meets the pre-registered win rule. Two rows of area R enter the Holm family, and both are TIE after correction (Holm p 0.553 and 0.784), so no attribution line is needed. The one exception is the query model (area Q): the champion needs fewer quantum reads than the classical ML\* at 1% and 2% routed, but the same quantum search gives the ML score the same advantage. Hybrids come within 0.02% to 0.6% of ML\* in most areas; pure span-program routers lose by 0.45% to 3.1%, and by 9.5% when UHF features are corrupted (S8).

- Pre-registration: spec/GOAL_V3.md and spec/ACCEPTANCE_V3.md (approved 2026-11-15). Freeze: DECISIONS.md "FREEZE v3", commit 5c37d38, recorded before any held-out row existed.
- Held-out run: code commit 2b43623 (source identical to the freeze; the only later commits add result files), data sha256 37e2d6b66fd2fed5…, 10,000 bootstrap replicates, bootstrap seed 778, ML seeds 20261007 to 20261011. HO-core seed 20261201 (1,000 base structures, 32,155 regions) and HO-L seed 20261202 (300 base structures, 6,197 regions), each evaluated once into results/v3/heldout.
- Oracle and costs (unchanged from v2): exact diagonalisation (D1), UHF as the cheap solver, `quantum_cost_columns`, cluster bootstrap over base_id.
- Machine-readable copies: results/v3/final_report.json and .md (every area and point), results/v3/scorecard.json and .md, results/v3/audit_heldout.json, results/v3/pareto.svg.

## 1. Verdicts per area

Metric: cost fraction at matched error (S7: also error at a fixed routed fraction). Mean rel. diff is the area statistic, champion minus ML\* relative to ML\*, mean over non-void points; positive means the champion is more expensive. Interval: unadjusted 95% paired cluster bootstrap. K: tuned parameters of the champion, which caps ML\*_area(K). "Won" counts points with d < 0.

| area | role | champion (K) | ML\*_area | CU\* | verdict | won | mean rel. diff [95% CI] |
|---|---|---|---|---|---|---|---|
| S1 fresh core set | SP | F11 (2) | CA5H+ | CU3 | LOSS | 0/4 | 1.17% [1.06, 1.24] |
| | hybrid | H11 (2) | CA5H+ | CU3 | LOSS | 0/4 | 0.30% [0.18, 0.33] |
| S2 label scarcity | SP | F3a (4) | CA6+ | CU3 | LOSS | 0/10 | 2.41% [2.30, 2.50] |
| | hybrid | H4 (3) | CA5H+ | CU3 | LOSS | 0/10 | 0.26% [0.23, 4.31] |
| S2-low (1 to 10% labels) | SP | F3a (4) | CA6+ | CU3 | LOSS | 0/6 | 3.14% [3.00, 3.25] |
| | hybrid | H4 (3) | CA5H+ | CU3 | LOSS | 0/6 | 0.35% [0.31, 7.10] |
| S3 cold start (system out) | SP | F11-F (3) | CA5H+-F | CU3 | LOSS | 0/3 | 2.12% [1.99, 2.24] |
| | hybrid | H4-F (4) | CA5H+-F | CU3 | LOSS | 1/3 | 0.08% [0.05, 0.12] |
| S4 prototype out | SP | F3a (4) | CA5H+ | CU3 | LOSS | 0/3 | 1.62% [1.49, 1.74] |
| | hybrid | H4 (3) | CA5H+ | CU3 | LOSS | 1/3 | 0.06% [0.04, 0.09] |
| S5 size shift (7 to 8 atoms) | SP | F6k2 (4) | CA5H+ | CU3 | LOSS | 0/3 | 1.81% [1.61, 2.10] |
| | hybrid | H15 (2) | CA5H+ | CU3 | TIE | 2/3 | 0.02% [-0.02, 0.11] |
| S6 temperature and vacancy shift | SP | F4 (3) | CA5H+ | CU3 | LOSS | 0/3 | 1.93% [1.51, 2.31] |
| | hybrid | H4 (3) | CA5H+ | CU3 | TIE | 1/3 | 0.06% [-0.03, 0.20] |
| S7 few routed regions | SP | F11 (2) | CA5H+ | CU3 | LOSS | 0/5 | 0.86% [0.81, 0.90] |
| | hybrid | H11 (2) | CA5H+ | CU3 | LOSS | 1/5 | 0.48% [0.45, 0.50] |
| S8 missing or noisy UHF features | SP | F3a (4) | CAS | CU1 | LOSS | 0/8 | 9.50% [8.90, 10.03] |
| | hybrid | H11 (2) | CAS | CU1 | LOSS | 0/8 | 8.35% [7.82, 8.87] |
| S9 VQE solver and noise | SP | F3a (4) | CA5H+ | CU3 | VOID | 0/5 | (2.03% over the 5 non-void of 12 points) |
| | hybrid | H11 (2) | CA5H+ | CU3 | VOID | 1/5 | (0.20%) |
| S11 stream order | SP | F11 (2) | CA5H+ | CU3 | LOSS | 0/6 | 1.26% [1.09, 1.38] |
| | hybrid | H4 (3) | CA5H+ | CU3 | LOSS | 0/6 | 0.17% [0.14, 0.20] |
| S12 noisy or biased feedback | SP | F11 (2) | CA5H+ | CU3 | LOSS | 0/8 | 1.26% [1.09, 1.38] |
| | hybrid | H4 (3) | CA5H+ | CU3 | LOSS | 0/8 | 0.17% [0.14, 0.20] |
| S13 depth-based cost | SP | F11 (2) | CA5H+ | CU2 | LOSS | 0/4 | 1.19% [1.06, 1.32] |
| | hybrid | H11 (2) | CA5H+ | CU2 | LOSS | 1/4 | 0.20% [0.16, 0.24] |
| S14 hardware limits | SP | F11 (2) | CA5H+ | CU2 | LOSS | 0/8 | 0.87% [0.72, 1.03] |
| | hybrid | H11 (2) | CA5H+ | CU2 | LOSS | 4/8 | 0.05% [0.00, 0.14] |
| S15 single system | SP | F11 (2) | CA5R+ | CU3 | LOSS | 0/6 | 0.56% [0.08, 1.13] |
| | hybrid | H11 (2) | CA5R+ | CU3 | TIE | 3/6 | 0.29% [-0.04, 0.59] |
| X expensive bits | SP | F13 (4) | CAS | CU1 | LOSS | 1/6 | 0.45% [0.38, 0.51] |
| | hybrid | H13 (4) | CAS | CU1 | LOSS | 1/6 | 0.57% [0.45, 0.60] |
| R risk (per source area and penalty) | SP, hybrid | champions of S1, S3, S6 | best of all members | | no WIN; LOSS or TIE in all 24 rows | | section 3 |
| Q query model | SP | champion of S7 | lazy classical ML\* | | no span-program advantage (query model only) | 2/3 | section 4 |
| S16 leakage audit | | | | | PASS | | section 5 |
| S10 coupled regions | | | | | DROPPED | | D20: dropped before the freeze |

- Holm: no main area meets conditions (a) d < 0 at a strict majority of non-void points and (c) no significant point loss, together with a negative area statistic. The Holm family over all areas and R rows therefore has two members, both from area R at penalty 1e5: S3 hybrid (statistic -0.23%, unadjusted p 0.277, Holm p 0.553) and S6 hybrid (-0.20%, p 0.784, Holm p 0.784). Neither passes 0.05, so both are TIE (section 3). Unadjusted p-values for every row are in results/v3/final_report.json and results/v3/scorecard.json.
- In every row ML\* is a direct regressor that has the new signals (CA5H+, CA5R+, CA6+), or, in S8 and X, the structure-only model CAS.
- Development expectation (FREEZE v3, D24): no WIN; LOSS for every SP champion; LOSS or TIE for every hybrid. Held-out agrees with this in every area that was non-void on development data. S4 hybrid, S7 hybrid and S14 hybrid were TIE on development and are LOSS on held-out; S3, S6 and S15 had no development estimate. On held-out, S3 is LOSS for both champions; S6 and S15 are LOSS for the SP champion and TIE for the hybrid.
- Cost-unaware routers: CU\* is more expensive than ML\* at all but four points (the three budget-mode points of S7 and the first S15 point). In S8 both champions are also more expensive than CU1 when UHF features are missing (2 of 8 points), and cheaper than CU1 in the three noise conditions. Per-point numbers for every router and the oracle are in results/v3/final_report.md.

### Per-point numbers for S1 (cost fraction at error 0.005, 0.010, 0.020, 0.030 eV per atom)

| router | 0.005 | 0.010 | 0.020 | 0.030 |
|---|---|---|---|---|
| F11 (SP champion) | 0.6112 | 0.4953 | 0.3230 | 0.1919 |
| H11 (hybrid champion) | 0.6069 | 0.4909 | 0.3211 | 0.1895 |
| CA5H+ (ML\*) | 0.6069 | 0.4901 | 0.3183 | 0.1892 |
| CU3 (best cost-unaware) | 0.6275 | 0.5209 | 0.3550 | 0.2181 |
| oracle ranking | 0.6023 | 0.4859 | 0.3145 | 0.1860 |

Gap closed (scorecard table 1): ML\* 0.876, H11 0.851, F11 0.745.

## 2. What the result means

- In-distribution (S1, S7, S11 to S14): the v2 finding holds on fresh data. A direct regressor with the same bits as features learns everything the frozen Boolean functions encode, and more.
- Few labels (S2, S2-low): the span-program champion F3a has the fewest learned parts and was expected to gain here, but it loses most here (3.1% at 1 to 10% labels). At 1% labels ML\* is within about 4% of the oracle (0.5068 against 0.4874 at error 0.010).
- Distribution shift (S3 to S6): hybrids tie in S5 and S6 and lose by under 0.1% in S3 and S4. The span-program clause never makes the ML ranking worse by much, and never makes it significantly better.
- Robustness (S8): Boolean thresholds on corrupted UHF signals fail badly; a model without those features (CAS) is the best router.
- Priced bits (X): reading the extra bits costs more than they save; the structure-only CAS wins.
- Guarantees: the rigorous lower-bound bit T certifies 0.47% of regions (D20), too few to change any routing. The V bit was dropped because its charge exceeds a full solve (D20).
- Mechanism: with no WIN, the table-lookup ablation is not needed to attribute a gain. Every span-program decision in this study equals a table lookup of the same Boolean function (zero mismatches on all 30 candidates), so the span-program mechanism itself adds nothing to classical routing.

## 3. Area R (risk-weighted cost)

Risk-weighted cost = cost fraction + penalty × miss rate; a miss is a block of 50 stream materials whose realised error exceeds 1.10 × target. Penalties 0, 1e3, 1e4, 1e5 (the approved sweep). ML\* is chosen among all members, cost-unaware ones included, separately for each row.

| source area | role | penalty 0 | 1e3 | 1e4 | 1e5 |
|---|---|---|---|---|---|
| S1 | SP | LOSS +5.5% | LOSS +5.3% | LOSS +3.2% | LOSS +1.1% |
| S1 | hybrid | LOSS +4.7% | LOSS +4.5% | LOSS +2.5% | TIE +0.1% |
| S3 | SP | LOSS +24.5% | LOSS +24.1% | LOSS +21.1% | LOSS +4.7% |
| S3 | hybrid | LOSS +17.1% | LOSS +16.8% | LOSS +14.0% | TIE -0.2% |
| S6 | SP | LOSS +1.1% | LOSS +1.1% | TIE +0.9% | LOSS +6.0% |
| S6 | hybrid | TIE +1.2% | TIE +1.1% | LOSS +0.3% | TIE -0.2% |

The two rows with a negative statistic (S3 and S6 hybrid at penalty 1e5, -0.23% and -0.20%) win 2 of 3 points and have no significant point loss, so they enter the Holm family. Their intervals include zero, and their Holm p-values are 0.553 and 0.784, so both are TIE. Intervals are in results/v3/scorecard.md table 2.

Interpretation. R is not a matched-error comparison. At a low penalty, a router that often misses its target spends less and looks cheap. The R comparator at penalties 0 to 1e4 is mostly CA1 or CA1-F, which misses in 44% to 59% of 50-material blocks, while the champions miss in 10% to 29% (mean over targets, derived from the penalty 0 and 1e3 rows). That is why the SP gap in S3 is 24.5% at penalty 0 but 2.1% at matched error. The penalty unit of the sweep converts to only 0.21 to 0.22 cost-fraction units per miss at 1e5 dollars, so even the highest penalty does not make misses expensive enough to reverse a ranking.

Best ML member per R row: S1 CA1-F (penalties 0 to 1e4), CA-MAT (1e5); S3 CA1 (0 to 1e4), CA5H+-F (1e5); S6 CA1 (0, 1e3), CA5H+ (1e4), CA-MAT (1e5).

## 4. Area Q (query model only)

Reads to find the routed set at routed fraction f, under the assumption of coherent quantum access to the scores (v2 Part B2 formulas):

| f | classical ML\* (lazy) | classical champion | quantum, one score | quantum champion |
|---|---|---|---|---|
| 1% | 1.0 | 2.0 | 0.314 | 0.628 |
| 2% | 1.0 | 2.0 | 0.444 | 0.889 |
| 5% | 1.0 | 2.0 | 0.702 | 1.405 |

The quantum champion needs fewer reads than the classical ML\* at 1% and 2%, and more at 5%. The gain comes from quadratic amplitude-amplification search, which applies equally to the ML score: a quantum search over that one score needs half the champion's reads at every f. So there is no advantage specific to span programs, and the result holds only in the query model. Deviation: the pre-registration listed 5 Q points, matching S7. The two eps-mode points of S7 have no fixed routed fraction, so only the 3 budget-mode points are evaluated.

## 5. S16 leakage audit (results/v3/audit_heldout.json)

PASS. Scope: each held-out set is compared with the development train and validation rows (and train with validation); the held-out sets are not compared with each other or with development test rows, because neither is used for fitting. Neither held-out set shares a base_id or structure hash with the development data. No test region lies within 1e-6 of a training region in standardised feature space; the smallest distances are 0.51 (HO-core), 0.75 (HO-L) and 0.76 (train against validation). No regions had to be removed, so no verdict changes, and the de-duplicated rerun of the freeze procedure was not needed.

## 6. Deviations, omissions and caveats

- Dropped before the freeze (D20, D21): S10 (coupled regions), F10, F12, CA-PSF, CA-NB, F2, F2b and the V clause. S10 is reported as DROPPED.
- Area X uses one priced read of the UHF group (D20) instead of separate prices per signal.
- Appendix C statistics not produced: energy-weighted recall, precision, FNR and AUROC (the label is not the objective); decision flip rate; feedback settling time; decision time and throughput (v2 measurements apply, not re-measured); retraining frequency; the CPU-cost sweep (0.02 to 0.20 dollars per core-hour). What is produced: gap closed, regret, seed SD, risk-weighted cost and the dollar projection (docs/BUSINESS_SCORECARD_V3.md).
- S11 and S12 use static champions and a static ML\*, so their points repeat the S1 points (D22). They are kept as pre-registered.
- Some bootstrap intervals are strongly skewed (S2 hybrid upper bound 4.31%, S2-low 7.10%). The cause is replicates in which one router misses a low-label target and is charged cost 1.0. The verdicts do not depend on the upper bound.
- In scorecard table 1, "gap closed" above 1 in S7 is an artefact. The budget-mode points measure error, not cost, so the gap-closed formula is not meaningful there.
- Exact diagonalisation is cheaper than UHF in this benchmark, and the quantum cost is a model. Every cost and dollar figure is a projection.

## 7. Authorship

All implementation code was written by local Qwen or by Sonnet after two failed Qwen attempts; DECISIONS.md D18 to D24 and the commit messages name the author of each commit. Specifications, tests, configs, the freeze and this report were written by the orchestrator (author: none). opus-reviewer reviews: wave 1 APPROVE (D18), three REQUEST_CHANGES rounds (D21 to D23), fourth review APPROVE (D24).
