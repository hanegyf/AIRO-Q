import math

import numpy as np

from airoq.v4.cost4 import PRICE_PAIRS, cpu_dollars, krylov_core_s, mp2_core_s, probe_cost_ratio, qpe_executions, uhf_core_s


def test_price_pairs():
    assert PRICE_PAIRS == {"P_lo": (0.02, 1e-3), "P_mid": (0.05, 1e-4), "P_hi": (0.20, 1e-5)}


def test_classical_costs():
    assert np.isclose(uhf_core_s(2e10), 2.0)
    assert np.isclose(mp2_core_s(5, 3, 2), 2 * 5 * 3 * 2 * 2 * 3 / 1e10)
    assert np.isclose(krylov_core_s(4, 2, 2), (4 ** 5 + 2 * (2 * 2 * 2 * 2) ** 2) / 1e10)
    assert mp2_core_s(4, 4, 2) == 0.0
    assert np.isclose(cpu_dollars(3600.0, 0.05), 0.05)
    assert np.allclose(uhf_core_s(np.array([1e10, 3e10])), [1.0, 3.0])


def test_qpe_executions_formula():
    assert qpe_executions(25.0, 5) == 16 * math.ceil(4 * math.pi * 25.0 / (0.07 * 5 * 3))
    assert qpe_executions(10.0, 3, reps=1, l_ref=1, tol=0.1) == math.ceil(4 * math.pi * 10.0 / 0.3)
    v = qpe_executions(np.array([25.0, 10.0]), np.array([5, 3]))
    assert v.shape == (2,) and v[0] == qpe_executions(25.0, 5)


def test_probe_cost_ratio():
    assert np.isclose(probe_cost_ratio(1.0, 1e5, 1e-4), 0.1)
