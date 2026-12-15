# AIRO-QS benchmark report

**What this is.** A small, honest proof-of-concept that tests one idea: *can a span-program routing rule decide which parts of a material need an expensive,
high-fidelity ("quantum") calculation, better than simpler alternatives?* It is a research prototype on a **reduced model of materials**, not a materials simulator.
All numbers below are read from files in `results/default/` and `results/default/tables/` (produced by `bash run_all.sh`); each table names its source file.

**Plain-English glossary** (every term used below).

| Term | Meaning |
|---|---|
| Region | A fragment of 3–6 neighbouring atoms cut out of a crystal. Regions never overlap, so the total energy is the sum of region energies. |
| Cheap solver | Unrestricted Hartree–Fock (UHF): a mean-field method that treats each electron as moving in the average field of the others. Fast, but misses electron–electron correlation. |
| Reference ("high-fidelity") solver | Exact diagonalisation (ED) of the same small Hamiltonian: the answer an ideal, noise-free quantum computer would give. |
| Correlation energy `E_c` | `E_UHF − E_ED ≥ 0`: the energy that mean-field theory misses in a region, in "model-eV" (the units of our reduced model). |
| Error of a routing | Total `E_c` of the regions left with the cheap solver, divided by the number of atoms: model-eV per atom. |
| Critical region | A region with `E_c` per atom above 0.07 model-eV. (A design choice; 32.7% of regions are critical.) |
| Router | A rule that sends each region to the quantum solver (1) or keeps it classical (0). |
| FNR (false-negative rate) | Share of critical regions the router kept classical. The dangerous mistake. |
| Cost | Modelled number of quantum-circuit executions of the routed regions (see §3.5; an assumption-based model, not a measurement). |
| Matched error | Comparing routers at the same final error, by asking "how much quantum cost does each need to get the error down to this level?". |
| Span program | A target vector plus a list of input vectors tagged with input bits. It *accepts* an input iff the target lies in the span of the vectors whose bits are on (§2). |
| Witness | A short certificate for the accept/reject answer of a span program (§2). |
| Query | One read of one input bit by an algorithm. Query complexity counts reads. |

---

## 0. Summary

1. **Hypothesis result: not supported in its main form.** The span-program router (AIRO-QS, "D") does **not** beat machine learning alone on quantum cost at matched error.
   It is cheaper than ML-only at the tightest tolerance (−4% cost at 0.005 model-eV/atom, interval excludes 0) and costlier at looser ones (+2% at 0.03). Its false-negative rate
   at the primary operating point is higher (3.2% vs 0.5% for ML-only). It clearly beats the *naive* routers: a single tuned physical descriptor (−3% to −10% cost) and the same Boolean rule
   without the ML bits (−10% to −14%).
2. **The span program contributes nothing to classification accuracy, by construction.** It computes the routing rule `f` exactly (0 mismatches on all 64 inputs and on 205,608 dataset rows),
   so decisions are identical to evaluating `f` directly. Its value is a certified query-complexity accounting, human-readable certificates (witnesses) and a route to a quantum evaluation algorithm.
3. **Query model (theory plus exact simulation).** For one region, the quantum span-program algorithm needs **14 queries versus at most 6 classical reads** for error ≤ ⅓. It only wins
   for the composed question "does any of M regions need the expensive solver?" with **M ≥ 6** (30 vs 36 queries), and only if the bits can be read coherently at unit cost, which they cannot in this pipeline.
   **No quantum advantage and no wall-clock saving is claimed.**
4. **Resource-aware routing helps, but not because of the span program.** A budget-constrained knapsack (D-RA) needs 3–11% less quantum cost than threshold routing (D) at matched error, but the same knapsack
   *without* the span-program gate does as well or slightly better. The gain comes from cost-aware allocation.
5. **Routing at all saves a lot; machine learning adds a modest amount on top.** To bring the error from 0.054 (classical-only) down to 0.01 model-eV/atom, the best single physical descriptor (B2) needs 59% of the quantum cost of routing every region, the ML-based routers 54–58% (D: 57%), the rule without ML bits 63%, and the unrealisable oracle 52%. ML's edge over B2 is 1–2 points at 0.01 (for C the interval includes 0: −1.5% [−3.9, +1.1]) and about 4 points (−9.5%) at 0.02, so most of the saving over routing everything is already available from one tuned physical indicator.
6. **The quantum solver itself is the weak link.** A finite-depth variational circuit (3 layers) recovers only about 47% of the missing correlation energy even with no noise, and under a simple noise model a two-qubit error rate of about 1×10⁻⁴ already cancels the benefit.

---

## 1. Research question and hypotheses

**Research question.** Given a material cut into regions and a limited quantum budget, does routing with a Boolean rule evaluated by a span program reach a target accuracy with less quantum cost,
fewer missed critical regions, or better generalisation than (a) the classical solver alone, (b) naive hybrid rules, (c) machine learning alone?

**The four-way comparison.**

| Label | Router | Information used |
|---|---|---|
| **A** | Classical-only (never route) | none |
| **B1** | Naive fixed rule: route regions next to a vacancy or with a bond strained by more than 5% | geometry |
| **B2** | Naive tuned: the best single physical descriptor with its threshold tuned on validation data | one of correlation index, spin contamination, strain, `U/W` |
| **C**, **C+** | ML-only: one threshold on the ML probability of being critical. C uses structural features; C+ also sees the cheap solver's output (a stronger comparator) | ML |
| **D** | **AIRO-QS**: six threshold bits fed to `f`, evaluated by the span program | physics bits + ML bits |
| **D-RA** | AIRO-QS resource-aware: span-program gate plus 0-1 knapsack under a budget and hardware limits | as D plus predicted energy and cost |

Controls added for honesty: `C-grid` (ML-only searched on the same fine threshold grid as D), `D-coarse` (D with a coarse grid), `D-noML` (the rule with the ML bits removed),
`D-vote` (a 2-of-6 vote function instead of `f`), `RA-nogate` (knapsack without the span-program gate), `Oracle` (ranks regions by their true `E_c` per cost; not realisable).

**Pre-specified hypotheses** (`docs/DESIGN.md` §6; the decision rule is fixed in `experiments/summarize_results.py`).

* **H1** At matched error, D needs less quantum cost than ML-only.
* **H2** At equal quantum budget, D has a lower FNR than ML-only.
* **H3** On unseen chemical systems D degrades less than ML-only.
* **H4** Under qubit, depth and budget limits, constrained optimisation beats "route first, truncate later".
* **H5** (mathematical) The span program's decisions equal `f` on all inputs, so it adds no accuracy by itself.
* **H6** (theory) Quantum query cost of `OR_M ∘ f` scales as `√M · Adv±(f)` versus `M` classical scans.

**Decision rule.** At each evaluation point, take the 95% cluster-bootstrap interval of the paired difference. "A wins" if the whole interval is on A's favourable side.
**Supported** = A wins at a strict majority of points; **refuted** = A loses at a strict majority; otherwise **not supported**.
The rule was written before the final fine-grid results existed but after the coarse-grid run had been seen; one detail (no verdict for the two-setting condition-shift results) was decided after seeing them.
(`DESIGN.md` §6 originally said "refuted if the interval includes 0 or is negative on most ε", which is stricter against D. Under that wording H1 against ML-only is *refuted*; both readings are shown.)

---

## 2. The span program (exact formulation)

Full derivations: `docs/MATH_SPEC.md`. Code: `src/airo_qs/span_program/`. Exhaustive tests: `tests/test_span_program.py`.

| Item | Definition in this project |
|---|---|
| **Input variables** | Six bits `x = (I, P, C, S, D, U)`, each "continuous indicator ≥ its threshold": **I**nstability (UHF spin contamination), **P**rediction (calibrated ML probability of being critical), **C**orrelation index (`(U/W)` × half-filling weight), **S**train (largest bond-length deviation), **D**efects (coordination deficit plus unlike-neighbour fraction), **U**ncertainty (disagreement between the ML trees). |
| **Boolean function** | `f(x) = I ∨ P ∨ (C ∧ (S ∨ D ∨ U))`. Monotone (more evidence never lowers the decision) and read-once (each variable appears once). 55 of the 64 inputs give `f = 1`. |
| **Target vector** | `t = (1, 0)ᵀ` |
| **Input vectors** | `A = [[1, 1, ½, ½, ½, ½], [0, 0, ½, −½, −½, −½]]`; column `k` is available iff `x_k = 1`. |
| **Acceptance condition** | `P` accepts `x` iff `t ∈ span{available columns}`, i.e. `A_x w = t` has a solution. |
| **Positive witness** | `w` with `A_x w = t`; size `‖w‖²` (minimum norm). Names the evidence for escalation. |
| **Negative witness** | `ω` with `ω A_x = 0` and `ω t = 1`; size `‖ωA‖²`. Proves the region may stay classical. |
| **Witness size** | `W = √(W₊ W₋)`: unweighted program `W₊ = 2, W₋ = 5, W = √10 ≈ 3.162`; leaf-weight-optimised program `W = √6 ≈ 2.449`. |
| **Link to quantum query algorithms** | `min_P W(P) = Adv±(f)` (Reichardt 2009) and `Q(f) = Θ(Adv±(f))` (Lee et al. 2011). Our independent SDP gives `Adv±(f) = 2.4495 = √6`, equal to the optimised program's `W`: the program is optimal. Classical worst-case reads: `D(f) = 6`. |
| **What runs on a quantum computer** | **Implemented and simulated:** the phase-estimation walk circuit for `f` (Qiskit; 9 qubits and 7 oracle calls per run at `t = 3`; exact statevector agrees with the dense-matrix reference to 1×10⁻¹³). **Theory only:** the polylogarithmic reflection about the kernel for large formulas; finding all critical regions among `M`. **Not run:** any hardware. |

**Tests against an independent implementation** (`results/default/exp1_routing_correctness.json`): span-program acceptance equals plain-Python `f` on all 64 inputs for `f`, for the no-ML variant and for the 2-of-6 vote
(192 patterns, 0 mismatches), and on all 205,608 dataset rows (13 tuned operating points × 15,816 regions, 0 mismatches).

---

## 3. Benchmark

### 3.1 Data (and what could not be used)

* **Public databases were not reachable.** Materials Project, JARVIS-DFT, OQMD and the other candidates are blocked by this sandbox's network policy (HTTP 403). **No database structure was used.**
  A loader (`load_external_structures`, folder `data/external/`) accepts user-supplied CIF/POSCAR files and sends them through the same code path; **it is implemented but was not exercised on database files here.**
* **Structures are generated** from six crystal prototypes (fcc A1, bcc A2, hcp A3, B2, L1₂, L1₀) for 10 alloy systems (Ni-Al, Ni-Cr, Ni-Fe, Ni-Co, Fe-Cr, Fe-Al, Ti-Al, Ti-V, Nb-Mo, Co-Al)
  from ASE's experimental elemental reference data with an additive-volume rule, then perturbed: vacancies (≤ 6%), strain (≤ 3%), thermal displacement (100–1500 K), antisite swaps (≤ 8%).
* **Size.** 500 base structures × 3 perturbed variants = 1,500 materials, **15,816 regions** (3 atoms: 1,969; 4: 4,696; 5: 5,453; 6: 3,698).
* **Model.** One orbital per atom, Hubbard-type Hamiltonian
  `H = Σ ε_i n_iσ − Σ t_ij (c†_iσ c_jσ + h.c.) + Σ U_i n_i↑ n_i↓`, with on-site energy `ε_i = −κ χ_i` (Pauling electronegativity `χ`), hopping `t_ij = t₀ (d_ref/r)⁵` and on-site repulsion
  `U_i = U₀ g` (`g` = 1 for 3d, 0.7 for 4d, 0.55 for 5d, 0.45 for sp metals). All parameters are in `configs/default.yaml` and are **assumptions, not fits to DFT.**
* **Why this is defensible and where it is not.** Geometry, species, defects and strain are real inputs to the model, and the exact solver gives a true region-by-region ground truth. But absolute energies say nothing about real alloys.
  Exact diagonalisation is classically cheap here (summed over all 15,816 regions: 110 s for ED, 354 s for our UHF with 4 starting guesses), so **no quantum advantage is possible in this benchmark**; it tests *allocation logic*.

### 3.2 Splits and leakage control

* The unit of splitting is the **base structure**: all variants of one base structure stay together. 275 / 100 / 125 base structures → 8,613 / 3,211 / 3,992 regions (train / validation / test). Verified: zero base structures shared between splits (notebook 2).
* ML models, scalers and the isotonic calibration are fitted on **training** rows only (calibration uses out-of-bag predictions). Every router's thresholds are tuned on **validation** only. Test rows are used once.
* Critical fraction: 32.1% train, 34.3% validation, 32.7% test; by system from 3.8% (Ni-Co) to 79.1% (Ti-V). Critical regions hold 54% of all correlation energy, so the error budget also depends on sub-critical regions
  (the error-vs-cost results use continuous `E_c`, not the 0.07 label).
* The 0.07 threshold is a design choice: moving it to 0.04 or 0.10 changes the critical fraction to 67% or 8%. **A retraining sensitivity study was not run.**

### 3.3 Models

* **ML** (`src/airo_qs/models/ml.py`): random forests (300 trees, min leaf 3). Outputs: calibrated probability `P`, tree disagreement `U`, and a regression head `ê` for `E_c` per atom. No deep learning, deliberately.
  Two feature sets: **structure-only** (geometry, composition, one-body descriptors; available before any solver runs) and **all** (adds the UHF output).
* **Quality on test data** (5 seeds, `exp2_scores_auroc.csv`): AUROC for "critical" 0.956 (structure) and 0.963 (all); calibration error 0.010 / 0.012; Brier score 0.077 / 0.072; `U` predicts where the ML is wrong with AUROC 0.851.
  Single physical indicators alone: correlation index 0.789, UHF instability 0.719, strain 0.535, defects 0.511.

### 3.4 Router tuning (identical for every router)

"Eps mode": the cheapest validation operating point whose validation error ≤ ε. "Budget mode": the lowest-error point whose validation cost ≤ B. Boolean-router thresholds are found by **exhaustive search** over a quantile grid (the true validation optimum on that grid).
Five independent ML trainings (seeds 20261007–20261011); intervals come from a **cluster bootstrap over base structures** (1,000 replicates).

### 3.4a A post-hoc change, disclosed

The first full run gave D's ML bit a coarse 6-level grid while ML-only had a continuous threshold. That handicapped D, so a finer grid for the `P` bit (21 levels) was added **after seeing those results**. Both runs are kept
(`results/default/coarse_grid_run/`; router `D-coarse`), and the control `C-grid` searches ML-only on D's grid. With the coarse grid, D's FNR was *worse* than ML-only at equal budget (a refutation of H2); with the fine grid it is no longer significantly different from structure-only ML (C) at 3 of 4 budgets (and it is worse than ML with UHF output, C+, at 2 of 4).

### 3.5 Cost model for the quantum solver (assumptions flagged)

* **Qubits** `q = 2 × atoms` (Jordan–Wigner, one qubit per spin orbital): 6 to 12.
* **Shots per energy estimate** `(λ₁/ε_q)²`, with `λ₁` the 1-norm of the Pauli coefficients of `H` and precision `ε_q = 0.25 × 0.07 × atoms` **[assumption]**; **100 energy evaluations per solve [assumption]**. Cost = shots × 100.
* **Circuit size** (measured on transpiled Qiskit circuits, basis {cx, rz, sx, x}): CX count is exactly `L(8·bonds + 2·atoms + 4·jw_span)` per `L` ansatz layers; depth is a regression on circuit features (R² = 0.995); `L = 3`.
* **Solver** (`src/airo_qs/quantum/hva.py`): UHF-initialised Hamiltonian-variational ansatz, optimised by COBYLA, simulated exactly in the symmetry sector (validated against Qiskit circuits to 10⁻¹⁵). Calibrated on 48 regions.
* **Reference result for all routed regions** is the exact (ED) energy (an ideal solver); the finite-depth and noisy cases are separate (§4.6).

---

## 4. Results

All results are on **held-out test data**. "Cost fraction" is the share of the cost of routing every region (3.53×10¹⁰ modelled circuit executions on the test set; 37,434 qubits and 1.43×10⁶ CX in total).
The all-classical error on the test set is **0.0541 model-eV/atom**.

### 4.1 Experiment 1: routing correctness (H5)

0 mismatches between span-program acceptance and the independent Boolean code on 64 inputs × 3 functions and on 205,608 dataset rows. Witness sizes and the SDP bound are in §2. Notebook 1 shows worked examples.
**Verdict: supported (exact).**

### 4.2 Experiment 2: classification (mean of 5 seeds; operating point tuned on validation for error ≤ 0.01)

| Router | Accuracy | Precision | Recall | F1 | **FNR** | Regions routed | Test error | Cost fraction |
|---|---|---|---|---|---|---|---|---|
| A classical-only | 0.673 | – | 0.000 | – | 1.000 | 0.0% | 0.0541 | 0.000 |
| B1 naive fixed rule | 0.345 | 0.327 | 0.949 | 0.487 | 0.051 | 94.9% | 0.0022 | 0.956 |
| B2 naive tuned | 0.654 | 0.484 | 0.871 | 0.622 | 0.129 | 58.9% | 0.0121 | 0.554 |
| C ML-only (structure) | 0.697 | 0.520 | 0.995 | 0.683 | **0.005** | 62.8% | 0.0101 | 0.575 |
| C+ ML-only (all features) | 0.720 | 0.539 | 0.997 | 0.700 | **0.003** | 60.5% | 0.0104 | 0.555 |
| D AIRO-QS | 0.703 | 0.525 | 0.968 | 0.681 | 0.032 | 60.3% | 0.0111 | 0.550 |
| D without ML bits | 0.633 | 0.468 | 0.887 | 0.613 | 0.113 | 62.0% | 0.0116 | 0.570 |
| D, 2-of-6 vote | 0.703 | 0.525 | 0.987 | 0.685 | 0.013 | 61.6% | 0.0107 | 0.554 |
| Oracle (not realisable) | 0.736 | 0.554 | 0.993 | 0.711 | 0.007 | 58.7% | 0.0100 | 0.517 |
| D-RA resource-aware | 0.706 | 0.528 | 0.978 | 0.685 | 0.022 | 60.7% | 0.0100 | 0.536 |

Source: `tables/exp2_eps_0.010.csv`; figure 3. Validation-tuned points do not guarantee the same test error (B2 reaches 0.0121). Because test errors differ slightly, **use §4.4 for fair cost comparisons**.
B1 routes 95% of regions: thermal disorder pushes almost every region above the 5% strain trigger, so B1 is a near "route everything" baseline and B2 is the fair naive comparator.

### 4.3 Experiment 3: quantum-resource usage

At the validation-tuned ε = 0.01 point (mean of 5 seeds; % of the value when every region is routed; `tables/exp2_operating_points_mean_over_seeds.csv`, figure 4):

| Router | Regions routed | Qubits allocated | Two-qubit gates (modelled) | Circuit executions (modelled) | Largest circuit |
|---|---|---|---|---|---|
| B1 | 94.9 | 95.4 | 96.4 | 95.6 | 12 qubits |
| B2 | 58.9 | 60.3 | 61.7 | 55.4 | 12 |
| C | 62.8 | 62.5 | 62.5 | 57.5 | 12 |
| C+ | 60.5 | 60.6 | 60.9 | 55.5 | 12 |
| D | 60.3 | 60.6 | 60.6 | 55.0 | 12 |
| D-RA | 60.7 | 61.3 | 61.4 | 53.6 | 12 |

At ε = 0.02: D routes 42.0% of regions and uses 36.1% of the circuit executions (C: 41.5% and 36.1%; B2: 52.8% and 43.6%). **Every router still needs the largest 12-qubit circuits** for some regions; the saving is in *how many* regions are routed, not in smaller circuits.

### 4.4 Experiment 4: error versus cost, matched error (bootstrap, 5 seeds)

Cost fraction needed to reach each test error (`tables/exp4_cost_at_matched_error.csv`; figures 5 and 6):

| Router | error 0.005 | error 0.010 | error 0.020 | error 0.030 |
|---|---|---|---|---|
| B2 naive tuned | 0.719 | 0.589 | 0.421 | 0.272 |
| C ML-only | 0.729 | 0.581 | 0.381 | 0.241 |
| C+ ML-only (all) | 0.712 | 0.566 | 0.375 | 0.241 |
| C-grid | 0.729 | 0.582 | 0.382 | 0.242 |
| **D AIRO-QS** | **0.698** | **0.571** | **0.383** | **0.246** |
| D without ML bits | 0.801 | 0.634 | 0.441 | 0.287 |
| D, 2-of-6 vote | 0.699 | 0.568 | 0.382 | 0.246 |
| D-RA | 0.672 | 0.537 | 0.355 | 0.218 |
| Knapsack, no gate | 0.652 | 0.534 | 0.355 | 0.218 |
| Oracle | 0.635 | 0.517 | 0.342 | 0.208 |

Paired relative cost difference, first router minus second, as % of the second's cost; 95% interval in brackets (`tables/exp4_paired_relative_cost_difference.csv`). Negative = first router cheaper.

| Comparison | 0.005 | 0.010 | 0.020 | 0.030 |
|---|---|---|---|---|
| D vs C | −4.2 [−6.0, −2.5] | −1.7 [−3.7, +0.1] | +0.5 [+0.1, +1.0] | +2.1 [+0.8, +3.6] |
| D vs C+ | −1.9 [−3.1, −0.7] | +1.0 [−0.9, +2.6] | +2.1 [+1.3, +2.9] | +2.2 [+0.9, +3.6] |
| D vs C-grid | −4.3 [−6.1, −2.7] | −1.9 [−3.8, −0.1] | +0.4 [−0.1, +0.8] | +2.0 [+0.5, +3.5] |
| D vs B2 | −2.9 [−4.7, −1.2] | −3.1 [−4.1, −2.2] | −9.0 [−11.3, −6.9] | −9.5 [−11.6, −7.7] |
| D vs D without ML bits | −13.2 [−16.8, −9.8] | −9.9 [−15.4, −4.3] | −13.3 [−15.8, −10.9] | −14.3 [−17.1, −11.7] |
| D vs Oracle | +10.0 [+8.0, +12.3] | +10.4 [+9.1, +11.9] | +12.0 [+10.2, +14.0] | +18.5 [+16.0, +21.5] |
| D-RA vs D | −2.9 [−4.9, −0.6] | −6.0 [−7.2, −4.9] | −7.2 [−8.6, −5.9] | −11.4 [−13.1, −9.9] |
| D-RA vs knapsack without gate | +3.6 [+1.3, +6.7] | +0.5 [0.0, +1.1] | 0.0 [−0.3, +0.3] | 0.0 [−0.4, +0.4] |
| D with 2-of-6 vote vs D | +0.1 [−0.1, +0.3] | −0.5 [−1.3, +0.1] | −0.2 [−0.8, +0.3] | 0.0 [−1.8, +1.9] |

Reading: **D and ML-only are within about ±2% of each other and the sign depends on the target.** ML gives its biggest gain over the physics-only routers at looser targets
(C vs B2: −9.5% at 0.02), but at the tightest targets ML-only is *not* clearly better than the best single physical descriptor (C vs B2: +1.3% [−1.4, +4.4] at 0.005). Against the oracle ranking (which sees the true labels and cannot be built), D is 10–19% costlier, ML-only 9–16% costlier and B2 13–31% costlier across the four targets; only the two knapsack variants (D-RA and knapsack without gate) come close, at 3–6% above the oracle.

**FNR at equal budget** (budget = share of the all-routed cost; `tables/exp4_fnr_at_equal_budget.csv`):

| Router | 15% | 25% | 35% | 50% |
|---|---|---|---|---|
| B2 | 0.563 | 0.378 | 0.228 | 0.218 |
| C | 0.538 | 0.251 | 0.106 | 0.022 |
| C+ | 0.546 | 0.245 | 0.091 | 0.016 |
| C-grid | 0.572 | 0.341 | 0.229 | 0.030 |
| **D** | **0.506** | **0.259** | **0.111** | **0.022** |
| D without ML bits | 0.640 | 0.469 | 0.335 | 0.201 |
| D-RA | 0.524 | 0.308 | 0.180 | 0.046 |
| Oracle | 0.502 | 0.254 | 0.099 | 0.006 |

D − C: −3.2 [−4.8, −1.7] points at 15%; +0.7 [−0.9, +2.4] at 25%; +0.6 [−0.8, +2.0] at 35%; 0.0 [−0.5, +0.4] at 50%. D is better than structure-only ML only at the smallest budget and tied elsewhere. Against ML with UHF output (C+), D − C+ is −4.1 [−5.7, −2.3] points at 15%, +1.4 [−0.3, +3.1] at 25%, +2.0 [+0.6, +3.6] at 35% and +0.7 [+0.0, +1.4] at 50%, so D is *worse* than C+ at the two larger budgets. (At 15% every router misses about half the critical regions: the budget cannot cover them.)

### 4.5 Experiment 5: generalisation

* **Leave-one-chemical-system-out (10 systems; `tables/exp5_generalisation_summary.csv`; figure 7).** Cost needed to reach a target error equal to 10%, 20% or 40% of the held-out all-classical error, D relative to the other router:
  vs C: −7.8% [−13.8, −2.4], −8.0% [−14.3, −3.0], −7.9% [−18.5, +0.9] (D cheaper in 26 of 30 system × target cells);
  vs C+: −4.2% [−8.9, −0.8], −0.3% [−2.6, +2.6], −1.2% [−5.3, +3.0] (21 of 30);
  vs B2: −2.4% [−10.9, +3.7], −3.3% [−8.6, +1.4], −3.7% [−7.2, −0.5] (19 of 28).
  So D degrades less than **structure-only** ML on unseen chemistry; it does not beat ML given the UHF output.
  A plausible reason is that the physics bits (instability, correlation index) transfer across systems while structure-only ML must extrapolate; **this explanation was not tested.**
* **Condition shift (train at low temperature or low vacancy density, test at high).** Only two settings, so no meaningful interval; descriptive only. Mean cost fraction at the 20% target under shift:
  B2 0.572, C 0.567, C+ 0.552, D 0.553; for held-out rows from the training condition: 0.600, 0.581, 0.570, 0.578. D vs C: −5.0%, −2.4%, +2.1% at the three targets under shift (−2.6%, −0.6%, +3.6% in-distribution).

### 4.6 Experiment 6: robustness and hardware sensitivity

Single ML seed (20261007), no confidence intervals (`tables/exp6_*`; figure 8).

* **Threshold perturbation** (all thresholds moved by ±5/10 percentile points of the training distribution, from the ε = 0.01 point). D is more fragile in FNR: at +0.05, D's FNR rises from 0.057 to 0.103 while C's rises from 0.008 to 0.017; at +0.10, 0.144 vs 0.045. Costs fall as expected (D 0.54 → 0.45).
* **Feature noise** (Gaussian noise of 0 to 0.5 training standard deviations added at test time, thresholds frozen). Error never exceeded 0.0121 for any router (the maximum is B2 without noise). ML-only routers respond by routing more regions
  (C cost fraction 0.57 → 0.88 at noise 0.5, FNR stays at 0.15%); D's cost rises less (0.55 → 0.65) but its FNR rises (0.047 → 0.092).
* **Qubit and depth limits** (budget 35% of the unconstrained cost; D error): no limit 0.0218; ≤ 10 qubits 0.0255; ≤ 8 qubits 0.0364; ≤ 6 qubits 0.0491 (only 3-atom regions fit, so almost nothing can be fixed; the classical-only error is 0.0541).
  D-RA has lower error than D in 19 of 32 (setting, budget) pairs, identical in 12 and higher in 1 (by 0.00002); mean −1.8% error, −5.2% with no limit.
* **Imperfect quantum solver** (`exp6_break_even.json`, `exp6_quantum_noise.csv`): the 3-layer variational circuit recovers **47%** of `E_c` on average even without noise (54% for 3–4 atoms, 43% for 5, 37% for 6). Routed with D, the test error is
  0.034 with that solver and no noise, versus 0.0115 for an exact solver and 0.054 classical-only. With global depolarising noise (a crude model), error is 0.037 at p = 10⁻⁵, **0.066 at p = 10⁻⁴ (worse than classical-only)** and 0.29 at 10⁻³.
  The break-even two-qubit error rate below which a routed region beats UHF has median 1.1×10⁻⁴ (5th to 95th percentile of critical regions: 3.8×10⁻⁵ to 8.1×10⁻⁴); median 342 CX per routed circuit.

### 4.7 Experiment 7 (theory): query model and quantum circuit (H6)

* One region: quantum QPE walk **14 queries** (2 runs × 7 calls at `t = 3`) versus **6** classical reads at worst. Acceptance probability ≥ 0.50 on accepted inputs and ≤ 0.045 on rejected ones at `t = 3`.
* `OR_M ∘ f`: witness size grows as `√M · W(f)` (`W₊` fixed, `W₋ = M·W₋(f)`). Queries (quantum / classical): M = 2: 14 / 12; M = 3: 30 / 18; M = 5: 30 / 30; **M = 6: 30 / 36**; M = 12: 62 / 72; M = 24: 62 / 144.
  M ≤ 3 is exhaustive; M ≥ 4 uses a restricted input family that contains the extremal cases.
* One circuit run at `t = 3`: 9 qubits, depth 34,126, 16,249 CX, because the reflection about the kernel is a generic dense unitary here. The efficient formula-based reflection is **theory only**.

---

## 5. Verdicts on the hypotheses (applied mechanically)

(`results/default/hypothesis_verdicts.json`; the rule is in §1.)

| Hypothesis | Comparison | Verdict | Evidence |
|---|---|---|---|
| **H1** cost at matched error | D vs ML-only (C) | **Not supported** (refuted under the DESIGN §6 wording) | D cheaper at 1 of 4 targets, costlier at 2, tied at 1 |
| | D vs ML-only with UHF output (C+) | **Not supported** | cheaper at 1, costlier at 2, tied at 1 |
| | D vs C-grid (post-hoc control) | **Not supported** | cheaper at 2, costlier at 1 |
| | D vs naive tuned single descriptor (B2) | **Supported** | cheaper at 4 of 4 (−3% to −10%) |
| | D vs D without ML bits | **Supported** | cheaper at 4 of 4 (−10% to −14%) |
| **H2** FNR at equal budget | D vs C | **Not supported** | lower at 1 of 4 budgets, tied at 3 |
| | D vs C+ | **Not supported** | lower at 1, higher at 2 |
| | D vs C-grid / B2 / D without ML | **Supported** | lower at 4 of 4 |
| **H3** unseen systems (leave-one-system-out) | D vs C | **Supported** | cheaper at 2 of 3 targets (third interval touches 0) |
| | D vs C+ ; D vs B2 | **Not supported** | 1 of 3 each |
| | condition shift | descriptive only | 2 settings |
| **H4** resource-aware | D-RA vs D at matched error | **Supported** | cheaper at 4 of 4 (−3% to −11%) |
| | attribution to the span-program gate | **Not supported** | knapsack without gate is as cheap or cheaper (the gated version is costlier by +3.6% at 0.005 and, marginally, by +0.5% [0.0, +1.1] at 0.01; tied at 0.02 and 0.03) |
| **H5** span program equals `f` | all 64 inputs and 205,608 dataset rows | **Supported (exact)** | 0 mismatches; adds no accuracy beyond `f` |
| **H6** query model | | **Theory plus exact simulation, not an empirical test** | 14 vs 6 queries for one region; quantum below classical from M = 6 |

**Overall: the central hypothesis (span-program routing beats ML-only routing) is not supported.** What *is* supported: routing with several physical and ML indicators beats a single physical indicator and beats the same rule without ML;
constrained optimisation beats threshold routing under a budget (but not because of the span program); and the span program is a correct, optimal-witness implementation of the rule.

---

## 6. What is implemented, simulated, theory, and future work

| Item | Status |
|---|---|
| Span program for `f`: construction, acceptance, witnesses, witness size, SDP adversary bound, weight optimisation | **Implemented (classical); verified exhaustively** |
| Quantum walk + phase-estimation circuit evaluating the span program (Qiskit) | **Implemented, simulated** (statevector; noiseless) |
| Query counts for `OR_M ∘ f` | **Exact simulation** for M ≤ 3; restricted input family for M ≥ 4 |
| Efficient reflection for large formulas; finding all critical regions among `M` | **Theory only** |
| Variational (HVA/VQE) solver for fragment Hamiltonians | **Implemented, simulated** on 48 calibration regions |
| Cost model (shots, evaluations) | **Assumption-based model** |
| Circuit sizes (qubits, CX, depth) | CX exact on transpiled circuits; depth regressed (R² 0.995) |
| Noise model | **Crude global-depolarising sensitivity analysis** |
| Hardware execution | **Not run** |

---

## 7. Limitations and threats to validity

1. **Reduced model, generated structures.** The Hamiltonian is a one-orbital-per-atom model with assumed parameters, and no database structure was used. Conclusions are about routing logic in this model, not about real alloys.
2. **Ground truth is exact diagonalisation of the same model.** Fragments are small enough for ED, so a quantum solver offers no advantage here; "cost" is modelled, not measured.
3. **Cost model rests on assumptions** (precision 0.25 × tolerance, 100 energy evaluations, 3 layers). Changing them rescales all costs; relative comparisons are less sensitive but were not re-run.
4. **The routing function is a design choice**, not learned or searched. A different `f` could do better or worse. The 2-of-6 vote performed the same as `f` within noise, which suggests the specific formula matters little.
5. **Post-hoc grid refinement** (§3.4a). Disclosed, with controls.
6. **Critical-label threshold** (0.07) not subjected to a retraining sensitivity study.
7. **Hardware-constrained and robustness experiments** use a single ML seed and have no confidence intervals.
8. **Condition-shift** results have only two settings.
9. **Single illustrative structure in figure 2** was chosen to contain a mix of routed, critical and missed regions; it is an illustration, not a sample.
10. **The quantum solver recovers only 47% of the correlation energy** in the simulated finite-depth case; the main tables assume the exact answer for routed regions.
11. **No quantum advantage, wall-clock saving, hardware result or industrial claim** is made. The query model needs coherent unit-cost access to bits that classical computation produces.

---

## 8. What must still be done before this could be called a serious materials simulator

1. Use real structures (Materials Project, JARVIS-DFT, OQMD) and real region energies from DFT versus a higher-level method (for example coupled-cluster or DMRG-quality fragment energies), instead of an assumed Hamiltonian.
2. Replace disjoint fragments by a proper embedding or fragmentation scheme with overlap and coupling corrections (DMET, QM/MM-style or active-space embedding), and report the fragment-coupling error.
3. Use multi-orbital, ab-initio fragment Hamiltonians and show a case where exact diagonalisation is no longer possible (beyond about 20 qubits), which is the only regime where a quantum solver could matter.
4. Run the variational or phase-estimation solver on real hardware (or a device-noise simulator) with error mitigation, and measure shots, depth and wall-clock time, not model them.
5. Calibrate the cost model against measured runs and report sensitivity to its assumptions.
6. Add statistically valid uncertainty (for example conformal prediction) and a safety guarantee on missed critical regions, and learn or search the routing function with proper nested validation.
7. Use larger and more diverse data, true out-of-distribution tests (new structure types, not only new element pairs), and multiple seeds in every experiment.
8. Show a use case where the oracle assumption is realistic, i.e. the indicator bits are available coherently at less cost than a classical scan, since otherwise a query advantage cannot become an end-to-end one.

---

## 9. Reproduction

```bash
pip install -r requirements.txt && pip install -e . --no-deps
bash run_all.sh            # full run: about 2–3 hours on 2 CPU cores, every stage resumable
bash run_all.sh --quick    # tests plus span-program and quantum checks only
python experiments/summarize_results.py     # tables and verdicts
python experiments/make_figures.py          # figures 1–8 and CSV twins
python experiments/make_notebooks.py        # executes notebooks 1–3
```

Pinned versions: Python 3.13, Qiskit 2.5.2, qiskit-aer 0.17.2, NumPy 2.5.3, SciPy 1.18.1, scikit-learn 1.9.1, pandas 3.0.5, CVXPY 1.9.3 (`requirements.txt`). Seed 20261007 (ML seeds 20261007–20261011).

## 10. Figures

1. `fig1_architecture.png` pipeline and what is implemented, simulated or theory.
2. `fig2_routing_graph.png` routing decisions on one held-out structure (illustrative).
3. `fig3_routing_accuracy.png`, `fig3b_indicator_auroc.png` classification and miss rates.
4. `fig4_quantum_resources.png` regions, qubits, gates and circuit executions.
5. `fig5_error_vs_resource.png` error against cost for every router.
6. `fig6_ablation.png` classical / + ML / + span program / + both.
7. `fig7_generalisation.png` unseen systems and condition shift.
8. `fig8_hardware_sensitivity.png` qubit limits, gate noise, break-even error.

Every figure has a CSV twin in `results/default/tables/`.

## 11. References

Karchmer and Wigderson, *On span programs* (1993). Reichardt and Špalek, *Span-program-based quantum algorithm for evaluating formulas*, STOC 2008. Høyer, Lee, Špalek, *Negative weights make adversaries stronger*, STOC 2007.
Reichardt, *Span programs and quantum query complexity: the general adversary bound is nearly tight for every Boolean function*, FOCS 2009 (Thm 1.2: `Adv±(f) = min_P W(P)`). Lee, Mittal, Reichardt, Špalek, Szegedy, *Quantum query complexity of state conversion*, FOCS 2011
(Thm 1.1: `Q(f) = Θ(Adv±(f))`). Wecker, Hastings, Troyer, Phys. Rev. A 92, 042303 (2015). Jiang et al., Phys. Rev. Applied 9, 044036 (2018). Details and the corrections to two commonly repeated statements: `docs/MATH_SPEC.md` §13.
