import numpy as np

from airo_qs.span_program import SpanProgram, all_inputs
from airoq.spstar.function import VARS, bits, boolean_f, boolean_f_array, decide, span_program, truth_table, verify_exact


def test_vars_and_reference_function():
    assert VARS == ("A", "B", "Q", "I")
    for x in all_inputs(4):
        a, b, q, i = (bool(v) for v in x)
        assert boolean_f(x) == int(a or (b and (q or i)))
    np.testing.assert_array_equal(boolean_f_array(all_inputs(4)), [bool(boolean_f(x)) for x in all_inputs(4)])


def test_span_program_is_exact():
    sp = span_program()
    assert isinstance(sp, SpanProgram) and sp.n_vars == 4
    for x in all_inputs(4):
        assert sp.accepts(x) == bool(boolean_f(x))
    tt = truth_table()
    assert tt.dtype == bool and tt.shape == (16,) and tt.sum() == 11
    assert verify_exact() == 0


def test_bits_and_decide():
    rng = np.random.default_rng(0)
    r, q, i = rng.uniform(0, 1, 500), rng.uniform(0, 1, 500), rng.uniform(0, 1, 500)
    thr = np.array([0.8, 0.4, 0.5, 0.7])
    for lam in (1.0, 0.5, 1.3):
        X = bits(r, q, i, thr, lam)
        assert X.dtype == bool and X.shape == (500, 4)
        np.testing.assert_array_equal(X[:, 0], r >= 0.8 * lam)
        np.testing.assert_array_equal(X[:, 1], r >= 0.4 * lam)
        np.testing.assert_array_equal(X[:, 2], q >= 0.5 * lam)
        np.testing.assert_array_equal(X[:, 3], i >= 0.7 * lam)
        z = decide(r, q, i, thr, lam)
        expect = (r >= 0.8 * lam) | ((r >= 0.4 * lam) & ((q >= 0.5 * lam) | (i >= 0.7 * lam)))
        assert z.dtype == bool
        np.testing.assert_array_equal(z, expect)


def test_infinite_thresholds_reduce_to_single_score():
    rng = np.random.default_rng(1)
    r, q, i = rng.uniform(0, 1, 200), rng.uniform(0, 1, 200), rng.uniform(0, 1, 200)
    z = decide(r, q, i, np.array([0.6, 0.6, np.inf, np.inf]))
    np.testing.assert_array_equal(z, r >= 0.6)
    assert not decide(r, q, i, np.array([np.inf, np.inf, np.inf, np.inf])).any()
