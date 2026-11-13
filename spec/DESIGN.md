# AIRO-QS — Stage-1 design analysis

This is the analysis written **before** any experiment code. It fixes the problem, the benchmark,
the span program, the hypotheses and the failure criteria, so that results cannot quietly redefine them.
Plain-English definitions are given the first time each term appears.

## 0. What was verified before choosing tools (Oct 2026)

| Item | Finding | How checked |
|---|---|---|
| Qiskit | v2.5 is the current series (2.5.2 installed). `QFTGate`, `StatevectorEstimator(*, default_precision, seed)`, `generate_preset_pass_manager(optimization_level, backend, basis_gates, seed_transpiler, ...)` are current. `qiskit.algorithms` / `opflow` are not used. | IBM Quantum docs pages (fetched), plus running the code |
| Materials Project | `pip install mp_api`; `from mp_api.client import MPRester`; key from `MP_API_KEY`. | MP docs (fetched) |
| JARVIS-DFT | `from jarvis.db.figshare import data; data("dft_3d")` (≈76k entries). | jarvis-tools docs (fetched) |
| **Database access from this sandbox** | Materials Project, figshare (JARVIS), OQMD, Alexandria, OPTIMADE hosts, COD, arXiv-from-shell are **blocked by the egress policy (HTTP 403 on CONNECT)**. PyPI and `raw.githubusercontent.com` work. The only real-structure repo reachable (cgcnn sample data) holds ~10 non-alloy CIFs. | `curl` probes, proxy status |
| Consequence | **No database structures could be downloaded here.** The benchmark generates structures from crystal prototypes using ASE's experimental elemental reference data, and the pipeline also accepts user-supplied CIF/POSCAR files (e.g. downloaded from MP/JARVIS) through the same code path. This is a limitation, stated again in the report. | — |

Literature statements used in the maths were checked against the primary sources (see `MATH_SPEC.md`, §References),
including two corrections to common memory: (i) Reichardt 2009 proves `Q(f) = O(W log W / log log W)` for a *given*
span program, and `Q = Θ(Adv±)` comes from Lee–Mittal–Reichardt–Špalek–Szegedy (2011); (ii) the dual of the
adversary bound is a minimisation over vectors with one equality constraint per pair of inputs that disagree on `f`.

## 1. The problem in one paragraph

A material is cut into many small **regions** (here: disjoint atomic fragments of 3–6 atoms). For each region we can run
a **cheap classical solver** (mean-field theory) or an **expensive high-fidelity solver** (stand-in for a quantum computer).
The cheap solver makes a region-dependent error. The question is: *which regions are worth the expensive solver, under a
limited quantum budget, so that the total simulation error stays below a tolerance?* A router that sends too few regions
to the quantum solver misses important physics (false negatives, the dangerous failure); one that sends too many wastes
the scarce resource.

## 2. Candidate benchmarks and the choice

Criteria: (a) technically defensible, (b) feasible here, (c) tied to real materials simulation, (d) small enough for
quantum simulation (≤ 12 qubits), (e) quantitatively comparable (a region-level ground truth exists).

| Candidate | (a) | (b) | (c) | (d) | (e) | Verdict |
|---|---|---|---|---|---|---|
| 1. DFT-vs-higher-level local errors from a database | strong | **no** (no DFT here, DBs blocked) | strong | – | – | rejected |
| 2. Molecular active-space chemistry (PySCF-type fragments) | strong | heavy, slow for metals | weak for alloys | ok | strong | rejected |
| 3. **Structure-derived Hubbard-type cluster model: mean-field (UHF) vs exact diagonalisation (ED)** | medium–strong | **yes** | medium (real crystal geometry, species, strain, defects, temperature feed the model) | 6–12 qubits | **exact ground truth per region** | **chosen** |
| 4. Spin-lattice / Ising toy with defects | weak | yes | weak | yes | yes | rejected (no materials link) |
| 5. Whole-material property regression only | medium | yes | medium | no region truth | no | rejected |

**Chosen: candidate 3.** Each region is an atom cluster. Its electrons are described by a one-orbital-per-atom
Hubbard-type Hamiltonian

`H = Σ_{iσ} ε_i n_{iσ} − Σ_{⟨ij⟩σ} t_ij (c†_{iσ}c_{jσ} + h.c.) + Σ_i U_i n_{i↑}n_{i↓}`

where `ε_i` is the on-site energy (from electronegativity), `t_ij` the hopping energy (from the bond length with the
Harrison-type `r⁻⁵` d–d scaling), and `U_i` the on-site repulsion (stronger for 3d than 4d/5d than sp elements).
`n_{iσ}` counts electrons of spin σ on atom `i`. The **cheap classical solver** is unrestricted Hartree–Fock (UHF,
a mean-field method). The **high-fidelity reference** is exact diagonalisation (ED) of the same Hamiltonian — the
answer an ideal, noise-free quantum solver (phase estimation, or a converged VQE) would return.
The **region error** is the *correlation energy* `E_c = E_UHF − E_ED ≥ 0` (the energy mean-field misses; it is
non-negative because UHF is variational), in model eV.

**Honest framing of what this is.** The Hamiltonian parameters are a *documented reduced model*, not fitted to DFT, so
absolute numbers are not predictions about real alloys. What is real: crystal geometries (from experimental lattice data
in ASE), chemistry-dependent parameters, the exact solver, the mean-field failure physics, the qubit/depth cost of
the actual circuits. ED is classically cheap for these sizes, so **no quantum advantage is possible or claimed**; the
benchmark tests the *allocation logic*, which is scale-free (the same router would face larger fragments).

**Regions partition the material** (disjoint fragments), so the total energy is the plain sum of fragment energies, there is
no double counting, and the simulation error of any routing is exactly `Σ_{classical regions} E_c / N_atoms ≥ 0`.

## 3. The routing decision, formally

Region `i` has six cheap indicator bits (each is "indicator ≥ threshold"):

| bit | meaning | source (cost) |
|---|---|---|
| `I` | **I**nstability: UHF spin-contamination per site is large (mean-field is visibly failing) | UHF run (cheap solver itself) |
| `P` | ML **P**rediction: calibrated probability that the region is critical is large | ML on structure-only descriptors |
| `C` | **C**orrelation strength: `corr_index = (U/W) × half-filling weight` large (`W` = one-body bandwidth; the weight is largest at half filling, where mean-field theory fails most) | one small matrix diagonalisation |
| `S` | **S**train: largest relative bond-length deviation is large | geometry |
| `D` | **D**efect/disorder: coordination deficit or unlike-neighbour fraction is large | geometry |
| `U` | ML **U**ncertainty: tree-ensemble disagreement is large | ML |

**Routing function** (`1` = send to quantum/high-fidelity, `0` = classical is enough):

`f(I,P,C,S,D,U) = I ∨ P ∨ ( C ∧ (S ∨ D ∨ U) )`

Reading: escalate if the cheap solver shows signs of failing (`I`), or the ML model says the region is critical (`P`),
or the region is strongly correlated **and** there is a reason to distrust the easy picture (perturbed `S`, defected `D`, or the ML
model is unsure `U`). `f` is monotone (more evidence never lowers the decision — a deliberate, conservative safety property)
and read-once (each variable appears once). It is a *design choice*; its quality is tested, not assumed.

## 4. The span program (the actual object, not a score)

A **span program** over the reals is a target vector `t ∈ ℝ^d` and a list of input vectors `v_1..v_m ∈ ℝ^d`, each tagged
with a literal `(x_k = b)`. On input `x`, the *available* vectors are those whose literal is true. The program
**accepts** `x` iff `t ∈ span(available vectors)`.

For `f` above (variable order `I,P,C,S,D,U`), `d = 2`, `m = 6`, `t = (1,0)ᵀ`. The program built by the AND/OR composition rules (code: `routing_span_program()`) is

```
        I    P    C     S     D     U
A =  [ 1.0  1.0  0.5   0.5   0.5   0.5 ]       columns v_k;  literal of v_k:  (x_k = 1)
     [ 0.0  0.0  0.5  −0.5  −0.5  −0.5 ]
```

(the hand-derived `[[1,1,1,0,0,0],[0,0,−1,1,1,1]]` is the same program after an invertible change of basis; the accepted inputs and all witness sizes are identical).

Check: `{I}` or `{P}` available ⇒ `t = v_I = v_P`. `{C,S}` ⇒ `v_C + v_S = (½,½)+(½,−½) = (1,0) = t`. `{C}` alone ⇒ span is the line
through `(½,½)`, which does not contain `t`. Construction by AND/OR composition rules is in `MATH_SPEC.md`, exhaustively
tested against the truth table (2⁶ = 64 inputs).

* **Positive witness** for accepted `x`: coefficients `w` on available vectors with `A w = t`. **Size** `w₊(x) = min ‖w‖²`.
* **Negative witness** for rejected `x`: a row vector `ω` with `ω v = 0` for every available `v` and `ω t = 1`. **Size**
  `w₋(x) = min ‖ωA‖²` (the squared lengths over the *unavailable* columns).
* `W₊ = max_{f(x)=1} w₊`, `W₋ = max_{f(x)=0} w₋`, **witness size** `W(P) = √(W₊W₋)` (invariant to rescaling `t`).
* Witnesses are *interpretable certificates*: a positive witness names the evidence for escalation; a negative witness
  names a combination of "all clear" indicators proving the region can stay classical.

**Why it is relevant to quantum query algorithms.** The *query* model counts how often the algorithm reads an input bit
`x_k`. Reichardt (2009) proved `min_P W(P) = Adv±(f)` (general adversary bound), and Lee et al. (2011) proved
`Q(f) = Θ(Adv±(f))`: **the optimal span program's witness size *is* the quantum query complexity of `f`**, up to constants.
Hence `W(P)` upper-bounds the bounded-error quantum query complexity of the routing function, and `Adv±(f)`, which we compute
by semidefinite programming, lower-bounds it.

**What is and is not new.** Span programs for AND/OR formulas and thresholds are textbook. The contribution of this
project is the *routing problem* posed in this form, the experiment asking whether it helps, and the verified
implementation. The span program computes `f` *exactly*, therefore **it cannot change which regions are selected
relative to evaluating `f` directly** (tested; ablation row). Any accuracy difference between AIRO-QS and other routers comes
from the *Boolean rule and its inputs*, not from the span-program machinery. The span program's own contribution is
(i) a certified query-complexity accounting, (ii) witnesses, (iii) a route to a quantum evaluation algorithm.

## 5. What can be run on a quantum computer (and what cannot)

| Component | Status |
|---|---|
| Span-program walk + phase-estimation evaluation of `f` for one region (oracle = black-box bit query) | **Implemented** as a Qiskit circuit, **simulated** noiselessly (all 64 inputs); resources reported |
| Same, composed over `M` regions (`OR_M ∘ f`) | **Implemented & simulated** for tiny `M`; witness size scaling `√M·W(f)` computed from the explicit composed program |
| Reflection about `ker Ã` for large `M` | **Theoretically specified** (formula structure allows efficient implementation, Reichardt–Špalek 2008); dense-matrix version only here |
| Finding all `K` critical regions among `M` | **Theory only** (repeated search, `O(√(MK))` queries, derived not simulated) |
| Variational (VQE) solver for the fragment Hamiltonians | **Implemented & simulated** (Hamiltonian-variational ansatz) on a calibration sample; resource counts reported |
| Real hardware | **Not run** (no access from this sandbox). Circuits are plain Qiskit and can be submitted by a user with IBM access |

**The oracle caveat (important).** A quantum query speed-up assumes each bit `x_k` of each region can be read coherently at unit
cost. In this pipeline the bits come from classical computations (geometry, ML, UHF) that already touch every region once, so
**no end-to-end wall-clock speed-up is claimed or possible** in this setting. The query model is a *clean theoretical
accounting*, not a deployment claim.

## 6. Hypotheses (falsifiable) and what would refute them

Operating-point comparisons use thresholds tuned on a **validation** set only; everything is scored on **held-out test
materials** (split by base structure, so variants of one material never straddle splits).

* **H1 (cost at matched accuracy).** AIRO-QS needs fewer quantum solves than ML-only routing to keep the test simulation
  error below ε, for ε in a grid. *Refuted* if the paired-bootstrap 95% CI of `cost_ML − cost_AIRO` includes 0 or is negative
  on most ε. Also compared against a stronger **ML-all** model trained on all indicators (expect this to be hard to beat).
* **H2 (false negatives).** At equal numbers of quantum regions, AIRO-QS has a lower miss rate of critical regions (FNR) than ML-only.
* **H3 (generalisation).** On chemical systems never seen in training (leave-one-system-out), AIRO-QS degrades less than ML-only.
* **H4 (resource-aware routing).** Under qubit/depth/shot budgets, constrained optimisation beats "route first, truncate later".
* **H5 (span-program equivalence — a mathematical claim, tested exhaustively).** Span-program decisions equal `f`'s truth table
  for all 64 inputs, so the span program adds *zero* classification accuracy beyond `f`.
* **H6 (query model — theory).** `Q(OR_M∘f) = Θ(√M · Adv±(f))` vs classical `Θ(M)` region scans. Not an experiment on data; the
  numbers come from explicit witness sizes and the SDP.

The ablation separates what each component contributes (classical only / + ML / + span program without ML / + both / direct Boolean).
Negative outcomes (e.g. ML-all ≥ AIRO-QS) will be reported as such.

## 7. Experiment suite

1 routing correctness (truth table, witnesses, quantum circuit vs `f`) · 2 classification performance (acc/prec/rec/F1/FNR/AUROC) ·
3 quantum-resource usage (regions, qubits, depth, modelled shots, query counts) · 4 error-vs-cost trade-off with bootstrap CIs ·
5 generalisation (leave-one-chemical-system-out; unseen conditions) · 6 robustness (thresholds, feature noise, quantum-solver noise,
hardware limits `Q_max`,`D_max`, condition shift) · ablation · quantum-solver validation (VQE vs ED).

## 8. Implementation risks (and mitigations)

1. **Benchmark degenerate** (one cheap indicator nearly perfect ⇒ everything ties). Mitigation: report AUROC of each indicator alone; a tie *is* a result.
2. **Tuning advantage by degrees of freedom** (AIRO-QS has 6 thresholds, ML-only has 1). Mitigation: separate validation/test, report the val–test gap, include a 6-parameter ML-all comparator.
3. **Model-world ≠ real alloys.** Mitigation: explicit scope statement; loader for real DB structures; no claims about real materials.
4. **Quantum-cost model rests on assumptions** (shots from the Pauli 1-norm, assumed iteration counts). Mitigation: label as modelled; depth/qubit/gate counts are measured on real transpiled circuits.
5. **Runtime budget** (2 CPU cores): moderate dataset size, cached solver outputs, parallel workers.
6. **Span-program walk constants.** Mitigation: all acceptance probabilities come from exact statevector simulation, compared with the spectral predictions and the effective-spectral-gap bound.

## 9. Deviations from this design, recorded after the fact

1. **Threshold grid for the ML bit (post-hoc).** The first full run gave the Boolean routers a coarse 6-level quantile grid for every bit, whereas the ML-only
   router has a continuous threshold. That handicapped AIRO-QS against ML-only, so a finer grid for the `P` bit (21 levels, 0.30–0.99) was added **after seeing
   that result**. Both versions were kept: the coarse-grid run is in `results/default/coarse_grid_run/` and the router `D-coarse` is evaluated in the final run.
   A control `C-grid` (a single threshold on `P`, searched on the *same* fine grid) separates "finer grid" from "Boolean combination". All comparisons with
   ML-only in the report therefore appear against `C`, `C+` and `C-grid`.
2. **Operationalisation of "most ε".** DESIGN §6 says "refuted if the interval includes 0 or is negative on most ε". The final analysis uses a fixed three-way rule
   (supported / refuted / not supported by a strict majority of evaluation points, see `experiments/summarize_results.py`). It is stricter about *support* and
   more neutral about *refutation* than the sentence above; both readings are reported.
3. **Hardware-constrained results (H4, Exp. 6d)** use one ML seed and no confidence intervals. The cluster-bootstrap evidence for H4 comes from the unconstrained main run.
4. **Databases.** Not reachable from the sandbox (§0). No real database structures were used.

