# Span-program router postmortem (AIRO-QS "system D")

Purpose: everything Fable needs to learn from the previous span-program routing function: what it was, what it measured, where it fell short, and why.
Status of every number: marked [R] = recorded in `reference/airo-qs/results/default` (5 seeds), [N] = new diagnostic run for this kit on seed 20261007 only (script and raw output in `learning/evidence/`). A [N] number is one seed. It reproduced the recorded 5-seed numbers within about 0.003 (see section 2), but treat it as indicative, not conclusive.

Units used throughout. Error = sum of E_c over regions left to the cheap UHF solver, divided by total atoms (model-eV per atom). Cost = modelled quantum cost summed over routed regions, reported as a fraction of "route everything". "Cost at matched error" = the cost read off a router's own (test error, cost) curve at a fixed error target, by linear interpolation (`interp_cost_at_error`).

## 1. What the previous function was

Inputs per region: six continuous indicators, each cut into a bit by one threshold.

| bit | indicator | meaning | test AUROC for "critical" [R] |
|---|---|---|---|
| I | `spin_contamination` | UHF instability | 0.719 |
| P | calibrated random-forest probability (structure features) | ML says critical | 0.956 |
| C | `corr_index` = (U/W) * half-filling weight | strong correlation | 0.789 |
| S | `strain_absmax` | large strain | 0.535 |
| D | `cn_deficit_sum/n_sites + unlike_frac` | defects / disorder | 0.511 |
| U | RF tree-disagreement | ML uncertainty | 0.707 |

Decision: f = I OR P OR (C AND (S OR D OR U)). A region is sent to the quantum solver when f = 1. The span program for f (`span_program/routing_function.py`) accepts exactly when f = 1; this was verified on all 64 inputs and 205,608 rows (H5, zero mismatches). Six thresholds are chosen on the validation set by exhaustive search over a quantile grid (`enumerate_boolean_router`), picking the cheapest combination whose validation error is at most eps. Test data is used once.

Plain-English consequence of H5: the span program is a different way of writing f. It cannot make f more accurate. Any gain or loss against ML comes entirely from (a) which six indicators were chosen, (b) the form of f, (c) how the thresholds were tuned. The span program mechanism contributes only the exact-computation guarantee and, in principle, a quantum query speed-up for evaluating f (H6: not realised at this size; 14 quantum queries vs 6 classical for one region, crossover only for M >= 6 regions in parallel).

## 2. What was measured (and a reproduction check)

Cost fraction at matched test error, 5 seeds [R] (from the report), and one seed re-run [N]:

| target error | ML-only C [R] / [N] | D span program [R] / [N] | Oracle [R] / [N] |
|---|---|---|---|
| 0.010 | .581 / .579 | .571 / .571 | .517 / .517 |

Oracle ranks regions by true E_c / cost and is not realisable; it is the floor.

Hypothesis verdicts [R]: H1 (D cheaper than ML-only) not supported against ML-only, supported against B2 and D-noML. H2 (lower miss rate) not supported against ML-only (D FNR 3.2% vs 0.5%). H3 supported against C only. H4 supported but not attributable to the span-program gate. H5 exact. H6 crossover only at M = 6.

## 3. New findings (all [N], seed 20261007, test rows)

### 3.1 Where D beats ML-only, and where it loses
Cost fraction at matched test error:

| target error | ML-only C | D | difference (D minus C) |
|---|---|---|---|
| 0.005 | .7257 | .6959 | -0.030 (D cheaper) |
| 0.010 | .5792 | .5709 | -0.008 |
| 0.020 | .3806 | .3843 | +0.004 (D dearer) |
| 0.030 | .2398 | .2464 | +0.007 (D dearer) |

D helps only at tight error targets and hurts at loose ones. Averaging over targets hides this. Pre-register the full set of targets.

### 3.2 Most of the six bits do nothing
Re-tuning D with one bit forced off (test cost at matched validation eps 0.01, error 0.0116 for the full function):
- Dropping S, D or U: identical result at eps 0.005 and 0.010 (cost .5406 to .5408). The tuner puts these thresholds at infinity or at values that route nothing new. D-coarse and D-vote picked S = inf and D = inf.
- Dropping C: the C bit only fires on 2% of regions at the chosen point (threshold at the 98th percentile). It is a near-dead clause at eps 0.005 and 0.010. At eps 0.02 it fires on 54% and the gate-only regions (302) carry 31% critical rate and 13.7% of routed error, but total cost is not lower than P alone.
- The I bit is the only non-ML bit that matters. At eps 0.005 and 0.010 it sits at the lowest grid level (the 50th-percentile threshold, 0.0346) and fires on 51.8% of regions. It acts as a coarse "route half of everything with any spin contamination" net, not a precise indicator.
- Clause-only functions give the same story: P alone, I OR P, and P OR (C AND U) all land within 0.01 of each other.

Reason in plain English: P has AUROC 0.956 and Spearman 0.836 with the real per-site correlation energy. The other indicators rank regions far worse (Spearman: I 0.56, C 0.56, U 0.50, S 0.17, D 0.08) and are strongly correlated with P (P-C 0.70, P-U 0.64), so they add almost no new information once P is known. A threshold bit also throws away rank information: a region just under the threshold looks the same as a region with the lowest score.

### 3.3 The label is not the objective, so H2 (FNR) was the wrong test
The reported error counts all of E_c, not only E_c of regions labelled critical. In the test set only 52.5% of the total E_c sits in critical-labelled regions, and 31.8% of regions are within +-20% of the 0.07 eV tolerance. So a region labelled non-critical can still hold real error. At eps 0.010, the I-only clause routes 1116 regions of which only 20% are critical, yet they carry 41% of the routed error. D deliberately gave up critical recall (59 of 1307 critical regions missed, FNR 4.5%) to buy cost, while ML-only missed 7 (0.5%). The ML model P is trained on the label, so it spends its effort on the wrong target. Judge routers on error-vs-cost, and use FNR only as a diagnostic.

Where D missed critical regions (eps 0.010): Ni-Al 15%, Ti-Al 13%, Co-Al 7.7%, Fe-Al 6.3%, versus Fe-Cr 0.3%; 6-atom regions 7.9% versus about 3% for 3 and 4 atoms. The median P of D's misses was 0.34 (ML unsure), against 0.012 for the ML-only misses.

### 3.4 Biggest unused lever: cost-awareness
Region cost varies 8.9 times (min 2.5e6, median 8.5e6, max 2.2e7), and size alone explains only part of it. The ML-only router ranks by P and ignores cost. Ranking by predicted error per unit cost, e_hat * n_sites / cost, needs no span program and no thresholds. Cost fraction at matched test error:

| target error | ML-only C | D | ML cost-aware (e_hat/cost) | Oracle |
|---|---|---|---|---|
| 0.005 | .7257 | .6959 | .6524 | .6349 |
| 0.010 | .5792 | .5709 | .5327 | .5165 |
| 0.020 | .3806 | .3843 | .3543 | .3418 |
| 0.030 | .2398 | .2464 | .2181 | .2080 |

Share of the gap between ML-only C and the Oracle that each closes: at 0.010, D 13%, cost-aware ML 74%; at 0.005, D 33%, cost-aware ML 81%; at 0.020 and 0.030, D is negative, cost-aware ML 68%. (Gap share = (cost_C - cost_X) / (cost_C - cost_Oracle).) The same pattern appears in the recorded results: knapsack without the span-program gate (.534) is as good as the resource-aware span-program router (D-RA .537).

Consequence for the goal: "span program beats ML" depends entirely on which ML router is the comparator. Against the weak ML-only router (rank by P) D wins at tight targets. Against an ML router that is also cost-aware, the previous D loses by a wide margin.

### 3.5 Other observations
- Threshold fragility: moving one threshold by one grid step changes validation error by up to 0.005 (I bit) and 0.0016 (P bit), and test cost by up to 9 points. The chosen point is one of many near-ties in a lumpy grid. S, D, U neighbours change nothing.
- Validation-to-test error overshoot is about +0.001 for both D and ML-only, so no extra over-fitting of D was found in this seed (an earlier suspicion that D overfits validation more was checked and is not supported).
- A logistic regression stacking all six continuous indicators on validation gives cost .5555 at test error 0.0109 (target 0.010), so a continuous combination of the same signals is about as good as D; the threshold form is not the main loss.

## 4. Pitfalls to avoid (each with its evidence)

1. Weak comparator. ML-only was "rank by P". A cost-aware ML ranking beats the span-program router by 2.8 to 4.4 points of cost at matched error (3.4). Fix: pre-register the strongest ML comparator, with equal tuning freedom.
2. Tuning after seeing results. The finer P grid (`FINE_P`) was added after the first run showed D losing; the original run is kept in `results/default/coarse_grid_run`. The refinement is disclosed but it is exactly the kind of post-hoc change that invalidates a pre-registered test. Fix: freeze grids, criteria and comparators before any held-out run.
3. Reusing a burned test set. The existing test split has now been used by all earlier experiments and by section 3 of this document. Fix: generate a fresh held-out dataset with a new seed (`build_dataset.py` with a new config seed; about 2 to 3 hours on 2 cores) and do not open it until the design is frozen.
4. FNR as the success metric (3.3). Use error at matched cost.
5. Averaging over targets (3.1). D wins at tight error and loses at loose; report each.
6. Dead bits. S, D and U contributed nothing; do not add bits just to make the function larger (3.2).
7. Claiming the span program as the cause. H4's gain is not attributable to the gate. By H5 the span program equals a Boolean formula, so attribution must be made at the level of the routing function, with ablations (3.2).
8. The cost model is an assumption: VQE recovers only about 47% of E_c in calibration, and a two-qubit error near 1e-4 erases the benefit [R]. Cost fractions are not hardware predictions.
9. The "model-eV" system is a one-orbital Hubbard model on synthetic structures (500 base structures x 3 variants), not real materials. The 2025 demo claims (95% accuracy, 10-100x speed-up, quantum advantage) are hard-coded and unsupported; do not reuse them.
10. Library versions differ from `requirements.txt` (the original used Python 3.13, scikit-learn 1.9.1; the reproduction used Python 3.10, scikit-learn 1.7.2). Numbers agreed within about 0.003, but pin versions in the new workspace.

## 5. Opportunity analysis (hypotheses for Fable to test, not conclusions)

A. Cost-aware routing function. Build the span-program router so that its bits are derived from cost-aware scores (for example, a bit on e_hat/cost rather than on P). The Boolean combination of cost-aware bits may add information the single cost-aware ranking lacks. Unproven; the stacking result in 3.5 suggests the combination step adds little unless the bits carry new information.

B. Robustness under distribution shift. This is the only place the previous D looked better than ML-only [R]: leave-one-system-out at relative error target 0.1: D .750 vs ML-only C .808; temperature/vacancy shift at 0.1: D .693 vs C .730. Physical bits (I, C) do not depend on a trained model and degrade less. Caveat: at the loose target 0.4 the order flips under shift (D .372 vs C .364) and in LOSO D is still ahead (.415 vs .443), so the advantage is target-dependent here too. This is the most credible "span program beats ML" story; it needs a pre-registered shift test and an ML comparator that is also cost-aware.

C. Runtime feedback (the stated AIRO-Q idea, not implemented anywhere in `airo-qs`). Each routed region returns true E_c from the high-fidelity solver; use it to update thresholds online. A fair comparator is the same ML model retrained or recalibrated online on the same feedback. Both sides must see the same labels.

D. Bit-acquisition cost. The benchmark treats all indicators as free. If some bits are expensive (an ML ensemble, extra solver runs), evaluating f lazily with an optimal decision tree (`optimal_expected_cost` in `span_program/classical.py`) lowers decision cost. Check whether this matters at the modelled scale before building anything.

E. Honest negative exit. If A to C cannot beat the pre-registered strongest ML comparator, the correct deliverable is a documented negative result plus the best hybrid found (see GOAL.md).

## 6. Files
- `learning/evidence/pm_analysis.py` and `pm_out.json`: clause decomposition, bit ablations, misses, fragility, stacking (seed 20261007).
- `learning/evidence/pm2.py` and `pm2_out.json`: matched-error cost curves for C, D, D-vote, C+, Oracle and the cost-aware rankings.
- Run both from the root of a copy of `airo-qs/` with `PYTHONDONTWRITEBYTECODE=1`; pm2.py imports the setup block from pm_analysis.py (both must sit in the repo root).
