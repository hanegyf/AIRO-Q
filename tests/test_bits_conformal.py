import math

import numpy as np

from airoq.bits.conformal import apply_bounds, conformal_quantile, fit_bounds


def test_quantile_index_and_infinite_case():
    s = np.array([5.0, 1.0, 3.0, 2.0, 4.0, 9.0, 7.0, 8.0, 6.0])
    assert conformal_quantile(s, 0.2) == 8.0
    assert conformal_quantile(s, 0.5) == 5.0
    assert conformal_quantile(s, 0.05) == math.inf
    assert conformal_quantile(np.array([]), 0.1) == math.inf


def test_fit_and_apply_with_and_without_scale():
    pred = np.array([1.0, 2.0, 3.0, 4.0])
    y = np.array([1.5, 1.0, 3.0, 6.0])
    b = fit_bounds(pred, y, 0.2)
    assert b == {"q_lo": 1.0, "q_hi": 2.0, "alpha": 0.2}
    lo, hi = apply_bounds(np.array([10.0, 20.0]), b)
    assert np.allclose(lo, [9.0, 19.0]) and np.allclose(hi, [12.0, 22.0])
    scale = np.array([1.0, 2.0, 1.0, 4.0])
    b = fit_bounds(pred, y, 0.2, scale)
    assert b == {"q_lo": 0.5, "q_hi": 0.5, "alpha": 0.2}
    lo, hi = apply_bounds(np.array([10.0]), b, np.array([4.0]))
    assert np.allclose(lo, [8.0]) and np.allclose(hi, [12.0])


def test_coverage_holds_on_exchangeable_data():
    rng = np.random.default_rng(0)
    alpha, below, above = 0.1, [], []
    for _ in range(300):
        pred = rng.normal(size=260)
        y = pred + rng.standard_t(3, size=260) * 0.3
        b = fit_bounds(pred[:200], y[:200], alpha)
        lo, hi = apply_bounds(pred[200:], b)
        below.append(np.mean(y[200:] >= lo))
        above.append(np.mean(y[200:] <= hi))
    assert np.mean(below) >= 1 - alpha - 0.01
    assert np.mean(above) >= 1 - alpha - 0.01
    assert np.mean(below) <= 1 - alpha + 0.03


def test_alpha_one_lists_and_ties():
    assert conformal_quantile([1.0, 2.0, 3.0], 1.0) == -math.inf
    assert conformal_quantile([2.0, 2.0, 2.0, 2.0], 0.5) == 2.0
    b = fit_bounds([1.0, 2.0, 3.0, 4.0], [1.5, 1.0, 3.0, 6.0], 0.2)
    assert b == {"q_lo": 1.0, "q_hi": 2.0, "alpha": 0.2}
    lo, hi = apply_bounds([10.0, 20.0], b)
    assert np.allclose(lo, [9.0, 19.0]) and np.allclose(hi, [12.0, 22.0])

