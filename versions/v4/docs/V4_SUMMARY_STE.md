# AIRO-Q: summary of the work (versions 1 to 4)

Status: 20 November 2026. The v4 design is frozen (commit f0fd7d7, tag v4-freeze). The held-out data sets are in production. No held-out result exists.

## 0. About this document

This document uses ASD-STE100 Simplified Technical English, with a small change to the vocabulary. These are the rules that the text obeys:

- A descriptive sentence has a maximum of 25 words. An instruction has a maximum of 20 words.
- A paragraph has one topic and a maximum of six sentences.
- The text uses the active voice and the simple tenses (present, past and future).
- Each word has one meaning. The text uses the same word for the same thing each time.
- The text uses articles ("the", "a") and does not use contractions, idioms or phrasal verbs.
- Numbers, units and formulas are written in full.

The change to the vocabulary: STE permits technical names and technical verbs that are necessary for a subject. Section 1 lists the technical words of this project. Each one has the meaning that section 1 gives and no other meaning. The core rules of STE do not change.

## 1. Technical words

| Word | Meaning in this document |
|---|---|
| region | A small group of lattice sites (3 to 6 sites) from a material. The router makes one decision for each region. |
| base | One material structure. A base has approximately 32 regions. The statistics resample bases, not regions. |
| router | A rule that gives each region one of two decisions: "compute on the quantum computer" or "use the classical result". |
| route (verb) | To send a region to the quantum computer. |
| correlation energy (E_c) | The energy error of the classical (UHF) result of a region. A region with a large E_c needs the quantum computer. |
| critical region | A region whose E_c per site is more than 0.07. |
| cost (c) | The quantum cost of a region, in circuit executions (column `quantum_cost`). |
| matched-error cost | The cost fraction of a router at a fixed total error (section 4.3). It is the main metric. |
| span program (SP) | A Boolean formula over threshold bits, with a quantum algorithm that calculates the formula. An SP router routes a region when the formula is true. |
| bit | A threshold on one signal, for example "M/c > 0.3". |
| primary bit | The bit whose threshold changes along the operating curve. It gives the order (ranking) of the regions. |
| side bit | A bit whose threshold comes from a short fixed list. It changes the decision for some regions only. |
| signal | A number for each region that a bit or an ML model reads. |
| ML score | A signal that a trained machine-learning model makes. |
| oracle | A new source of signals for an SP (for example, the SDP bound). |
| gate | A pre-registered test of an oracle on development data. The project drops an oracle that fails its gate. |
| Adv± | The general adversary bound of a Boolean function. It is the quantum query count of an optimal SP for that function. |
| W(P) | The witness size of a span program P. It is the query count of that program. W(P) is never less than Adv±. |
| query count (Q) | The number of stored values that a router reads for one region, in the T2 query model (section 4.5). |
| ML* | The strongest cost-aware ML comparator of a test. A fixed rule selects it. |
| development data (Dev) | Data that the project uses to build, tune and select. |
| held-out data (HO) | New data with new seeds. The project makes it after the freeze and uses it one time. |
| freeze | One commit that fixes all champions, comparators, grids, prices, seeds and code. Nothing changes after the freeze. |
| champion | The SP router that the champion rule selects for a test on development data. |
| bootstrap | A statistical method. It resamples the bases 10,000 times to calculate intervals and p-values. |
| Holm | A correction of p-values when the project makes several claims at the same time. |
| UHF, MP2, ED | Classical methods: unrestricted Hartree-Fock, second-order perturbation theory, and exact diagonalization. ED gives the true labels. |
| Krylov | A small subspace method. Its energy E_K is never below the true ground-state energy. |
| SDP | A semidefinite program on the two-particle density matrix (PQG conditions). Its energy e_SDP is never above the true ground-state energy. |
| LB, UB, MID | The Krylov lower bound on E_c (E_UHF − E_K), the SDP upper bound on E_c (E_UHF − e_SDP), and their mean. |

## 2. The goal

The user gave this definition: "a fully implemented AIRO-Q would mean having a span program that beats the machine learning model in efficiency (better predicts which regions get computed where)."

The project tests this definition with a pre-registered rule. The SP router must have a lower matched-error cost than the strongest cost-aware ML router. The test uses new held-out data. A documented negative result is a valid result. The project must not change a rule after it sees held-out data.

## 3. History before version 4

Versions 1, 2 and 3 are closed. Each version gave a negative result. The reports are docs/FINAL_REPORT_V3.md and the earlier reports.

In version 3, the best SP routers read the ML score as their primary bit. These routers were approximately equal to the ML router or slightly worse. The physics-only SP routers were clearly worse. A cost-aware ML ranking was the strongest router in all areas.

Version 4 adds new oracles, new tests and stronger comparators. The plan is in spec/GOAL_V4.md and spec/ACCEPTANCE_V4.md. The user approved the plan before the work started.

## 4. Method

### 4.1 Data and seeds

| Data set | Use | Seed | Size |
|---|---|---|---|
| Dev-core | Development for T1 to T4 | 20261007 | 500 bases, 15,816 regions |
| Dev-C4 | Development for T5 (coupled regions) | 20261221 | 200 bases, 7,695 regions, 39,187 pairs |
| HO4-core | Held-out for T1 to T4 | 20261301 | 1,000 bases (in production) |
| HO4-C | Held-out for T5 | 20261302 | 300 bases (in production) |

The ML models use five seeds, 20261007 to 20261011. Each result is the mean over the five seeds. The bootstrap uses seed 778 and 10,000 replicates.

### 4.2 Labels and cost

The true label of a region is its correlation energy E_c from ED. The project froze this oracle (D1) before it made any held-out data. The cost of a region is its quantum cost in circuit executions. A phase-estimation probe costs 16·⌈4π·λ₁/(0.07·n·3)⌉ executions.

### 4.3 Main metric

The error of a set of decisions is the sum of E_c over the regions that the router does not route. The project divides this sum by the number of atoms. The cost fraction is the routed cost plus all probe charges, divided by the total cost. Each router has an operating curve with 17 points (the eps grid of configs/v3.yaml). The metric is the cost fraction at a fixed error, by linear interpolation on this curve.

The error targets are:

- A4: 0.005, 0.010, 0.020 and 0.030 eV per atom.
- A2: 0.010 and 0.020.
- R3 (T5 only): 10%, 20% and 40% of the all-classical error.

A target that a router cannot reach gets cost 1.0. A point is void when no set of decisions can reach it, or when the test has fewer than 30 bases.

### 4.4 Fairness rules

- Every signal that an SP reads is also an input of the ML comparators.
- Each probe price applies to the SP and to the ML routers.
- The project never makes the ML comparators weaker.

### 4.5 Tests

| Test | Question | Points |
|---|---|---|
| T1 | Matched-error cost. Is the SP cheaper than ML*? | A4 |
| T2 | Primitive queries. At the same cost, does the SP read fewer stored values? | A4 |
| T3 | Verifiability price. How much more does an exhaustively checkable SP cost? | error 0.010 |
| T4 | Total cost with priced probes | A2 × 3 price pairs |
| T5 | Coupled regions | R3 |

T1, T4 and T5 use the v3 rule. All three conditions must be true for a WIN:

1. The SP is cheaper than ML* at most of the non-void points.
2. The mean relative difference has a two-sided bootstrap p-value that passes Holm at level 0.05.
3. No point has a 95% interval that is fully above zero.

The result is LOSS when the 95% interval of the mean difference is fully above zero. It is VOID when fewer than half of the points are non-void. All other results are TIE.

T2 compares the SP with each comparator whose query count is the same or lower. The SP wins a point when each such comparator costs more than 1.005 times the SP cost. A WIN needs 3 of 4 points and a Holm pass. T2 is a "query model only" test.

T3 calculates the price π: the relative cost difference between the champion and the strongest ML router, with no parameter limit, at error 0.010. A checkable SP has 6 bits or fewer, reads no ML score, and is checked on all 64 inputs. The result is SUPPORTED when the upper 95% bootstrap bound of π is 1.5% or less and the p-value passes Holm.

### 4.6 Query counting (T2)

A bit reads its stored columns. The user decided this rule (D52). Thus a bit on M/c reads 2 columns, and a bit on UB = (E_UHF − e_SDP)/c reads 3 columns.

| Router | Query count |
|---|---|
| SP | W(P) × the largest number of columns of one of its bits |
| ML-k | The number of different columns of its k inputs, plus the cost column |
| ML-1:f | The columns of the input f, plus the cost column |
| ML-tree-b | Adv± of its Boolean function × the largest number of columns of one of its bits |

### 4.7 Comparators

| Name | Description |
|---|---|
| CU1 to CU3 | Cost-unaware routers |
| CAS | A cost-aware router on structure features only |
| CA5H+, CA5R+ | Cost-aware gradient-boosting and random-forest routers with stacked features (v3) |
| CA6+ | A non-negative linear stack of three v3 scores (four parameters) |
| CA5H+4, CA6+4 | The v3 routers with the eight v4 features |
| CA-ALL4 | CA5H+4 with all SP signals as features: k6, ub7, LB, UB, MID and the raw bounds |
| CA-ACQ4 | A router that buys a probe tier only when the tier reduces its cost by more than the tier price |
| CA-NB4 | A coupled-region ML router that ranks a region together with its neighbours (T5) |
| ML-k | Gradient boosting on the best k inputs, k = 1 to 12, by forward selection (T2) |
| ML-1:f | Gradient boosting on one input f, for every candidate input (T2) |
| ML-tree-b | A decision tree with 6 bits or fewer (T2) |
| Oracle | The router that knows E_c. It shows the lowest possible cost. |

ML* of a test is the cost-aware member with the best mean metric and no more tuned parameters than the champion. A stack counts four parameters. T3 uses no parameter limit.

### 4.8 Champion rule and freeze

The project selects one champion for each test on development data. The selection fits on the Dev train rows, tunes on the Dev validation rows, and scores on the Dev test rows.

- T1, T4 and T5: the lowest mean metric.
- T2: the most points won, then the lowest query count.
- T3: the lowest cost at error 0.010.
- Ties (within 0.0005): fewer parameters, then the catalogue order.

In the held-out run, the models fit and tune on the Dev rows only. Every held-out row is a test row.

## 5. Oracles and gates

Each oracle had a viability gate on development data. The project built no router on an oracle before its gate passed.

| Oracle | Signal | Gate result | Status |
|---|---|---|---|
| O1 | Amplitude SP (soft bits) | The best variant (F3a) was +0.95% against CA6+ | DROPPED |
| O2 | Learned SP geometry (λ·W loss) | At λ = 0, the best (F0) was +1.09% against CA6+; the gate needs 0.5% | DROPPED |
| O3 | Bond-graph signals (Kirchhoff index, R_max) | Information gain ΔI of 0.012 or less | DROPPED |
| O4 | Coupled region graph (T5) | Coupling share 0.734 | PASSED |
| O5 | Spectral probe (p₀, gap) | ΔI −0.061 for p₀ and +0.034 for the gap | DROPPED |
| O6 | Krylov must-route certificate | Fires on 21.3% of critical regions, 0 violations | PASSED |
| O7 | SDP lower bound on the energy | All 15,816 Dev regions: certifies 78.6% of the non-critical regions, 0 violations | PASSED |
| O8 | Approximate SP with deferral | Deferral above 60%, or no saving | DROPPED |
| O9 | Priced tier order | The order UHF, MP2, Krylov, phase estimation passes | PASSED |
| O10 | Material screen (T2) | ML* uses 31 inputs, more than any SP count | PASSED |
| O11 | Feedback evidence | ΔI +0.029 | DROPPED |

The O7 SDP pass was the largest computation. The full solver needed 7.5 GB for each 6-site region. A spin-block form of the same bound needed 0.8 GB and gave the same optimum. The full Dev pass used 17 processes and took approximately five hours.

## 6. Span programs that the project tested

### 6.1 Programs that read the ML score

The v3 F family reads the ML score r as the primary bit. The family has 12 programs: F0, F1, F3, F3a, F4, F5, F6k2, F6k3, F7, F8, F9 and F11. The v4 programs T4a, T4b and T4c also read r. They add a Krylov certificate bit (T4a), an SDP safe-skip bit (T4b), or both (T4c).

On Dev-core, these programs cost 1.3% to 3% more than CA5H+4. F6k3 is an outlier at +38%. The reason is clear: the ML router already reads all the side signals. The Boolean gates add no new information, and they make the ML order coarser.

The user decided that these programs cannot be champions (D54). They stay in the runs as context rows.

### 6.2 Physics-only programs

V1 to V4 and F14 read only physics ratios: M/c (the MP2 energy), the spin contamination, g_spread, corr_index and t_ub/c. These programs cost 4.6% (F14) to 13% (V1) more than CA5H+4. A few thresholds on a few ratios carry much less information than a regressor with 31 inputs.

### 6.3 Bound programs

The project found a strong new signal in the O6 and O7 oracles. The Krylov energy gives a lower bound on E_c, and the SDP energy gives an upper bound. Neither bound uses ML.

| Program | Formula | Dev cost against CA5H+4 (mean of A4) |
|---|---|---|
| B0 | [LB] | +8.6% |
| B1 | [UB] | +1.28% |
| B2 | [MID] | +1.11% |
| B6 | or(UB, and(UB′, M)) | +1.44% (+0.71% at error 0.010) |
| B7 | or(UB, and(UB′, or(M, I))) | +1.31% (+0.71% at error 0.010) |

On the same rows, CA-ALL4 is −0.4% and the Oracle is −0.75% against CA5H+4. The bound programs are much better than the physics-only programs. They are still more expensive than the best ML router, because that router also reads the bounds.

### 6.4 Other SP routers

- O4 region-graph routers (T5): O4-cl costs 6.72% more and O4-nb costs 9.00% more than CA-NB4 on Dev-C4.
- O2 learned-geometry programs: all eight candidates failed the O2 gate.
- O8 deferral programs: dropped at the gate.

## 7. Fairness corrections before the freeze

Three development runs showed a T2 WIN. Each WIN came from a gap in the ML comparators. The project closed each gap before the freeze. Each correction only adds ML candidates or charges the ML routers in the same way as the SP.

| Step | Problem | Correction |
|---|---|---|
| D48 | The ML comparators did not have the ratio signals of the SP. | ML-k and ML-tree-b also read the ratio signals. |
| D55 | The ML routers had UB only as UB/c. They predict E_c and then divide by c, so they could not recover E_c. Also, the SP paid for c and the ML routers did not. | The ML routers also read the raw bounds. Every ML count includes the cost column. |
| D56 | With columns counted, no ML-k model read 2 columns or fewer. Thus V1 (Q = 2) met only weak trees. | The family ML-1:f adds one model for each single input, so each query budget has an ML rival. |

After these corrections, ML-1 on the raw UB bound costs the same as B1, and no SP wins a T2 point on development data.

## 8. Development results at the freeze

| Test | Champion | Comparator | Dev result | Held-out expectation |
|---|---|---|---|---|
| T1 | B1 [UB] | CA-ALL4 | LOSS, +1.74% (95% interval 1.46% to 2.09%) | LOSS, approximately 90% |
| T2 | V1 | ML-1, ML-k, trees | LOSS, 0 of 4 points | LOSS or TIE |
| T3 | B6 | CA-ALL4 | SUPPORTED: π = +1.13%, upper bound 1.42%, p = 0.018 | SUPPORTED, approximately 35% |
| T4 | B2 [MID] | CA-ACQ4 | LOSS, +1.57% | LOSS, approximately 85% |
| T5 | O4-cl | CA-NB4 | LOSS, +6.72% | LOSS |

The T3 development result is optimistic. The project selected B6 as the best of 10 candidates on the same Dev test rows. For this reason, the held-out probability is lower than the development result suggests.

The classical probe tiers cost approximately 10⁻¹² of a quantum solve. Thus T4 gives approximately the same order of routers as T1.

## 8a. Held-out results (the final verdicts)

The project built two new data sets after the freeze. HO4-core has 32,026 regions from 1,000 bases. HO4-C has 11,733 regions from 300 bases, with 60,255 region pairs. The models were fitted and tuned on the Dev rows only. The evaluation ran one time.

| Test | Champion | Comparator | Held-out result | Status |
|---|---|---|---|---|
| T1 | B1 [UB] | CA-ALL4 | +1.63% (95% interval 1.48% to 1.73%), 0 of 4 points | LOSS |
| T2 | V1 | ML-1, ML-k, trees | 0 of 4 points | LOSS |
| T3 | B6 | CA-ALL4 | π = +0.89%, upper bound 0.99%, Holm p = 0.0001 | SUPPORTED |
| T4 | B2 [MID] | CA-ACQ4 | +1.47% (95% interval 1.34% to 1.59%) | LOSS |
| T5 | O4-cl | CA-NB4 | +6.71% (95% interval 5.33% to 8.18%) | LOSS |

No test gives a WIN. Thus the result of version 4 is a documented negative result. The span program does not beat the strongest cost-aware ML router.

T3 is SUPPORTED. The best checkable span program (B6) costs only 0.89% more than the ML router at error 0.010. This is the price of a router that gives a certificate for each decision. It is not a win.

The held-out results are almost the same as the development results (a difference of 0.25 percentage points or less). The T3 result is better than the expectation of approximately 35%.

During the SDP pass, the Clarabel solver failed on one region (b0705v0, fragment 7). The user approved a retry with the SCS solver for that region only (D60). SCS gave the status "optimal_inaccurate". Thus, by the frozen rule, that region has no bound.

## 9. Reviews

An independent reviewer (Opus) examined the evaluation code two times before the freeze.

The first review found four blockers, and the project corrected all of them (D52):
- The held-out run fitted the models on held-out rows.
- The T5 results had operating grids of different lengths.
- The T2 rival test had no tolerance.
- The T2 grid had 16 values in place of 17.

The second review found one blocker (D57). The development and held-out builds both number their materials and bases from zero. The project now gives the held-out rows their own identifiers, and the code makes sure that the two sets do not share an identifier.

Before the freeze, the full test suite ran on the frozen code: 332 tests passed, and pytest gave exit code 0.

## 10. Work process

The orchestrator (Opus) wrote the plans, the specifications, the tests and the job scripts. It did not write the library code. A local model (qwen3-coder:30b) wrote most library modules, one file and one test for each task. Sonnet wrote a task only after two Qwen attempts failed. Opus did one batched review for each wave.

Qwen passed approximately half of its tasks on the first attempt. These were the main failure modes:
- files written into the main tree in place of the task worktree
- extra files that the task did not permit (for example test_import.py or CHANGES.md)
- time-outs when the computer was fully loaded

The gate scripts merged only tasks with the status "pass".

The computer ran many jobs at the same time. A guard script commits a checkpoint every 30 minutes. It stops all jobs when the battery charge falls below 20%. Each job saves its results one unit at a time, so a stopped job continues from its last saved unit.

## 11. Work that remains

1. Attribution for the T3 claim (ACCEPTANCE_V4 section 10): remove one ingredient at a time and measure the change. This step needs the approval of the user.
2. Report the near-duplicate regions between the Dev and held-out sets.
3. Do the price sweep and the risk sweep for the business scorecard.
4. Get an independent review of the final reports.

## 12. Where to find the evidence

| Item | Location |
|---|---|
| Pre-registered rules | spec/GOAL_V4.md, spec/ACCEPTANCE_V4.md |
| Decisions and the freeze record | DECISIONS.md (D26 to D61, "## FREEZE v4") |
| Gate results | results/v4/gate_*.json |
| Development runs | results/v4/t1_dev, t2_dev, t4_dev, t5_dev, o2_dev, eval_dev |
| Development verdicts and champions | results/v4/eval_dev/verdicts.json, champions.json |
| SDP bounds | data/v4/sdp_dev_full.csv |
| Evaluation driver | scripts/v4_eval_job.py, src/airoq/v4/ |
| Held-out verdicts | results/v4/eval_ho/verdicts.json, docs/FINAL_REPORT_V4.md, docs/BUSINESS_SCORECARD_V4.md |
| Held-out build | scripts/v4_build_ho.sh |
| Current state | STATE.md |
