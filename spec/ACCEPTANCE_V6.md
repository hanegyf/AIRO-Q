# AIRO-Q v6: goal and pre-registered acceptance

Status: FROZEN 2026-11-26, written on development data only, before any v6 held-out row was read. The user approved the design on 2026-11-26 ("Continue by pre-registering WIT"). Development evidence: explore/v6sp/ (probes 1 to 6) and the report "AIRO-Q v6: span-program gains beyond the certificate".

## 1. Question

On a new alloy system, does the span-program router WIT route regions more cheaply than the strongest equally informed ML router, when every skipped region must be safe?

## 2. Data

- Held-out: HO5-new (configs/v5_ho_new.yaml, seed 20261501; systems Al-Cu, Ni-Ti, Ti-Nb, Co-Cr, Ni-Mo, Fe-Co). The v5 thread built it and nobody has read it (D-v5 close). Files: data/v5_heldout_unread/ho_new_aug4.csv.gz and sec_ho_new.csv.
- The build is partial. Scope: regions with 3 to 5 sites that have a row in sec_ho_new.csv (a sector bound was attempted). A region without a row was not reached by the build; this does not depend on its label. A row with a status other than "optimal" stays in and counts as uncertified.
- Training and calibration: Dev-core train and val rows (the v5 loader, 3 to 5 sites). Only T6 is tested (HO5-core was never built).

## 3. Routers

Notation: C = [ub_site <= 0.07] (certificate), K = [lb_site > 0.07] (Krylov), M = the v5 CLF member (certified.py) with the loso zero-miss calibration on the 10 dev systems. z1 = logit(CLF probability), z2 = ub_site / 0.01.

- WIT (primary): route = AND(NOT C, OR(K, W)), W = [exp(b (z1 - a1)) + exp(b (z2 - a2)) >= 1]. (a1, a2, b) are chosen on dev by the probe 5 grid (explore/v6sp/probe5.py, grid_wit, best_rule): the largest skipped cost with zero misses on the leave-one-system-out scores of the dev train and val rows. One parameter set per seed.
- AND (secondary): route = AND(NOT C, OR(K, M)), M with the loso threshold (the lowest critical inner score).
- Context only (not in the decision): SP-C, WIT-bool, LIN, the ML leaf alone, the oracle.
- ML comparators: the six v5 members (reg, q95, clf) x (pooled, loso), fitted and calibrated on dev train and val, as in scripts/v5_eval.py run_test.
- Seeds 20261007 to 20261011 for every learned part.

## 4. Metrics

cost = routed quantum_cost / total quantum_cost; miss = critical regions (E_c / n > 0.07) that are skipped, summed over the five seeds. Reported also: max missed E_c / n.

## 5. Decision rule (the v5 rule, certified.verdict)

- Paired cluster bootstrap over base_id, 10,000 replicates, seed 778, of C_ML - C_router, each side the mean routing over the five seeds.
- A member is safe only with 0 misses on all five seeds.
- LOSS if the router misses any critical region on any seed, or if a safe ML member has an upper 95% bound below 0.
- WIN if the router misses none and every safe ML member has a lower 95% bound above 0 ("safety WIN" if no member is safe).
- TIE otherwise.
- The confirmatory claim is WIT only (one test, no multiplicity correction). AND is reported with its own status as a secondary result and cannot make the overall result positive.

## 6. Attribution (reported, not part of the decision)

The ablation ladder on the held-out data: SP-C, ML leaf alone (clf-loso), AND, WIT-bool, WIT, and LIN as the control.

## 7. Honesty rules

- Nothing in sections 2 to 5 changes after this file is committed. The held-out data is evaluated once, by scripts/v6_eval.py at the commit that adds this file.
- A bug fix after the freeze that does not change a rule is allowed only if recorded in the final report with the reason.
- A LOSS or TIE is reported with the same detail as a WIN.
