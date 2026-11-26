# AIRO-Q v5: final report

Date 2026-11-26. Pre-registration: spec/ACCEPTANCE_V5.md (draft, not frozen). Decisions: DECISIONS.md D63 to D68. Branch `v5` of hanegyf/AIRO-Q.

## Outcome

**Documented negative result on development data. No held-out evaluation was run.**

The certificate span-program router (SP-C) does not beat the strongest ML router on development data, in either pre-registered test. The user chose to freeze the design only if the span program led on development data (decision card, Nov 26). It did not lead, so the design was not frozen. The new held-out sets were not read.

| test | SP-C cost | misses | best safe ML router | its cost | difference (ML − SP) [95%] | status |
|---|---|---|---|---|---|---|
| T6-dev: new alloy system (leave one system out, 10 folds) | 0.3603 | 0 | clf-loso | 0.3541 | −0.0063 [−0.0085, −0.0043] | LOSS |
| T7-dev: known systems (dev test split) | 0.3763 | 0 | clf-pooled | 0.3488 | −0.0275 [−0.0369, −0.0188] | LOSS |
| T6-dev, best case: exact certificate for every 4-site region | 0.3475 | 0 | clf-loso | 0.3457 | −0.0018 [−0.0034, −0.0002] | LOSS |

- Scope: 12,118 development regions with 3 to 5 sites, 4,125 critical (E_c/n > 0.07). Cost is the routed quantum cost as a fraction of the total cost.
- T6-dev uses one seed (20261007) and 10,000 bootstrap replicates over base_id. T7-dev is the 1-seed table of the driver smoke test (the 5-seed tables were lost in a container restart; the log records the same status, LOSS).
- The perfect router costs 0.2936 on T6-dev.

## What v5 tested

1. **The function.** Each router decides, for each region, "quantum" or "classical". The safety rule says that a router must not skip a critical region. The metric is the cost of the routing that the router chose before it saw the test labels.
2. **The span program.** SP-C = OR(K, NOT C). C is the certificate bit "the SDP upper bound on E_c/n is at most 0.07". K is the Krylov bit "the lower bound on E_c/n is above 0.07". The program has no tuned parameter. It can never skip a critical region, because the SDP value is a proven lower bound on E_0.
3. **The new certificate.** The spin-sector SDP (src/airoq/v5/sdp_sector.py) adds the fixed N_up and N_down of the ground multiplet to the PQG conditions. It is valid by SU(2) symmetry, it had 0 violations on all development regions, and it has the same cost as the old bound. It certifies 59% of the regions (the old PQG bound certified less, see D65).
4. **The ML pool.** Three models (regression of E_c/n, 0.95 quantile regression, weighted classifier of the critical label), each with two safety calibrations (pooled validation, and leave-one-system-out). Every ML model gets every signal that SP-C reads.

## Why the span program loses

- **The ML classifier with leave-one-system-out calibration is also safe.** It missed no critical region on T6-dev. It routes about 0.6 points cheaper, because it uses all 50 features together. The certificate uses one bound.
- **The certificate is still loose on 5-site regions.** Of the 0.067 cost between SP-C and the perfect router, 0.054 comes from 5-site regions, 0.013 from 4-site regions, and almost none from 3-site regions.
- **A tighter bound also helps the ML router.** The fairness rule gives the bound to the ML router as a feature. When I made the 4-site certificate exact (the best case for the T2 conditions), SP-C improved by 1.3 points, but clf-loso improved by 0.8 points. The ML router stayed ahead.
- **The T2 conditions are too expensive here.** The PQG+T2 bound (src/airoq/v5/sdp_t2.py, 7 tests pass, checked against brute-force Fock-space values) takes about 30 s per 4-site region (100 times the sector bound) and runs out of memory on 5-site regions on this 4-core, 15 GB machine.
- **On the first probe, the span program looked good.** With 4-site regions only, SP-C was the only router with 0 misses in all 10 systems. With the 5-site regions added, the ML calibration had more data and became safe. This shows why the design must use the full scope before a freeze.

## What v5 shows that is still useful

- The certificate router is the only router that is safe by proof. Five of the six ML routers missed 1 to 15 critical regions on new alloy systems. The missed regions were near the threshold (largest missed E_c/n 0.083, against the tolerance 0.070).
- The safe ML router needs a careful calibration (leave one system out). The simple calibration on validation rows was not safe on new systems.
- The cost of safety by proof is small: 0.6 points on new systems.

## Integrity

- Development data only. The configs of the held-out sets (configs/v5_ho_new.yaml, configs/v5_ho_core.yaml) were committed before any held-out row existed (commit f3930f9). Part of HO5-new was built (all regions, and sector bounds for 3,069 of 4,338 regions with 3 to 5 sites). Nobody read its labels. The files are kept unread in /mnt/project-files/airo-q-v2/data/v5_heldout_unread/ for a later version.
- Tests: tests/test_v5_certified.py (9), tests/test_v5_eval.py (7), tests/test_v5_sdp_t2.py (7), all pass.
- Code authors: opus-implementer (certified.py, v5_eval.py, sdp_t2.py, the kit change); orchestrator (sdp_sector.py, specs, tests of v5eval, configs, reports).

## Orchestration change (user request)

Opus 5.5 high-effort implementers (opus-implementer) replace the Qwen workers, and the Sonnet 5.5 fallback is removed. This applies to the repository and to Claude outputs/orchestration-kit.sh. Both self-tests print ALL PASS.

## Options for v6 (not tested)

1. A cheaper strong certificate for 5-site regions, for example T2 restricted to the rows with k not in {i, j}, or a first-order SDP solver that works on the 1,000 RDM entries instead of the cone entries.
2. A hybrid router: route = AND(NOT C, clf-loso), that is, the certificate as a veto on the ML route. A parallel dev-only probe found 0.3512 with 0 misses, cheaper than both. This is a hybrid, so the fairness rules of v4 require a matching ML member, and the gain would belong mostly to the ML score.
3. Larger regions (8 to 14 sites) on a machine with more memory, where classical certificates cost more and a metric that charges for information can matter.
