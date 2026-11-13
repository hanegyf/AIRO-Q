"""H6 (theory + exact simulation): query cost of evaluating the routing function with the span-program phase-estimation algorithm.

For the 6-bit routing function f and for the composed function OR_M o f (M independent copies; "does ANY region in a material need
the quantum solver?") this script reports
  * witness sizes of the weight-optimised span program, the dual-adversary SDP value, classical query measures of f,
  * exact acceptance probabilities of the phase-estimation algorithm (matrix form, verified against Qiskit circuits),
  * the number of oracle calls per run, repetitions needed for error <= 1/3, total queries, versus classical reads,
  * Qiskit resources (qubits, depth, cx) of the dense small-instance circuit.
Everything is noiseless simulation of the *query model*; nothing here is a wall-clock or hardware statement.
"""
from __future__ import annotations

import argparse
import itertools
import json
import time

import numpy as np

from airo_qs.config import load_config, paths
from airo_qs.quantum.resources import min_total_queries, transpile_resources
from scipy.linalg import schur

from airo_qs.quantum.walk import accept_probability_matrix, accept_probability_statevector, qpe_circuit, spectral_data, walk_matrix
from airo_qs.span_program import all_inputs, boolean_f_array, routing_tree, truth_table
from airo_qs.span_program.adversary import adversary_bound
from airo_qs.span_program.classical import (
    block_sensitivity, certificate_complexity, decision_tree_depth, sensitivity,
)
from airo_qs.span_program.formula import or_of_copies
from airo_qs.span_program.weights import optimise_formula_weights


def block_input(patterns, X6):
    return np.concatenate([X6[p] for p in patterns])


def accept_probs_all_t(P, alpha, x, t_values):
    """Acceptance probability of the phase-estimation algorithm for several ancilla counts from ONE Schur decomposition
    (same formula as ``accept_probability_matrix``: sum_l |<l|e_0>|^2 * Fejer_T(phi_l))."""
    Tm, Z = schur(walk_matrix(P, alpha, x).astype(complex), output="complex")
    c2 = np.abs(Z[0, :]) ** 2
    phi = np.angle(np.diag(Tm))
    out = {}
    for t in t_values:
        T = 2**t
        s2 = np.sin(phi / 2) ** 2
        ker = np.where(s2 < 1e-24, 1.0, np.sin(T * phi / 2) ** 2 / (T**2 * np.where(s2 < 1e-24, 1.0, s2)))
        out[t] = float(np.real(np.sum(c2 * ker)))
    return out


def evaluate_program(P, alpha, f_tab, M, X6, t_values, max_inputs=None):
    """Acceptance probabilities for every multiset of block patterns (OR of blocks is invariant under block permutation)."""
    combos = list(itertools.combinations_with_replacement(range(64), M))
    stats = {t: {"p1": [], "p0": []} for t in t_values}
    wp, wm = [], []
    n_checked = 0
    for pat in combos:
        x = block_input(pat, X6)
        f = bool(any(f_tab[p] for p in pat))
        probs = accept_probs_all_t(P, alpha, x, t_values)
        for t in t_values:
            (stats[t]["p1"] if f else stats[t]["p0"]).append(probs[t])
        n_checked += 1
    return stats, n_checked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--M_max", type=int, default=3)
    a = ap.parse_args()
    cfg = load_config(a.config)
    P = paths(cfg)
    out = {}
    X6 = all_inputs(6)
    f_tab = truth_table()
    t0 = time.time()

    # ---- classical measures, adversary bound, weight-optimised program
    out["classical_measures"] = {
        "decision_tree_depth_D": int(decision_tree_depth(f_tab, 6)),
        "certificate_complexity_C0_C1": [int(v) for v in certificate_complexity(f_tab, 6)],
        "sensitivity": int(sensitivity(f_tab, 6)), "block_sensitivity": int(block_sensitivity(f_tab, 6)),
    }
    out["adversary_bound_SDP"] = float(adversary_bound(f_tab, 6))
    w, Wp, Wm, W = optimise_formula_weights(routing_tree, 6, 6, seed=0, restarts=12)
    out["optimised_program"] = {"leaf_weights_IPCSDU": [float(v) for v in w], "W_plus": Wp, "W_minus": Wm, "W": W}
    print("classical + SDP done", round(time.time() - t0), "s", flush=True)

    # ---- per-M evaluation
    ts = list(range(1, 9))
    res_M = {}
    for M in range(1, a.M_max + 1):
        Pm = or_of_copies(lambda: routing_tree(w), 6, M)
        # theory: OR of M blocks has W_plus = W_plus(f) (one accepting block) and W_minus = M * W_minus(f) (all blocks must reject)
        Wp_th, Wm_th = Wp, M * Wm
        if M <= 2:                                              # numerical check of the composition rule on the explicit program
            Wp_M, Wm_M, W_M = Pm.witness_sizes()
            assert abs(Wp_M - Wp_th) < 1e-6 and abs(Wm_M - Wm_th) < 1e-6, (Wp_M, Wp_th, Wm_M, Wm_th)
        else:
            Wp_M, Wm_M, W_M = Wp_th, Wm_th, float(np.sqrt(Wp_th * Wm_th))
        alpha_M = np.sqrt(Wp_M)                                 # alpha^2 = W_plus  (choice used in the analysis)
        stats, n_chk = evaluate_program(Pm, alpha_M, f_tab, M, X6, ts)
        rows = []
        for t in ts:
            p1 = min(stats[t]["p1"])
            p0 = max(stats[t]["p0"]) if stats[t]["p0"] else 0.0
            tot = min_total_queries(p1, p0, 2**t - 1)
            rows.append({"t_ancillas": t, "oracle_calls_per_run": 2**t - 1, "min_p_accept_over_f1": p1, "max_p_accept_over_f0": p0,
                         "total_queries_for_error_1_3": None if tot is None else list(tot)})
        classical_D = out["classical_measures"]["decision_tree_depth_D"] * M
        best = min([r for r in rows if r["total_queries_for_error_1_3"]], key=lambda r: r["total_queries_for_error_1_3"][0])
        res_M[M] = {"W_plus": Wp_M, "W_minus": Wm_M, "W": W_M, "n_input_classes_checked": n_chk, "by_t": rows,
                    "best_total_queries": best["total_queries_for_error_1_3"], "best_t": best["t_ancillas"],
                    "classical_worst_case_reads_D": classical_D}
        print(f"M={M} done", round(time.time() - t0), "s  best", best["total_queries_for_error_1_3"], "classical", classical_D, flush=True)
    out["composition"] = res_M

    # ---- circuit vs matrix agreement + resources of the dense small instance (M = 1)
    P1 = or_of_copies(lambda: routing_tree(w), 6, 1)
    alpha = np.sqrt(Wp)
    rng = np.random.default_rng(0)
    diffs = []
    for k in rng.choice(64, 6, replace=False):
        diffs.append(abs(accept_probability_statevector(P1, alpha, 3, X6[k]) - accept_probability_matrix(P1, alpha, 3, X6[k])))
    out["circuit_vs_matrix_max_abs_diff_t3"] = float(max(diffs))
    res = {}
    for t in (2, 3, 4):
        qc, lay = qpe_circuit(P1, alpha, t, X6[5])
        res[t] = transpile_resources(qc.decompose(reps=3))
        res[t]["oracle_calls"] = 2**t - 1
    out["qpe_circuit_resources_M1"] = res
    # the multi-t routine must agree with the reference implementation
    chk = max(abs(accept_probs_all_t(P1, alpha, X6[k], [2, 3, 4])[t] - accept_probability_matrix(P1, alpha, t, X6[k])) for k in range(0, 64, 7) for t in (2, 3, 4))
    out["multi_t_routine_vs_reference_max_abs_diff"] = float(chk)
    # Effective-spectral-gap bound for rejected inputs:  weight of e_0 on |phase| <= Theta  is  <= (Theta^2 / 4) (1 + alpha^2 w_minus(x))
    tab1 = P1.witness_table()
    worst = 0.0
    for k in range(64):
        if f_tab[k]:
            continue
        for theta in (0.05, 0.1, 0.2, 0.4, 0.8):
            _, window = spectral_data(P1, alpha, X6[k], theta)
            bound = theta**2 / 4 * (1 + alpha**2 * tab1["w_minus"][k])
            worst = max(worst, window / bound)
    out["reject_window_weight_over_bound_max_ratio"] = float(worst)
    # overlap / leakage bounds (theory) vs numbers
    plus, window = zip(*[spectral_data(P1, alpha, X6[k], 0.3) for k in range(64)])
    acc = f_tab.astype(bool)
    out["accept_overlap_min_over_f1"] = float(min(np.array(plus)[acc]))
    wplus1 = np.array(tab1["w_plus"], float)
    out["accept_overlap_theory_bound_min"] = float(min((alpha**2 / (alpha**2 + wplus1))[acc]))        # alpha^2/(alpha^2+w_plus(x))
    out["accept_overlap_holds_for_all_f1_inputs"] = bool(all(np.array(plus)[k] >= alpha**2 / (alpha**2 + wplus1[k]) - 1e-9 for k in range(64) if acc[k]))
    (P["results"] / "quantum_queries.json").write_text(json.dumps(out, indent=2, default=float))
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
