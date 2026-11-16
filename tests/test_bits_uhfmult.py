import numpy as np

from airo_qs.simulation.exact import sector_ground_energy
from airo_qs.simulation.mean_field import uhf_sector
from airoq.bits.uhfmult import guess_patterns, multiplicity, scf_from_guess
from bits_util import rand_model


def test_guess_patterns_follow_the_reference_stream():
    a = guess_patterns(5, 4, np.random.default_rng(9))
    rng = np.random.default_rng(9)
    assert np.allclose(a[0], rng.normal(0.0, 1e-3, 5))
    assert np.array_equal(a[1], np.ones(5))
    assert np.array_equal(a[2], rng.choice([-1.0, 1.0], 5))
    assert np.array_equal(a[3], rng.choice([-1.0, 1.0], 5))


def test_lowest_energy_equals_reference_uhf_with_same_stream():
    rng = np.random.default_rng(13)
    for k in range(12):
        m = rand_model(rng, 3 + k % 4)
        Na, Nb = (m.N_el + 1) // 2, m.N_el // 2
        ref = uhf_sector(m.h, m.U, Na, Nb, np.random.default_rng(k), 4)
        got = multiplicity(m.h, m.U, Na, Nb, np.random.default_rng(k), n_guess=4)
        assert abs(got["e_min"] - ref["E"]) < 1e-9
        assert got["e_min"] >= sector_ground_energy(m.h, m.U, Na, Nb) - 1e-9
        assert 1 <= got["n_distinct"] <= 4
        assert got["spread"] >= 0.0
        assert 0 <= got["n_converged"] <= 4


def test_single_solution_without_interaction():
    m = rand_model(np.random.default_rng(1), 5)
    got = multiplicity(m.h, np.zeros(5), 3, 2, np.random.default_rng(0), n_guess=8)
    assert got["n_distinct"] == 1 and got["spread"] < 1e-8 and got["n_converged"] == 8
    w = np.linalg.eigvalsh(m.h)
    assert abs(got["e_min"] - (w[:3].sum() + w[:2].sum())) < 1e-8


def test_distinct_count_uses_the_energy_tolerance():
    m = rand_model(np.random.default_rng(6), 4, 3.5, 4.0)
    loose = multiplicity(m.h, m.U, 2, 2, np.random.default_rng(0), n_guess=8, etol=1e3)
    assert loose["n_distinct"] == 1


def test_scf_returns_energy_and_flag():
    m = rand_model(np.random.default_rng(8), 4)
    e, ok = scf_from_guess(m.h, m.U, 2, 2, np.ones(4))
    assert isinstance(e, float) and isinstance(ok, bool)
    assert e >= sector_ground_energy(m.h, m.U, 2, 2) - 1e-9

