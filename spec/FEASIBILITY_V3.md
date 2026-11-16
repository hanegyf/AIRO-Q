# Feasibility note v3 (wave 0)

Times are estimates from v2 measurements (UHF 22.4 ms and ED 7.0 ms per 3 to 6 atom region, single core; 20 worker processes available). No timing pilot was run: the workspace refused a 6-structure pilot build without the user's approval. A pilot (under 2 minutes) is requested with the first build, and any job that the pilot projects above 30 minutes is brought back to the user.

## 1. Jobs that need the user's approval

| job | what | estimate (20 processes) | new code |
|---|---|---|---|
| J1 augmentation of the development set | regenerate each Hamiltonian with `fragment_models`, rerun UHF, compute the signals for T, V, M, G; no ED | 5 to 15 min | one module per bit, one driver |
| J2 VQE energies for S9 | HVA L = 3 statevector VQE per region (sector dimension up to 400) | 30 to 90 min, pilot decides | numpy copy of the reference statevector HVA class (the reference file imports qiskit, which is not installed; the class itself needs only numpy and scipy, so no new dependency) |
| J3 Dev-L, 7 to 8 atoms, 150 base structures | UHF + ED | 5 to 20 min | config only |
| J4 Dev-C, coupled pairs, 300 base structures | UHF + ED on regions and on pair unions (up to 8 sites) | 10 to 30 min | pair generator |
| J5 HO-core, 1,000 base structures, with J1 and J2 signals | after the freeze | 15 min plus twice the J2 time | none |
| J6 HO-L, 300 base structures | after the freeze | 10 to 40 min | none |
| J7 HO-C, 300 base structures | after the freeze | 10 to 30 min | none |

## 2. S5 (7 to 8 atoms)

- `simulation/exact.py` already switches to sparse `eigsh` above dimension 900; the largest sector at 8 sites has dimension 4,900 (C(8,4) squared), so no solver change is needed. Expected 0.1 to 0.5 s per region.
- Code change: a config with `fragment_sizes: {7: 0.5, 8: 0.5}`. `quantum_cost_columns` is a closed formula in n and works unchanged (14 to 16 qubits). The hardware depth fit is extrapolated beyond its fitted range; S5 does not use it.
- Risk: the greedy partition can return smaller fragments when neighbours run out; test rows are filtered to n_sites >= 7.

## 3. S10 (coupled regions): needs a coupling term

Proposed definition, to be frozen in DECISIONS.md before J4:
- Regions of 3 to 4 atoms; bonded regions are matched into disjoint pairs P = (i, j); H_P = H_i + H_j + the hopping across the cut (already in the bond graph, currently discarded).
- E_c(P) = E_UHF(P) - E_ED(P) on the union; Delta_P = E_c(P) - E_c(i) - E_c(j).
- Error left by decisions z: sum over pairs of |E_c(P) - z_i E_c(i) - z_j E_c(j) - z_i z_j Delta_P|, per atom. Cost: z_i c_i + z_j c_j + z_i z_j (c_P - c_i - c_j), with c_P from `quantum_cost_columns` of the union. Routing both regions is one joint solve and leaves no error.
- Code: a pair generator (matching, union model, two solvers), a pair-aware objective in the evaluation module, neighbour features. Three to four Qwen-sized files.
- Risk: if Delta_P is small against E_c the scenario reduces to S1; the Dev-C build reports the share of error carried by Delta_P and the scenario is DROPPED with that number if the share is below 5%.

## 4. Per scenario

| scenario | data | code changes | status |
|---|---|---|---|
| S1 | HO-core | none beyond candidates | keep |
| S2 | development set, HO-core | subsampling in the harness | keep |
| S3, S4 | same | group-out split (S3 exists in v2; prototype is the same code path) | keep |
| S5 | J3, J6 | config | keep |
| S6 | same as S1; 1,735 development rows qualify for training, 1,150 for test | joint-shift filter | keep; low power is reported |
| S7 | same | budget-mode points, three extra eps values | keep |
| S8 | same | feature corruption at test time | keep |
| S9 | J2 | residual-error objective using reference `quantum_region_error` | keep, subject to the J2 pilot; fallback is the v2 calibration constant (47% recovered) for all regions, labelled as such |
| S10 | J4, J7 | section 3 | keep, with the 5% drop rule |
| S11, S12 | same as S1 | stream order and label corruption in `feedback/stream.py` (edit task) | keep |
| S13 | same; `reference/.../hw_fit.json` is read, not edited | cost column swap | keep |
| S14 | same | feasibility mask | keep |
| S15 | same; about 870 training rows per system | system filter | keep |
| S16 | all sets | audit module | keep |
| X, R, Q | same as S1 | price list, miss blocks, v2 speed formulas | keep |

No scenario is dropped at wave 0.

## 5. Risks in the bits (decided in wave 1)

- T (rigorous lower bound on E0). The Anderson bound (sum of exact sub-cluster ground energies, minimised over particle number, with a Lagrange multiplier on N) is rigorous. The Temple bound needs a rigorous lower bound on the first excited energy, which is not available without ED; unless wave 1 finds one, T uses Anderson only. Expected: low certificate coverage, because the bound gap is likely larger than E_c. Coverage is reported either way.
- V (E_UHF - E_VQE(L = 1) <= E_c). Rigorous only if the VQE state lies in a sector the oracle minimises over (imbalance <= 4); the test checks this on every row. Its charge is comparable to a full solve (the cost model charges per energy evaluation, not per layer), so V is likely to pay only in area X style accounting; the evaluation cap is a tuned parameter.
- M and G need the UHF orbitals, which the dataset does not store. J1 reruns UHF; a test requires the rerun E_UHF to equal the dataset column to 1e-8. If the random stream cannot be reproduced, mismatching rows are counted and reported.
- F6 needs cvxpy (installed). No new dependency is foreseen.
