# Decisions

## User decisions (final, from spec/GOAL.md section 4)
- U1 Comparator: SP* is tested against cost-unaware and cost-aware ML routers; both appear in every table; success is judged against the strongest cost-aware one.
- U2 Oracle and attribution: the orchestrator chooses the oracle, quantum-chemistry solvers allowed, and freezes it before held-out data exists. The gain is treated as equivalent across oracles. Attribution is function-level.
- U3 Outcome: a positive result is wanted; criteria are never relaxed; a negative result is reported honestly with the best hybrid; escalate with evidence if stuck.
- U4 Held-out data is generated after the design freeze, after asking the user (about 2 to 3 hours).

## D1 Oracle: exact diagonalisation of the fragment Hubbard model (FROZEN 2026-11-13, wave 0)

Options considered for the solver that gives the true region energy:

| option | fidelity | cost per region | consistency with cheap solver and cost model | new dependency | verdict |
|---|---|---|---|---|---|
| A. Exact diagonalisation (ED) of the one-orbital Hubbard-type model, reference `simulation/exact.py` | exact for the model; E_c >= 0 to round-off | about 7 ms (110 s for 15,816 regions) | same Hamiltonian as UHF and as the 2n-qubit cost model | none | chosen |
| B. DMRG on the same model | equal to ED at 3 to 6 sites | slower than ED at this size | same | yes (tensor-network library) | rejected: no gain |
| C. Ab initio CCSD(T) or CASCI on 3 to 6 transition-metal atoms (PySCF) | real chemistry, but single-reference coupled cluster is unreliable for open-shell 3d clusters | minutes to hours per region; about 30,000 regions needed | breaks the pipeline: the cheap solver, features and qubit cost model would all need replacing (hundreds of qubits per region) | yes (pyscf) | rejected: infeasible in the 2 to 3 hour data budget and changes the benchmark |
| D. ED of a multi-orbital model | higher model fidelity | up to 24 qubits per region, far slower | needs a new Hamiltonian, UHF and cost model, none tested | none | rejected: untested physics, no comparison with earlier results |
| E. Simulated VQE (3-layer HVA) energy as the label | recovers about 47% of E_c, optimiser-dependent | seconds per region | consistent | qiskit | rejected: noisy labels |

Justification: ED gives noise-free labels for exactly the Hamiltonian that the cheap solver and the cost model use, the code is tested, a fresh dataset builds within the stated budget, and results stay comparable with the postmortem. The user treats the gain as equivalent across oracles, so fidelity to real materials is not what decides; label exactness and feasibility are. Known limit, to be stated in the final report: the system is a model, not a real alloy.

Frozen with it: reference UHF as the cheap solver, reference `quantum_cost_columns` as the cost model, label tolerance 0.07 (diagnostic only).

## D2 Comparator suite and ML* rule (approved 2026-11-13)
Suite CU1 to CU3, CA1 to CA6 and feedback versions (spec/ACCEPTANCE.md section 4). ML* is the cost-aware member with the lowest mean held-out cost over the four targets. Rejected: naming ML* in advance from development data, because a different member could then be stronger on held-out data and the claim "beats the strongest" would be false. Rejected: leaving out the stacked score CA6, because that is the weak-comparator pitfall of the postmortem.

## D3 Held-out design (approved 2026-11-13)
Seed 20261113, same config, all rows test, models fitted on development data. Rejected: splitting the fresh set into train, validation and test, because it shrinks the test set to a quarter and gives no cleaner separation.

## D4 QWEN_SLOTS
QWEN_SLOTS = 2 (measured 2026-11-13 with `python3 scripts/bench_parallel.py --levels 1 2 3 4`). Aggregate tokens per second at N = 1, 2, 3, 4: 40.7, 54.2, 47.5, 54.1; no failures. N = 2 is the smallest level within 90% of the best aggregate speed, and levels above it only queue (slowest request 9.5 s at N = 2 against 18.9 s at N = 4). Raw rows: .orchestration/results/bench_parallel.json.

## D5 Environment (approved 2026-11-13)
The system Python is 3.14.10 with no numpy, pandas, scikit-learn, ase or pytest. Proposal: create `.venv` in the workspace (ignored by git) and install the pinned reference requirements except qiskit, qiskit-aer, matplotlib, networkx and the notebook packages. No package outside reference/airo-qs/requirements.txt.

## D6 Routing of work and reviews
- Wave 1 review (opus-reviewer): APPROVE, no blocking finding. Deferred minor items: style clean-up of Qwen files, guard for cost_b = 0 in `paired_bootstrap`, a leakage test for `run_seed`.
- Reviewer note taken into the plan: the 5-seed average of the paired bootstrap belongs in the held-out driver (mean of the per-replicate relative difference over seeds, same bootstrap weights).
- w1-matched went to Sonnet after two Qwen failures. All other merged code is Qwen's. Orchestrator edits to code: a two-line fix in `dev_baseline.main` (seed list, rounding).

## D7 Evidence from development data that shapes the design (2026-11-13, one seed unless stated; scratch scripts, no claim)
- In-distribution, the best cost-aware ML rankings (CA2, direct regressors CA5) are within about 0.007 cost fraction of the unrealisable oracle ranking at every target (5-seed baseline: CA2 .643 .526 .351 .216, oracle .635 .517 .342 .208).
- Thermometer bits on an ML score combined with physics bits (I, I per cost, C) by AND/OR changed the cost by less than 0.001; validation tuning switches the physics clauses off.
- On unseen systems the pure ranking quality of ML scores stays better than the physics signals in all 10 systems (cost at relative target 0.2: CA2 .543, I per cost .626, oracle .522), and rank blends with physics signals are worse than ML alone.
- What fails on unseen systems is the transfer of validation-tuned thresholds (4 of 30 cells unreachable for CA2 and CA5). An online threshold multiplier removes that failure (mean cost at relative target 0.2 from .699 to .550) and costs about 0.001 to 0.003 in-distribution. It works as well without the true labels as with them, and it is equally available to ML rankings.
- Consequence: no information is available to a span-program router that an ML router with the same feedback lacks. Criteria 1 and 2 are therefore unlikely to be met; the build continues to the pre-registered held-out evaluation so that the result, positive or negative, is documented.

## D8 SP* design (to be frozen with the freeze commit)
- Signals: r = direct-regressor (HGB) predicted E_c / cost; q = all-features e_hat * n_sites / cost; i = spin_contamination * n_sites / cost.
- Bits: A = [r >= a], B = [r >= b] with b = a * ratio, Q = [q >= c], I = [i >= d]. Function f = A or (B and (Q or I)), read-once and monotone, span program built with the reference formula composition; decisions are read from the span program's acceptance table.
- Tuning: exhaustive grid on validation rows per eps (61 quantile levels for a plus "off", ratios 1, 0.9, 0.8, 0.65, 0.5, six levels plus "off" for c and for d).
- Feedback (SP*-F, the headline candidate): all four thresholds are multiplied by a common factor lam, updated after each material from the calibrated predicted unrouted error (src/airoq/feedback/stream.py), step eta = 0.035, prior mass m0 = 20 * mean validation prediction.
- eta was selected from {0, 0.01, 0.02, 0.035, 0.05, 0.07, 0.1} by leave-one-system-out emulation on train and validation rows only (lowest mean cost over the three relative targets: 0.671, 0.552, 0.365). The same eta and m0 are used by every feedback comparator.
- K_SP = 5 (a, ratio, c, d, eta). Rejected: more bits (S, D, U were dead in the postmortem; C added nothing here), static OR with a physics bit (no gain on unseen systems).

## D9 Suite clarifications before the freeze
- CA5 has two members: CA5H (gradient boosting) and CA5R (random forest).
- CA6 is a non-negative linear stack w1 * r + w2 * q + w3 * i fitted on validation rows against E_c / cost (3 parameters, within K_SP).
- CA4-F: a knapsack with an online multiplier is a ratio threshold, which is CA2-F; CA4 is reported static and CA2-F stands for its feedback version.
- Feedback versions replace an "off" (infinite) threshold by 1.001 * the largest validation score so that the multiplier can act.
- Attribution ablation (a): for SP*'s tuned bits, the validation-optimal function among all 168 monotone Boolean functions of the four bits, evaluated by table lookup with no span program. Ablation (b) is CA6.

## D10 Wave 2 review (opus-reviewer): APPROVE, no blocking finding
Applied before the freeze: floating-point tolerance 1e-12 on the 0.010 allowance of criterion 1 (with a boundary test); CA4 uses 64 budget levels and a 20 s solver limit so its frontier is not coarser than the other comparators. Clarification of D9: in SP*-F only the thresholds a and b get the "off" replacement; an "off" Q or I bit stays removed (this can only disadvantage SP*). Deferred to the clean-up task: copied spec comments, blank-line style, stronger tests for decide.py and for "decisions come from the span program".
Orchestrator edits to code: these two one-line changes (criteria.py line 37, decide.py line 32).

## D11 Literature check on super-quadratic span-program speedups (2026-11-13, orchestrator web search; the workspace guard refused a research subagent)
- Any quantum query speedup can be written as a span program (general adversary bound), so "span program" does not limit the speedup; the function does.
- Total Boolean functions: proven randomized-versus-quantum gaps are polynomial (power 2.5 by cheat sheets, arXiv:1511.01937; cubic conditional on k-fold Forrelation in that paper). The functions are artificial (pointer functions, cheat sheets) and have no honest mapping to region routing.
- Promise problems: exponential gaps exist (welded trees in O(n) queries by multidimensional quantum walks, arXiv:2208.13492; Forrelation), but they need a structural promise that region data does not have.
- Natural candidates give at most quadratic gains: span programs built from a classical decision tree (cost about sqrt(G * T), arXiv:1905.13095, arXiv:2203.02968) and st-connectivity span programs (effective resistance and capacitance, arXiv:1804.10591).
- All of these reduce the number of signal reads. None changes which regions are routed, so none affects the approved metric (quantum solve cost at matched error). They matter only under a total-cost metric that prices reads.
- Proposed remaining method: an ML model that learns an adaptive read policy (a cost-sensitive decision tree over region signals), compared on read counts with the span program compiled from that same tree. Not started; needs the user's decision on the metric.

## D12 User decision 2026-11-13: two-part result, plus speed and hard-subset comparisons (ACCEPTANCE amendment 1)
The user chose to keep the approved routing test and add (a) a decision-cost test with a learned adaptive read policy against span-program read counts, (b) query count, wall-clock time and other speed measures, (c) accuracy on sharp transitions, barren-plateau-like regions and out of distribution. The user's permission to run without asking covers the held-out build after the freeze.
Development measurements (seed 20261007, scratch script, not a claim):
- Reads: the best lazy classical policy needs 1.06 to 1.36 signal reads per region (read-all is 3). Routed region fraction is 0.26 to 0.68. Quantum search needs 0.80 to 1.29 reads per region with ideal constants and 4.8 to 7.8 with compute and uncompute; break-even routed fraction is about 0.45 to 0.75 (ideal) and 0.013 to 0.021 (realistic). A quantum algorithm cannot output M independent decisions in fewer than about sqrt(M * K) reads, so the possible gain is set by the routed fraction, not by batch size.
- Wall clock per region: random-forest inference 45 us, gradient boosting 3.7 us, SP* table lookup 27 ns, ML threshold under 1 ns; cheap solver 22.4 ms, exact solver 7.0 ms. SP* reads ML scores, so its decision time includes ML inference; only a physics-only span program avoids it, and that one costs more quantum budget.
- Subsets at eps = 0.010 (unrouted energy share / routed cost share), SP vs CA6: label boundary .083/.863 vs .074/.875; instability onset .252/.558 vs .234/.580; correlation crossover .102/.732 vs .106/.725; hardest circuits .168/.582 vs .157/.595; ML-flat .671/.055 vs .652/.062. Differences are small and mostly follow the total cost each router spends.
- Out-of-distribution design attempts so far: physics OR-clauses (switched off by tuning), rank blends with physics signals (worse than ML in all 10 systems), online threshold feedback (large gain, equal for ML). Rejected: a feedback dead-band that keeps SP* static in-distribution; it would be given to the comparators as well and yields a tie, not a win.

## D13 Pre-freeze review (opus-reviewer, waves 3 and 4): REQUEST_CHANGES, two blocking findings, both accepted
- Blocking 1, provenance: outputs of different datasets could be mixed and the report did not check completeness. Fix task w5-provenance: required --out, dataset hash and commit stored in every run file, refusal to reuse a file from another dataset, completeness check (13 settings x 5 seeds, one hash).
- Blocking 2, amendment 1 not fully implemented: model size (B4), read counts for every listed router, solver reference times, all routers in the subsets, SP* against the strongest feedback comparator. Fix tasks w5-provenance (comparator, attribution statement) and w5-speedfix (the rest).
- Also accepted: the stacked router CA6 can be read lazily and is now credited for it (the earlier development verdict "SP* reads fewer signals than CA6" was overstated); quantum counts are compared like with like; timings run single-threaded for every model; subset intervals use seed-averaged bootstrap replicates; the speed report refuses a criteria report built from a different dataset.
- Clarifications logged: CA3A (p * e_hat * n / cost with the all-features model) is a suite member added before the freeze; the C2 subset uses spin contamination above 1e-6 as "positive"; the physics-only span program is an OR of two threshold bits evaluated directly; the 5-seed development results in results/dev_report.md and results/dev_speed.md were produced before these fixes and are superseded by a rerun at the freeze commit.
- The reviewer confirmed: held-out rows are only ever test rows, models are fitted on development train rows, routers tuned on development validation rows, ML* selection and criteria 1 to 3 are computed as pre-registered, and the development numbers are internally consistent.

## D14 Pre-freeze re-review (opus-reviewer): APPROVE
All eight findings of D13 confirmed fixed; development numbers consistent between the two reports. Non-blocking items applied before the freeze (orchestrator edits, three lines): the completeness check also refuses run files without provenance and run files from more than one commit; the solver reference times are labelled as coming from the earlier development build. Handled by procedure: the held-out run is started only from a clean working tree at the freeze commit (checked with `git status --porcelain -- src configs scripts`), and that check is recorded with the freeze. Left as is and stated in the report: the physics-only read count charges 2 reads when its first threshold is off; break-even fractions above 100% mean "any routed fraction"; the lazy count for the stacked router can be 0 reads while the span-program count is at least 1, which errs against SP*.

## FREEZE (2026-11-14)
- Code, configuration, comparator suite, SP* design, grids, seeds and report code are frozen at commit e65e582. This entry is the only change after it; the held-out run executes at the commit that adds this entry, which differs from e65e582 in DECISIONS.md only.
- Frozen: oracle = exact diagonalisation (D1); SP* = SP-F (D8, eta 0.035, K_SP = 5); suite = CU1 to CU3, CA1, CA2, CA3, CA3A, CA4, CA5H, CA5R, CA6 and the feedback versions (D2, D9); ML* rule = lowest mean held-out cost among names starting with "CA"; criteria 1 to 5 (ACCEPTANCE section 8); Parts B and C (ACCEPTANCE section 10).
- Reviews before the freeze: wave 1 APPROVE, wave 2 APPROVE, waves 3 and 4 REQUEST_CHANGES then APPROVE after fixes (D13, D14).
- Working tree checked clean for src, configs, scripts and tests before the held-out build.
- Held-out data: configs/heldout.yaml, seed 20261113, built once; evaluated once into results/heldout_eval. No held-out row has been generated or read before this entry.
- Development expectation recorded before seeing held-out data: criteria 1, 2 and 3 fail against ML*; SP-F beats the strongest cost-unaware router; Part B verdicts are "equal".

## D15 Final review (opus-reviewer) of the held-out run and the final report
- Integrity confirmed independently: no change under src, configs, scripts or tests between the freeze commit e65e582 and the run commit 6ea0847; all 65 run files carry the same dataset hash and commit; the held-out dataset shares no structure with the development dataset; the freeze entry precedes the dataset and results in time; criterion 1 and the criterion 2 intervals were recomputed with separate code and agree.
- First verdict REQUEST_CHANGES on the report's claims, all accepted: the unseen-system saving of 13% to 14% comes from the 1.0 rule for unreachable targets in two systems (Ni-Co, Ni-Fe), not from cheaper routing; "matches ML*" replaced by the measured significant loss; the win over the cost-unaware router is attributed to cost-awareness, which ML* has too; the wrong development expectation for Part B is stated; ablation (b) is reported; subset shares are flagged as not cost-matched; config file name, timezone, eps 0.006 and the solver-time ratio are corrected or disclosed; SHA-256 list of the run files recorded in results/heldout_eval.sha256.
- Negative-result exit of spec/GOAL.md applies: criteria 1, 2 and 3 fail on held-out data against ML* (CA5H). No criterion was relaxed.
- Follow-up to D15: after two rounds of wording corrections (commits b740560 and b370fb4) the final review verdict is APPROVE: held-out run intact, numbers match the result files, negative result stated plainly, criteria applied as pre-registered. Criterion 5 (APPROVE in two consecutive waves): the pre-freeze code review (D14) and this final review of run and report are both APPROVE.

# v3

## D16 v3 wave 0 plan (2026-11-15, DRAFT until the user approves spec/ACCEPTANCE_V3.md)
- Documents: spec/V3_CANDIDATES.md (appendices A to C, verbatim), spec/GOAL_V3.md, spec/ACCEPTANCE_V3.md, spec/FEASIBILITY_V3.md.
- Reused from v2 with no reason found to change: ED oracle (D1), UHF cheap solver, `quantum_cost_columns`, cluster bootstrap over base_id, ML seeds 20261007 to 20261011, QWEN_SLOTS = 2 (D4).
- Seeds. Spent: 20261113 (v2 held-out; file not read in v3). Development dataset seeds: 20261007 (existing), 20261121 (Dev-L, 7 to 8 atoms), 20261122 (Dev-C, coupled pairs). Held-out dataset seeds, none built: 20261201 (HO-core), 20261202 (HO-L), 20261203 (HO-C). Bootstrap seed 778, 10,000 replicates (1,000 replicates cannot resolve a Holm-adjusted p-value over about 40 claims).
- ML*_area is chosen mechanically on the held-out run among cost-aware members with at most the champion's number of tuned parameters (as D2). Rejected: naming ML* from development data.
- Added by the orchestrator to the 16 scenarios, for approval: areas X (priced signal reads), R (risk-weighted cost) and Q (query model), because "expensive bits", "guarantees" and "coherent access" from the structural fact have no scenario of their own in appendix B; sub-area S2-low (1 to 10% labels).
- Void-point rule added: a point the oracle ranking cannot reach does not count. Reason: in v2 the 1.0 rule for unreachable targets produced apparent savings of 13 to 14% that were not cheaper routing (D15).
- S10 coupling definition proposed in FEASIBILITY_V3 section 3; to be frozen before the Dev-C build. Drop rule: coupling share of error below 5%.
- Temple bound: not rigorous without a lower bound on the first excited energy; T uses the Anderson bound unless wave 1 finds one.
- A 6-structure timing pilot was refused by the workspace (dataset build without approval); build times in FEASIBILITY_V3 are estimates.
- No v3 freeze yet. No held-out row exists for any v3 seed.

## D17 Approval and wave 1 evidence (2026-11-15)
- The user approved spec/ACCEPTANCE_V3.md as drafted (areas X, R, Q and S2-low included), chose the business-parameter sweep, and approved a timing pilot.
- Pilot (throwaway seed 999001, scratch folder, 6 base structures, 6 processes): 192 regions of 3 to 6 atoms in 2.3 s; 124 regions with target size 7 to 8 (115 of them 7 or 8 atoms) in 2.2 s. UHF + ED builds are minutes at any planned size; no solver change is needed for S5.
- Bit V as written in appendix A (HVA L = 1 from the UHF determinant) gains nothing: 0.0000 of E_c on 8 of 8 random models under three optimiser settings; the UHF determinant is a stationary point of the one-layer ansatz, and a computational-basis start ends far above the UHF energy. L = 2 with 3 restarts recovers 30 to 90% of E_c but needs 435 to 600 energy evaluations, against 100 for a full solve in the cost model. Scratch runs, not a claim. Decision: `variational_gain` takes L as an argument; F2 and F15 are evaluated with L = 1 as written and with L = 2 as a logged variant (F2b, F15b), both charged per evaluation. Expectation: V is dead at L = 1 and too expensive at L = 2.
- L = 3 VQE (S9 solver) takes 1.5 to 2.0 s per region: about 25 minutes for the development set and about 50 minutes for HO-core on 20 processes. The HO-core part exceeds 30 minutes and needs the user's approval.
- src/airoq/bits/hva_np.py is a mechanical copy of the numpy parts of reference quantum/hva.py (qiskit parts left out); no new dependency. Author: none (reference code).

## D18 Wave 1 review (opus-reviewer): APPROVE, no blocking finding
- Confirmed independently: the Anderson bound held on 300 random cases against exact diagonalisation (dense h, U of either sign, every filling); the MP2 formula is the correct opposite-spin term; the conformal index is the standard one; uhfmult reproduces the reference UHF loop; hva_np.py is identical to the reference for the copied parts.
- Fixed after the review: the VQE signal now starts from the caller's own UHF orbitals (argument `start`) and leaves the random generator untouched; conformal_quantile returns -inf for alpha >= 1 and accepts lists; spec comments removed from anderson.py and uhfmult.py (orchestrator edit, comment lines only); tests widened (dense h, negative U, all fillings, ties).
- Left as is and noted: the mu grid [-12, 12] keeps the bound valid but can be loose outside it; MP2 uses a denominator floor of 1e-6; n_distinct counts runs that did not converge.
- Routing: Qwen passed 3 of 5 bit modules first time and 2 on retry, plus vqe1 edit and signals on retry; Sonnet escalations: v1b-conformal, v1-augment.

## D19 User decisions for the unattended run (2026-11-16)
- All waves may run without asking, including job J1, the long VQE jobs and the three held-out builds after the freeze (each built once, evaluated once, freeze recorded first).
- Edit only files inside this directory. Commit after every step; push main to GitHub after each wave only if the push works without a passphrase prompt (SSH batch mode), otherwise commit locally only.
- 20 processes allowed (the lid stays open). Safety measures chosen by the orchestrator: one BLAS thread per process, low priority (nice 10), no job that needs more than a few GB of memory, a timeout on every job.
- A systemd inhibitor lock (lid switch, power key, idle, sleep) is held by a background process of this session; no system file was changed. It ends when the session ends.

## D20 Job J1 result: new signals on the development set (2026-11-16, data/processed/dataset_default_aug.csv.gz, 15,816 rows)
- Rerun UHF reproduces the stored energy on every row (max difference 3.6e-15). Certificate checks, all rows: T 0 violations, V (L = 1) 0, V (L = 2) 0.
- T (Anderson upper bound on E_c): valid but loose. Median bound 1.11 against a median E_c of 0.25; the bound is at least 1.7 times E_c on 99% of rows; it certifies E_c per site below 0.07 on 0.47% of regions and below 0.02 on 0.006%. Expected certificate coverage is near zero. T stays in the candidates (F1, F9-type gates, F14, H15) so that the held-out numbers are measured, not assumed.
- V at L = 1: the gain is zero on every row (max 1.4e-13). F2 is therefore identical to F0 and the V clause of F15 never fires. Dropped as separate candidates; F15 is evaluated as H15 (ML ranking gated by T).
- V at L = 2: fires on 77% of rows and recovers a median 32% of E_c, but needs at least 121 energy evaluations (median 438) against 100 for a full solve in the cost model. Reading V on a region always costs more than routing it, so any router that reads V is dominated by the same router that routes the region instead. F2b and F15b are dropped by this dominance argument; the numbers are reported.
- Rank correlation with E_c (Spearman, raw / per cost): M 0.79 / 0.83, V2 0.74 / 0.80, G spread 0.71 / 0.72, spin contamination 0.63 / 0.70, G count 0.54 / 0.68, T bound 0.42 / 0.64. M is the strongest physics signal so far (the v1 ML probability had 0.84).
- Area X clarification (before the freeze): there is one priced read, the UHF run. M, G, T, spin contamination and every ML score that uses UHF features become available with that one read; structure-only scores are free. The acceptance text listed them as separate reads; they are not separate computations.
- Suite clarification: the acquisition cascade CA-ACQ, the material screen CA-MAT and the hybrids are expressed in the same formula machinery as the span-program candidates (configs/v3_candidates.yaml, field `class`). ML-plus regressors (CA5H+, CA5R+) get every new signal and the material aggregates as features. CA-PSF, F10 and F12 are pending.

## D21 Development run 1 and the wave 2-3 review (2026-11-16): REQUEST_CHANGES, fix wave before any freeze
Development run 1 (250 cell-seed files, results/v3/dev, report results/v3/dev_report.md, produced before the fixes below; not a claim): no area is a win. Span-program champions lose by 0.3% to 2.5% in most areas (7.8% in S8); hybrid champions are within 0.2% of ML* in every area except S8 and X; S9 is void. At 1% labels the physics-only program F14 (no trained model) costs 0.555 / 0.381 at errors 0.010 / 0.020, against 0.537 / 0.493 for CA5H+, 0.538 / 0.361 for CA6+, 0.569 / 0.391 for CA5H and 0.600 / 0.418 for CU3.

Review (opus-reviewer, two parallel passes). Blocking findings, all accepted:
- The ML-plus regressors did not get every signal the bits read (base HGB and RF predictions, their disagreement, the structure-only prediction). Fix: these four are added as plus features, out-of-fold on the training rows (tasks f7, f8).
- ML* and the champions were ranked by a median-normalised score instead of the pre-registered plain mean. Fix: plain mean over non-void points (f3). The WIN test uses a Holm-adjusted p strictly below 0.05.
- The "fewer than 30 test base structures" void rule was missing, and "the oracle cannot reach the target" was judged from a validation-tuned oracle. Fix: a cell with fewer than 30 test bases is void; a target is void when it is below the lowest error any routing can reach on the test rows (f1, f2). In mean mode the bootstrap uses the same non-void cells as the estimate (f4).
- The leakage audit used a signature that is not a structure identity. Fix: a per-material hash of the feature rows (f9). The audit is run for train against validation and for development against each held-out set; if it finds duplicates, the areas are also evaluated on a test file without them and that verdict is the one reported.
- Result files could be reused across commits or datasets. Fix: a file with other provenance is refused; the report refuses mixed files; the hash covers both test files (f10, f11). Candidate formulas are checked against their span programs at load time.
Other accepted changes: S6 test rows bounded above (vacancies <= 6%) (f5); CA-CONF has no feedback version because its score can be negative (f6); CA-ACQ and H13 read the own-region model r, so that the lazy charge is correct (catalogue).

Deviations from the approved text, recorded before the freeze (none was made after seeing held-out data; there is none):
- Operating grids: cells with relative targets or an offset (S3 to S6, S9, S14, S15) tune on the absolute grid plus 13 fractions of the validation all-classical error; S7 tunes on 0.0005 to 0.003 plus 8 fractions between 0.80 and 0.99, because its targets lie outside the standard grid. Same grid for every router.
- S13: the depth-based test cost is rescaled to the same total as the original cost; only the relative cost of regions changes. Without it every router missed every target (unit mismatch).
- S14: a region over the hardware limit has its label set to zero and stays routable; routing it costs budget and removes no error. This applies to every router alike. A hard mask was not built.
- S12: multiplicative label noise can make a feedback label negative (about 2% at SD 0.5); both sides see the same labels.
- Area X: one priced read (D20); CA4 and the feedback versions are not run there.
- F8: "neighbours" are the regions of the same material, and the neighbour bit has its own threshold. F9: the screen is a threshold on the material's predicted error per atom. F6: unweighted k-of-4 votes (weights change the witness size, not the function).
- Parameter counts: one per bit of a formula, one per score router, four for the stack CA6+, plus one for a feedback version. The conformal offset is fitted on validation rows and not counted, for either side.
- Tie-break of the champion rule: fewer parameters, then catalogue order.
- The bootstrap divides by the fixed ML* point metric, not the resampled one.
- Not built, reported as DROPPED: S10 (coupled regions; needs a non-additive objective that the per-region harness cannot express, not built within the wave budget), F10, F12 and its ML counterpart CA-PSF. F2 and the V clause of F15: D20.

## D22 Development run 2 and the re-review (2026-11-16)
Development run 2 (commit f21cd76, 250 files, results/v3/dev_report.md, champions results/v3/champions_dev.json), produced after the D21 fixes: no area is a win. Span-program champions lose by 0.4% to 3.0% (7.8% in S8). Hybrid champions lose by 0.16% to 0.5% in S1, S2, S2-low, S11, S12, S13 and X, lose by 7.1% in S8, and tie in S4, S5, S7 and S14. S3, S6 and S15 are void on development data (fewer than 30 test base structures per cell); S9 is void (7 of 12 targets below the lowest reachable error). The hybrid's 10-of-10 points in S2 of run 1 disappeared once the ML-plus regressors received every signal the bits read.

Re-review (opus-reviewer): all blocking findings of D21 confirmed fixed; REQUEST_CHANGES for a second set, all accepted:
- The planned held-out command (`--only` champions and `--keep`) would have removed ML-class routers from the ML* pool. Fix: run_v3 always keeps the ML-class candidates (f13); the final report refuses a result set in which a suite member is missing (f15). The held-out run uses `--only` with the champions and no `--keep`.
- Provenance: the hash now covers the development file as well, and run_v3 refuses to start from a working tree with uncommitted changes to tracked files (f13).
- The leakage audit had no driver. Fix: experiments/audit_v3.py runs it for train against validation and for development against each held-out set and writes a test file without near-duplicates when any are found (f14). If duplicates are found, the areas are evaluated on that file too and that verdict is the one reported (stricter than the approved text, which asks for this only when a verdict changes).
- Scorecard (area R): the interval covered only the last cell, and R used the cost ML* instead of the ML router with the lowest risk-weighted cost. Fix in the scorecard spec (v3-scorecard2): mean over all cells; ML*_R chosen per penalty by the risk metric among ML routers with at most the champion's parameter count; the same win rule (verdict function) and one Holm family over the main areas and the R rows; 10,000 replicates.

Further deviations recorded before the freeze:
- R is evaluated per source area (S1, S3, S6) and per penalty, not as one 10-point area. Its bootstrap resamples stream blocks of 50 materials (the unit of a miss), not base structures. The penalty is converted with the middle price (1e-4 dollars per execution); the other prices are a sensitivity table.
- Q is a table of read counts with a per-fraction label "lower" or "higher" against one classical read per region for a single-score ML router. It is labelled "query model only", carries no WIN verdict, and the same amplitude-amplified search applies to an ML threshold.
- Business figures carry no miss term; misses are in the R table.
- Appendix C statistics that are not produced: energy-weighted recall, precision, FNR and AUROC (the label is not the objective, postmortem 3.3); decision flip rate; feedback settling time; decision time and throughput (v2 measurements are quoted, not re-measured); retraining frequency. They are listed as not measured in the report.
- S11 and S12 with static champions and a static ML* reproduce the S1 points; they are kept as pre-registered and counted (this only enlarges the Holm family).

## D23 Third review (opus-reviewer, 2026-11-16): REQUEST_CHANGES, third fix set, all accepted
The reviewer confirmed the five D22 findings fixed, no held-out leakage, and that the planned held-out procedure handles feedback champions, S5 and S2-low correctly and cannot reuse development files. New findings and fixes:
- One Holm family: the scorecard now applies the joint correction (main areas and R rows) and sets the final status of the main areas as well (g6). The status in the scorecard JSON is the one that counts; report_v3 on its own corrects over the main areas only.
- The R verdict uses the void points of its source area (g6); the R comparator pool includes the cost-unaware routers (g6).
- The v2 stack CA6 (r, CA2 score, spin contamination) and its feedback version were missing from the v3 suite. Added (g1), counted with four parameters (g2), and required by the suite check together with every feedback version (g3).
- The final report refuses a result set in which an area of the champion list has no files, an area has no champions, or a cell has other than 5 seeds (g3).
- The clean-tree check also covers untracked files under src, configs and scripts (g4). The audit exits with status 1 on a failure and writes the de-duplicated file whenever near-duplicate regions exist (g5).
- Recorded, not changed: the recommendation rule gives the ML router on a tie; the 0.5% equivalence margin of the approved text is not used separately (a tie is any result that is neither a win nor a loss).
Authorship of the third fix set: Qwen g3, g4, g5; Sonnet g1, g2, g6 (each after two Qwen failures). Development run 3 follows because the router set changed.

## D24 Development run 3 and the fourth review (2026-11-16): APPROVE
- Development run 3 (code commit ecd5ecd, suite with CA6): results/v3/dev (250 files), results/v3/dev_report.md, results/v3/champions_dev.json. No WIN in any area. SP champions: LOSS by 0.4% to 3.0% (7.8% in S8). Hybrid champions: LOSS by 0.16% to 0.50% in S1, S2, S2-low, S11, S12, S13, X and by 7.1% in S8; TIE in S4, S5, S7, S14. S3, S6, S15 are void on development data (fewer than 30 test base structures), S9 is void (targets below the reachable error).
- Fourth review (opus-reviewer): APPROVE, no blocking finding; all eight D23 findings confirmed fixed. Notes taken into the freeze entry: the de-duplication procedure; a test joins the Holm family only if its area statistic is also negative (conditions (a) and (c) of the win rule and statistic < 0); the D23 wording on the de-duplicated file is corrected above. Not fixed (recorded): scorecard main has no test; seed values are not asserted by a test.

## FREEZE v3 (2026-11-16)
Recorded before any v3 held-out row exists (data/processed holds no file of seed 20261201 or 20261202).
- Code: the tree of this commit; source code identical to commit ecd5ecd (development run 3). Nothing under src, configs, scripts or tests changes after this entry.
- Champions: results/v3/champions.json (copy of champions_dev.json). S1 F11/H11; S2 and S2-low F3a/H4; S3 F11-F/H4-F; S4 F3a/H4; S5 F6k2/H15; S6 F4/H4; S7 F11/H11; S8 F3a/H11; S9 F3a/H11; S11 and S12 F11/H4; S13, S14, S15 F11/H11; X F13/H13. R uses the champions of its source areas S1, S3, S6; Q uses those of S7.
- Suite: every ML member in configs/v3_candidates.yaml and evalx3/routers.py (CU1 to CU3, CA1, CA2, CA3, CA3A, CA4, CA5H, CA5R, CA6, CA5H+, CA5R+, CAS, CA-CONF, CA6+, CA-MAT, CA-ACQ, feedback versions). Dropped before the freeze: S10, F10, F12, CA-PSF, CA-NB, F2, F2b, the V clause (D20).
- Grids, targets, tolerances: configs/v3.yaml and spec/ACCEPTANCE_V3.md sections 2, 5, 6. ML seeds 20261007 to 20261011, bootstrap seed 778, 10,000 replicates.
- Held-out data: HO-core seed 20261201 (configs/v3_ho_core.yaml, 1,000 base structures), HO-L seed 20261202 (configs/v3_ho_L.yaml, 300 base structures). Each is evaluated once, into results/v3/heldout.
- Leakage audit: shared structures > 0 stops the run. Near-duplicate regions with no shared structure: the audit writes de-duplicated files, the evaluation is repeated on them in a separate output directory, and if a verdict differs the de-duplicated verdict is reported (ACCEPTANCE_V3 section 8).
- Development expectation: no WIN in any area. LOSS for every SP champion; LOSS or TIE for every hybrid champion (D24 table). S3, S6, S15 have no development estimate. Expected overall outcome: a documented negative result.
- File hashes (sha256, first 16 hex):
  22e1a54cb3e80aed  results/v3/champions.json
  be487f2b3470c2da  configs/v3.yaml
  4c3f4940b0e3d4d3  configs/v3_candidates.yaml
  73a51dc1e763d3eb  configs/v3_ho_core.yaml
  96a04f00632ca8be  configs/v3_ho_L.yaml

## D25 Held-out evaluation and final review (2026-11-17)
- Held-out builds HO-core (seed 20261201, 32,155 regions) and HO-L (seed 20261202, 6,197 regions) after the freeze; audit PASS (no shared structure, no region within 1e-6). One run at commit 2b43623, source identical to the freeze 5c37d38.
- Outcome: documented negative result. No WIN in any area. The Holm family has two members (R, S3 and S6 hybrid at penalty 1e5, Holm p 0.553 and 0.784), both TIE. SP champions LOSS in every non-void area; hybrids TIE in S5, S6, S15, LOSS elsewhere; S9 VOID; S10 DROPPED; Q gives a query-model-only read advantage at 1% and 2% that applies equally to the ML score. The result matches the development expectation of the freeze.
- Final review (opus-reviewer): REQUEST_CHANGES on the documents only (the Holm family statement, the S8 claim about CU1, the R recommendations and interpretation, the Q headline, and minor points); procedure approved. Fixed in 30f2634 and 6d63106; re-review APPROVE. With the D24 APPROVE this is two consecutive waves that end in APPROVE, so the stop condition is met.
- Deliverables: docs/FINAL_REPORT_V3.md, docs/BUSINESS_SCORECARD_V3.md, results/v3/final_report.*, results/v3/scorecard.*, results/v3/pareto.svg, results/v3/audit_heldout.json. Not pushed (the remote needs the user's SSH passphrase).

## D26 v4 wave 0 plan (2026-11-18, DRAFT until the user approves spec/ACCEPTANCE_V4.md)
- Documents: spec/V4_CANDIDATES.md (appendices A and B, verbatim), spec/GOAL_V4.md, spec/ACCEPTANCE_V4.md, spec/FEASIBILITY_V4.md.
- Seeds. Never used in v4: 20261113, 20261201, 20261202, 20261203. Development: Dev-core 20261007 (existing, augmentation only), Dev-C4 20261221. Held-out, none built: HO4-core 20261301, HO4-C 20261302. ML seeds 20261007 to 20261011. Bootstrap seed 778, 10,000 replicates. No v4 held-out row exists.
- Errata to appendix A recorded before any data (GOAL_V4 section 7):
  - E1: E_K ≥ E₀ (Rayleigh–Ritz), so O6 is a must-route certificate.
  - E2: O3 citations corrected. Negative witness = effective capacitance is Jarret, Jeffery, Kimmel and Piedrafita 2018.
  - E3: sqrt(M) applies to ML too, so k·M does not decide T2.
  - E4: O7 safe-skip uses the dual objective minus a margin of 1e-4·n.
  - E5: the O5 probe is idealised by ED values.
  - E6: classical tiers cost ≤ 1.2e-9 of a full solve, and the phase-estimation probe a median 5.7e-4 (dataset-column estimate).
  - E7: the O1, O2 and O8 gates need a minimal router.
- Comparator additions for fairness: CA5H+4 and CA6+4 (all v4 signals), ML-k, ML-tree-b (Adv± countable), CA-ACQ4 and CA-ALL4 (same tiers and prices), CA-NB4 (neighbour aggregates, κ model, pair-aware greedy), CA-ON4 (online), CA-DEF4 (deferral). Rejected: counting ML-k at k·M in T2 (unfair, E3); letting ML scores be bits in T3 (not exhaustively checkable).
- T5 definition: κ_ij = max(E_c(ij) − E_c(i) − E_c(j), 0) over bonded fragment pairs, with fragment sizes 3 to 5 so that every pair has ≤ 10 sites. The joint solve costs c_i + c_j. Rejected: the v3 disjoint-matching objective, because the launch prompt defines a boundary term for every adjacent pair.
- Rejected: reusing the v3 held-out files as development data (forbidden by scope). Rejected: a GPU library (new dependency; HGB on CPU suffices at this size).
- cvxpy 1.9.3 with Clarabel and SCS is installed in .venv; torch and networkx are not.

## D27 Approval and unattended run (2026-11-18)
- The user approved spec/ACCEPTANCE_V4.md as drafted and asked for all jobs to be queued to finish within about 7 hours while they sleep. Read as: the run continues unattended through the waves, and jobs J1 to J6 of FEASIBILITY_V4 are approved. J5 and J6 (held-out builds) run only after the FREEZE v4 entry is committed, and each held-out set is evaluated once. Every other rule is unchanged: Qwen first, Sonnet only after two Qwen failures, merge only on pass, local commits only.
- Configs written before any v4 data: configs/v4_c4dev.yaml (seed 20261221, 200 bases, fragment sizes 3 to 5), configs/v4_ho_c4.yaml (seed 20261302, 300 bases), configs/v4_ho_core.yaml (seed 20261301, 1,000 bases).
- The PQG formulas for O7 (Q, G, partial trace, energy) were checked against exact RDMs from a Jordan–Wigner Fock-space ground state before specification: maximum difference 7e-16.

## D28 User directive on speed (2026-11-18, overnight) and what it changes
- The user asked to maximise the number of waves, the number of parallel Qwen tasks, and use of the CPU and GPU (laptop stays open).
- Qwen parallelism stays at 2. The Ollama service is configured by root (/etc/systemd/system/ollama.service.d/environment.conf: OLLAMA_NUM_PARALLEL=2, flash attention, q8_0 KV cache, 16k context per slot). Changing it needs the user's password, which is not available. D4 measured no aggregate gain above 2 slots (54.2 tok/s at N = 2, 54.1 at N = 4). The GPU is at about 98% use with 6.4 of 8 GB taken by the model, so it is already saturated. Not done: raising QWEN_SLOTS on the client side, because the server would only queue the extra requests and lose its prompt cache.
- What is done instead: the queue is always kept full (specs written ahead of their dependencies, dispatched when the dependency merges); specs are near-code; Sonnet escalation right after the second Qwen failure; data jobs run on 20 processes at nice 19.
- Qwen failure pattern so far: most failures are scope violations (a stray test_*.py file) with otherwise passing code. Specs now forbid using Write on any other file.

## D29 W1 evidence so far (2026-11-18, development data, no held-out data exists)
- Dev-C4 (seed 20261221, configs/v4_c4dev.yaml): 7,695 regions, 200 bases, sizes 3/4/5 = 2,819/3,067/1,809, build 25 s. Pair solves: 39,187 bonded pairs, all ≤ 10 sites, mean 0.28 s per pair, minimum E_c(pair) −5e-14 (round-off), data/v4/pairs_v4_c4dev.csv.gz.
- O4 gate: coupling share Σκ / (ΣE_c + Σκ) = 0.734 ≥ 0.10. PASS. Σκ = 4,444, ΣE_c = 1,611, negative Δ mass −1,035, Δ > 0 on 66.7% of pairs, median |Δ| / (E_c,i + E_c,j) = 0.225. Note: each region sits in about 10 bonded pairs, so Σκ exceeds ΣE_c. This is the pre-registered definition (a term for every adjacent pair), not a partition of a total material energy; the report will state it.

## D30 Memory event and stop (2026-11-18, overnight)
- Claude Code stopped four background commands because the system ran critically low on memory: the systemd inhibitor lock (lid, power key, sleep, idle), the Qwen worker v4w1-aug4-a1, the Qwen worker v4w3-nb4-a2, and the O7 SDP sample job.
- Likely cause (orchestrator error): the SDP sample ran 20 parallel cvxpy/Clarabel problems of 12 spin orbitals (G condition 144 x 144, sparse maps of 20,736 x 4,356). Per process that is several GB, above the few-GB-per-job limit of D19. Memory afterwards: 57 GB free.
- Per the harness notice, none of the four is restarted without the user's instruction. The two incomplete worktrees (no result files) were removed; neither attempt counts as a Qwen failure.
- O7 cost evidence (Sonnet, during v4w1-sdp): one 6-site region takes 141 to 144 s with Clarabel; n = 4 takes 6 to 10 s; n = 3 takes 0.3 s. A full Dev-core pass would take about 11 h on 20 cores and HO4-core about 21 h. Before the sample is rerun, either limit it to about 4 parallel processes (memory) or restrict O7 to regions with n ≤ 4. The restriction would be a pre-freeze scope change, logged here.

## D31 User decision on O7 (2026-11-18, resume)
- The user said to resume, and to run O7 with at most 4 processes for now, with the full pass later. Restarted: the inhibitor lock, Qwen v4w1-aug4 (attempt 1), Qwen v4w3-nb4 (attempt 2), and the O7 1,000-region stratified validation sample (4 processes, nice 19, 3 h timeout).
- The O7 gate verdict comes from the sample (the coverage and violations of ACCEPTANCE_V4 section 9 on 1,000 regions). The full Dev-core pass (about 11 h on 20 cores) is deferred and not run without the user's go-ahead. If O7 passes on the sample, a router on O7 needs the full pass first, so O7 candidates stay out of the champion selection until then.

## D32 Resumable jobs (user directive, 2026-11-18)
- The user asked for the O7 time limit to be raised as far as is safe, and for every job to save results as it goes so that a crash can resume where it left off.
- O7 sample: restarted as scripts/v4_sdp_sample.py with 4 processes, a 24 h timeout, and one append to data/v4/sdp_sample_dev.csv per finished base. On restart, finished regions are skipped (the sample is fixed by seed 20261007). The 3 h run had been going for a few minutes and saved nothing; it was stopped.
- Policy for every later job: per-unit outputs (per base for data passes, per ML seed for development and held-out runs, one JSON file each); a restart skips units whose output exists; job logs use line-buffered output. Held-out evaluation stays single-shot per the freeze: a resumed held-out run may only complete missing seeds of the same commit, never redo finished ones.

## D33 O7 throughput: processes, memory and GPU (2026-11-18, user request)
- Memory picture before the change (62 GB total): Ollama llama-server about 15 to 17 GB resident (Qwen weights paged in; evicting them would slow every Qwen task); desktop apps (browser, Spotify, Claude desktop, compositor) about 6 GB; this session and the Qwen worker CLIs about 1 GB; the old 4-worker O7 job 25 GB and growing, because each worker cached one compiled problem per electron count.
- Measured single solves: n = 5: 67 s, peak 1.9 GB. n = 6: 286 s under load, peak 7.5 GB. The sample has 227 / 352 / 298 / 123 regions with n = 6 / 5 / 4 / 3.
- New scheduler (scripts/v4_sdp_sample.py): one task per region; a fixed memory budget = MemAvailable at start − 20 GB reserve (Ollama page cache plus desktop), each task charged its measured peak (8.5 GB for n = 6, 2.5 GB for n = 5); at most 4 six-site solves at once; up to 20 workers; one compiled problem per worker; results appended per region. First run: 37.2 GB budget, 4 six-site solves plus small regions in parallel, 10 regions saved in 20 s.
- GPU: not used. The RTX 5070 has 8.1 GB, of which Qwen (Ollama) holds about 6.5 GB. No GPU library is installed (no cupy, torch or jax), and Clarabel and SCS are CPU builds. A GPU SDP path would need a new dependency and would have to evict Qwen from the GPU, which stops all coding work. Rejected for now; the user can ask for it.
- Speed-up by symmetry instead: H conserves S_z and the PQG set is invariant under spin rotation, so the full SDP has a block-diagonal optimum. Splitting the PSD cones into spin blocks (D, Q: 15/36/15 for n = 6 instead of 66; G: 72/36/36 instead of 144) gives the same bound. Task v4w1-sdpblock, whose test requires equality with the full bound to 1e-5. Once it passes, the remaining sample regions switch to it, and rows already computed with the full solver are kept (same value). This is not a change to any pre-registered quantity.

## D34 W1 viability verdicts (2026-11-18, Dev-core with v4 signals, data/v4/dataset_default_aug4.csv.gz; results/v4/gate_dI_dev.json, gate_cert_probe_dev.json, gate_O4_dev.json)
- ΔI (partial Spearman with the CA5H+ residual per cost, controlling for its prediction per cost; 3,211 validation rows; ML seed 20261007; 95% cluster bootstrap over base_id, 1,000 replicates):
  - O3: kf_c −0.000 [−0.039, 0.037], rmax_c −0.002, kf_j −0.011, rmax_j −0.012. Max |ΔI| 0.012 < 0.10: DROP.
  - O5: p0 −0.061 [−0.091, −0.030], gap_clip +0.034 [0.000, 0.067] < 0.10: DROP. Its probe-cost ratio, median 5.7e-4, would have passed.
  - O11: feedback evidence +0.029 [−0.011, 0.065] < 0.10: DROP.
  - O6 (reported only, not a gate term): Krylov gain +0.006, sigma² −0.007.
- O6 certificate: E_UHF − E_K ≥ 0.07·n fires on 1,100 regions, all of them critical: coverage 21.3% of 5,168 critical regions (≥ 20%), 0 violations; probe-cost ratio 1.3e-12 at P_mid. PASS.
- O9 tiers (P_mid medians, without SDP until the O7 sample is done): UHF 1.31e-12, MP2 1.31e-12, Krylov 1.32e-12, phase estimation 5.7e-4; phase estimation over Krylov is far above 3x. PASS. Consequence for T4: the classical tiers are effectively free, so T4 differs from T1 only through the phase-estimation probe and the O6/O7 certificates.
- O4: PASS (D29).
- Pending: O7 (sample running, D33); O1, O2, O8, O10 (router-level gates, from the T1 development run).
- Consequences: T1 keeps O1, O2, O7, O8 (O3 and O11 dropped). T4 keeps O6, O7, O8, O9 (O5 dropped). T5 keeps O4. T2 waits on O2 and O10.

## D35 T1 development run: O1 gate and T3 development price (2026-11-18; 5 ML seeds 20261007 to 20261011; results/v4/t1_dev/seed_*.json, results/v4/t1_dev_summary.json)
- O1 gate: the best amplitude router is O1:F3a, with mean d_rel vs CA6+ of +0.95% over A4. Other O1 variants run from +1.04% (O1:F11) to +13.5% (O1:F14). The gate needs ≤ 0.5%: O1 DROP.
- The v4-informed ML routers are the strongest: CA5H+4 and CA6+4 at −0.21% vs CA6+ (identical, because the NNLS stack puts all weight on the CA5H+4 score). The oracle ranking is 0.75% below CA5H+4: the room left for any router.
- Boolean span programs (context): best F11 at +1.26% vs CA5H+4; v3 pattern unchanged.
- T3 development price at error 0.010: the best exhaustively checkable program is F14 (5 bits on m, i, g, c, tn; no ML score) at 0.5417, against ML* = CA5H+4 at 0.5197: π = +4.24% (per-seed +4.21% to +4.27%). The V1 to V4 programs do worse (V4 +5.9%). The pre-registered threshold is an upper bound ≤ 1.5%. Development expectation: T3 NOT SUPPORTED.
- T1 candidates left: O2 (runner in progress), O7 (sample in progress), O8 (gate next).

## D36 O8 gate procedure (recorded before any O8 number is computed)
- Programs: the F-class candidates F0, F1, F3, F3a, F4, F6k2, F7, F14, with ECDF soft bits (reference = validation signals, as for O1). Per row: w₊ = w_plus_soft, w₋ = w_minus_soft (relaxed negative witness, μ = 1e8).
- Decision: accept (route) if w₊ ≤ λ₁; otherwise reject (skip) if w₋ ≤ λ₀; otherwise defer.
- Reference on the decided set D: ML* = CA5H+4, its threshold tuned on validation at error 0.010. Costs and errors on D: sum of c_i over routed regions of D, sum of E_c over unrouted regions of D.
- Choice of (λ₁, λ₀) on validation rows: λ₁ over the quantiles {0.05, 0.10, ..., 0.50} of the finite w₊, λ₀ over the same quantiles of w₋. Among pairs with deferral rate in [0.10, 0.60] and SP error on D ≤ ML* error on D, take the largest ML* cost minus SP cost on D. If no pair qualifies, the candidate fails.
- Gate on development test rows (ML seed 20261007), with the chosen pair: deferral rate in [0.10, 0.60], SP cost on D < ML* cost on D, and SP error on D ≤ ML* error on D. O8 passes if any candidate passes.

## D37 Spin-block O7 solver (2026-11-18)
- src/airoq/bits4/sdp_block.py (Sonnet, after two Qwen scope failures): the PQG bound with spin-block PSD cones. The test requires equality with the full bound to 1e-5 for n = 2, 3, 3, 4. Sonnet's measurement at n = 6, N = 5: block 37.8 s, peak 0.8 GB, e_lb −24.908744023; full 265.0 s, peak 7.5 GB, e_lb −24.908744029. The difference of 6e-9 is within solver tolerance.
- scripts/v4_sdp_sample.py uses the block solver from now on. Rows already computed with the full solver are kept (same optimum).
- New estimate for the full Dev-core pass (about 12 workers, memory no longer binding): about 4 to 5 h; HO4-core about 2x that. Not started; the user asked to limit the power draw.

## D38 O7 stopped by the user; provisional gate on the partial sample (2026-11-18)
- The user asked to stop O7 after 20 more minutes (the laptop was not charging under the load) and to use the current results for now. Stopped with 186 of 999 regions saved (data/v4/sdp_sample_dev.csv, full PQG solver). The run resumes from that file later, with the block solver (D37).
- Partial-sample gate (results/v4/gate_O7_dev_partial.json): 186/186 optimal; e_sdp > E_ED in 0 regions; the safe-skip certificate E_UHF − (e_sdp − 1e-4·n) ≤ 0.07·n fires on 98 regions, all non-critical: coverage 83.1% of 118 non-critical regions, 0 violations. Tightness: median (E_ED − e_sdp)/n = 0.0000, P90 0.018. Coverage by size: n = 3 59/62, n = 5 22/28, n = 6 17/28.
- Verdict: O7 PASS (provisional). The sample is biased by the stop: no n = 4 rows, and n = 3 over-represented (122 of 186). The verdict becomes final when the 1,000-region sample is complete. As in D31, no O7 router enters champion selection before the full Dev-core pass (about 4 to 5 h with the block solver, D37), which needs the user's go-ahead.

## D39 O8 gate: DROP (2026-11-18; D36 procedure; ML seed 20261007; results/v4/gate_O8_dev.json)
- Test-row deferral rates: F0 64.7%, F3 65.8%, F3a 64.8%, F4 65.6%, F6k2 65.6%, F7 64.8% (above 60%). On the regions they do decide, their decisions are identical to ML* (same cost and error).
- F1 (55.5%) and F14 (61.3%) defer within or near range but cost more than ML* on the decided set: F1 1.006e10 vs 9.988e9 (error 16.4 vs 17.9); F14 8.00e9 vs 7.81e9 (error 26.5 vs 30.2). This is a trade-off, not the required strict saving at no more error.
- No candidate passes: O8 DROP. T1 keeps O2 (running) and O7 (provisional, D38); T4 keeps O6, O7 and O9.

## D40 T2 input pool (recorded before any T2 number)
- The T2 primitive-input pool is primitive_inputs(Dev-core v4) minus p0 and gap_sec: 62 inputs. p0 and gap_sec are ED-derived outputs of the dropped probe O5. As free primitive inputs they would give ML-k exact ground-state information that no router may read unpriced.
- In T1, CA5H+4 keeps p0 and gap_clip as features, as pre-registered (ACCEPTANCE_V4 section 5). This can only strengthen the comparator. The v3 CA5H+, which lacks them, is reported in every T1 table, so a reader can see both.
- T2 span-program side: the O2 learned programs (results/v4/o2_dev). Query count: W(P) of the learned program. Classical inputs: a bit on an ML score (r, q, u) costs all inputs of that model (ACCEPTANCE_V4 section 7), so only programs whose bits use fixed physics ratios (F14: m, i, g, c, tn = 7 distinct inputs) have a small classical input count.

## D41 T4 design details (recorded before any T4 number)
- SP candidates: T4a (O6 must-route bit OR score), T4b (O7 "not certified skip" bit AND score), T4c (both: the O9 tier order). They are in configs/v4_candidates.yaml with signals k6 = (E_UHF − E_K)/(0.07·n) and ub7 = (E_UHF − e_sdp + 1e-4·n)/(0.07·n). Thresholds are tuned on validation like every bit; the certificate values k6 = 1 and ub7 = 1 are reported.
- Charges (src/airoq/t4/charges.py): each router pays, for every test region, each tier it reads (READS table), at each price pair, in execution units. CA5H+4 pays the phase-estimation tier, because it reads p0 and gap (O5's probe outputs).
- ML pool for T4: CAS (no reads), CA5H+, CA6+, CA5H+4, CA6+4, CA-ALL4 (CA5H+4 plus k6 and ub7 as features, reading all tiers), and CA-ACQ4.
- CA-ACQ4 interpretation, the tier-level form of ACCEPTANCE_V4 section 5. Tiers are considered in the order UHF, MP2, Krylov, SDP, phase estimation. A tier is read for all regions when its estimated reduction in validation routing cost at error 0.010 (CA5H+-type model with and without the tier's features) exceeds its mean validation charge. Per-region acquisition is not used: with every classical tier at about 1e-12 of a solve, the per-region and tier-level rules agree on the classical tiers, and only the phase-estimation decision is non-trivial.

## D42 O7 gate on the full 1,000-region sample (00:25 Nov 19)
- 999 of 999 sample regions solved, all optimal (spin-block solver, D37). Coverage 77.8% of the 657 non-critical regions, 0 violations, 0 bounds above E_ed; median E_ed − E_sdp is 0.0088 per site. The sample gate passes (results/v4/gate_O7_dev_sample.json; it replaces the provisional D38 numbers).
- t_SDP(n) median wall times in seconds, measured on these rows with one thread per worker: n=3 1.50, n=4 0.68, n=5 7.11, n=6 42.0. This table is the O7 probe price of ACCEPTANCE_V4 section 6 and is frozen now, before any held-out row exists.
- Per section 11, violations are recounted on all Dev-core rows when the full pass (data/v4/sdp_dev_full.csv) ends; any violation drops O7.
- Checkpointing: scripts/v4_guard.sh commits outputs every 30 min and stops all jobs below 20% battery (user request, 00:10 Nov 19).

## D43 Verdict module details (recorded before any held-out row)
- src/airoq/v4/verdict4.py applies the v3 rule (T1, T4, T5) with v4 parameter counting: CA6+4 is a stack and counts four parameters like CA6 and CA6+ (v3 D21); the v3 counter would have counted it as one. ML-k and ML-tree-b are cost-aware ML members.
- T2 LOSS, "significantly cheaper": the one-sided upper 95% bootstrap bound of (C_m − C_SP)/C_SP is below 0 for some member with Q_m ≤ Q_SP. T2 point p-values use H0 (C_m − C_SP)/C_SP ≤ 0.005, floored at 1/(B+1).
- T3: π at error 0.010 against the uncapped ML*; the upper bound is the 95th bootstrap percentile; p is the share of replicates with π ≥ 1.5%, floored at 1/(B+1).

## D44 T4 runner details (recorded before any T4 number)
- T4 signals: k6, ub7 as D41; the SDP tier price uses the frozen t_SDP(n) table of D42, not the per-region time.
- Reads: READS in t4/charges.py; any other router reads UHF and MP2, except CU1 to CU3, CA1, CA3, CAS and Oracle, which read nothing. Feedback versions read what their base reads.
- CA-ACQ4 (D41) always reads UHF and MP2 (its CA5H+-type model is built on UHF features). It then considers Krylov (k_gain, k_sigma2), SDP (ub7) and phase estimation (p0, gap_clip) in that order; the Hamiltonian-only features kf_c, rmax_c, kf_j and rmax_j are always present. The selection is per price pair.
- Total cost at a target = routing cost fraction + the router's summed tier charges over test regions / the test route-everything cost; charges do not depend on decisions, so decisions are tuned without them.

## D45 O2 gate (provisional, 2 of 5 seeds) and a T2 counting note (03:50 Nov 19)
- O2 at λ = 0 against CA6+ (t1_dev, same seeds 20261007 and 20261008): mean relative cost over A4 is +1.12% for the best candidate (F0), +1.17% F3, +1.19% F6k2 and F7, +1.25% F3a, +1.31% F1, +1.69% F4, +3.31% F14; the worst-point gap is above 1.5% for all. Both readings of "within 0.5%" fail. The final verdict uses all 5 seeds (seeds 20261009 to 20261011 running; seed 20261009 restarted after an orchestrator error killed its process at 03:33).
- T2 counting (ACCEPTANCE_V4 section 7, applied as written): every O2 candidate reads the bit signal r = CA5H base prediction / cost, which is an ML score, so each such bit costs every primitive input of that model; W(P) alone is not the count for these programs. A first look that used W(P) alone made the SP look ahead of ML-k at all 4 points; under the rule as written, every ML-k (k ≤ 12) is a rival and ML-k12 is cheaper (0.6385 against 0.6415 for F4 at error 0.005, seed 20261007). T2 SP candidates without score bits are the physics-only programs V1 to V4.
- T2 dev: results/v4/t2_dev/seed_*.json, all 5 seeds done (ML-k path k = 1 to 12, ML-tree-b b = 1 to 6).

## D46 O10 gate (04:20 Nov 19)
- ML* (CA5H+ family) depends on at least k = 31 of its 35 direct inputs (nonzero permutation importance on validation, base HGB of CA5H+, seeds 20261007 and 20261008; results/v4/gate_O10_dev.json, scripts/v4_o10_gate.py). The gate k > W(f) passes for any T2 SP champion with W(P) < 31; every ≤ 6-bit program measured so far has W(P) ≤ 3. The check is repeated against the chosen T2 champion's W(P) at the freeze. T2 stays testable through O10 even if O2 drops.

## D47 O7 gate on all Dev-core rows: PASS (04:45 Nov 19)
- 15,816 of 15,816 Dev-core regions solved (15,799 optimal, 17 optimal_inaccurate). Coverage 78.6% of non-critical regions, 0 violations, 0 bounds above E_ed, also for the 17 inaccurate rows (results/v4/gate_O7_dev_full.json, data/v4/sdp_dev_full.csv). O7 survives for T1 and T4.
- Rule fixed now, before any held-out row: a region whose SDP status is not "optimal" does not fire the certificate: its e_sdp is replaced by E_UHF − 70,000·n, so ub7 ≈ 1e6 (finite, because the HGB models reject infinities), on development and held-out data alike.

## D48 T2 comparator inputs include the SP bit signals (05:15 Nov 19, development data only)
- The first T2 dev run gave ML-k and ML-tree-b only stored primitive columns. The physics-only programs V1 to V4 read fixed ratios (m = M/c, i = spin contamination·n/c, g, c = corr_index·n/c), which section 7 counts as one bit query each. Rule 4 (every SP signal is also an ML feature) requires the ML comparators to see them too. The rerun adds sig_m, sig_i, sig_g, sig_c and sig_tn as ML-k / ML-tree-b candidate inputs, each counted as one query, exactly as the SP counts its ratio bits. Reason: fairness. A tree on raw columns cannot form these ratios, so the first run made the comparators weaker than the SP.
- What the first run showed: V2 (W(P) = Adv± = √3, read-once) cost less than every rival with Q ≤ √3 at errors 0.010, 0.020 and 0.030 by point estimate. The earlier output is kept in results/v4/t2_dev_prim as context; the T2 dev table uses the rerun.
- Quantum count of the V programs: W(P) of the read-once composed program, equal to Adv± (V1 1, V2 √3, V3 2, V4 √5). A count of two primitive queries per ratio bit is reported as a sensitivity row, "query model only", and is not the pre-registered count.

## D49 T4 dev run started (05:40 Nov 19)
- t4_dev.py (Sonnet, after 2 Qwen failures) is merged. The augmented Dev-core file carries an empty e_sdp column (augment4 placeholder), so the runner's merge produced e_sdp_x and e_sdp_y. The dev run uses data/v4/dataset_default_aug4_t4in.csv.gz (the same file with that column dropped). Before any held-out run, main() is fixed to drop existing e_sdp and sdp_status columns before the merge (Qwen edit task).

## D50 Development results at the 07:00 checkpoint (Nov 19)
- O2 final (5 seeds): best λ = 0 candidate F0 is +1.09% against CA6+ (mean over A4); all candidates are above 0.5%. O2 is DROPPED.
- T2 dev rerun with ratio signals available to ML (D48; results/v4/t2_dev): ML-k1 now selects sig_m. V2 (W(P) = √3) wins points 2 to 4 by point estimate: at error 0.010 it costs 0.5525, against 0.5590 for ML-k1 (+1.2%) and 0.5651 for ML-tree-b with Adv± ≤ √3. At error 0.005 it loses to ML-k1 (0.6744 against 0.6672). V1, V3 and V4 win no points: V3 and V4 have W ≥ 2, which admits ML-k2. V2 is the T2 development champion, 3 of 4 points by point estimate; the bootstrap p is not computed yet.
- T4 dev (5 seeds; results/v4/t4_dev): CA-ACQ4 acquires Krylov and SDP (not phase estimation) at every price pair. The best SP, T4b, is +1.56% against CA-ACQ4 at all three prices: TIE or LOSS expected. Prices do not change the ordering (classical tiers cost about 1e-12 of a solve, as expected in FEASIBILITY_V4).
- v4w3-t4load (the load_dev4 fix needed for held-out T4) failed Qwen twice on scope violations (CHANGES.md, test_import.py): escalate to Sonnet next session.

## D51 Evaluation driver and candidate lists (19:20 Nov 19, before the freeze, no held-out row exists)
- scripts/v4_eval_job.py runs the same code on development data (champions by the section 4 rule, development expectation) and later on held-out data. Per seed it runs run_seed4 (all routers, return_z), builds T1 (A4, no charges) and T4 (A2 × 3 prices, tier charges) with v4/ho_core, and T5 with run_seed5 and agg4 (pairs included). T2 joins the SP decisions with the ML-k and ML-tree-b decisions saved by the T2 job (same test rows, checked by base_id). Verdicts and Holm come from v4/report4 (10,000 replicates, boot seed 778).
- Candidates (configs/v4_candidates.yaml): T1 = V1 to V4, T4a to T4c and F14; T3 = the exhaustively checkable ones, V1 to V4 and F14 (no ML score bit); T4 = T4a to T4c; T5 = O4-nb, O4-cl; T2 = V1 to V4 and F14. F14 is copied unchanged from the v3 catalogue (it was the T3 development champion in D35).
- T2 quantum counts: SP = Adv± of the formula (V1 1, V2 √3, V3 2, V4 √5, F14 √5); ML-k = k; ML-tree-b = the stored Adv± per point (mean over seeds); CA5H+4 = its number of primitive inputs.

## D52 Review of W3/W4 (opus-reviewer, REQUEST CHANGES) and the user's T2 counting decision (19:50 Nov 19, before the freeze)
- User decision (T2, section 7): a bit on a ratio of two stored quantities costs 2 primitive queries. It supersedes the 1-per-bit count of D48. SP count = W(P) × the largest per-bit input count (2 for the V1 to V4 and F14 ratio bits). ML-k count = the number of distinct stored columns its features read (sig_m = M and c, and so on). ML-tree-b count = Adv± × the largest per-bit input count of its bits. The 1-per-bit count is reported as context only.
- Fixes, all before the freeze:
  1. Held-out mode. Models are fitted and tuned on development train and val rows only; every held-out row is a test row (section 2). The drivers concatenate the Dev train and val rows with the held-out rows relabelled split = "test", and assert that the two sets share no base_id.
  2. T5 ragged operating grids (Oracle has 201 points, the others 13): the driver pads each router's decisions to the largest K by repeating its last row, which leaves the interpolated metric unchanged.
  3. T2 rival test: Q_m ≤ Q_SP + 1e-6 (Adv± comes from an SDP).
  4. The T2 job tunes on the 17-value eps grid of configs/v3.yaml (it had a 16-value list without 0.005). The ML-tree Adv± operating point is chosen on the validation curve.
  5. Alignment is checked on (mat_id, frag_id), not only on base_id; the SDP merge asserts unique keys and an unchanged row count; sdp_time is asserted finite.
  6. T3: ML* is the strongest uncapped cost-aware member at error 0.010 (the test's point), not over all of A4.
  7. CA-ACQ4's Krylov tier features gain k6 (rule 4: every SP signal is an ML feature).
  8. Champion pick: mean over non-void points; the dev report refuses to overwrite champions.json after the freeze; CA5H+4's T2 count is its own input count.
  9. T1 candidates are restricted to routers whose oracles passed: T4a (O6), T4b (O7), T4c (O6 and O7). The physics-only programs (no v4 oracle) stay in T2 and T3, which section 4 allows.
- Kept as is and documented: the bootstrap ratio uses the point-estimate denominator (v3 rule, D43).

## D53 Non-ML span programs: development exploration (20:30 Nov 19; dev rows only; no candidate added yet)
- The user asked for SP candidates that read no ML score. Prototype: scripts/v4_proto_nonml.py, the same spv3 tune/decide as the runner, tuned on Dev val and scored on Dev test (no ML fitting, so no seed).
- New primary signals from oracles that passed: UB = (E_UHF − e_SDP)/c, an upper bound on E_c (O7), and LB = (E_UHF − E_K)/c, a lower bound (O6). Single-signal rankings, mean over A4 against CA5H+4 (dev t1, 5 seeds): M/c +13.1%, LB +8.6%, UB +1.34%, MID = (LB + UB)/2 +1.17%, GEO +2.6%.
- Programs: B1 [UB] +1.28%; B2 [MID] +1.11%; B3 or(K, UB) +1.37%; B4 and(U, UB) +1.79%; B5 or(K, and(U, MID)) +1.94%; B6 or(UB, and(UB', M)) +1.44%; B7 or(UB, and(UB', or(M, I))) +1.31% (+0.71% at error 0.010); B8 or(UB, and(UB', gap)) +1.42%; B9 or(MID, and(MID', chi)) +1.46%. On the same rows CA-ALL4 is −0.4% and the Oracle −0.75% against CA5H+4.

## D54 Bound programs added; champion pools without ML-score programs (20:15 Nov 19; user decision; before the freeze)
- User decision: span programs that read an ML score cannot beat the ML router that sees the same signals, so the champion pools hold only programs with no ML score bit. T4a, T4b, T4c and the v3 F programs that read r stay in the runs as context rows.
- Added to configs/v4_candidates.yaml: B0 [LB], B1 [UB], B2 [MID], B6 or(UB, and(UB', M)), B7 or(UB, and(UB', or(M, I))) (dev numbers in D53). LB = (E_UHF − E_K)/c (O6), UB = (E_UHF − e_SDP)/c (O7), MID = (LB + UB)/2.
- Pools: T1 = B0, B1, B2, B6, B7; T3 = V1 to V4, F14, B0, B1, B2, B6, B7; T4 = B0, B1, B2, B6, B7; T2 = V1 to V4, F14, B0, B1, B2; T5 unchanged.
- Fairness (rule 4): lb, ub and mid are CA-ALL4 features and CA-ACQ4 tier features (Krylov: lb; SDP: ub, mid), and ML-k / ML-tree-b candidate inputs in T2. T4 charges B programs for the tiers they read (READS: B0 uhf, krylov; B1 uhf, sdp; B2 uhf, krylov, sdp; B6 and B7 uhf, mp2, sdp).
- T2 counts: a bit reads its stored columns: m, i, g, c, tn 2; lb, ub 3; mid 4. The same counts apply to ML-k and ML-tree-b.
- Development predictions, held-out (recorded before any held-out row): T1 LOSS 90%, TIE 10%; T2 TIE 70%, LOSS 25%, WIN 5%; T3 SUPPORTED 35%; T4 LOSS 85%, TIE 15%; T5 LOSS.

## D55 Dev report under D54, and a fairness fix before the freeze (21:00 Nov 19; dev data only)
- Dev report (results/v4/eval_dev/verdicts_d54.*, 10,000 replicates): T1 B1 LOSS (+1.73% vs CA-ALL4); T4 B2 LOSS (+1.57% vs CA-ACQ4); T5 O4-cl LOSS (+6.72% vs CA-NB4); T2 B1 WIN at 4 of 4 points (p_area 1e-4, Holm 2e-4); T3 B6 SUPPORTED (π = +1.10% vs CA-ALL4 at 0.010, upper 95% 1.40%, Holm 0.013).
- Fairness defect behind the T2 WIN. Every ML router predicts E_c and divides by c. ML-k got the bound only as UB/c, so its model cannot recover E_c (the scale c is gone): ML-k1 on sig_ub cost 0.6504 against 0.6396 for B1 at error 0.005. With the raw bound E_UHF − e_SDP, ML-k1 would reproduce B1's ranking. The query count was also asymmetric: the SP pays for c, the ML-k score divided by c for free.
- Fix (rule 4, never weaken ML): ML gets the raw bounds lb_raw = E_UHF − E_K, ub_raw = E_UHF − e_SDP and mid_raw (CA-ALL4 features, CA-ACQ4 tier features, ML-k and ML-tree-b inputs counted 2, 2 and 3 columns). Every ML-k count includes quantum_cost, which its score reads. The dev evaluation and the T2 dev run are repeated; the champions come from the repeated run.

## D56 Dev report under D55, and a gap in the T2 comparator family (Nov 19; dev data only)
- Dev report (results/v4/eval_dev/verdicts_d55.*): T1 B1 LOSS (+1.74% vs CA-ALL4); T4 B2 LOSS (+1.57%); T5 O4-cl LOSS (+6.72%); T3 B6 SUPPORTED (π = +1.13% vs CA-ALL4 at 0.010, upper 95% 1.42%, p 0.018); T2 V1 WIN at 4 of 4 points.
- With raw bounds, ML-k1 picks raw_ub and costs 0.6396 at error 0.005, equal to B1, so B1 no longer wins T2 (as expected in D55).
- The T2 WIN of V1 is a comparator gap. With columns counted (D52, D55), the forward-selection path has no member with Q ≤ 2: its first step reads 3 columns. V1 (Q = 2) then meets only weak trees as rivals. A one-feature model on M/c (Q = 2) costs 0.6672 against 0.6907 for V1.
- Fix (never weaken ML; the intent of section 7 is "ML at the same or lower query count"): T2 adds the family ML-1:f, a gradient-boosting model on each single candidate input f, with Q = its stored columns plus c. scripts/v4_t2_single_job.py makes it; the T2 member set is ML-k, ML-1:f, ML-tree-b and CA5H+4.

## D57 Pre-freeze review (opus-reviewer, REQUEST CHANGES with one blocker): fixes and documented limits (Nov 20)
- Fixed (scripts/v4_eval_job.py, scripts/v4_t2_dev_job.py; test tests/test_v4_eval_job.py):
  1. Blocker: dev and held-out builds both number materials and bases from 0. Held-out rows, and held-out pairs, are relabelled on load (mat_id "h" + id, base_id + 10^6), and both id sets are asserted disjoint.
  2. In held-out mode the report raises when the T2 or T5 inputs, --t2 or --ho-core are missing, so no test drops out of the Holm family silently.
  3. The report asserts that its test frame matches the run's row ids.
  4. Held-out rows must carry every development column.
  5. The T2 job asserts unique (mat_id, frag_id) after the SDP merge (core_frame already did).
  6. The T3 pick uses the section 4 tie rule. On dev, B6 (0.52332) and B7 (0.52339) tie and B6 has fewer bits, so the champion is unchanged.
- Documented, no change to any result:
  - mid and mid_raw are SDP-tier features of CA-ACQ4 but contain Krylov information. CA-ACQ4 buys both tiers at every price on dev; if it buys SDP without Krylov on held-out data, the report flags it. The effect can only favour ML.
  - sig_i and sig_c also read n_sites, but both sides count 2 columns (the same undercount on both sides).
  - The T2 Q of ML-k and ML-1 members is the mean over seeds.
  - The operating grid is the 17-value eps grid of configs/v3.yaml (ACCEPTANCE_V4 section 3 says 16).
  - π for the best ML-tree-b (T3 context row) is not computed.

## FREEZE v4 (Nov 20, before any held-out row exists)
- Frozen code, configs and report code: commit bd4b08e (scripts/v4_eval_job.py, scripts/v4_t2_dev_job.py, src/airoq/, configs/v4_candidates.yaml, configs/v3.yaml eps grid). Tests: 332 passed, pytest exit 0 (results/v4/pytest_prefreeze.log). This entry is added in the next commit with no other change.
- Champions (results/v4/eval_dev/champions.json, section 4 rule on Dev test rows): T1 B1 [UB]; T2 V1; T3 B6 or(UB, and(UB', M)); T4 B2 [MID]; T5 O4-cl.
- Comparator suite: as D41, D52, D54 to D56. CA-ALL4 (with k6, ub7, lb, ub, mid and the raw bounds), CA-ACQ4, CA5H+4, CA6+4, the v3 suite, CA-NB4 (T5), and for T2 ML-k (k = 1 to 12), ML-1:f (every single input), ML-tree-b (b ≤ 6) and CA5H+4. ML* is chosen mechanically on the held-out run.
- Grids, prices and seeds: the 17-value eps grid of configs/v3.yaml; A4, A2, R3; P_lo, P_mid, P_hi (ACCEPTANCE_V4 section 6); t_SDP(n) table (D42); ML seeds 20261007 to 20261011; bootstrap 10,000 replicates, seed 778; Holm at 0.05. Held-out: HO4-core seed 20261301 (configs/v4_ho_core.yaml, 1,000 bases), HO4-C seed 20261302 (configs/v4_ho_c4.yaml, 300 bases).
- T2 counting (user decision, D52; extended in D54 and D55): a bit reads its stored columns; ML counts include c.
- Development expectation (results/v4/eval_dev/verdicts.json):
  - T1 LOSS: B1 +1.74% [1.46, 2.09] vs CA-ALL4. Held-out: LOSS about 90%.
  - T2 LOSS: V1 0 of 4 points. Held-out: LOSS or TIE.
  - T3 SUPPORTED on dev: π = +1.13% vs CA-ALL4 at 0.010, upper 95% 1.42%, p = 0.018. Held-out: SUPPORTED about 35%, because B6 was picked among 10 candidates on the same dev rows.
  - T4 LOSS: B2 +1.57% vs CA-ACQ4. Held-out: LOSS about 85%.
  - T5 LOSS: O4-cl +6.72% vs CA-NB4. Held-out: LOSS.
- After this entry: no change to a champion, comparator, grid, price, seed, tolerance or code path of the evaluation. The held-out builds (J5, J6) wait for the user's approval.

## D58 Held-out builds J5 and J6 started (Nov 20, 22:30; user approval: "Build the held-out data")
- scripts/v4_build_ho.sh repeats the development builds step by step. J5 HO4-core (configs/v4_ho_core.yaml, seed 20261301): build, v3 augmentation with VQE layers 1 to 3 (as Dev-core), v4 augmentation, then the SDP bound on every row. J6 HO4-C (configs/v4_ho_c4.yaml, seed 20261302): build, v3 augmentation without VQE (as Dev-C4), then pair solves.
- scripts/v4_sdp_sample.py gains --config, --data and --out. The Hamiltonians are rebuilt from the data set's own config. The solver and the computation are unchanged: on two Dev regions it reproduces the stored e_sdp to 4e-15. This is a data script; no evaluation code path changes after the freeze.
- The held-out evaluation (scripts/v4_eval_job.py run/report --tag ho) is a separate job of more than 30 minutes and waits for the user's approval.

## D59 Held-out evaluation approved (Nov 20, 22:40; user: "Begin the held-out evaluation as soon as the builds finish")
- scripts/v4_heldout_eval.sh waits for J5 and J6, then runs the frozen driver once:
  - scripts/v4_eval_job.py run --tag ho for 5 seeds (T1, T3, T4 and T5);
  - the T2 job and its ML-1 family in held-out mode (models fitted and tuned on Dev train and val only);
  - report --tag ho with the frozen champions.
- Before the start, a load-only test with dev files in the held-out role passed: relabelled ids, column checks, and pairs aligned with regions.
- Every step resumes from its saved seeds. The result is reported as it comes; nothing frozen changes.

## D60 (Nov 21, user, after FREEZE v4): SCS retry for a Clarabel failure in the held-out SDP pass
- J5 stopped after 29,940 of 32,026 HO4-core regions: one 3-site region (b0705v0, fragment 7) makes Clarabel raise SolverError on every attempt (diagnostic run on the 2,086 remaining regions: 1 error, 2,079 optimal, 6 optimal_inaccurate). Dev had no such failure (15,799 optimal, 17 optimal_inaccurate).
- User chose (options: mark as no bound, retry with SCS, stop): retry with SCS. scripts/v4_sdp_sample.py solve() now retries only on SolverError, with solver="SCS"; every other region keeps Clarabel and its computation is unchanged. The frozen loader still maps any status other than "optimal" to no bound.
- SCS result for that region: e_sdp -11.12284 (optimal), below E_ed -11.09233, so the bound is valid. One region of 32,026; no criterion, comparator, grid, seed, price or tolerance changes.
- In the J5 run, SCS returned status optimal_inaccurate for that region (e_sdp -11.12285; the single test run had returned optimal). By the frozen loader rule, that row gets no bound, like the other 30 optimal_inaccurate rows. HO4-core SDP: 32,026 of 32,026 rows, 31,995 optimal.

## D61 (Nov 21): held-out verdicts (one evaluation, frozen driver)
- T1 B1 LOSS +1.63% [1.48, 1.73] vs CA-ALL4; T2 V1 LOSS 0/4; T3 B6 SUPPORTED π +0.89% (upper 0.99%, Holm p 0.0001); T4 B2 LOSS +1.47% [1.34, 1.59] vs CA-ACQ4; T5 O4-cl LOSS +6.71% [5.33, 8.18] vs CA-NB4.
- Overall: no WIN, so v4 ends as a documented negative result (GOAL_V4 section 6). Reports: docs/FINAL_REPORT_V4.md, docs/BUSINESS_SCORECARD_V4.md.
- Open pre-registered items: T3 attribution (ingredient removal), near-duplicate report, business sweeps. A follow-up read of the stored held-out pickles was blocked by the permission system, so these wait for the user's approval.

## D62 (Nov 21, user): v4 concluded
- User: run the open checks only if they matter for v5, else conclude v4. Orchestrator judgment: they do not. v5 design must use development data only; reading the v4 held-out outputs to choose v5 programs would leak into v5, and HO4-core and HO4-C now count as spent (v5 needs new held-out seeds). The lessons for v5 already come from dev data: SDP and Krylov bound bits are the strongest non-ML signals; CA-ALL4 receives the same bounds as features and uses them continuously, so a thresholded Boolean program loses resolution; classical probe tiers are nearly free, so T4 collapses towards T1.
- Not done, recorded as open: T3 attribution on held-out rows, the near-duplicate report, the business sweeps, and the final opus review. None can change a verdict.
- v4 closed as a documented negative result (D61). Background guard and lid lock stopped.

## D63 (Nov 25, user): v5 starts; orchestration change
- User, in the project thread: "Using Claude code cloud, have it run the improvements for v5 to obtain an improvement over the machine learning model. Replace the qwen subagents with opus 5.5 high effort agents, and remove the sonnet 5.5 fallback agents."
- Done (task kit5, author opus-implementer, merged 7fb046f): opus-implementer (Opus 5.5, high effort) is the only implementer; sonnet-implementer, sonnet_allowlist, qwen-worker.sh, bench_parallel.py and the worker rules are removed; the same change is in Claude outputs/orchestration-kit.sh. Selftests: ALL PASS (repo and kit).
- Compute: a 4-core cloud container, no GPU (the RTX 5070 machine is not used). This sets the v5 scope (D66).
- The user's request to run v5 counts as the approval to build the v5 held-out sets after the configs are fixed (CLAUDE.md decision 4).

## D64 (Nov 25): v5 ideas probed on development data only
- Zero-miss cost (route every critical region), Dev test split, PQG bound: ML q95 0.378, ML regression 0.420, SP [UB/n > 0.07] 0.446, perfect 0.285. With deployed thresholds (val zero-miss): ML regression 0.372 with 4 misses, q95 0.388 with 0 misses, SP 0.448 with 0 misses. Edge-case weighting alone does not help: the PQG bound is too loose.
- Leave-one-system-out, matched error (T1 metric): ML 0.527, SP 0.532, perfect 0.525. No headroom.
- Conclusion: under equal information an SP can only match ML in ranking; the remaining levers are a tighter certificate and safety without calibration on unseen systems.

## D65 (Nov 25): sector SDP bound (src/airoq/v5/sdp_sector.py)
- Adds N_up = ceil(N/2), N_down = floor(N/2) and the spin-resolved contractions to the PQG SDP. Valid lower bound on E_0 because the Hubbard model is SU(2) symmetric (the ground multiplet has an S_z = 0 or 1/2 member). Same cost as the PQG SDP.
- Dev n <= 4, 3,058 regions not certified by PQG: 0 violations; on a 12-region sample the median gap closed is 42%.
- Dev n <= 4, in-distribution: SP 0.3625 (0 misses) vs ML deployed 0.347 to 0.354 (0 to 2 misses): LOSS expected for T7.
- Dev n <= 4, leave-one-system-out with deployed thresholds: SP 0.382, 0 misses in 10 systems. ML regression pooled 0.372 (21 misses), q95 pooled 0.404 (6), classifier pooled 0.370 (14), regression loso 0.411 (0), q95 loso 0.536 (16), classifier loso 0.383 (3). Results/v5/probe_p7_n4.log.

## D66 (Nov 26): v5 design (spec/ACCEPTANCE_V5.md)
- Tests T6 (6 new alloy systems, HO5-new) and T7 (dev systems, HO5-core) of safe routing; SP-C = OR(K, NOT C) with no tuned parameter; ML pool REG, Q95, CLF x pooled, loso calibration, 5 seeds; rule in section 7.
- Scope n <= 5 (6-site SDP costs about 75 CPU-s per region).
- Rejected: matched-error variants (no headroom, D64); tail-weighted error (ML trains with the same weights); PQG+T2 SDP (cost); quantum-query counting tests (T2 showed that fair counting cancels the advantage).
- Held-out configs fixed in commit f3930f9 before any held-out row existed. The HO5-new build started on Nov 26 00:52 while the dev expectation was still computing; no held-out output is read before FREEZE v5.

## FREEZE v6 (2026-11-26, before any v6 held-out row was read)

- D67. The user approved pre-registering WIT (primary) and AND (secondary) on 2026-11-26. Binding spec: spec/ACCEPTANCE_V6.md; driver: scripts/v6_eval.py (dry run on dev passed, results/v6/dryrun_dev). Held-out data: the unread partial HO5-new build kept by the v5 thread. Only T6 is tested. Orchestrator wrote the spec and the driver (no implementer: user deadline under one hour).

## v6 held-out result (2026-11-26 15:00 UTC, D68)

- One run of scripts/v6_eval.py at the freeze commit db58615 on HO5-new (3,069 regions, 1,512 critical, 180 bases, 6 new systems). Results: results/v6/eval_ho/.
- WIT (primary): LOSS. Cost 0.4831, but 4 misses over 5 seeds (1, 0, 0, 1, 2), max missed E_c/n 0.0702.
- AND (secondary): TIE. Cost 0.4852, 0 misses. vs clf-loso: ML 0.19 points dearer [0.05, 0.37]; vs clf-pooled: ML 0.24 points cheaper [-0.03, +0.50], not significant.
- SP-C: LOSS (cost 0.4911; clf-pooled 0.4829 and clf-loso 0.4871 are safe and cheaper). Oracle 0.4327.
- Attribution: the soft OR with the bound leaf (WIT, WIT-bool, LIN) caused the misses; the veto alone (AND) kept 0 misses and was cheaper than its own ML leaf (0.4852 vs 0.4871).

## D69 (2026-11-26, user): v7 starts; metric, comparator, scope
- User, in the project thread: "Start the next version, to implement the new span program and see if it beats the Machine Learning Model." The earlier 10:30 time limit no longer stands (runs are in the cloud).
- User decisions: (1) the v7 metric is total cost; (2) the ML comparator is the router that best matches industry practice and prior research, not an ML that mirrors our own design; (3) re-test every earlier span program that can win under these rules on dev data, with many metrics, choose the best, pre-register, then run a fresh held-out set once; (4) working prototype by 2026-12-06.
- The user's request counts as the approval to build the fresh held-out set (CLAUDE.md decision 4), as in D63. HO7-new config fixed in commit 26c2ed8 before any held-out row existed; the build (scripts/v7_build_ho.sh) started at 15:32 UTC and no output row is read before FREEZE v7.
- No opus-implementer agent type is available in this session, so the orchestrator wrote the v7 code (explore/v7/, scripts/v7_eval.py), as in v6.

## D70 (2026-11-26): total cost and the industry-practice comparator
- Total cost = (routed circuit executions x 2.5e-4 QPU-s x 1.60 USD/QPU-s + certificate CPU-s x 0.05 USD/core-hour) / all-quantum cost (spec/ACCEPTANCE_V7.md section 4). IBM pay-as-you-go "$96 USD / minute" read on 2026-11-26.
- At these prices the SDP is about 3e-8 of the quantum cost, so total cost equals quantum cost to 7 decimals. Consequence: SDP-time savings (lazy leaf 11 to 24%, early stop 13%) are real but do not change total cost. Rejected: an exchange rate that makes SDP time matter (no price basis).
- Comparator IND: gradient-boosted classifier on the standard cheap descriptors (FEATS_ALL + quantum_cost), validation zero-miss threshold. Citations: Duan et al. JCTC 2020 and JPCL 2020 (ML on cheap descriptors decides when a multireference method is needed), RouteLLM 2024 and FrugalGPT 2023 (learned router with a held-out threshold), Grinsztajn et al. NeurIPS 2022 (boosted trees for tabular data). Rejected as primary: the research-grade v5 members (they read our SDP and Krylov bounds, which is our research, user decision 2); they stay as context.

## D71 (2026-11-26): v7 development re-test and champion
- Routers re-tested (explore/v7/v7_dev.py, 5 seeds): SP-C, AND, SIZE, WIT, WIT-bool, LIN, FB, AND-IND, OR-IND, AND-FULLP, SP-MID (v4 B2 form), SP-MP2 (v4 B6 form). Not re-tested, with reason: the v1 function I or P or (C and (S or D or U)) routes a superset of its ML bit P, so it cannot cost less than the ML it contains; the v3 F programs on ML score bits are superseded by AND and WIT; the v4 ranking programs B0 to B9 reduce under safe routing to SP-C, SP-MID or SP-MP2; the T2 query-count programs measure query count, which total cost does not contain.
- Results in spec/ACCEPTANCE_V7.md section 9. T6-dev: every industry member misses critical regions (1 to 16 over 5 seeds) at cost 0.73 to 0.82; safe span programs LIN 0.3502, AND 0.3529, FB 0.3538, SP-C 0.3603.
- Champion AND (cheapest router with 0 misses on T6-dev, T7-dev and v6 HO5-new). LIN and WIT missed on HO5-new (D68).
- Most of the gain over IND is the SDP certificate information (AND-IND 0.3598 vs IND 0.7434 on T6-dev); the span-program structure lets that information act as a hard veto with no calibration.

## FREEZE v7 (2026-11-26, before any HO7-new row was read)
- Binding spec: spec/ACCEPTANCE_V7.md. Champion AND, primary comparator IND, metric total cost, rule in section 7. Driver: scripts/v7_eval.py with explore/v7/v7_lib.py and v7_dev.py; dry run on the dev test split passed (results/v7/dryrun_dev, equal to T7-dev). HO7-new is evaluated once, at this commit, after the build ends.

## D72 (2026-11-26 16:25 UTC): v7 held-out result (one run at dd56e8a)
- HO7-new: 4,080 regions, 841 critical, 180 bases, 6 new systems. AND total cost 0.2442, 0 misses over 5 seeds. IND 0.6903, misses 0, 1, 2, 0, 1 (all in Ni-W, max E_c/n 0.089).
- Primary: WIN (safety WIN, IND not safe; difference +0.446 [+0.403, +0.489]). Industry family: WIN. All ML members, research-grade included: WIN (full-clf-loso 0.2470, +0.0028 [+0.0012, +0.0047]; full-clf-pooled 0.2473).
- Not pre-registered, reported only: LIN 0.2419 and WIT 0.2424 (0 misses), SP-C 0.2539 (0 misses), AND-IND 0.2470 (4 misses). Report: docs/FINAL_REPORT_V7.md.
