import numpy as np
import pytest

from airo_qs.simulation.exact import exact_ground, sector_ground_energy
from airo_qs.simulation.mean_field import uhf_ground
from airoq.bits.anderson import anderson_lower_bound, cluster_sector_energies, skip_upper_bound
from bits_util import exact_all_sectors, rand_model

SCFG = {"uhf_guesses": 4, "uhf_max_iter": 200, "uhf_tol": 1e-8, "max_spin_imbalance": 4}


def test_cluster_sector_energies_match_ed():
    m = rand_model(np.random.default_rng(0), 3)
    e = cluster_sector_energies(m.h, m.U)
    assert set(e) == {(a, b) for a in range(4) for b in range(4)}
    assert e[(0, 0)] == 0.0
    for key in ((1, 0), (2, 1), (3, 3)):
        assert abs(e[key] - sector_ground_energy(m.h, m.U, *key)) < 1e-10


def test_bound_never_exceeds_exact_energy():
    rng = np.random.default_rng(11)
    for k in range(40):
        m = rand_model(rng, 3 + k % 4)
        lb = anderson_lower_bound(m.h, m.U, m.N_el)
        assert np.isfinite(lb)
        assert lb <= exact_all_sectors(m.h, m.U, m.N_el) + 1e-9
        assert lb <= exact_ground(m, 4)["E"] + 1e-9


def test_bound_is_exact_without_bonds_and_interaction():
    h = np.diag([-3.0, -1.0, 1.0, 3.0])
    assert abs(anderson_lower_bound(h, np.zeros(4), 4) - (-8.0)) < 1e-9


def test_more_mu_values_never_loosen_the_bound():
    m = rand_model(np.random.default_rng(3), 5)
    coarse = anderson_lower_bound(m.h, m.U, m.N_el, mu_grid=np.array([-4.0, 0.0]))
    fine = anderson_lower_bound(m.h, m.U, m.N_el, mu_grid=np.array([-4.0, -2.0, 0.0, 2.0]))
    assert fine >= coarse - 1e-12


def test_skip_upper_bound_is_above_true_correlation_energy():
    rng = np.random.default_rng(21)
    for k in range(20):
        m = rand_model(rng, 3 + k % 4)
        E_uhf = uhf_ground(m, SCFG, np.random.default_rng(k))["E"]
        E_c = E_uhf - exact_ground(m, 4)["E"]
        ub = skip_upper_bound(E_uhf, m.h, m.U, m.N_el)
        assert ub >= E_c - 1e-9
        assert abs(ub - (E_uhf - anderson_lower_bound(m.h, m.U, m.N_el))) < 1e-12


def test_small_fragment_is_rejected():
    with pytest.raises(ValueError):
        anderson_lower_bound(np.zeros((2, 2)), np.ones(2), 2)


def test_bound_holds_for_dense_h_any_sign_of_u_and_any_filling():
    rng = np.random.default_rng(41)
    for k in range(60):
        n = 3 + k % 3
        h = rng.normal(size=(n, n))
        h = (h + h.T) / 2
        U = np.zeros(n) if k % 3 == 0 else rng.uniform(-3.0, 3.0, n)
        N_el = int(rng.integers(0, 2 * n + 1))
        assert anderson_lower_bound(h, U, N_el) <= exact_all_sectors(h, U, N_el) + 1e-9

