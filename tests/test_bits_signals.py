import numpy as np

from airo_qs.simulation.exact import exact_ground
from airo_qs.simulation.mean_field import uhf_ground
from airoq.bits.signals import region_signals
from bits_util import rand_model

SCFG = {"uhf_guesses": 4, "uhf_max_iter": 200, "uhf_tol": 1e-8, "max_spin_imbalance": 4}
KEYS = {"E_uhf_rerun", "t_ub", "m_mp2", "g_count", "g_spread", "v_gain1", "v_nfev1"}


def test_signals_are_consistent_with_the_solvers():
    rng = np.random.default_rng(31)
    for k in range(10):
        m = rand_model(rng, 3 + k % 4)
        s = region_signals(m, SCFG, np.random.default_rng([5, k]), np.random.default_rng([5, k, 7]))
        assert set(s) == KEYS
        E_uhf = uhf_ground(m, SCFG, np.random.default_rng([5, k]))["E"]
        E_c = E_uhf - exact_ground(m, 4)["E"]
        assert s["E_uhf_rerun"] == E_uhf
        assert s["t_ub"] >= E_c - 1e-9
        assert 0.0 <= s["v_gain1"] <= E_c + 1e-9
        assert s["m_mp2"] >= 0.0 and s["g_spread"] >= 0.0
        assert isinstance(s["g_count"], int) and 1 <= s["g_count"] <= 8
        assert isinstance(s["v_nfev1"], int)


def test_deterministic_and_extra_layers():
    m = rand_model(np.random.default_rng(2), 4)
    a = region_signals(m, SCFG, np.random.default_rng(1), np.random.default_rng(2))
    b = region_signals(m, SCFG, np.random.default_rng(1), np.random.default_rng(2))
    assert a == b
    c = region_signals(m, SCFG, np.random.default_rng(1), np.random.default_rng(2), vqe_layers=(1, 2))
    assert set(c) == KEYS | {"v_gain2", "v_nfev2"}
    assert c["v_gain2"] >= 0.0 and c["v_nfev2"] <= 600

