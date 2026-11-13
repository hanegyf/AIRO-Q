"""Exhaustive tests of the span-program layer against independent implementations."""
import cvxpy as cp
import numpy as np
import pytest

from airo_qs.span_program import (
    And, Leaf, Or, SpanProgram, all_inputs, boolean_f, boolean_f_array, or_of_copies, routing_span_program,
    routing_tree, threshold_span_program, threshold_truth_table, truth_table, tree_witness_sizes,
)
from airo_qs.span_program import classical
from airo_qs.span_program.adversary import adversary_bound
from airo_qs.span_program.formula import or_, and_


# ------------------------------------------------------------------ Experiment-1 style checks
def test_boolean_reference_matches_spec_by_hand():
    # a few hand-computed rows of  f = I or P or (C and (S or D or U)),  order (I,P,C,S,D,U)
    assert boolean_f((0, 0, 0, 0, 0, 0)) == 0
    assert boolean_f((1, 0, 0, 0, 0, 0)) == 1
    assert boolean_f((0, 1, 0, 0, 0, 0)) == 1
    assert boolean_f((0, 0, 1, 0, 0, 0)) == 0          # correlated but nothing else -> classical
    assert boolean_f((0, 0, 1, 1, 0, 0)) == 1
    assert boolean_f((0, 0, 1, 0, 0, 1)) == 1
    assert boolean_f((0, 0, 0, 1, 1, 1)) == 0          # perturbed but not correlated -> classical
    assert truth_table().sum() == 55 and truth_table().size == 64


def test_span_program_equals_boolean_function_on_all_64_inputs():
    sp = routing_span_program()
    X = all_inputs(6)
    got = np.array([sp.accepts(x) for x in X])
    want = np.array([bool(boolean_f(x)) for x in X])          # independent scalar implementation
    assert np.array_equal(got, want)
    assert np.array_equal(want, boolean_f_array(X))            # vectorised implementation agrees too


def test_weighted_program_computes_same_function():
    rng = np.random.default_rng(1)
    for _ in range(5):
        sp = routing_span_program(np.exp(rng.normal(0, 1, 6)))
        assert np.array_equal(sp.truth_table(), truth_table())


# ------------------------------------------------------------------------- witnesses
def test_witnesses_are_valid_for_every_input():
    sp = routing_span_program()
    for x in all_inputs(6):
        mask = sp.available_mask(x)
        if boolean_f(x):
            w, size = sp.positive_witness(x)
            assert np.allclose(sp.A @ w, sp.t, atol=1e-9)
            assert np.all(w[~mask] == 0)
            assert size == pytest.approx(float(w @ w))
            assert sp.negative_witness(x) is None
        else:
            assert sp.positive_witness(x) is None
            om, size = sp.negative_witness(x)
            assert np.allclose(om @ sp.A[:, mask], 0, atol=1e-9)
            assert om @ sp.t == pytest.approx(1.0)
            assert size == pytest.approx(float(np.sum((om @ sp.A) ** 2)))


def test_witness_sizes_are_minimal_against_independent_qp():
    """Cross-check the closed-form minimisers with a generic convex solver (cvxpy)."""
    sp = routing_span_program()
    for x in all_inputs(6):
        mask = sp.available_mask(x)
        if boolean_f(x):
            w = cp.Variable(int(mask.sum()))
            prob = cp.Problem(cp.Minimize(cp.sum_squares(w)), [sp.A[:, mask] @ w == sp.t])
            prob.solve(solver="CLARABEL")
            assert sp.positive_witness(x)[1] == pytest.approx(prob.value, rel=1e-5, abs=1e-6)
        else:
            om = cp.Variable(sp.d)
            cons = [om @ sp.t == 1]
            if mask.any():
                cons.append(om @ sp.A[:, mask] == 0)
            prob = cp.Problem(cp.Minimize(cp.sum_squares(om @ sp.A)), cons)
            prob.solve(solver="CLARABEL")
            assert sp.negative_witness(x)[1] == pytest.approx(prob.value, rel=1e-5, abs=1e-6)


def test_closed_form_series_parallel_rules_match_linear_algebra():
    rng = np.random.default_rng(7)
    for _ in range(4):
        tree = routing_tree(np.exp(rng.normal(0, 0.8, 6)))
        sp = tree.to_span_program(6)
        tab = sp.witness_table()
        acc, wp, wm = tree.witness(tab["X"])
        assert np.array_equal(acc, tab["accept"])
        assert np.allclose(wp[acc], tab["w_plus"][acc], rtol=1e-8)
        assert np.allclose(wm[~acc], tab["w_minus"][~acc], rtol=1e-8)


def test_witness_sizes_invariant_under_invertible_change_of_basis():
    sp = routing_span_program()
    rng = np.random.default_rng(3)
    M = rng.normal(size=(2, 2)) + 2 * np.eye(2)
    assert np.allclose(sp.witness_sizes(), sp.transform_space(M).witness_sizes(), rtol=1e-9)


def test_witness_size_scale_invariance_of_target():
    sp = routing_span_program()
    sp2 = SpanProgram(sp.A, 5.0 * sp.t, sp.var, sp.val, sp.n_vars)
    Wp, Wm, W = sp.witness_sizes()
    Wp2, Wm2, W2 = sp2.witness_sizes()
    assert Wp2 == pytest.approx(25 * Wp) and Wm2 == pytest.approx(Wm / 25) and W2 == pytest.approx(W)


def test_known_witness_sizes_or_and():
    for n in range(1, 7):
        t_or = Or(*[Leaf(i) for i in range(n)])
        t_and = And(*[Leaf(i) for i in range(n)])
        assert tree_witness_sizes(t_or, n)[:2] == pytest.approx((1.0, float(n)))
        assert tree_witness_sizes(t_and, n)[:2] == pytest.approx((float(n), 1.0))
        assert tree_witness_sizes(t_or, n)[2] == pytest.approx(np.sqrt(n))   # Grover scaling


def test_unweighted_routing_witness_sizes_hand_derived():
    # hand derivation in MATH_SPEC: W+ = 2 (only C,S true among the AND branch), W- = 1 + 1 + 3 = 5
    Wp, Wm, W = routing_span_program().witness_sizes()
    assert Wp == pytest.approx(2.0) and Wm == pytest.approx(5.0) and W == pytest.approx(np.sqrt(10))


# ------------------------------------------------------------------ composition / threshold
def test_composition_rules_on_small_cases():
    a, b = Leaf(0).to_span_program(2), Leaf(1).to_span_program(2)
    X = all_inputs(2)
    assert [or_([a, b]).accepts(x) for x in X] == [bool(x[0] or x[1]) for x in X]
    assert [and_([a, b]).accepts(x) for x in X] == [bool(x[0] and x[1]) for x in X]


def test_negated_literal():
    sp = Leaf(0, 0).to_span_program(1)
    assert [sp.accepts(x) for x in all_inputs(1)] == [True, False]


@pytest.mark.parametrize("n,k", [(3, 1), (3, 2), (3, 3), (4, 2), (5, 3), (6, 2)])
def test_threshold_span_program_truth_table(n, k):
    sp = threshold_span_program(n, k)
    assert np.array_equal(sp.truth_table(), threshold_truth_table(n, k))


def test_composed_or_of_regions_witness_scaling():
    """OR over M copies of the routing function: W+ unchanged, W- multiplies by M, so W = sqrt(M) W(f)."""
    Wp1, Wm1, W1 = routing_span_program().witness_sizes()
    sp2 = or_of_copies(routing_tree, 6, 2)                         # 12 variables -> 4096 inputs
    X = all_inputs(12)
    # truth table equals OR of the two blocks
    got = np.array([sp2.accepts(x) for x in X[::7]])
    want = np.array([boolean_f(x[:6]) or boolean_f(x[6:]) for x in X[::7]])
    assert np.array_equal(got, want)
    Wp2, Wm2, W2 = sp2.witness_sizes()
    assert Wp2 == pytest.approx(Wp1) and Wm2 == pytest.approx(2 * Wm1) and W2 == pytest.approx(np.sqrt(2) * W1)


# ---------------------------------------------------------------- classical measures
def test_classical_measures_known_values():
    for n in (2, 3, 4):
        tt = np.array([x.any() for x in all_inputs(n)])
        assert classical.decision_tree_depth(tt, n) == n
        assert classical.certificate_complexity(tt, n)[:2] == (n, 1)
        assert classical.sensitivity(tt, n) == n and classical.block_sensitivity(tt, n) == n


def test_optimal_expected_cost_matches_hand_calculation():
    # OR of two independent bits, P(x_i = 1) = p: read one bit, stop if 1, else read the other: 2 - p
    p = 0.3
    probs = np.array([(p if (k & 1) else 1 - p) * (p if (k >> 1 & 1) else 1 - p) for k in range(4)])
    tt = np.array([x.any() for x in all_inputs(2)])
    assert classical.optimal_expected_cost(tt, 2, probs) == pytest.approx(2 - p)
    # with unequal costs, read the cheaper-per-information bit first: cost c0 + (1-p) c1 vs c1 + (1-p) c0
    c = [1.0, 3.0]
    assert classical.optimal_expected_cost(tt, 2, probs, c) == pytest.approx(min(1 + (1 - p) * 3, 3 + (1 - p) * 1))


def test_routing_function_classical_measures():
    tt, n = truth_table(), 6
    assert classical.decision_tree_depth(tt, n) == 6          # read-once formula: all bits may be needed
    c0, c1, c = classical.certificate_complexity(tt, n)
    # C_0 = 5: for the rejected input (C=1; I=P=S=D=U=0) the bit C=1 certifies nothing, so I,P,S,D,U must all be shown 0.
    # C_1 = 2: the accepted input with only C=S=1 is certified by those two bits (other accepted inputs need 1).
    assert (c0, c1) == (5, 2) and c == 5


# ------------------------------------------------------------------------- adversary SDP
@pytest.mark.parametrize(
    "name,fn,n,expected",
    [
        ("OR3", lambda x: x.any(), 3, np.sqrt(3)),
        ("AND3", lambda x: x.all(), 3, np.sqrt(3)),
        ("AND2", lambda x: x.all(), 2, np.sqrt(2)),
        ("PARITY3", lambda x: x.sum() % 2 == 1, 3, 3.0),
        ("MAJ3", lambda x: x.sum() >= 2, 3, 2.0),       # Reichardt-Spalek 2008, Claim 4.10
    ],
)
def test_adversary_bound_known_values(name, fn, n, expected):
    tt = np.array([bool(fn(x)) for x in all_inputs(n)])
    assert adversary_bound(tt, n) == pytest.approx(expected, rel=1e-4)


def test_adversary_lower_bounds_every_span_program_witness_size():
    """Reichardt 2009, Thm 2.8: W(P) >= Adv^±(f) for every span program computing f."""
    tt = threshold_truth_table(4, 2)
    adv = adversary_bound(tt, 4)
    assert adv == pytest.approx(np.sqrt(2 * 3), rel=1e-4)       # Theta(sqrt(k(n-k+1))), exact here
    rng = np.random.default_rng(0)
    for _ in range(4):
        sp = threshold_span_program(4, 2, rng.normal(size=4), np.exp(rng.normal(0, 0.5, 4)))
        assert sp.witness_sizes()[2] >= adv - 1e-6


@pytest.mark.slow
def test_routing_function_adversary_bound_and_optimal_weights():
    from airo_qs.span_program.weights import optimise_formula_weights

    adv = adversary_bound(truth_table(), 6)
    w, Wp, Wm, W = optimise_formula_weights(lambda w: routing_tree(w), 6, 6, restarts=6)
    assert W >= adv - 1e-6                                  # theorem (cannot go below the adversary bound)
    assert W == pytest.approx(adv, rel=1e-3)                # empirical: the optimised formula program is optimal
    assert adv == pytest.approx(np.sqrt(6), rel=1e-4)
