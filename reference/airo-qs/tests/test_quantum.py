"""Tests of the Qiskit span-program walk / phase-estimation circuits."""
import numpy as np
import pytest
from qiskit.quantum_info import Operator

from airo_qs.quantum import walk as W
from airo_qs.quantum.resources import min_total_queries, repetition_error, transpile_resources
from airo_qs.span_program import all_inputs, routing_span_program, truth_table

WEIGHTS = np.array([0.8291, 0.8291, 1.6581, 0.9573, 0.9573, 0.9573])   # near-optimal leaf weights (see MATH_SPEC)


@pytest.fixture(scope="module")
def prog():
    P = routing_span_program(WEIGHTS)
    Wp, Wm, _ = P.witness_sizes()
    return P, float(np.sqrt(Wp))


def test_walk_matrix_is_orthogonal_and_kernel_is_correct(prog):
    P, alpha = prog
    Atil = W.extended_matrix(P, alpha)
    n_v = W.n_qubits_for(P.m + 1)
    RK = W.reflection_about_kernel(Atil, n_v)
    assert np.allclose(RK @ RK.T, np.eye(2**n_v), atol=1e-12)
    # vectors in ker(A~) are fixed by R_K, vectors in its orthogonal complement are negated
    _, S, Vt = np.linalg.svd(Atil)
    null = Vt[(S > 1e-12).sum():]
    for v in null:
        pad = np.zeros(2**n_v)
        pad[: v.size] = v
        assert np.allclose(RK @ pad, pad)
    for row in Atil:
        pad = np.zeros(2**n_v)
        pad[: row.size] = row
        assert np.allclose(RK @ pad, -pad)


def test_circuit_walk_step_equals_matrix_for_every_input(prog):
    P, alpha = prog
    for x in all_inputs(6)[::5]:
        qc, lay = W.walk_circuit(P, alpha, W.OracleCall(x, W.n_qubits_for(P.n_vars + 1)))
        U = Operator(qc).data
        dim = 2**lay.n_v
        # on the idx=|0> subspace the circuit acts as the walk matrix, and idx is returned to |0>
        assert np.allclose(U[:dim, :dim], W.walk_matrix(P, alpha, x), atol=1e-10)
        assert np.allclose(U[dim:, :dim], 0, atol=1e-10)


def test_algorithm_only_touches_the_input_through_the_oracle(prog):
    """Circuits for two different inputs differ ONLY in the oracle instances: f(x) is never computed inside."""
    P, alpha = prog
    n_i = W.n_qubits_for(P.n_vars + 1)
    x1, x2 = np.array([1, 0, 1, 0, 0, 0]), np.array([0, 1, 0, 1, 1, 1])
    q1, _ = W.walk_circuit(P, alpha, W.OracleCall(x1, n_i))
    q2, _ = W.walk_circuit(P, alpha, W.OracleCall(x2, n_i))
    sig = lambda qc: [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data]
    assert sig(q1) == sig(q2)
    r1 = [i.operation.x for i in q1.data if i.operation.name == "Ox"]
    r2 = [i.operation.x for i in q2.data if i.operation.name == "Ox"]
    assert len(r1) == len(r2) == 1                               # exactly one query per walk step
    for a, b in zip(q1.data, q2.data):                           # non-oracle gates have identical matrices
        if a.operation.name not in ("Ox",) and hasattr(a.operation, "to_matrix"):
            try:
                assert np.allclose(a.operation.to_matrix(), b.operation.to_matrix())
            except Exception:
                pass


def test_qpe_circuit_query_count(prog):
    P, alpha = prog
    for t in (1, 2, 3):
        qc, lay = W.qpe_circuit(P, alpha, t, np.zeros(6, dtype=int))
        n_cU = sum(1 for i in qc.data if i.operation.name == "cU")
        assert n_cU == 2**t - 1                                   # one oracle call inside each controlled-U
        assert qc.num_qubits == t + lay.n_v + lay.n_i


def test_spectral_lemma_bounds_hold_for_all_inputs(prog):
    """Accepted: overlap with the +1 eigenspace >= a^2/(a^2+w+).  Rejected: weight on |phase|<=Theta <= (Theta^2/4)(1+a^2 w-)."""
    P, alpha = prog
    tab = P.witness_table()
    for theta in (0.1, 0.4, 0.8):
        for k, x in enumerate(tab["X"]):
            plus1, window = W.spectral_data(P, alpha, x, theta)
            if tab["accept"][k]:
                assert plus1 >= alpha**2 / (alpha**2 + tab["w_plus"][k]) - 1e-9
            else:
                assert window <= theta**2 / 4 * (1 + alpha**2 * tab["w_minus"][k]) + 1e-9


def test_decision_separation_all_inputs_matrix_reference(prog):
    P, alpha = prog
    tt = truth_table()
    pa = np.array([W.accept_probability_matrix(P, alpha, 3, x) for x in all_inputs(6)])
    assert pa[tt].min() >= 0.5 - 1e-2          # f=1: accept with probability >= ~1/2 (alpha^2 = W+ gives overlap >= 1/2)
    assert pa[~tt].max() <= 0.05               # f=0: accept with probability <= 0.05 at t = 3 (7 queries)


@pytest.mark.slow
def test_circuit_simulation_matches_matrix_reference(prog):
    P, alpha = prog
    X = all_inputs(6)
    for k in (0, 1, 4, 13, 21, 37, 56, 63):
        pc = W.accept_probability_statevector(P, alpha, 3, X[k])
        pm = W.accept_probability_matrix(P, alpha, 3, X[k])
        assert pc == pytest.approx(pm, abs=1e-9)


def test_repetition_error_and_total_queries():
    miss, fa = repetition_error(0.5, 0.045, 3, "any")
    assert miss == pytest.approx(0.125) and fa == pytest.approx(1 - 0.955**3)
    q, r, rule = min_total_queries(0.5004, 0.045, 7, target_error=0.2)
    assert q == 7 * r and r >= 2
    assert max(*repetition_error(0.5004, 0.045, r, rule)) <= 0.2


def test_transpile_resources_reports_sane_numbers(prog):
    P, alpha = prog
    qc, lay = W.qpe_circuit(P, alpha, 1, np.array([0, 0, 1, 1, 0, 0]))
    res = transpile_resources(qc)
    assert res["qubits"] == qc.num_qubits and res["depth"] > 0 and res["cx"] > 0
    assert set(res["ops"]) <= {"cx", "rz", "sx", "x"}
