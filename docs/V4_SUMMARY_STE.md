# AIRO-Q: summary of the work (versions 1 to 4)

Status: 19 November 2026, before the v4 design freeze. No held-out v4 data exists.

This document uses ASD-STE100 Simplified Technical English. Descriptive sentences have a maximum of 25 words. Each paragraph has one topic. The text uses the active voice and simple tenses. The vocabulary is the STE vocabulary plus the technical names and technical verbs in section 1. Each technical word has one meaning in this document.

## 1. Technical words

These words are technical names. They are not in the STE dictionary. This document uses them with these meanings only.

| Word | Meaning |
|---|---|
| region | A small group of lattice sites (3 to 6 sites) from a material. The router makes one decision for each region. |
| base | One material structure. A base has many regions. The statistics resample bases, not regions. |
| router | A rule that decides, for each region, "compute on the quantum computer" or "use the classical result". |
| route (verb) | To send a region to the quantum computer. |
| correlation energy (E_c) | The energy error of the classical (UHF) result for a region. A large E_c means that the region needs the quantum computer. |
| cost (c) | The quantum cost of a region, in circuit executions (column `quantum_cost`). |
| matched-error cost | The cost fraction of a router at a fixed total error (section 4). This is the main metric. |
| span program (SP) | A Boolean formula over threshold bits, with a quantum algorithm that evaluates it. The SP router routes a region when the formula is true. |
| bit | A threshold on one signal, for example "M/c > 0.3". |
| primary bit | The bit whose threshold changes along the operating curve. It gives the ranking of the router. |
| side bit | A bit with a threshold from a short fixed list. It changes the decision only in some regions. |
| signal | A number for each region that a bit or an ML model reads. |
| ML score | A signal that a trained machine-learning model makes. |
| oracle | A new source of signals for the SP (for example the SDP bound). Each oracle has a viability gate. |
| gate | A pre-registered test on development data. An oracle that fails its gate is dropped. |
| Adv± | The general adversary bound of a Boolean function. It is the quantum query count of an optimal SP. |
| W(P) | The witness size of a span program P. It is the query count of that program. W(P) ≥ Adv±. |
| ML* | The strongest cost-aware ML comparator for a test, selected by a fixed rule. |
| development data (Dev) | Data that the project uses to build, tune and select. |
| held-out data (HO) | New data with new seeds. The project makes it after the freeze and uses it one time. |
| freeze | One commit that fixes all champions, comparators, grids, prices, seeds and code. Nothing changes after it. |
| bootstrap | A statistical method that resamples bases 10,000 times to get intervals and p-values. |
| Holm | A correction of p-values for several tests at the same time. |
| UHF, MP2, ED | Classical methods: unrestricted Hartree-Fock, second-order perturbation theory, exact diagonalization. ED gives the true labels. |
| Krylov | A small subspace method. Its energy E_K is never below the true ground-state energy. |
| SDP | A semidefinite program on the two-particle density matrix (PQG conditions). Its energy is never above the true ground-state energy. |

## 2. The goal

The user gave this definition: "a fully implemented AIRO-Q would mean having a span program that beats the machine learning model in efficiency (better predicts which regions get computed where)."

The project tests this definition with a pre-registered rule. The SP router must have a lower matched-error cost than the strongest cost-aware ML router. The test uses new held-out data. A documented negative result is a valid result. The project must not change a rule after it sees held-out data.

## 3. History before version 4

Versions 1, 2 and 3 are closed. Each version gave a negative result. The reports are docs/FINAL_REPORT_V3.md and the earlier reports.

In version 3, the best SP routers read the ML score as their primary bit. These routers were approximately equal to the ML router or slightly worse. The physics-only SP routers were clearly worse. A cost-aware ML ranking was the strongest router in all areas.

Version 4 adds new oracles (new physics signals), new tests and stronger comparators. The plan is in spec/GOAL_V4.md and spec/ACCEPTANCE_V4.md. The user approved the plan before the work started.

## 4. Method

### 4.1 Data and seeds

| Data set | Use | Seed | Size |
|---|---|---|---|
| Dev-core | Development, tests T1 to T4 | 20261007 | 15,816 regions |
| Dev-C4 | Development, test T5 (coupled regions) | 20261221 | 7,695 regions, 39,187 pairs |
| HO4-core | Held-out, T1 to T4 | 20261301 | 1,000 bases (not built) |
| HO4-C | Held-out, T5 | 20261302 | 300 bases (not built) |

The ML models use five seeds, 20261007 to 20261011. Each result is the mean over the five seeds. The bootstrap uses seed 778 and 10,000 replicates.

### 4.2 Labels and cost

The true label of a region is its correlation energy E_c from ED (the frozen oracle D1). A region is "critical" when E_c per site is more than 0.07. The cost of a region is its quantum cost in circuit executions. A phase-estimation probe has a cost of 16·⌈4π·λ₁/(0.07·n·3)⌉ executions.

### 4.3 Main metric

The error of a routing is the sum of E_c over the regions that the router does not route, divided by the number of atoms. The cost fraction is the routed cost plus all probe charges, divided by the total cost. Each router has an operating curve with 17 points (the eps grid of configs/v3.yaml). The metric is the cost fraction at a fixed error, by interpolation on this curve.

The error targets are:
- A4: 0.005, 0.010, 0.020 and 0.030 eV per atom.
- A2: 0.010 and 0.020.
- R3 (T5 only): 10%, 20% and 40% of the all-classical error.

A target that a router cannot reach gets cost 1.0. A point is void when no routing can reach it, or when the test has fewer than 30 bases.

### 4.4 Fairness rules

- Every signal that an SP reads is also an input of the ML comparators.
- Each probe price applies to both sides.
- The project never makes the ML comparators weaker.

### 4.5 Tests

| Test | Question | Win rule (summary) |
|---|---|---|
| T1 | Matched-error cost at A4. Is the SP cheaper than ML*? | v3 rule (below) |
| T2 | Primitive queries at matched cost. Does the SP need fewer queries? | point rule, 3 of 4 points, Holm |
| T3 | Verifiability price. How much does an exhaustively checkable SP cost? | upper 95% bound of the price ≤ 1.5%, Holm |
| T4 | Total cost with priced probes at A2 and three price pairs | v3 rule |
| T5 | Coupled regions at R3 | v3 rule |

The v3 rule has three conditions. All three must be true for a WIN:
1. The SP is cheaper than ML* at most non-void points.
2. The mean relative difference has a two-sided bootstrap p-value that passes Holm at level 0.05.
3. No point has a 95% interval that is fully above zero.

The result is LOSS when the 95% interval of the mean difference is fully above zero. It is VOID when fewer than half of the points are non-void. All other results are TIE.

The T2 point rule compares the SP with each comparator that uses the same or fewer queries. The SP wins the point when each such comparator costs more than 1.005 times the SP cost. T2 is a "query model only" test.

The T3 price π is the relative cost difference between the best checkable SP and the strongest ML router at error 0.010. A checkable SP has 6 bits or fewer, reads no ML score and is checked on all 64 inputs.

### 4.6 Comparators

| Name | Description |
|---|---|
| CU1 to CU3 | Cost-unaware routers |
| CAS | Cost-aware router on structure features only |
| CA5H+, CA5R+ | Cost-aware gradient-boosting and random-forest routers with stacked features (v3) |
| CA6+ | A non-negative linear stack of three v3 scores (four parameters) |
| CA5H+4, CA6+4 | The v3 routers with the eight v4 features |
| CA-ALL4 | CA5H+4 with all v4 SP signals (k6, ub7, lb, ub, mid) as features |
| CA-ACQ4 | A router that buys a probe tier only when the tier reduces its cost by more than the tier price |
| CA-NB4 | A coupled-region ML router that ranks a region with its neighbours (T5) |
| ML-k | Gradient boosting on the best k primitive inputs, k = 1 to 12, by forward selection (T2) |
| ML-tree-b | A decision tree with b ≤ 6 bits; its quantum count is Adv± (T2) |
| Oracle | The router that knows E_c. It shows the best possible cost. |

ML* for a test is the cost-aware member with the best mean metric that has no more tuned parameters than the champion. A stack counts four parameters. T3 uses no parameter limit.

### 4.7 Champion rule and freeze

The project selects one champion for each test on development data. The selection fits on Dev train rows, tunes on Dev validation rows and scores on Dev test rows. T1, T4 and T5 use the lowest mean metric. T2 uses the most points won, then the lowest query count. T3 uses the lowest cost at error 0.010. Ties go to fewer parameters.

The freeze commit fixes the champions, the comparators, the grids, the prices, the seeds and all code. DECISIONS.md records the commit as "FREEZE v4" with a development expectation for each test. The held-out data is made after the freeze. In the held-out run, the models fit and tune on Dev rows only, and every held-out row is a test row.

## 5. Oracles and gates

Each oracle had a viability gate on development data. The project built no router on an oracle before its gate passed.

| Oracle | Signal | Gate result | Status |
|---|---|---|---|
| O1 | Amplitude SP (soft bits) | Best variant (F3a) was +0.95% against CA6+ | DROPPED |
| O2 | Learned SP geometry (λ·W loss) | At λ = 0, best (F0) was +1.09% against CA6+; the gate needs 0.5% | DROPPED |
| O3 | Bond-graph signals (Kirchhoff, R_max) | Information gain ΔI ≤ 0.012 | DROPPED |
| O4 | Coupled region graph (T5) | Coupling share 0.734 | PASSED |
| O5 | Spectral probe (p₀, gap) | ΔI −0.061 for p₀ and +0.034 for the gap | DROPPED |
| O6 | Krylov must-route certificate | Fires on 21.3% of critical regions, 0 violations | PASSED |
| O7 | SDP lower bound on the energy | All 15,816 Dev regions: certifies 78.6% of non-critical regions, 0 violations | PASSED |
| O8 | Approximate SP with deferral | Deferral above 60% or no saving | DROPPED |
| O9 | Priced tier order | Order uhf, mp2, krylov, qpe passes | PASSED |
| O10 | Material screen (T2) | ML* uses 31 inputs, more than any SP count | PASSED |
| O11 | Feedback evidence | ΔI +0.029 | DROPPED |

The O7 SDP pass was the largest computation. The full solver needed 7.5 GB for each 6-site region. A spin-block version of the same bound needed 0.8 GB. It gave the same optimum and ran about seven times faster. The final pass used 17 to 18 processes and a memory-aware scheduler. The full Dev pass took about five hours.

## 6. Span programs that the project tested

### 6.1 Programs that read the ML score

The v3 F family (F0, F1, F3, F3a, F4, F5, F6k2, F6k3, F7, F8, F9, F11) reads the ML score r as the primary bit. The v4 programs T4a, T4b and T4c also read r. They add a Krylov certificate bit (T4a), an SDP safe-skip bit (T4b), or both (T4c).

On Dev-core, these programs cost 1.3% to 3% more than CA5H+4 (F6k3 is an outlier at +38%). The reason is clear. The ML router already reads all the side signals. The Boolean gates add no new information, and they make the ML ranking coarser. For this reason, the user decided that these programs are context rows only (D54).

### 6.2 Physics-only programs

V1 to V4 and F14 read only physics ratios: M/c (MP2 energy), spin contamination, g_spread, corr_index and t_ub/c. These programs cost 4.6% (F14) to 13% (V1) more than CA5H+4. A few thresholds on a few ratios carry much less information than a regressor with 31 inputs.

### 6.3 Bound programs (new, no ML score)

The project found a strong new signal in the O6 and O7 oracles. The Krylov energy gives a lower bound on E_c: LB = E_UHF − E_K. The SDP energy gives an upper bound: UB = E_UHF − e_SDP. Neither bound uses ML.

| Program | Formula | Dev cost against CA5H+4 (mean of A4) |
|---|---|---|
| B0 | [LB] | +8.6% (single signal) |
| B1 | [UB] | +1.28% |
| B2 | [MID], MID = (LB + UB)/2 | +1.11% |
| B6 | or(UB, and(UB′, M)) | +1.44% (+0.71% at error 0.010) |
| B7 | or(UB, and(UB′, or(M, I))) | +1.31% (+0.71% at error 0.010) |

On the same rows, CA-ALL4 is −0.4% and the Oracle is −0.75% against CA5H+4. The bound programs are much better than the physics-only programs. They are still slightly more expensive than the best ML router, which also reads the bounds.

### 6.4 Other SP routers

- O4 region-graph routers (T5): O4-cl costs 6.72% and O4-nb costs 9.00% more than CA-NB4 on Dev-C4.
- O2 learned-geometry programs: all eight candidates failed the O2 gate.
- O8 deferral programs: dropped at the gate.

## 7. Development results

| Test | Dev result | Expectation |
|---|---|---|
| T1 | Best non-ML SP (B2) is about +1.5% against CA-ALL4 | LOSS (about 90%) |
| T2 | With 2 or more queries for each ratio bit, the ML-k routers on the same signals are rivals | TIE (about 70%) |
| T3 | With F14, π = +4.24%. With B6 or B7, π is about +1.1% at error 0.010 | SUPPORTED possible (about 35%) |
| T4 | Best SP (T4b) +1.56% against CA-ACQ4; CA-ACQ4 buys the Krylov and SDP tiers | LOSS (about 85%) |
| T5 | O4-cl +6.72% against CA-NB4 | LOSS |

The classical probe tiers cost about 10⁻¹² of a quantum solve. For this reason, T4 gives approximately the same order as T1.

## 8. Decisions that changed the plan

The project records each decision in DECISIONS.md before it uses held-out data. The important decisions are:

- D42, D47: O7 passes. The SDP time table by region size is the frozen O7 price. A region with an SDP status other than "optimal" never certifies.
- D45, D50: O2 fails on five seeds and is dropped.
- D48: The ML comparators of T2 must read the same ratio signals as the SP.
- D52 (user decision): In T2, a bit on a ratio of stored values costs one query for each stored value it reads. Thus a bit on M/c costs 2 queries. This replaces the first count of 1 query for each bit.
- D52 (review fixes): The held-out run fits on Dev rows only. The T2 grid is the 17-point grid. T3 selects ML* at error 0.010. The rival test has a tolerance of 10⁻⁶.
- D54 (user decision): The champion pools contain only programs without an ML score bit. The bound programs B0, B1, B2, B6 and B7 are new candidates. The ML routers also get the bound signals.

## 9. Work process

The orchestrator (Opus) wrote the plans, the specifications, the tests and the job scripts. It did not write the library code. A local model (qwen3-coder:30b) wrote most library modules, one file and one test for each task. Sonnet wrote a task only after two failed Qwen attempts. Opus did one batched review for each wave.

Qwen passed about half of its tasks on the first attempt. The main failure modes were:
- files written into the main tree instead of the task worktree,
- extra files that the task did not permit,
- time-outs when the computer was fully loaded.

The gate scripts merged only tasks with status "pass".

The computer ran many jobs at the same time. A guard script commits a checkpoint every 30 minutes. It stops all jobs when the battery falls below 20%. Each job saves its results one unit at a time, so a stopped job continues from its last saved unit.

## 10. Work that remains

1. Merge the last fixes (the bound signals in acq4 and t4_dev, the READS table for the B programs).
2. Run the Dev evaluation again with the new candidates. Select the champions. Record "FREEZE v4" with the development expectations.
3. Get the user's approval to build HO4-core (seed 20261301, with about four hours of SDP time) and HO4-C (seed 20261302).
4. Run the held-out evaluation one time. Apply Holm. Write docs/FINAL_REPORT_V4.md and docs/BUSINESS_SCORECARD_V4.md.

## 11. Where to find the evidence

| Item | Location |
|---|---|
| Pre-registered rules | spec/GOAL_V4.md, spec/ACCEPTANCE_V4.md |
| Decisions | DECISIONS.md (D26 to D54) |
| Gate results | results/v4/gate_*.json |
| Development runs | results/v4/t1_dev, t2_dev, t4_dev, t5_dev, o2_dev |
| SDP bounds | data/v4/sdp_dev_full.csv |
| Evaluation driver | scripts/v4_eval_job.py, src/airoq/v4/ |
| Current state | STATE.md |
