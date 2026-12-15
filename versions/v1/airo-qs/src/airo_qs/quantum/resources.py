"""Resource accounting for the quantum circuits (qubits, depth, two-qubit gates, queries, repetition cost)."""
from __future__ import annotations

from math import comb

import numpy as np
from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager

BASIS = ("cx", "rz", "sx", "x")


def transpile_resources(qc: QuantumCircuit, basis=BASIS, optimization_level: int = 1, coupling_map=None, seed: int = 0) -> dict:
    """Transpile to a plain {cx, rz, sx, x} gate set (all-to-all unless ``coupling_map`` is given) and count."""
    kwargs = dict(optimization_level=optimization_level, basis_gates=list(basis), seed_transpiler=seed)
    if coupling_map is not None:
        kwargs["coupling_map"] = coupling_map
    tqc = generate_preset_pass_manager(**kwargs).run(qc)
    ops = dict(tqc.count_ops())
    return {
        "qubits": int(qc.num_qubits),
        "depth": int(tqc.depth()),
        "size": int(tqc.size()),
        "cx": int(ops.get("cx", 0)),
        "two_qubit_depth": int(tqc.depth(lambda inst: inst.operation.num_qubits >= 2)),
        "ops": {k: int(v) for k, v in ops.items()},
    }


def repetition_error(p_acc_one: float, p_acc_zero: float, r: int, rule: str = "any") -> tuple[float, float]:
    """Error probabilities (miss on f=1, false alarm on f=0) after r independent runs.

    ``p_acc_one`` = worst-case (smallest) acceptance probability over inputs with f=1,
    ``p_acc_zero`` = worst-case (largest) acceptance probability over inputs with f=0.
    rule 'any': accept if at least one run accepts;  'majority': accept if more than r/2 runs accept.
    """
    if rule == "any":
        miss = (1 - p_acc_one) ** r
        false_alarm = 1 - (1 - p_acc_zero) ** r
    elif rule == "majority":
        k_min = r // 2 + 1
        miss = sum(comb(r, k) * p_acc_one**k * (1 - p_acc_one) ** (r - k) for k in range(0, k_min))
        false_alarm = sum(comb(r, k) * p_acc_zero**k * (1 - p_acc_zero) ** (r - k) for k in range(k_min, r + 1))
    else:
        raise ValueError(rule)
    return float(miss), float(false_alarm)


def min_total_queries(p_acc_one: float, p_acc_zero: float, queries_per_run: int, target_error: float = 1 / 3, max_runs: int = 200):
    """Smallest r (and rule) so that BOTH error probabilities are <= target_error; returns (queries, r, rule) or None."""
    best = None
    for rule in ("any", "majority"):
        for r in range(1, max_runs + 1):
            miss, fa = repetition_error(p_acc_one, p_acc_zero, r, rule)
            if max(miss, fa) <= target_error:
                cand = (r * queries_per_run, r, rule)
                if best is None or cand < best:
                    best = cand
                break
    return best
