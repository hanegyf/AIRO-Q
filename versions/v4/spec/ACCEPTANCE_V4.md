# Acceptance criteria v4 (pre-registered)

Status: DRAFT 2026-11-18, waits for the user's approval. Derived from spec/GOAL_V4.md. For this run, read this file wherever CLAUDE.md says spec/ACCEPTANCE.md. After approval, a change before the freeze is logged in DECISIONS.md with its reason. After the freeze nothing in sections 2 to 11 changes. No comparator, target, grid, seed, price or tolerance changes after any held-out row has been seen.

## 1. User decisions carried over

- U1 to U4 (DECISIONS.md). Both cost-aware and cost-unaware ML routers appear in every table, and success is judged against the strongest cost-aware one. The ED oracle (D1) stays frozen, with function-level attribution. A positive result is wanted, but the criteria are never relaxed. The user is asked before every dataset build, every job over 30 minutes and every new dependency.
- Frozen from v2/v3 with no reason to change: the ED reference solver, UHF as the cheap solver, `quantum_cost_columns`, label tolerance 0.07 per site (`critical` = E_c_site > 0.07), the cluster bootstrap over `base_id`, the void-point rules (v3 D21), QWEN_SLOTS = 2.
- Cost numbers in this benchmark are projections. ED is cheaper than UHF here, and the quantum cost is a model (GOAL_V4 E6).

## 2. Data and seeds

| set | seed | config | size | use | status |
|---|---|---|---|---|---|
| Dev-core | 20261007 (existing) | configs/default.yaml + v4 augmentation pass | 15,816 regions, 500 bases | T1 to T4 fit, tune, select | augmentation needs approval (FEASIBILITY_V4) |
| Dev-C4 | 20261221 | configs/v4_c4.yaml: fragment sizes {3: 0.35, 4: 0.40, 5: 0.25}, 200 bases, plus region-pair solves | about 8,000 regions, about 15,000 pairs (estimate) | T5 fit, tune, select | build needs approval |
| HO4-core | 20261301 | default config, 1,000 bases, + v4 augmentation | about 32,000 regions | T1 to T4 held-out | after the freeze, needs approval |
| HO4-C | 20261302 | configs/v4_c4.yaml, 300 bases, + pair solves | about 12,000 regions | T5 held-out | after the freeze, needs approval |

- Spent or reserved and never used in v4: 20261113, 20261201, 20261202, 20261203. Existing held-out files are not read.
- ML seeds: 20261007, 20261008, 20261009, 20261010, 20261011 (5 retrainings, each with re-tuning). Stream order and subsamples derive from the ML seed.
- Bootstrap: paired cluster bootstrap over test `base_id`, 10,000 replicates, seed 778. Each held-out row is a test row; models are fitted and tuned on development rows only.
- Splits on development sets: the stored `split` column (train / val / test by base structure).

## 3. Metrics (common to all tests)

- Error of a routing Z (T1 to T4): Σ_{i∉Z} E_c,i / total atoms of the test rows (model-eV per atom). T5 adds the coupling term (section 8).
- Cost fraction: (Σ_{i∈Z} c_i + every probe charge) / Σ_i c_i, with c_i = `quantum_cost` (circuit executions). T4 states it in dollars as well (section 6).
- Point metric: cost fraction at matched error, interpolated on the router's frozen operating points (reference `interp_cost_at_error`). Operating grid: the 16-value eps grid of configs/v3.yaml (same for every router).
- Absolute error targets A4 = {0.005, 0.010, 0.020, 0.030}, A2 = {0.010, 0.020}. Relative targets R3 = {0.10, 0.20, 0.40} of the all-classical (coupled, for T5) test error.
- Unreachable target: cost 1.0. Void point: a target below the lowest error any routing can reach on the test rows, or fewer than 30 test base structures (v3 D21).
- Relative difference d_rel = (metric_champion − metric_comparator) / metric_comparator, as the mean over the 5 ML seeds; negative favours the champion.

## 4. Champion rule (one champion per test, development data, then frozen)

- Candidates of a test are span-program routers whose oracles passed their viability gate (section 9). Candidate formulas and bit definitions live in configs/v4_candidates.yaml (written in W2). Each formula is checked against an independent truth table on all 2^n inputs (zero mismatches) or the candidate is removed.
- Fit on development train rows, tune on development validation rows, score on development test rows, 5 seeds, under the test's protocol.
- T1, T4, T5: the lowest mean point metric over the test's points.
- T2: the most points won under the T2 point rule (section 8), then the lowest mean query count.
- T3: among exhaustively checkable SP routers (section 8), the lowest cost fraction at error 0.010.
- Ties (within 0.0005 of the metric, or equal point counts): fewer tuned parameters, then catalogue order.
- Freeze: champions, suite, grids, prices, seeds, code and report code go into one commit. That commit is recorded in DECISIONS.md ("FREEZE v4") with the development expectation for every test, before any held-out row exists.

## 5. Comparator suite (members can be added before the freeze, never removed)

- Carried from v3: CU1 to CU3; CA1, CA2, CA3, CA3A, CA4, CA5H, CA5R, CA6, CA5H+, CA5R+, CAS, CA-CONF, CA6+, CA-MAT, CA-ACQ and the feedback versions.
- New in v4:
  - CA5H+4 and CA6+4: CA5H+ and CA6+ with every v4 signal (sections 6 and 9) and every v4 bit as features. They are in the pool of every test.
  - ML-k (T2): an HGB regressor of E_c on k primitive inputs (section 7), ranked by prediction / c_i. The inputs are chosen by greedy forward selection on validation rows, by validation cost at error 0.010, for k = 1 to 12.
  - ML-tree-b (T2, T3): a cost-aware decision tree over threshold bits on primitive inputs, with b ≤ 6 distinct bits and depth ≤ 6, fitted on training rows with leaf values E_c / c_i. Its decision is a Boolean function of ≤ 6 bits, so its Adv± is computable.
  - CA-ACQ4 (T4): a cost-sensitive acquisition cascade over the T4 tiers with the same prices. At each tier an HGB model on the features read so far predicts E_c / c_i, and the next tier is read when its expected reduction in routing cost exceeds its price (estimated on validation rows). CA-ALL4 reads every tier and pays for all of them; CAS reads none.
  - CA-NB4 (T5): HGB with neighbour aggregates (sum, max and mean over adjacent regions of the features and of the out-of-fold predicted E_c), plus an HGB model of κ_ij on pair features. Selection is pair-aware greedy, maximising (removed E_c + removed κ) / c_i, with κ removed once both ends are selected. CA5H+ independent ranking is also in the T5 pool.
  - CA-ON4 (O11): the online ML that updates its threshold multiplier and its material-level features from the same solved regions, in the same stream order.
  - CA-DEF4 (O8): ML* with the same deferral split (ML decides inside the deferred set and outside it), so a deferral router is matched by a deferral ML.
- ML*_test(K): the cost-aware member of the test's pool with at most K tuned parameters that has the best mean test metric over the test's points on the held-out run (5 seeds), chosen mechanically after the run (v3 D2). Parameter counting as v3 D21: one per bit, one per score router, four for a stack, plus one for a feedback version.

## 6. Cost model of every probe (frozen at the freeze; units stated)

Dollar prices are a sweep: quantum price p_q ∈ {1e-5, 1e-4, 1e-3} dollars per circuit execution, CPU price p_c ∈ {0.02, 0.05, 0.20} dollars per core-hour. T4 uses three price pairs (p_c, p_q): P_lo = (0.02, 1e-3), P_mid = (0.05, 1e-4) and P_hi = (0.20, 1e-5). These are the lowest, middle and highest CPU-to-quantum price ratio. Classical work is converted at 1e10 flop per core-second (a fixed assumption, not a measurement).

| tier / probe | cost per region | units | assumptions |
|---|---|---|---|
| structure features | 0 | | read from geometry |
| UHF bundle (UHF energy, gaps, spin contamination, M needs it) | `uhf_flops` / 1e10 | core-seconds | stored flop count of the reference UHF |
| MP2 M | 2·n·N_a·N_b·V_a·V_b / 1e10, plus the UHF bundle | core-seconds | opposite-spin Hubbard MP2; V = n − N per spin |
| Krylov moments μ, σ², m₃ (O6) | (n⁵ + 2·(N_a·N_b·V_a·V_b)²) / 1e10, plus the UHF bundle | core-seconds | integral transform plus double-excitation sums |
| SDP bound (O7) | t_SDP(n): median Clarabel wall time by n, measured on development rows in W1 and frozen as a table | core-seconds | a measured table, not a formula; frozen before any held-out row |
| phase-estimation probe (O5) | c_PE = 16 · ⌈4π·λ₁ / (Δ_res · L_ref)⌉, with Δ_res = 0.07·n and L_ref = 3 | circuit executions | 16 repetitions; total evolution time 4π/Δ_res with Trotter step 1/λ₁; one execution of the 3-layer solver circuit counts as L_ref steps |
| full solve (routing) | c_i = `quantum_cost` | circuit executions | frozen v2 model |

- Probe-cost ratio = probe cost in dollars / (c_i · p_q), at P_mid unless stated.
- The phase-estimation probe returns the exact p₀ and the clipped gap Δ̃ = max(Δ, Δ_res) (GOAL_V4 E5).
- An idealised ED-based probe value is charged at the price of the probe it stands for, never at ED cost.

## 7. Primitive-query counting rule (T2; query model only)

- A primitive input is one stored descriptor or physics quantity of a region: a structure feature, a UHF output, M, the O3 graph signals, c_i itself, or a probe output. An ML score is not primitive. Reading a score costs every primitive input the model uses.
- A bit is a threshold on one primitive input, or on a fixed ratio of two primitive inputs with no learned parameter (for example M / c_i). Reading a bit queries its input or inputs.
- Classical count of a router: the number of distinct primitive inputs it reads for one region, with lazy reading in the best fixed order (mean over test rows).
- Quantum count:
  - For a router whose decision is a Boolean function g of b ≤ 6 bits, the count is Adv±(g), from `airo_qs/span_program/adversary.py` (CVXPY + Clarabel).
  - For the SP champion, the count is W(P) of its weight-optimised program (W(P) ≥ Adv±, with equality when the program is optimal). Both numbers are reported, and W(P) is the one counted.
  - For ML-k, the count is k (no quantum discount is claimed or denied).
  - For ML-tree-b, the count is Adv± of its Boolean function.
- Material level (O10): every count is multiplied by sqrt(M) for an OR over M regions, on both sides (GOAL_V4 E3). The k·M classical count is reported as context only.

## 8. Tests: points and win rules

The v3 rule (used where stated): per point d = metric(champion) − metric(ML*), mean of 5 seeds, paired cluster bootstrap. WIN needs all three of the following. (a) d < 0 at a strict majority of non-void points. (b) The area statistic (mean d_rel over non-void points) has a two-sided bootstrap p-value that passes Holm at family level 0.05 (section 10). (c) At no non-void point does the unadjusted 95% interval of d lie entirely above zero. LOSS: the unadjusted 95% interval of the area statistic lies entirely above zero. VOID: fewer than half the points are non-void. TIE: everything else.

- **T1 matched-error cost.** Data: HO4-core. Points: A4 (4). Pool: the full suite including CA5H+4, CA6+4 and CA-DEF4. Rule: v3.
- **T2 primitive-query Pareto.** Data: HO4-core. Points: A4 (4). Comparators: ML-k (k = 1 to 12), ML-tree-b (b ≤ 6), and ML* counted with all its primitive inputs.
  - Point rule. The point is won if every comparator member m with Q_m ≤ Q_SP is more expensive than the champion by more than τ = 0.5%. The point estimate must satisfy C_m(e) > 1.005 · C_SP(e), and the point p-value is the largest, over those members, of the one-sided bootstrap p for H0: (C_m − C_SP)/C_SP ≤ 0.005.
  - If no member has Q_m ≤ Q_SP, the point is won with p = 0 for that point. In both cases the champion's own cost at e must reach the target (not 1.0).
  - WIN: (a) the point is won at ≥ 3 of the 4 points; (b) the area p-value is the largest point p over the won points, and it passes Holm. Otherwise TIE; LOSS if some member with Q_m ≤ Q_SP is significantly cheaper than the champion at a strict majority of points. Labelled "query model only".
- **T3 verifiability price.** Data: HO4-core. Exhaustively checkable SP router: a span program over at most 6 bits as defined in section 7 (no ML score as a bit), checked on all 64 inputs. Every decision stores its positive or negative witness. Price π = d_rel(champion, ML*) at error 0.010, where ML* is the strongest cost-aware member with no parameter cap.
  - SUPPORTED: the one-sided upper 95% bootstrap bound of π is ≤ 1.5%, and the bootstrap p-value of H0: π ≥ 1.5% passes Holm. Otherwise NOT SUPPORTED.
  - π is also reported at 0.005, 0.020 and 0.030, and for the best ML-tree-b as context.
- **T4 priced-oracle total cost.** Data: HO4-core. Metric: total cost (routing plus every probe charge) as a fraction of route-everything at the same prices. Points: A2 × {P_lo, P_mid, P_hi} (6). Pool: CA-ACQ4, CA-ALL4, CAS, CA5H+4 paying for every tier it uses, and every suite member priced the same way. Rule: v3.
- **T5 coupled regions.** Data: HO4-C. Points: R3 (3) of the all-classical coupled error. Pool: CA-NB4, CA5H+ independent ranking, the suite members that apply. Rule: v3.
  - Fragments i and j are adjacent if at least one bond of the material's bond graph (same variant) joins them.
  - The pair model is built by `build_fragment_model` on the union of their atoms with every bond among them, with N_el = round(Σν) over the union. Its value is E_c(ij) = E_UHF(ij) − E_ED(ij), with the same UHF settings and sectors as the regions.
  - Δ_ij = E_c(ij) − E_c(i) − E_c(j), and κ_ij = max(Δ_ij, 0). The negative mass Σ min(Δ_ij, 0) is reported.
  - Error(Z) = [Σ_{i∉Z} E_c,i + Σ_{adjacent (i,j): i∉Z or j∉Z} κ_ij] / total atoms. Cost = Σ_{i∈Z} c_i: routing both ends is modelled as a joint solve at cost c_i + c_j, an assumption that holds for both sides.
  - Fragment sizes 3 to 5 keep every pair at ≤ 10 sites.

## 9. Viability gates (development data, before any router on that oracle is built)

- ΔI: CA5H+ fitted on Dev-core train rows (ML seed 20261007). Residual ρ = E_c/c − Ê_c/c on validation rows. ΔI = partial Spearman correlation of the signal with ρ, controlling for Ê_c/c (rank-based: Pearson correlation of the rank residuals after linear regression on rank(Ê_c/c)). The gate uses |ΔI| ≥ 0.10, and a 95% bootstrap interval over base_id is reported.
- Certificate coverage: the share of regions where the certificate fires, among critical regions (O6) or among non-critical regions (O7). Violations: certified regions whose true label contradicts the certificate. The count is over all Dev-core rows; any violation drops the certificate.
- Coupling share (O4): Σκ / (Σ E_c + Σκ) over all Dev-C4 regions and pairs.

| oracle | test(s) | gate (from appendix A) | computed in |
|---|---|---|---|
| O1 | T1 | development cost within 0.5% of CA6+ (mean d_rel over A4) | W2 |
| O2 | T1, T2 | at λ = 0, within 0.5% of CA6+ | W2 |
| O3 | T1 | ΔI ≥ 0.10 for at least one of the four signals (R_max and Kf, for c and J weights) | W1 |
| O4 | T5 | coupling share ≥ 0.10 | W1 |
| O5 | T4 | ΔI ≥ 0.10 (p₀ or Δ̃) and median probe-cost ratio ≤ 0.3 | W1 |
| O6 | T4 | fires on ≥ 20% of critical regions, 0 violations, probe-cost ratio ≤ 0.3 (also ΔI reported) | W1 |
| O7 | T1, T4 | coverage ≥ 10% of non-critical regions, 0 violations (dual objective minus margin 1e-4·n) | W1, on a 1,000-region stratified validation sample; on all Dev-core rows if it passes |
| O8 | T1, T4 | deferral rate in [10%, 60%] and decided regions cheaper than ML* on them | W2 |
| O9 | T4 | some tier costs ≥ 3x the tier below it (section 6 prices, median over regions) | W1 |
| O10 | T2 | ML* depends on k > W(f) primitive inputs (k = inputs with nonzero permutation importance on validation) | W2 |
| O11 | T1 | ΔI ≥ 0.10 for the feedback-evidence signal in stream order | W1 |

A test whose candidate oracles all fail is NOT TESTABLE, reported with the gate numbers. T3 needs no new oracle and is always testable.

## 10. Holm, attribution, leakage

- One Holm family over every test claim that meets its own pre-Holm conditions (T1, T4, T5: (a), (c) and a negative statistic; T2: (a); T3: upper bound ≤ 1.5%). Family level 0.05.
- Attribution for each WIN or SUPPORTED claim: a table-lookup ablation (same function, no span program) and removal of one ingredient at a time (each oracle signal, the function form, the read order, feedback). If the lookup ablation gives the same decisions, the gain is attributed to the oracle information, the function or the read order, not to the span-program mechanism.
- Leakage audit before the held-out evaluation is read (v3 S16 procedure). No shared `base_id` or structure hash is allowed. Near-duplicate regions (< 1e-6 in standardised feature space) are reported, and if removing them changes a verdict, the verdict without them is the one reported.

## 11. Budget, exits, business parameters, review

- Wave budget: 8 waves after approval. W1 viability, W2 oracle and SP modules, W3 comparators and harness, W4 development runs, champion selection and freeze, W5 held-out builds and one evaluation, W6 to W8 review fixes only.
- Two waves in a row without measurable progress: stop and report. Negative exit as GOAL_V4 section 6.
- Business parameters: the price sweep of section 6 and the risk penalty sweep {0, 1e3, 1e4, 1e5} dollars per miss (v3). Routers within 0.5% relative cost are called equivalent, and the simpler one (fewer parameters, fewer dependencies) is recommended; on a tie the ML router is recommended.
- Stop: every test has a verdict and opus-reviewer returns APPROVE in two consecutive waves.
