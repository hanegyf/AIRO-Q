# AIRO-Q v7: goal and pre-registered acceptance

Status: FROZEN 2026-11-26, written on development data only, before any HO7-new row was read. The user delegated the choice of the champion ("Pick the best, pre-register, then run the fresh held-out set once").

## 1. Question

On six alloy systems that appear in no earlier dataset, does the v7 span-program router send regions to quantum or classical hardware at a lower total cost than the industry-practice ML router, with no missed critical region?

## 2. User decisions (2026-11-26, Sumer)

1. The metric is total cost (section 4).
2. The ML comparator is the router that best matches industry practice and prior published research, not an ML that mirrors our own design (section 5).
3. Re-test every earlier span-program design that can win under these rules on development data, collect many metrics, choose the best, pre-register it, and run the fresh held-out set once.
4. A working prototype is due on 2026-12-06.

## 3. Data

- Held-out: HO7-new, configs/v7_ho_new.yaml (commit 26c2ed8, fixed before any held-out row existed). Seed 20261701, 180 bases, 3 variants per base. Systems: Al-Li (A1), Ti-Zr (A3), Ni-Nb (A1), Ni-W (A1), Ta-W (A2), Nb-Hf (A2). No system appears in development data, HO4 or HO5-new. Build: scripts/v7_build_ho.sh (the v5 pipeline: UHF and ED, v3 and v4 augmentation, sector SDP on every region with 3 to 5 sites).
- Scope: regions with 3 to 5 sites that have a row in data/v7/sec_ho_new.csv. A row whose status is not "optimal" stays in and counts as uncertified.
- Training and calibration: all ten development systems (Dev-core), with the split column as stored (train, val, test). Every learned part follows the v5 convention (fit on train, or on train and val, as stated per member).
- Seeds 20261007 to 20261011 for every learned part.

## 4. Total cost

For a router with routing vector r (1 = quantum) over regions i:

total(r) = sum_i [ q_i r_i SHOT_S QPU_USD_S + s_i(r) CPU_USD_S ] / sum_i q_i SHOT_S QPU_USD_S

- q_i: modelled circuit executions (column quantum_cost).
- SHOT_S = 2.5e-4 QPU-seconds per circuit execution (the IBM default repetition delay of 250 microseconds; assumption).
- QPU_USD_S = 96 / 60 USD per QPU-second (IBM Quantum pay-as-you-go list price, "starts at $96 USD / minute", ibm.com/quantum/pricing, read 2026-11-26).
- CPU_USD_S = 0.05 / 3600 USD per core-second (typical cloud on-demand price per vCPU-hour; assumption).
- s_i(r): classical certificate CPU-seconds that the router must spend on region i: measured Clarabel solve time of the sector SDP (sec_time; the held-out pipeline solves only the sector SDP), charged only where the router reads the certificate (lazy evaluation, v7_lib.sdp_seconds). ML inference and the UHF solve, which every router runs, are not charged.
- Total cost is normalised by the all-quantum cost, so 1.0 means "every region on quantum hardware".
- Development scale: the SDP cost is below 1e-4 of the quantum cost, so total cost and quantum cost agree to 4 decimals. A sensitivity table reports SHOT_S in {5e-5, 2.5e-4, 1e-3} and CPU_USD_S x {1, 100}.

## 5. Comparators

Primary comparator, IND ("industry practice"): a gradient-boosted decision-tree classifier (scikit-learn HistGradientBoostingClassifier, 300 iterations, learning rate 0.05, max_features 0.8, class weight 10 on critical rows) on the standard cheap region descriptors (airo_qs FEATS_ALL: structure, chemistry, condition, one-body and UHF diagnostics, plus quantum_cost; airoq.suite.direct.direct_features). It is fitted on the dev train rows. Its threshold is the lowest validation critical score (recall 1 on the validation split, "pooled" calibration), and it routes a region when its score is at or above the threshold.

Why this router:
- Prior research on the same decision (when a cheap method fails and an expensive one is needed) trains supervised ML on cheap descriptors and mean-field diagnostics: Duan, Liu, Nandy and Kulik, "Data-driven approaches can overcome the cost-accuracy trade-off in multireference diagnostics", J. Chem. Theory Comput. 2020; Duan et al., "Semi-supervised machine learning enables the robust detection of multireference character at low cost", J. Phys. Chem. Lett. 2020.
- Industry routing practice uses a learned score with a threshold set on held-out data to meet a quality target: Ong et al., "RouteLLM: learning to route LLMs with preference data", 2024 (arXiv 2406.18665); Chen et al., "FrugalGPT", 2023.
- Gradient-boosted trees are the standard model for tabular data of this size: Grinsztajn, Oyallon and Varoquaux, "Why do tree-based models still outperform deep learning on typical tabular data?", NeurIPS 2022 Datasets and Benchmarks.
- The research signals of this project (SDP bounds, Krylov bound, the v4 and v5 probes) are not IND inputs, because they are our own research, not industry practice (user decision 2).

Secondary comparators (the industry family, reported with their own verdict): IND-loso (same model, leave-one-system-out threshold), IND-RF (random forest classifier, the original AIRO-QS model choice), IND-reg (gradient-boosted regression of E_c per site, validation zero-miss threshold), IND-MP2 (IND with the MP2 correlation estimate as an extra input).

Context only (reported, not in any decision): the six research-grade v5 ML members (reg, q95, clf) x (pooled, loso) that read every feature, the SDP bounds included.

## 6. Routers

Notation: C = [ub_site <= 0.07] (SDP certificate: the region is not critical); K = [lb_site > 0.07] (Krylov certificate: the region is critical); M = the v5 CLF leaf with the loso zero-miss threshold.

- Primary (champion): AND = AND(NOT C, OR(K, M)). M is the v5 CLF on all research features (certified.fit_score "clf"), fitted on the dev train and val rows; its threshold is the lowest critical score among the leave-one-system-out scores of those rows (explore/v6sp/probe5.py fit_and). Selection rule (section 9): the cheapest router with 0 misses on every seed of T6-dev and T7-dev and of the v6 HO5-new run.
- Reported, not in the decision: SP-C = OR(K, NOT C); AND = AND(NOT C, OR(K, M)); SIZE, WIT, WIT-bool, LIN, FB (v6); AND-IND = AND(NOT C, OR(K, IND)); OR-IND = OR(K, IND); AND-FULLP (AND with the full-feature pooled CLF leaf); SP-MID; SP-MP2; the oracle; all-quantum.
- Attribution ladder (function level, reported): IND, OR-IND (adds the Krylov bit), AND-IND (adds the certificate veto to IND itself), SP-C (certificate only, no ML), the champion.

## 7. Decision rule

- Paired cluster bootstrap over base_id, 10,000 replicates, seed 778, of total(IND) - total(router), each side the routing averaged over the five seeds.
- A comparator is safe only with 0 misses on all five seeds. A miss is a skipped critical region (E_c / n > 0.07).
- LOSS if the champion misses any critical region on any seed, or if IND is safe and the upper 95% bound is below 0.
- WIN if the champion misses none and either IND is safe with the lower 95% bound above 0, or IND is not safe ("safety WIN").
- TIE otherwise.
- One confirmatory test (champion against IND), no multiplicity correction. The same rule is applied to the industry family and to all ML members and is reported as secondary results; they cannot change the primary status.

## 8. Metrics reported for every router

Total cost, quantum cost, SDP CPU-hours, misses per seed, largest missed E_c / n, missed energy, routed fraction, recall, precision, F1, waste (quantum cost spent on non-critical regions), edge cases (misses among critical regions with E_c / n in (0.07, 0.08]; routed fraction of non-critical regions with E_c / n in [0.06, 0.07]), cost on 5-site regions, per-system cost and misses, calibration of the score models (Brier, ECE, AUROC), and the price sensitivity of section 4.

## 9. Development evidence

Source: explore/v7/v7_dev.py, results/v7/dev/v7_dev.md and v7_dev.json (5 seeds, 10,000 bootstrap replicates).

T6-dev (outer leave-one-system-out over the 10 dev systems, 12,118 regions, 4,125 critical), total cost and misses over 5 seeds:
- Oracle 0.2936. LIN 0.3502 (0). AND 0.3529 (0). FB 0.3538 (0). SP-C 0.3603 (0). WIT 0.3493 (5), WIT-bool 0.3502 (5), SIZE 0.3498 (8), AND-FULLP 0.3487 (11), SP-MID 0.3602 (10), AND-IND 0.3598 (16).
- Industry family: IND 0.7434 (16 misses), IND-reg 0.7328 (10), IND-MP2 0.7562 (5), IND-RF 0.8156 (10), IND-loso 0.8186 (1). No industry member is safe on new systems.
- Research-grade context: full-clf-loso 0.3562 (0, the only safe one), full-clf-pooled 0.3530 (11), full-reg-pooled 0.3521 (53).
- AND against IND: +0.3905 [+0.3695, +0.4112] (primary status WIN); against every ML member: WIN (full-clf-loso is the only safe member and is significantly costlier).

T7-dev (dev train+val to test, 3,072 regions): AND 0.3506 (0), LIN 0.3461 (0), SP-C 0.3688 (0), IND 0.7054 (5 misses), full-clf-pooled 0.3476 (0). AND: primary WIN, all-ML TIE.

Selection. LIN and WIT missed critical regions on HO5-new in v6 (D68). AND had 0 misses on HO5-new and on every dev seed, and is the cheapest router with that record. SP-C (no learned part) is safe by construction but costs 0.0074 more on T6-dev and loses to the research-grade ML. FB is safe on dev but was never tested on held-out data and adds random audits.

Attribution on T6-dev (function level): IND 0.7434; OR-IND 0.7434 (the Krylov bit adds nothing); AND-IND 0.3598 (the certificate veto on IND itself removes 0.384); SP-C 0.3603 (the certificate alone); AND 0.3529 (a research-grade ML leaf inside the veto removes a further 0.007). Most of the gain over IND is the SDP certificate information, which IND does not read.

Total cost. The SDP costs 26.65 CPU-hours on T6-dev, about 1.3 USD, against about 4.1e7 USD of all-quantum cost, so total cost equals quantum cost to 7 decimals. The lazy route leaf and the early-stop certificate (v6 probes) save SDP time but cannot change total cost at these prices.

Expectation for HO7-new: primary WIN (about 90%), most likely as a safety WIN because IND misses critical regions on new systems; LOSS (about 10%) if the AND leaf misses a critical region. Against all ML members: TIE or WIN.

## 10. Honesty rules

- Nothing in sections 3 to 7 changes after the freeze commit. HO7-new is evaluated once, by scripts/v7_eval.py at the freeze commit.
- A bug fix after the freeze that does not change a rule is allowed only if the final report records it with the reason.
- A LOSS or TIE is reported with the same detail as a WIN.
- The gain of a router that reads the SDP certificate over IND comes partly from information that IND does not have. The attribution ladder separates the certificate information from the span-program structure, and the research-grade ML members show what an ML with the same information achieves.
