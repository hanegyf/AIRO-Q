# AIRO-Q v5: goal and pre-registered acceptance

Status: DRAFT 2026-11-26, written on development data only, before any v5 held-out row exists. It becomes binding at "FREEZE v5" in DECISIONS.md. For this run, read this file wherever CLAUDE.md says spec/GOAL.md or spec/ACCEPTANCE.md.

## 1. Question

Does a certificate span-program router (SP-C) route regions more efficiently than the strongest equally informed ML router when every skipped region must be safe, on fresh held-out data?

- T6: new alloy systems. The held-out set HO5-new contains 6 alloy systems that are not in the development data.
- T7: new structures of the 10 development systems (HO5-core).

The user's definition stays: "a span program that beats the machine learning model in efficiency (better predicts which regions get computed where)".

## 2. Why v5 changes the test (development evidence, D63 to D66)

- v4 (T1) measured cost at matched total error. There, ML* is within about 0.25% of the perfect router, so no router can win (D61, the "AIRO-Q span program failure" chat).
- The user asked for a test that weights edge cases, where classical computation fails. A safety rule does this directly: a skipped critical region is a failure, whatever its size. The tolerance is the project's own label, E_c / n > 0.07, fixed since v1.
- An SDP lower bound on E_0 gives a proof that a region is safe. An ML score gives no proof. So the real contest is: safety on data that the router has not seen, and the cost of that safety.

## 3. Scope and data

- Regions with 3 to 5 sites. 6-site regions are excluded because their SDP costs about 75 CPU-seconds each, and v5 runs on a 4-core cloud machine. The generator is unchanged (6-site regions are built and then dropped before evaluation).
- Development data: Dev-core (configs/default.yaml), 12,118 regions with 3 to 5 sites.
- HO5-new: configs/v5_ho_new.yaml, seed 20261501, 180 bases, systems Al-Cu (A1), Ni-Ti (B2), Ti-Nb (A2), Co-Cr (A1), Ni-Mo (A1), Fe-Co (A2, B2).
- HO5-core: configs/v5_ho_core.yaml, seed 20261502, 150 bases, the 10 development systems.
- The HO4 sets are spent and are not used.
- Held-out ids are relabelled (mat_id "h" + id, base_id + 10^6). The driver asserts that dev and held-out ids do not overlap.

## 4. Signals

- e_sec: the S_z-sector PQG SDP lower bound (src/airoq/v5/sdp_sector.py). The bound fixes N_up and N_down to the S_z = 0 or 1/2 sector. This is valid because the Hubbard model is SU(2) symmetric, so the ground multiplet always has a member in that sector. On Dev-core n ≤ 4 the bound has 0 violations on 3,058 regions. It closes a median of 42% of the gap between the PQG bound and E_0 on a sample.
- On dev, e_sec is computed only where the PQG bound does not already certify. The sector bound is never looser, so the certificate bit is the same. On held-out data, e_sec is computed for every region.
- e_best = the larger valid lower bound (status "optimal" only). ub_site = (E_UHF − e_best + 1e-4·n) / n. lb_site = max(E_UHF − E_K, 0) / n (Krylov).

## 5. Routers

- SP-C (the champion, fixed before any data): route = OR(K, NOT C), with C = [ub_site ≤ 0.07] and K = [lb_site > 0.07]. The program has no tuned parameter. K lets the program skip the SDP solve where the Krylov bound already forces a route; the decisions are those of NOT C.
- ML members (each one gets every SP-C input as a feature, plus all v4 features and MP2):
  - REG: gradient boosting regression of E_c / n.
  - Q95: gradient boosting regression at the 0.95 quantile.
  - CLF: gradient boosting classifier of the critical label, weight 10 on critical rows.
- ML safety calibrations (both are applied to each member, so the pool has 6 members):
  - pooled: threshold = the lowest score of a critical region on the dev validation rows.
  - loso: leave-one-system-out over the 10 dev systems; threshold = the lowest score of a critical region over every inner held-out system. This is the strongest deployable calibration for a new system.
- Five seeds (20261007 to 20261011) set the feature subsampling of each model. A member is safe only if all five seeds have 0 misses.
- Reference rows (not routers in the contest): the perfect router, and each ML member at its hindsight zero-miss threshold (chosen on the held-out labels, so it cannot be deployed).

## 6. Metrics

- cost = routed quantum_cost / total quantum_cost on the held-out set.
- miss = the number of critical regions that the router skips. Also reported: the largest missed E_c / n, and the missed energy per site.
- Context only: the cost at matched error 0.010 (the v4 T1 metric), SP ranked by the bound per cost.

## 7. Decision rule (for T6 and T7 separately)

- Paired cluster bootstrap over base_id, 10,000 replicates, seed 778, of C_ML − C_SP for each ML member (the mean of the five seeds).
- LOSS if SP-C misses any critical region, or if any safe ML member has an upper 95% bound below 0 (it is significantly cheaper).
- WIN if SP-C misses none and every safe ML member has a lower 95% bound above 0. A WIN with no safe ML member means that every ML router failed the safety rule; the report states this case separately.
- TIE otherwise.
- Holm correction over the WIN claims of T6 and T7 at family level 0.05. The p-value of a WIN is the bootstrap one-sided p of the safe member with the smallest margin (1.0 with no safe member is not used; such a WIN is reported as "safety WIN").
- Overall positive result: at least one WIN after Holm.

## 8. Development expectation (filled in at the freeze)

See DECISIONS.md "FREEZE v5".

## 9. Attribution

The decisions of SP-C are a function of one certificate bit. A lookup table of the same bit gives the same decisions. So a gain belongs to the certificate (the sector SDP) and to the safety rule that uses it without calibration, not to the span-program mechanism.

## 10. Honesty rules

- Nothing in sections 3 to 7 changes after the freeze.
- Held-out data is evaluated once, with the frozen driver.
- A LOSS or TIE is reported with the same detail as a WIN.
