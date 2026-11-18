import numpy as np

from airo_qs.span_program import And, Leaf, Or, all_inputs
from airo_qs.span_program.routing_function import routing_span_program
from airoq.spv4.amplitude import amplitude_scores, column_signals, w_minus_soft, w_plus_soft


def programs():
    p1 = routing_span_program()
    p2 = Or(Leaf(0, 1, 1.3), And(Leaf(1, 1, 0.7), Leaf(2, 0, 1.1)), Leaf(3, 1, 0.9)).to_span_program(4)
    p3 = And(Or(Leaf(0), Leaf(1)), Or(Leaf(2), Leaf(3, 0, 2.0))).to_span_program(4)
    return [p1, p2, p3]


def test_column_signals():
    S = column_signals(np.array([0, 1, 1]), np.array([1, 1, 0]), np.array([[0.2, 0.9], [1.0, 0.0]]))
    assert np.allclose(S, [[0.2, 0.9, 0.1], [1.0, 0.0, 1.0]])


def test_boolean_inputs_match_witness_sizes():
    for P in programs():
        for x in all_inputs(P.n_vars):
            s = column_signals(P.var, P.val, x[None, :].astype(float))[0]
            wp, wm = w_plus_soft(P.A, P.t, s), w_minus_soft(P.A, P.t, s)
            pw = P.positive_witness(x)
            if P.accepts(x):
                assert np.isclose(wp, pw[1], rtol=1e-8)
                assert wm > 1e3
            else:
                assert wp == np.inf
                assert np.isclose(wm, P.negative_witness(x)[1], rtol=1e-4)


def test_soft_scores_are_monotone_and_finite():
    rng = np.random.default_rng(0)
    P = programs()[0]
    X = rng.uniform(0.05, 0.95, (300, P.n_vars))
    sc = amplitude_scores(P, X)
    assert sc.shape == (300,) and np.all(np.isfinite(sc)) and np.all(sc > 0)
    up = amplitude_scores(P, np.minimum(X + 0.04, 1.0))
    assert np.all(up >= sc - 1e-12)
    assert np.array_equal(amplitude_scores(P, np.zeros((2, P.n_vars))), [0.0, 0.0])


def test_closed_form_equals_min_norm_solution():
    rng = np.random.default_rng(1)
    P = programs()[1]
    for _ in range(20):
        s = rng.uniform(0.1, 1.0, P.A.shape[1])
        B = P.A * s[None, :]
        w = np.linalg.lstsq(B, P.t, rcond=None)[0]
        assert np.isclose(w_plus_soft(P.A, P.t, s), w @ w, rtol=1e-8)
