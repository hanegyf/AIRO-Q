"""Build and execute the three walkthrough notebooks in notebooks/.

    python experiments/make_notebooks.py [--only 1,2,3]

The notebooks only READ result files and run small, fast computations (no model training), so they execute in about a minute.
Run the experiments first (``bash run_all.sh``) for notebook 2.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"


def md(s):
    return nbf.v4.new_markdown_cell(s.strip("\n"))


def code(s):
    return nbf.v4.new_code_cell(s.strip("\n"))


SETUP = """
import json, pathlib, warnings
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
ROOT = pathlib.Path.cwd()
if not (ROOT / "configs").exists():
    ROOT = ROOT.parent
RES = ROOT / "results" / "default"
pd.set_option("display.precision", 4, "display.width", 140)
"""


def nb1():
    c = [md("""
# 1. The span program, step by step

**What this notebook shows.** The routing rule `f`, the span program that computes it, how a program *accepts* an input, what a
*witness* is, and how big the witnesses are. Everything is computed here, nothing is typed in by hand.

**Plain-English definitions.**
* *Boolean function* `f(x)`: a rule that turns six yes/no bits `x = (I, P, C, S, D, U)` into one yes/no decision (`1` = send the region to the expensive solver).
* *Span program*: a target vector `t` and a list of input vectors (the columns of a matrix `A`), each tagged "available when bit `x_k` = 1".
  The program **accepts** `x` exactly when `t` can be written as a sum of the *available* vectors (i.e. `t` lies in their *span*).
* *Positive witness* `w`: the coefficients of such a sum, `A_x w = t`. Its size is `‖w‖²` (smallest possible).
* *Negative witness* `ω`: a row vector with `ω A_x = 0` and `ω t = 1`; its size is `‖ωA‖²`. It *proves* that `t` is NOT in the span.
* *Witness size* `W = √(W₊ W₋)`, with `W₊` / `W₋` the largest positive / negative witness sizes over all inputs. It is the cost measure that links span programs to quantum query algorithms.
"""), code(SETUP + """
from airo_qs.span_program import (routing_span_program, boolean_f, truth_table, all_inputs, VARS)
sp = routing_span_program()
print("variables:", VARS)
print("target t =", sp.t)
print("input vectors A (columns, one per variable):")
print(pd.DataFrame(sp.A, columns=[f"{VARS[v]}={b}" for v, b in zip(sp.var, sp.val)]))
"""), md("""
The rule is `f = I ∨ P ∨ (C ∧ (S ∨ D ∨ U))`. The OR is built by *identifying the first coordinate* of the vectors, the AND by a *direct sum*; the
resulting program has dimension 2 and 6 vectors.
"""), code("""
# Exhaustive correctness: all 2^6 = 64 inputs, span-program acceptance vs an independent plain-Python implementation of f
X = all_inputs(6)
via_sp  = np.array([sp.accepts(x) for x in X])
via_ref = np.array([bool(boolean_f(x)) for x in X])
print("inputs checked:", len(X), "| mismatches:", int((via_sp != via_ref).sum()), "| accepted inputs:", int(via_sp.sum()))
"""), md("## Accepting and rejecting: two worked examples"), code("""
def show(bits):
    x = np.array([bits[v] for v in VARS])
    print("input", dict(zip(VARS, x)), "-> accepted" if sp.accepts(x) else "-> rejected")
    pw = sp.positive_witness(x)
    if pw is not None:
        w, size = pw
        print("  positive witness w =", np.round(w, 3), " size ||w||^2 =", round(size, 3), " check A w =", np.round(sp.A @ w, 3))
    nw = sp.negative_witness(x)
    if nw is not None:
        om, size = nw
        print("  negative witness omega =", np.round(om, 3), " size ||omega A||^2 =", round(size, 3))
        print("  omega A =", np.round(om @ sp.A, 3), "  (zero on the available columns, omega t =", round(float(om @ sp.t), 3), ")")
show(dict(I=0, P=0, C=1, S=1, D=0, U=0))     # strongly correlated AND strained -> escalate
show(dict(I=0, P=0, C=1, S=0, D=0, U=0))     # strongly correlated alone -> no evidence of trouble -> stay classical
"""), md("""
Reading the two examples: with `C` and `S` available, `v_C + v_S = (½,½) + (½,−½) = (1,0) = t`, a positive witness with two non-zero entries.
With only `C`, the available vectors span the line through `(½,½)`, which misses `t`; the negative witness is the row vector perpendicular to that line
(`ω = (1,−1)`, so `ω·(½,½) = 0` and `ω·t = 1`). The hand-derived program `[[1,1,1,0,0,0],[0,0,−1,1,1,1]]` is the same program after an invertible change of basis.
These are *certificates*: a reader can check them with one matrix product.
"""), md("## Witness sizes"), code("""
tab = sp.witness_table()
acc = tab["accept"]
Wp, Wm, W = sp.witness_sizes()
print(f"unweighted program: W+ = {Wp:.3f}, W- = {Wm:.3f}, W = sqrt(W+ W-) = {W:.4f}")
q = json.loads((RES / "quantum_queries.json").read_text())
print(f"leaf-weight-optimised program: W+ = {q['optimised_program']['W_plus']:.4f}, W- = {q['optimised_program']['W_minus']:.4f}, "
      f"W = {q['optimised_program']['W']:.4f}")
print(f"general adversary bound Adv+- (semidefinite program): {q['adversary_bound_SDP']:.4f}   (sqrt(6) = {6**.5:.4f})")
print("classical measures:", q["classical_measures"])
"""), md("""
**What this means.** For any Boolean function, `min over span programs of W(P) = Adv±(f)` (Reichardt 2009) and the bounded-error quantum
query complexity is `Θ(Adv±(f))` (Lee–Mittal–Reichardt–Špalek–Szegedy 2011). Here the best program we found has `W ≈ 2.449 = √6`,
which equals the adversary bound computed by an independent semidefinite program: the program is optimal, up to the numerical precision.
Classically, the deterministic decision tree must read up to `D(f) = 6` bits in the worst case. A constant like this says nothing about
large inputs: the interesting regime (many regions) is studied in notebook 3.
"""), md("## Weights do not change the function"), code("""
from airo_qs.span_program import routing_span_program
sp_w = routing_span_program(q["optimised_program"]["leaf_weights_IPCSDU"])
print("same truth table with optimised weights:", bool((np.array([sp_w.accepts(x) for x in X]) == via_ref).all()))
print("W(optimised) =", round(sp_w.witness_sizes()[2], 4), " vs W(unweighted) =", round(W, 4))
""")]
    return c


def nb3():
    c = [md("""
# 3. The quantum side: what is simulated, what is theory

**What this notebook shows.** (a) A real Qiskit circuit that evaluates the span program by a *quantum walk + phase estimation*, simulated exactly;
(b) its qubit, depth and query counts; (c) the query-count crossover when many regions are examined; (d) the calibrated finite-depth VQE solver
and the noise break-even. **No hardware was used and no quantum advantage is claimed.**

**Plain-English definitions.** *Query*: one call of the oracle that reads one bit `x_k`. *Phase estimation*: a quantum subroutine that measures
the "rotation angle" of a unitary; here the unitary is the span-program walk `U`, and angle 0 means "accept". *VQE*: a variational circuit whose
angles are tuned by a classical optimiser to lower the energy.
"""), code(SETUP + """
from airo_qs.span_program import routing_span_program, all_inputs, boolean_f, VARS
from airo_qs.quantum.walk import qpe_circuit, accept_probability_statevector, accept_probability_matrix
from airo_qs.quantum.resources import transpile_resources
q = json.loads((RES / "quantum_queries.json").read_text())
P1 = routing_span_program(q["optimised_program"]["leaf_weights_IPCSDU"])
alpha = np.sqrt(q["optimised_program"]["W_plus"])      # alpha^2 = W+  (the normalisation used in the analysis)
X6 = all_inputs(6)
"""), md("""
## (a) One region, exact simulation
The oracle is a **black box** gate `O_x |k, 0⟩ = |k, x_k⟩`. The walk is `U = (2Π_K − I)(2Π_X − I)`, with `K` the kernel of the extended matrix and `X` the
subspace of available vectors. `K` is applied as an explicit dense unitary here (a *simulation device*); the efficient formula-based reflection is theory only.
"""), code("""
t = 3                                                   # phase-estimation ancillas -> 2^3 - 1 = 7 oracle calls per run
rows = []
for bits in [(0,0,1,1,0,0), (0,0,1,0,0,0), (1,0,0,0,0,0), (0,0,0,0,0,0), (0,1,0,0,0,0), (0,0,1,0,0,1)]:
    x = np.array(bits)
    rows.append({"x (I,P,C,S,D,U)": "".join(map(str, bits)), "f(x)": boolean_f(x),
                 "P(accept), circuit": accept_probability_statevector(P1, alpha, t, x),
                 "P(accept), matrix reference": accept_probability_matrix(P1, alpha, t, x)})
pd.DataFrame(rows)
"""), md("""
Accepted inputs (`f = 1`) give acceptance probability at least ≈ 0.50, rejected inputs (`f = 0`) at most ≈ 0.045 (see `quantum_queries.json` for the worst case over all 64 inputs).
Repeating the run twice and accepting if either run accepts gives error below 1/3 for **all 64** inputs: 2 runs × 7 oracle calls = **14 queries**, compared with at most **6** classical reads.
"""), code("""
qc, lay = qpe_circuit(P1, alpha, 3, X6[5])
res = transpile_resources(qc.decompose(reps=3))
print("one run of the t=3 circuit:", {k: res[k] for k in ("qubits", "depth", "cx", "two_qubit_depth")})
print("worst-case total queries for error <= 1/3 (all 64 inputs):", q["composition"]["1"]["best_total_queries"], "| classical worst-case reads:", q["composition"]["1"]["classical_worst_case_reads_D"])
print("circuit vs dense-matrix probability, max |difference| over 64 inputs:", q["circuit_vs_matrix_max_abs_diff_t3"])
"""), md("""
## (b) Many regions: the query crossover (exact simulation, restricted input family)
`OR_M ∘ f` asks "does ANY of `M` regions need the quantum solver?". Classical decision trees need `6M` reads in the worst case. The quantum walk's witness size grows
only like `√M`.
"""), code("""
cx = json.loads((RES / "quantum_crossover.json").read_text())
tab = pd.DataFrame([{"M regions": int(m), "quantum queries": v["best_total_queries"][0], "classical reads (worst case)": v["classical_D"]} for m, v in cx["M"].items()])
tab["ratio quantum / classical"] = tab["quantum queries"] / tab["classical reads (worst case)"]
print(tab.to_string(index=False))
print("first M with fewer quantum than classical queries:", cx["first_M_quantum_below_classical_worst_case"])
fig, ax = plt.subplots(figsize=(5.2, 3.2))
ax.plot(tab["M regions"], tab["classical reads (worst case)"], "o-", label="classical (6M)")
ax.step(tab["M regions"], tab["quantum queries"], "s-", where="post", label="quantum QPE walk (powers of two in t)")
ax.set_xlabel("regions M"); ax.set_ylabel("queries"); ax.legend(); plt.tight_layout(); plt.show()
"""), md("""
**Caveat.** The step shape comes from the ancilla count `t` being an integer (`2^t − 1` calls per run). The quantum count only wins for `M ≥ 6` here, and even
then it needs the oracle `x_k` to be a *coherent unit-cost* read; in this project the bits come from classical computation that already touches every region.
So: query-model statement, not a wall-clock one.
"""), md("""
## (c) The quantum *solver*: UHF-initialised Hamiltonian-variational VQE
For one fragment (3–6 sites → 6–12 qubits) the circuit has `L` layers; its two-qubit gate count is exactly `L(8·n_bonds + 2·n_sites + 4·jw_span)` (measured on
transpiled circuits, see `hva_resources.csv`). Energies are computed by exact simulation of the symmetry sector (validated against Qiskit circuits to ~1e-15).
"""), code("""
cal = pd.read_csv(RES / "vqe_calibration.csv")
cal = cal[cal.recovered.notna()]
print("share of the correlation energy E_c recovered by the VQE (mean), by ansatz layers L and fragment size:")
print(cal.pivot_table(index="n_sites", columns="L", values="recovered", aggfunc="mean").round(3))
print("\\nregions in the calibration sample:", cal.mat_id.nunique() , "materials,", len(cal[cal.L == 3]), "fragments")
res_df = pd.read_csv(RES / "hva_resources.csv")
print("\\ntranspiled circuit resources (mean):")
print(res_df.groupby(["n_sites", "L"])[["qubits", "depth", "cx"]].mean().round(0).head(16))
"""), md("""
Finite-depth VQE recovers only about **40–50%** of the missing correlation energy at the depth used for cost accounting. That is why "send to the quantum solver"
is not "error removed": the report keeps the exact (ED) reference as the idealised answer and shows the finite-depth and noisy cases separately (Exp. 6).
"""), code("""
be = json.loads((RES / "exp6_break_even.json").read_text())
print("recovered fraction at the cost-model depth:", round(be["recovered_fraction_L"]["mean"], 3))
print("break-even two-qubit gate error p* (below it the quantum result beats UHF), quantiles over critical regions:")
print({k: f"{v:.2e}" for k, v in be["break_even_p2q_critical_regions_quantiles"].items()})
print("median CX count of a routed circuit:", be["median_n_cx"])
"""), md("""
Reading: on these circuits the global-depolarising model needs a two-qubit error rate of order **1e-4 or lower** for the quantum answer to beat the mean-field answer, which is
below what current hardware routinely reaches. This is a crude, pessimistic model; it is reported as a sensitivity, not a prediction.
""")]
    return c


def nb2():
    c = [md("""
# 2. The benchmark and the routing experiments

**What this notebook shows.** The data, the machine-learning model, how every router is tuned on *validation* data only, and the main results on the *held-out test* materials.
All numbers are read from `results/default/` (produced by `run_all.sh`).

**Plain-English definitions.** A *region* = a fragment of 3–6 atoms. *Error of a routing* = the correlation energy per atom that is left unrecovered because those regions
stayed with the cheap solver (model-eV/atom). *Cost* = modelled number of circuit executions of the routed regions (an assumption-based model, see the report).
*FNR* (false-negative rate) = fraction of truly critical regions that the router kept classical (the dangerous mistake).
"""), code(SETUP + """
from airo_qs.data.dataset import load_dataset
df = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
print(json.loads((RES / "dataset_summary.json").read_text()))
print(df.groupby("split").agg(regions=("mat_id", "size"), base_structures=("base_id", "nunique"), critical=("critical", "mean")).round(3))
print("leakage check - base structures shared between splits:",
      len(set(df[df.split=='train'].base_id) & set(df[df.split=='test'].base_id)) + len(set(df[df.split=='train'].base_id) & set(df[df.split=='val'].base_id)))
"""), md("## The cheap solver's error, and what is critical"), code("""
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
ax[0].hist(np.log10(df.E_c_site.clip(lower=1e-6)), bins=60, color="#6b7280")
ax[0].axvline(np.log10(0.07), color="#e34948", lw=1.5, label="critical threshold 0.07")
ax[0].set_xlabel("log10 correlation energy per atom (model-eV)"); ax[0].set_ylabel("regions"); ax[0].legend()
df.groupby("system").critical.mean().sort_values().plot.barh(ax=ax[1], color="#6b7280")
ax[1].set_xlabel("critical fraction"); ax[1].set_ylabel("")
plt.tight_layout(); plt.show()
"""), md("## Experiment 1 - routing correctness"), code("""
e1 = json.loads((RES / "exp1_routing_correctness.json").read_text())
print({k: v for k, v in e1.items() if k.startswith("truth_table") or k == "dataset_level"})
"""), md("## Experiment 2 - classification of regions (test data, mean of 5 seeds)"), code("""
T = RES / "tables"
print(pd.read_csv(T / "exp2_scores_auroc.csv").round(3).to_string(index=False))
t = pd.read_csv(T / "exp2_eps_0.010.csv")
cols = [c for c in ("router","accuracy","precision","recall","f1","fnr","fraction_routed","error","cost_frac") if c in t]
print("\\nAt the operating point tuned for validation error <= 0.01 model-eV/atom:")
print(t[cols].round(3).to_string(index=False))
"""), md("## Experiments 3-4 - quantum cost at matched error, with confidence intervals"), code("""
print(pd.read_csv(T / "exp4_cost_at_matched_error.csv").pivot(index="router", columns="target_error", values="cost_frac_mean").round(3))
print("\\npaired relative cost difference (negative = first router cheaper), 95% cluster-bootstrap interval:")
pr = pd.read_csv(T / "exp4_paired_relative_cost_difference.csv")
print(pr.round(3).to_string(index=False))
"""), md("## Hypothesis verdicts (applied mechanically)"), code("""
v = json.loads((RES / "hypothesis_verdicts.json").read_text())
print(v["rule"])
for k, val in v["verdicts"].items():
    print("\\n==", k)
    if isinstance(val, dict) and "verdict" in val:
        print(val["verdict"])
    else:
        for kk, vv in val.items():
            print("  ", kk, "->", vv.get("verdict") if isinstance(vv, dict) else vv)
"""), md("## Figures"), code("""
from IPython.display import Image, display
for f in sorted((ROOT / "figures" / "default").glob("fig*.png")):
    print(f.name); display(Image(filename=str(f), width=900))
""")]
    return c


def build(n, cells, execute=True):
    nb = nbf.v4.new_notebook()
    nb.cells = cells
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    path = NB / {1: "01_span_program.ipynb", 2: "02_benchmark_and_routing.ipynb", 3: "03_quantum_circuits.ipynb"}[n]
    if execute:
        ExecutePreprocessor(timeout=1800, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(ROOT)}})
    nbf.write(nb, path)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="1,2,3")
    a = ap.parse_args()
    NB.mkdir(exist_ok=True)
    for n in map(int, a.only.split(",")):
        build(n, {1: nb1, 2: nb2, 3: nb3}[n]())


if __name__ == "__main__":
    main()
