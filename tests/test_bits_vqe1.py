import numpy as np

from airo_qs.simulation.exact import exact_ground, sector_ground_energy
from airo_qs.simulation.mean_field import occupied_orbitals, uhf_ground
from airo_qs.simulation.model import FragmentModel
from airoq.bits.vqe1 import variational_gain
from bits_util import rand_model

SCFG = {"uhf_guesses": 4, "uhf_max_iter": 200, "uhf_tol": 1e-8, "max_spin_imbalance": 4}


def test_gain_never_exceeds_true_correlation_energy():
    rng = np.random.default_rng(17)
    for k in range(12):
        m = rand_model(rng, 3 + k % 3)
        u = uhf_ground(m, SCFG, np.random.default_rng(k))
        E_c = u["E"] - exact_ground(m, 4)["E"]
        got = variational_gain(m, u["sector"], u["E"], SCFG, np.random.default_rng(100 + k), maxiter=30)
        assert set(got) == {"v_gain", "E_vqe", "nfev"}
        assert 0.0 <= got["v_gain"] <= E_c + 1e-9
        assert got["E_vqe"] >= sector_ground_energy(m.h, m.U, *u["sector"]) - 1e-9
        assert got["v_gain"] == max(u["E"] - got["E_vqe"], 0.0)
        assert 1 <= got["nfev"] <= 30


def test_two_layers_gain_is_positive_for_a_correlated_ring():
    h = -(np.eye(4, k=1) + np.eye(4, k=-1))
    h[0, 3] = h[3, 0] = -1.0
    m = FragmentModel(["X"] * 4, h, np.full(4, 4.0), 4, [(0, 1, 1.0, 1.0), (1, 2, 1.0, 1.0), (2, 3, 1.0, 1.0), (0, 3, 1.0, 1.0)])
    u = uhf_ground(m, SCFG, np.random.default_rng(0))
    got = variational_gain(m, u["sector"], u["E"], SCFG, np.random.default_rng(1), L=2, maxiter=200, restarts=3)
    assert got["v_gain"] > 1e-3
    assert got["nfev"] <= 600


def test_given_start_orbitals_are_used_and_rng_is_untouched():
    rng = np.random.default_rng(23)
    for k in range(6):
        m = rand_model(rng, 3 + k % 3)
        u = uhf_ground(m, SCFG, np.random.default_rng(k))
        Na, Nb = u["sector"]
        start = (occupied_orbitals(u["Pa"], Na), occupied_orbitals(u["Pb"], Nb))
        r = np.random.default_rng(9)
        before = r.bit_generator.state
        got = variational_gain(m, u["sector"], u["E"], SCFG, r, maxiter=30, start=start)
        assert r.bit_generator.state == before
        assert got["E_vqe"] <= u["E"] + 1e-7
        assert got["v_gain"] <= u["E"] - exact_ground(m, 4)["E"] + 1e-9

