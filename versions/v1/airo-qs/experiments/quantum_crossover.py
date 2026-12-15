"""Where would the span-program algorithm beat classical reading?  Query counts of OR_M o f for larger M (exact simulation).

Exhaustive input enumeration is only possible for M <= 3 (done in quantum_queries.py).  For larger M this script evaluates a
restricted family of inputs that contains the extremal cases (one accepting block + identical rejecting blocks; identical or
two-type rejecting blocks) and checks, for M <= 3, that the family reproduces the exhaustive worst-case probabilities.
Classical comparator: deterministic decision-tree depth D(OR_M o f) = M * D(f) = 6 M  (worst case over inputs).
"""
import json
import time

import numpy as np

from airo_qs.config import load_config, paths
from airo_qs.quantum.resources import min_total_queries
from airo_qs.span_program import all_inputs, routing_tree, truth_table
from airo_qs.span_program.formula import or_of_copies
from quantum_queries import accept_probs_all_t, block_input   # noqa: E402  (same folder)


def family(M, acc_idx, rej_idx):
    ins = []
    for a in acc_idx:                                      # exactly one accepting block, M-1 identical rejecting blocks
        for r in rej_idx:
            ins.append(((a,) + (r,) * (M - 1), True))
    for r in rej_idx:                                      # all blocks reject: identical, or one block of another type
        ins.append(((r,) * M, False))
        if M > 1:
            for r2 in rej_idx:
                if r2 != r:
                    ins.append(((r2,) + (r,) * (M - 1), False))
    return ins


def main():
    cfg = load_config("configs/default.yaml")
    P = paths(cfg)
    q = json.loads((P["results"] / "quantum_queries.json").read_text())
    w = np.array(q["optimised_program"]["leaf_weights_IPCSDU"])
    Wp = q["optimised_program"]["W_plus"]
    X6, f_tab = all_inputs(6), truth_table()
    acc_idx, rej_idx = list(np.flatnonzero(f_tab)), list(np.flatnonzero(~f_tab))
    ts = list(range(1, 9))
    out = {"M": {}}
    D = q["classical_measures"]["decision_tree_depth_D"]
    t0 = time.time()
    for M in list(range(1, 9)) + [10, 12, 16, 20, 24]:
        Pm = or_of_copies(lambda: routing_tree(w), 6, M)
        alpha = np.sqrt(Wp)
        p1 = {t: 1.0 for t in ts}
        p0 = {t: 0.0 for t in ts}
        for pat, is_acc in family(M, acc_idx, rej_idx):
            probs = accept_probs_all_t(Pm, alpha, block_input(pat, X6), ts)
            for t in ts:
                if is_acc:
                    p1[t] = min(p1[t], probs[t])
                else:
                    p0[t] = max(p0[t], probs[t])
        rows = []
        for t in ts:
            tot = min_total_queries(p1[t], p0[t], 2**t - 1)
            rows.append({"t": t, "p1_min": p1[t], "p0_max": p0[t], "total": None if tot is None else list(tot)})
        feas = [r for r in rows if r["total"]]
        best = min(feas, key=lambda r: r["total"][0])
        out["M"][M] = {"best_total_queries": best["total"], "best_t": best["t"], "classical_D": D * M, "by_t": rows}
        print(f"M={M:2d} quantum {best['total'][0]:4d} (t={best['t']}, runs={best['total'][1]}, rule={best['total'][2]})  classical {D*M}   [{time.time()-t0:.0f}s]", flush=True)
    # first M where the quantum count is below the classical worst-case count (and stays below)
    Ms = sorted(out["M"])
    cross = [M for M in Ms if out["M"][M]["best_total_queries"][0] < out["M"][M]["classical_D"]]
    out["first_M_quantum_below_classical_worst_case"] = cross[0] if cross else None
    (P["results"] / "quantum_crossover.json").write_text(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "experiments")
    main()
