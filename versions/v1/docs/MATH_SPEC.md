# AIRO-QS — Mathematical specification

This document defines every object used by AIRO-QS and says, for every claim, what kind of claim it is.
Plain English first; every symbol is defined where it first appears.

**Status labels used throughout**

| Label | Meaning |
|---|---|
| **[THEOREM]** | A result proved in the literature (cited in §12). Not re-proved here unless a short proof is given. |
| **[DERIVED]** | Derived in this document (short proof or derivation given). |
| **[CHECKED]** | A finite statement verified by exact computation in this repository (exhaustive over all inputs, or by exact linear algebra). The test or script is named. |
| **[EMPIRICAL]** | Measured on the benchmark data. Depends on the benchmark and on random seeds. |
| **[ASSUMPTION]** | A modelling choice that the results depend on. |
| **[THEORY-ONLY]** | Specified on paper; not implemented or not run here. |

---

## 1. The routing problem

A material is cut into **regions**: disjoint groups of 3–6 atoms. For region *i* we can run

* a **cheap solver** (classical, mean-field): returns an energy `E_cheap,i`;
* an **expensive solver** (a stand-in for a quantum computer): returns the exact energy `E_exact,i`.

The **region error** of the cheap solver is the *correlation energy*

`E_c,i = E_cheap,i − E_exact,i ≥ 0` (model eV).

A **routing** is a vector `z ∈ {0,1}^N`; `z_i = 1` means "send region *i* to the expensive solver".
Because regions are disjoint, energies add, and the simulation error of a routing is exactly

`Err(z) = (1 / N_atoms) · Σ_i (1 − z_i) · E_c,i` (model eV per atom), 

and its quantum cost is `Cost(z) = Σ_i z_i · c_i`, where `c_i` is the modelled quantum cost of region *i* (§9).
The goal is the cheapest routing with `Err(z) ≤ ε`. We never know `E_c,i` before running the expensive solver, so a router has to
guess from cheap information. A region is called **critical** if `E_c,i / n_i > τ` (`n_i` = atoms in the region, `τ` = 0.07 model eV per atom).
Missing a critical region is a **false negative**; the **false-negative rate** is FNR = (critical regions left classical) / (critical regions).

## 2. Input variables and the Boolean function

Each region gets six **bits** `x = (I, P, C, S, D, U) ∈ {0,1}^6`. Each bit is "an indicator is at least its threshold":

| Bit | Indicator (continuous) | Meaning when 1 |
|---|---|---|
| `I` | UHF spin contamination per site | the cheap solver is visibly failing (instability) |
| `P` | ML calibrated probability of "critical" | ML says the region is critical |
| `C` | correlation index (`U/W` × half-filling weight) | electrons strongly correlated |
| `S` | largest relative bond-length deviation | strained |
| `D` | coordination deficit per site + unlike-neighbour fraction | defect or chemical disorder nearby |
| `U` | standard deviation of the random-forest trees' probabilities | ML is unsure |

The thresholds are free parameters, tuned on validation data (§10). The **routing function** is the Boolean function

`f(I,P,C,S,D,U) = I ∨ P ∨ ( C ∧ (S ∨ D ∨ U) )`

`f = 1` means "route to the expensive solver". `f` is **monotone** (turning any bit from 0 to 1 never turns the decision from 1 to 0)
and **read-once** (every variable appears once in the formula). It is a design choice, not a theorem; whether it is a *good* rule is
tested empirically (§10, report).

Two variants are used in the ablation: `f' = I ∨ (C ∧ (S ∨ D))` (no ML bits) and the 2-of-6 vote `THR₂⁶` (§7).

## 3. Span programs

**Definition.** A span program `P` over the real numbers on `n` Boolean variables consists of

* a **target vector** `t ∈ ℝ^d`;
* **input vectors** `v_1, …, v_m ∈ ℝ^d` (the columns of a `d × m` matrix `A`);
* for each column `j`, a **literal** `(x_{i_j} = b_j)` with variable index `i_j ∈ {1..n}` and value `b_j ∈ {0,1}`.

For an input `x`, column `j` is **available** if its literal is true (`x_{i_j} = b_j`). Let `A_x` be `A` restricted to the available columns.
`P` **accepts** `x` iff `t ∈ span(available columns)`, i.e. iff `A_x w = t` has a solution `w`.
`P` **computes** `f` if it accepts exactly the inputs with `f(x) = 1`.

**Concrete program for `f`** (code: `routing_span_program()`, built by the AND/OR rules of §4). Variable order `I,P,C,S,D,U`, `d = 2`, `m = 6`,
all literals `(x_k = 1)`, target `t = (1, 0)ᵀ`, and

```
            I    P    C     S     D     U
  A  =  [ 1.0  1.0  0.5   0.5   0.5   0.5 ]
        [ 0.0  0.0  0.5  −0.5  −0.5  −0.5 ]
```

This is the hand-derived program `[[1,1,1,0,0,0],[0,0,−1,1,1,1]]` after the invertible change of basis `M = [[1, ½],[0, −½]]`
(changing basis in `ℝ^d` does not change which inputs are accepted, nor any witness size). Check by hand:

* `I` or `P` available: the column `(1,0)` equals `t`. Accepted.
* `C` and `S` available: `(½,½) + (½,−½) = (1,0) = t`. Accepted (same for `C` with `D` or with `U`).
* `C` alone: its span is the line through `(½,½)`, which does not contain `t`. Rejected. `S, D, U` without `C`: the span is the line through `(½,−½)`. Rejected.

**[CHECKED]** (`tests/test_span_program.py`, `experiments/run_experiments.py exp1`; results `results/default/exp1_routing_correctness.json`): acceptance by linear
algebra agrees with an independent plain-Python implementation of `f` on all `2⁶ = 64` inputs (0 mismatches), for `f`, `f'` and `THR₂⁶`; and on
205,608 dataset rows × 13 tuned operating points (0 mismatches).

### 3.1 Witnesses and witness size

* **Positive witness** for an accepted `x`: coefficients `w` on the available columns with `A_x w = t`. Its size is `w₊(x) = min ‖w‖²`.
  It names the evidence for escalation (which indicators carry the `t`).
* **Negative witness** for a rejected `x`: a row vector `ω ∈ ℝ^d` with `ω t = 1` and `ω v = 0` for every available `v`.
  Its size is `w₋(x) = min ‖ωA‖²` (squared length of `ω` against *all* columns; only unavailable columns contribute).
  Such `ω` exists exactly when `t ∉ span(available)`; it is a proof that the region may stay classical.
* `W₊ = max_{f(x)=1} w₊(x)`, `W₋ = max_{f(x)=0} w₋(x)`, and the **witness size** `W(P) = √(W₊ · W₋)`.

**[DERIVED]** `W` is unchanged if `t` is rescaled (`t → c·t` gives `w₊ → c²w₊`, `w₋ → w₋/c²`) and unchanged by an invertible change of basis of `ℝ^d`
(`w` does not depend on the basis; `ω` transforms as a covector, `ωA` does not change).

Computation (`SpanProgram.positive_witness / negative_witness`): `w₊` is a minimum-norm least-squares solution; `w₋` is the minimum of a convex quadratic over the
affine space `{ω : ωA_x = 0, ωt = 1}`, solved in closed form via a basis of the left null space of `A_x`.

**[CHECKED]** Unweighted program for `f`: `W₊ = 2`, `W₋ = 5`, `W = √10 ≈ 3.162`. Weight-optimised program (columns rescaled, §5): `W₊ = 1.4548`, `W₋ = 4.1242`, `W = 2.4495 = √6`.

## 4. Building span programs from formulas

For read-once AND/OR formulas the program is built recursively (Karchmer–Wigderson 1993; Reichardt–Špalek 2008), code `formula.py`.

* **Leaf** `x_i = b` with weight `a > 0`: `d = 1`, `t = (1)`, one vector `(a)` with literal `(x_i = b)`.
* **AND** of programs `P_1..P_r`: direct sum. Each `P_k` lives in its own block of coordinates; the target is the concatenation `(t_1, …, t_r)`.
  `t ∈ span` iff every block target is in its block's span iff every `P_k` accepts. ✔
* **OR**: first change basis in each `P_k` so that `t_k = e₁`; then **identify** the first coordinates of all `P_k` (keep the other coordinates separate);
  the new target is `e₁`. A positive witness of any one child, extended by zeros, is a positive witness of the OR; conversely if the OR accepts,
  the first coordinate of the combination is `1`, which is the sum of the children's first coordinates, so some child's partial combination reaches its own target
  after a basis change that is already built in. (See Reichardt–Špalek 2008, §4, for the construction; the check here is the exhaustive test in `tests/test_span_program.py`.)

**[DERIVED] Closed-form witness sizes** (series–parallel rules; verified against the linear algebra by tests):

| Node | accepted: `w₊` | rejected: `w₋` |
|---|---|---|
| leaf, weight `a` | `1/a²` | `a²` |
| OR | `1 / Σ_k (1/w₊,k)` over accepting children ("parallel") | `Σ_k w₋,k` ("series") |
| AND | `Σ_k w₊,k` ("series") | `1 / Σ_k (1/w₋,k)` over rejecting children ("parallel") |

Proof sketch for OR/accepted: the OR accepts through any mixture `Σ_k λ_k w_k` of the children's positive witnesses with `Σ_k λ_k = 1`
(the first coordinate must equal 1). The squared norm is `Σ_k λ_k² w₊,k`; minimising under `Σ λ_k = 1` gives `λ_k ∝ 1/w₊,k` and minimum `1/Σ(1/w₊,k)`.
For OR/rejected the children's negative witnesses all have first coordinate 1 and otherwise act on disjoint coordinates, so squared sizes add.
AND is the same argument with the roles of `w` and `ω` exchanged.

**[DERIVED]** Composition: for `OR_M ∘ f` (M copies of `f` on disjoint variables) `W₊(OR_M∘f) = W₊(f)` (worst case: exactly one block accepts) and
`W₋(OR_M∘f) = M · W₋(f)` (all blocks must reject), hence `W(OR_M∘f) = √M · W(f)`. **[CHECKED]** on the explicit composed program for M = 1, 2 (`quantum_queries.py` asserts it).

## 5. Optimal weights and the adversary bound

Rescaling column `j` by `a_j > 0` leaves the computed function unchanged and changes `W`. **[CHECKED]** Minimising `W` over the six leaf weights (Nelder–Mead, 13 starts,
`weights.py`) gives `W = 2.449495`, with weights `(I,P,C,S,D,U) ∝ (0.829, 0.829, 1.658, 0.957, 0.957, 0.957)`.

**General adversary bound.** `Adv±(f)` is a lower bound technique for quantum query complexity (Høyer–Lee–Špalek 2007). Its dual semidefinite program is

`Adv±(f) = min  max_x Σ_j G_j[x,x]` over positive-semidefinite matrices `G_j` (`j = 1..n`) indexed by inputs, subject to
`Σ_{j : x_j ≠ y_j} G_j[x,y] = 1` for every pair with `f(x) ≠ f(y)`.

(`G_j[x,y] = ⟨v_{x,j} | v_{y,j}⟩` for vectors `v_{x,j}`; Reichardt 2009, §2.) **[CHECKED]** (`adversary.py`, CVXPY + Clarabel): `Adv±(f) = 2.449490` (= √6 to solver tolerance).

**[THEOREM]** `Adv±(f) = min_P W(P)` over all span programs `P` for `f` (Reichardt 2009, Thm 1.2; `W(P) ≥ Adv±(f)` for every `P` is his Thm 2.8).
Combined with the two numbers above, **[CHECKED]** the weight-optimised program is optimal among *all* span programs for `f`, to within 2·10⁻⁶ (relative).

**[THEOREM]** `Q(f) = Θ(Adv±(f))` for the bounded-error quantum query complexity `Q` (Lee–Mittal–Reichardt–Špalek–Szegedy 2011, Thm 1.1).
Hence the quantum query complexity of the routing function is `Θ(√6)` — a constant. For one region this carries **no information**: classical reading of all 6 bits costs 6 queries.
(Classical measures of `f` **[CHECKED]**, `classical.py`: deterministic decision-tree depth `D = 6`, certificate complexities `C₀ = 5`, `C₁ = 2`, sensitivity `5`, block sensitivity `5`.)

## 6. The quantum algorithm (what can run on a quantum computer)

Given a span program `P`, a scale `α > 0` and query access to `x`:

1. Build `Ã = [ t/α | A ]` (`d × (m+1)`, column 0 is the extra "target" coordinate).
2. `K = ker Ã ⊂ ℝ^{m+1}`; `X(x) = span{e₀} ⊕ span{e_j : column j available under x}`.
3. **Walk operator** `U(x) = (2Π_K − I)(2Π_{X(x)} − I)`, where `Π_K`, `Π_X` are orthogonal projectors. `U` is a product of two reflections, an orthogonal matrix.
4. Start in `|e₀⟩`, run **phase estimation** of `U(x)` with `t` ancilla qubits (resolution `T = 2^t`), and **accept iff the measured phase is 0**.

**Oracle model.** Only `Π_X` depends on `x`: `2Π_X − I` is diagonal, equal to `+1` on `e₀` and to `(−1)^{b_j}(−1)^{x_{i_j}}` on `e_j`.
It is implemented by writing the variable index `i_j` of column `j` into an index register, calling the **phase oracle** `O_x|i⟩ = (−1)^{x_i}|i⟩` once, uncomputing the index,
and applying the input-independent diagonal `(−1)^{b_j}`. In the code (`quantum/walk.py`) the oracle is an opaque `OracleCall` gate; the circuit contains no `f`.
`2Π_K − I` does not depend on `x`; here it is a dense `(m+1)`-dimensional unitary (a generic gate). One application of `U` costs exactly **one oracle call**;
phase estimation with `t` ancillas uses `Σ_{k<t} 2^k = 2^t − 1` calls.

**[DERIVED] Accepting inputs.** If `f(x) = 1` with positive witness `w` (`A_x w = t`), then `(α, −w)` lies in `K ∩ X(x)`, so it is a `+1`-eigenvector of `U(x)`.
Its overlap with `e₀` is `α/√(α² + ‖w‖²)`. Phase estimation returns phase 0 with probability at least the squared overlap, so

`Pr[accept | f(x)=1] ≥ α² / (α² + w₊(x))`, and for `α² = W₊` this is **≥ ½ for every accepted input**.

**[CHECKED]** The bound holds for all 55 accepted inputs, and is attained (min = 0.5000) for the worst input.

**[DERIVED, constants loose] Rejecting inputs.** If `f(x) = 0` with negative witness `ω`, the Effective Spectral Gap Lemma (LMRSS 2011, Lemma 4.2, applied with the projectors in the
roles swapped, which preserves the eigenphase windows) gives that the weight of `e₀` on eigenphases `|φ| ≤ Θ` is at most `(Θ²/4)(1 + α² w₋(x))`.
**[CHECKED]** the ratio (measured window weight)/(bound) is at most 0.795 over all 9 rejected inputs and `Θ ∈ {0.05, 0.1, 0.2, 0.4, 0.8}`.
Phase estimation with resolution `T` outputs 0 for an eigenphase `φ` with probability `F_T(φ) = sin²(Tφ/2) / (T² sin²(φ/2)) ≤ π²/(T²φ²)`. Splitting the
spectrum at `Θ`:

`Pr[accept | f(x)=0] ≤ (Θ²/4)(1 + W₊W₋) + π²/(T²Θ²)`, minimised at `≈ π √(1+W²) / T`.

So `T = O(W)` suffices for a constant gap; with the bound's constants (error ≤ ⅙) it would ask for `T ≈ 6π√(1+W²) ≈ 50`. **[CHECKED]** the *exact* acceptance
probabilities for `f` (matrix form; verified against Qiskit statevector simulation of the full circuit to 1.2·10⁻¹³) are much better than this bound: at `t = 3` (`T = 8`, 7 oracle calls)
the minimum acceptance probability over accepted inputs is 0.5000 and the maximum over rejected inputs is 0.045.

**Error reduction.** Repeat `r` times and accept if any run accepts: miss probability `≤ (1 − p₁)^r`, false-alarm probability `1 − (1 − p₀)^r`.
Total queries `= r · (2^t − 1)`.

**[CHECKED] Query counts for error ≤ ⅓ on both sides** (exact simulation; `results/default/quantum_queries.json`, `quantum_crossover.json`):

| Function | per-run calls (`t`) | runs | total queries | classical worst case (`D`) |
|---|---|---|---|---|
| `f` (one region, M = 1) | 7 (`t = 3`) | 2 | **14** | 6 |
| `OR_M ∘ f`, M = 2 | 7 | 2 | 14 | 12 |
| M = 3 | 15 (`t = 4`) | 2 | 30 | 18 |
| M = 4, 5 | 15 (`t = 4`) | 2 | 30 | 24, 30 |
| **M = 6** | 15 (`t = 4`) | 2 | **30** | **36** (first M where quantum < classical) |
| M = 8 / 12 / 24 | 15 / 31 / 31 | 2 | 30 / 62 / 62 | 48 / 72 / 144 |

(M ≤ 3: exhaustive over all input multisets. M ≥ 4: a restricted family of inputs that contains the extremal cases, checked to reproduce the exhaustive worst case for M ≤ 3; the counts for M ≥ 4 are therefore
exact for that family, not a proof over all inputs. M = 10 is an artefact of the integer ancilla count: 62 quantum vs 60 classical queries.)

Therefore **for the 6-bit routing function of a single region the quantum algorithm uses MORE queries than reading the bits (14 vs 6)**. A query advantage can only appear for
the composed problem "does *any* of `M` regions need escalation?" and only for `M ≥ 6` (the crossover found here: 30 quantum vs 36 classical queries; at M = 24, 62 vs 144), and only if the 6M bits can be
read coherently at unit cost (the **oracle caveat**, §11).

**Resources of the circuit [CHECKED, Qiskit 2.5, basis {cx, rz, sx, x}, all-to-all, dense `R_K`]** for `M = 1` (`m + 1 = 7`, 3 vector qubits + 3 index qubits + `t` ancillas):
`t = 2`: 8 qubits, depth 14,630, 6,965 cx, 3 oracle calls; `t = 3`: 9 qubits, depth 34,126, 16,249 cx, 7 oracle calls; `t = 4`: 10 qubits, depth 73,114, 34,818 cx, 15 oracle calls.
These are enormous for 6 bits because `R_K` is synthesised as a generic dense unitary. **[THEORY-ONLY]** For read-once formulas the reflection about `ker Ã` has an efficient
implementation of cost polylogarithmic in the formula size (Reichardt–Špalek 2008); that is not implemented here.

## 7. Threshold (vote) programs

`THR_k^n(x) = 1` iff at least `k` of the `n` bits are 1. It is not read-once, so §4 does not apply. **[DERIVED]** Pick distinct reals `a_1..a_n`, let vector `i` be
`(1, a_i, a_i², …, a_i^{k−1}) ∈ ℝ^k` with literal `(x_i = 1)`, and `t = e_k = (0,…,0,1)`.
Any `k` distinct Vandermonde vectors are linearly independent, so they span `ℝ^k` and contain `t` (accept). With at most `k−1` vectors, `Σ c_i v_i = e_k` would need
`Σ c_i a_i^j = 0` for `j = 0..k−2` — an invertible Vandermonde system when at most `k−1` points are present, forcing `c = 0`, which contradicts the last coordinate (reject). ∎
**[CHECKED]** exhaustive for `THR₂⁶`. This program is *valid but not witness-size-optimal*: `Adv±(THR_k^n)` is known to scale as `√(k(n−k+1))` (√10 for `THR₂⁶`); the numerical optimiser
(`optimise_threshold_program`, slow) is not used in the benchmark. The vote router is an *alternative routing function* in the ablation, not part of the main claim.

## 8. The benchmark physics

**Hamiltonian of a region** (one orbital per atom, `n` = atoms in the region, spin `σ ∈ {↑,↓}`):

`H = Σ_{i,σ} ε_i n_{iσ} − Σ_{⟨ij⟩,σ} t_ij (c†_{iσ} c_{jσ} + h.c.) + Σ_i U_i n_{i↑} n_{i↓}`

* `n_{iσ} = c†_{iσ}c_{iσ}` counts electrons of spin `σ` on atom `i`; `c†, c` create/destroy an electron.
* `ε_i = −κ χ_i`: on-site energy from the Pauling electronegativity `χ_i` (`κ = 2`). **[ASSUMPTION]**
* `t_ij = t₀ (d_ref / r_ij)^5`: hopping between bonded atoms (`r_ij` = distance, `d_ref` = mean elemental nearest-neighbour distance, `t₀ = 1`). **[ASSUMPTION]** (Harrison-type scaling).
* `U_i = U₀ g(species)`, `U₀ = 4`, `g = 1` (3d), `0.7` (4d), `0.55` (5d), `0.45` (sp metals). **[ASSUMPTION]**
* `N_el = round(Σ_i ν_i)` electrons with `ν_i = clip(n_valence,i / 6, 0.1, 1.9)`. **[ASSUMPTION]**

The parameters are not fitted to DFT. Crystal geometry is real (ASE experimental lattice data, additive-volume rule, prototype structures); everything else is a documented model.

**Cheap solver:** unrestricted Hartree–Fock (UHF): the best single Slater determinant, several initial guesses, all spin sectors with imbalance ≤ 4. Its energy is variational.
**Reference solver:** exact diagonalisation (ED) over all `(N↑,N↓)` sectors with imbalance ≤ 4. Hence `E_c = E_UHF − E_ED ≥ 0` — **[CHECKED]** minimum over 15,816 regions: −2.8·10⁻¹⁴ (round-off).

ED is classically cheap for ≤ 12 qubits, so **no quantum advantage is possible or claimed** here; the benchmark tests the *allocation logic*.

**Fragment qubits.** Jordan–Wigner mapping, spin-orbital `(i,↑) → qubit i`, `(i,↓) → qubit n+i`: `q = 2n` qubits. **[CHECKED]** (`tests/test_simulation.py`) the resulting Pauli
Hamiltonian reproduces the ED energy in every particle-number sector to 10⁻¹⁰.

## 9. Quantum-solver model and cost model

**Solver circuit [IMPLEMENTED, SIMULATED].** Hamiltonian-variational ansatz (Wecker–Hastings–Troyer 2015): prepare a mean-field determinant, then `L` layers of
`exp(−iθ_{l1} H_hop) exp(−iθ_{l2} H_U) exp(−iθ_{l3} H_ε)` (3 parameters per layer). Every gate conserves `N↑` and `N↓`, so the circuit is simulated exactly inside the
sector (**[CHECKED]** equal to the Qiskit 2n-qubit statevector energy to 10⁻¹⁵). The VQE optimiser is COBYLA, noiseless. Starting from the UHF determinant means the result can never be worse than UHF.
The measured fraction of `E_c` recovered at depth `L` is reported in the benchmark report **[EMPIRICAL]**.
Circuit cost (two-qubit gates, depth) is measured by transpiling real circuits to {cx, rz, sx, x} and regressed (`hw_model.py`) — **[CHECKED]** cx count is exactly `L(8·n_bonds + 2·n + 4·s)` where `s` is the total Jordan–Wigner
Z-string length; depth fits with R² = 0.995. The mean-field state preparation (Givens network, `N(n−N)` rotations per spin species, 2 cx each, following Jiang et al. 2018 as we read it) is **[ASSUMPTION / ESTIMATE]**, not transpiled.

**Quantum cost of a region [ASSUMPTION].** `λ₁` = sum of absolute Pauli coefficients of `H` (identity excluded); shots per energy evaluation
`s = (λ₁/ε_q)²`, `ε_q = 0.25 · τ · n` (a quarter of the tolerance for the region); `n_eval = 100` energy evaluations; cost `c_i = s · n_eval` circuit executions.
This is a variance bound for Pauli measurement (std ≤ λ₁/√shots), a standard but crude estimate. It ignores measurement grouping, error mitigation and optimiser convergence beyond the assumed 100 evaluations.

**Noise model [ASSUMPTION; used only in the robustness experiment].** Global depolarising: with `n_cx` two-qubit gates each failing with probability `p`,
the energy becomes `E = c_I + (1 − P)(E_vqe − c_I)`, `P = 1 − (1−p)^{n_cx}`, `c_I = Σ_i (ε_i + U_i/4)` (identity coefficient of the Pauli expansion; **[CHECKED]**).
Break-even gate error `p*`: the largest `p` for which the quantum answer is no worse than UHF. No hardware run was made.

## 10. Routers, tuning, and the constrained optimisation

All routers follow the same protocol: **tuned on validation data only**, evaluated once on test data; train/val/test split by *base structure* (all thermal/defect variants of one structure stay together), 55/20/25 %.

| System | Rule | Free parameters |
|---|---|---|
| **A** classical-only | `z = 0` | none |
| **B1** naive fixed | route if a vacancy neighbour or any bond strained > 5 % | none |
| **B2** naive tuned | one threshold on the best single physical descriptor (`U/W`-type index, spin contamination, strain), chosen on validation | 1 (+ choice) |
| **C** ML-only | one threshold on calibrated ML probability (structure features) | 1 |
| **C+** ML-only, all features | same, ML sees every feature including UHF output | 1 |
| **D** AIRO-QS | six threshold bits → span program (accepts ⇔ route) | 6 |
| **D-RA** AIRO-QS resource-aware | span-program gate + knapsack under quantum budget, `Q_max`, `D_max` | budget |

**Tuning objective (all routers).** Choose the operating point with the lowest validation quantum cost subject to validation error ≤ ε (or, in the equal-budget comparison, the lowest
validation error subject to cost ≤ B). For `D` the thresholds are found by *exhaustive* search over a quantile grid (6 quantile levels per bit plus "always 0", and "always 1" for `C`), so the
optimiser itself cannot disadvantage any router. Because `D` can set any five bits to "always 0" and reproduce `C`, `D` can only do better than `C` on the *validation* set; any test-set gain beyond that must survive the extra 5 degrees of freedom.

**Resource-aware formulation.** Decision `z_i ∈ {0,1}`; region cost `c_i`; predicted correlation energy `v_i` (ML regression head); qubits `q_i`; predicted circuit depth `d_i`; span-program gate `g_i = f(x_i)`:

`min_z  J(z) = λ_q Σ_i c_i z_i + λ_c Σ_i C_c,i + λ_e Σ_i v_i (1 − z_i)`

`subject to  Σ_i v_i (1 − z_i) ≤ ε · N_atoms,   z_i ≤ g_i · 1[q_i ≤ Q_max] · 1[d_i ≤ D_max]`.

`C_c,i` is the classical cost of region `i`; it is spent on every region in every routing (quantum regions also use the classical solver for the starting determinant), so it is constant and drops out of the argmin.
**[DERIVED]** Without the hard constraint, `J` separates over regions: route region `i` iff `λ_q c_i < λ_e v_i`, a threshold on `v_i / c_i`. With the constraint it is the 0-1 **knapsack**
`max Σ v_i z_i  s.t.  Σ c_i z_i ≤ B`, solved exactly (mixed-integer LP, HiGHS; **[CHECKED]** against brute force on random small instances), and the budget `B` is swept to trace the Pareto frontier.

## 11. What is implemented, simulated, theory-only, and not claimed

| Item | Status |
|---|---|
| Span program for `f`, acceptance, witnesses, witness size, SDP adversary bound, weight optimisation | Implemented classically; **[CHECKED]** exhaustively |
| Phase-estimation span-program circuit (Qiskit), black-box oracle, 64 inputs | Implemented and **simulated** (statevector); matches exact linear algebra to 10⁻¹³ |
| `OR_M ∘ f` composition | Explicit program built; witness scaling `√M` **[CHECKED]** (M ≤ 2 exact, M = 3 by the derived rule); acceptance probabilities exact for M ≤ 3, restricted worst-case family beyond |
| Efficient (polylog) reflection `R_K` for formulas | **[THEORY-ONLY]** |
| Finding *all* critical regions among `M` (search with repetition) | **[THEORY-ONLY]** (`O(√(MK))` queries by repeated amplitude-amplified search; not implemented) |
| VQE for the fragment Hamiltonians (HVA) | Implemented, **simulated noiselessly** on a calibration sample |
| Hardware execution | **Not run** |

**Oracle caveat.** A quantum query advantage assumes `x_k` can be read coherently at unit cost. In this pipeline the bits are produced by classical computation (geometry, ML, UHF) that already
touches every region. **No end-to-end wall-clock advantage is claimed, and none follows from the query model here.**
Not claimed: quantum advantage; automatic exponential speed-ups; wall-clock savings; results for real alloys; industrial deployment; hardware results.

## 12. Statistics

* **Cluster bootstrap** over base structures (1,000 replicates): the unit of resampling is the base structure, never a single variant or region.
* **Matched-error cost comparison:** each router's (test error, test cost) points for 13 validation-tuned `ε` values are interpolated linearly along the lower cost envelope at fixed target errors; compared as paired relative differences per bootstrap replicate, averaged over 5 independent ML trainings (seeds).
* **Generalisation:** leave-one-chemical-system-out (10 systems) and condition shifts (train low temperature / low vacancy, test high); targets are fractions of the held-out all-classical error. Intervals are bootstrap over held-out settings: n = 10 for leave-one-system-out (used for the verdict); the condition-shift summaries average only n = 2 settings, so their intervals are meaningless and those results are reported descriptively only.
* Hypotheses and their pass/fail criteria were written before the experiments (`DESIGN.md` §6). The verdict table in the report applies them mechanically through the fixed rule in `experiments/summarize_results.py` (strict majority of evaluation points whose 95% interval lies entirely on one side). One post-hoc change (a finer threshold grid for the ML bit) and its controls are disclosed in `DESIGN.md` §9.

## 13. References (checked against the primary sources, Oct 2026)

* M. Karchmer, A. Wigderson, *On span programs*, Proc. 8th IEEE Structure in Complexity Theory (1993) 102–111.
* B. Reichardt, S. Špalek, *Span-program-based quantum algorithm for evaluating formulas*, STOC 2008 (arXiv:0710.2630).
* P. Høyer, T. Lee, R. Špalek, *Negative weights make adversaries stronger*, STOC 2007 (arXiv:quant-ph/0611054).
* B. Reichardt, *Span programs and quantum query complexity: the general adversary bound is nearly tight for every Boolean function*, FOCS 2009 (arXiv:0904.2759). Thm 1.2 `Adv±(f) = min_P wsize(P)`; Thm 2.8 `wsize(P) ≥ Adv±(f)`; Thm 1.3 gives only `Q = O(W log W / log log W)` for a *given* program.
* T. Lee, R. Mittal, B. Reichardt, R. Špalek, M. Szegedy, *Quantum query complexity of state conversion*, FOCS 2011 (arXiv:1011.3020). Thm 1.1 `Q(f) = Θ(Adv±(f))`; Lemma 4.2 (Effective Spectral Gap Lemma).
* D. Wecker, M. Hastings, M. Troyer, *Progress towards practical quantum variational algorithms*, Phys. Rev. A 92, 042303 (2015).
* Z. Jiang, K. Sung, K. Kechedzhi, V. Smelyanskiy, S. Boixo, *Quantum algorithms to simulate many-body physics of correlated fermions*, Phys. Rev. Applied 9, 044036 (2018) (Givens-rotation state preparation).

Two corrections to commonly repeated statements, both checked at the source: (i) `Q = Θ(Adv±)` is due to LMRSS 2011; Reichardt 2009 alone gives the log-factor bound for a given program;
(ii) the dual adversary program has one equality constraint per pair of inputs with `f(x) ≠ f(y)` (not an inequality).
