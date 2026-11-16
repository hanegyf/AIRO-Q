import numpy as np

from airo_qs.simulation.exact import sector_ground_energy
from airo_qs.simulation.mean_field import uhf_sector
from airoq.bits.mp2 import mp2_correlation, uhf_orbitals
from bits_util import rand_model


def brute(h, U, Pa, Pb, Na, Nb, floor=1e-6):
    ea, Ca = np.linalg.eigh(h + np.diag(U * np.diag(Pb)))
    eb, Cb = np.linalg.eigh(h + np.diag(U * np.diag(Pa)))
    n = len(U)
    tot = 0.0
    for i in range(Na):
        for a in range(Na, n):
            for j in range(Nb):
                for b in range(Nb, n):
                    v = sum(U[s] * Ca[s, i] * Ca[s, a] * Cb[s, j] * Cb[s, b] for s in range(n))
                    tot += v * v / max(ea[a] + eb[b] - ea[i] - eb[j], floor)
    return tot


def test_orbitals_are_fock_eigenpairs():
    m = rand_model(np.random.default_rng(2), 4)
    r = uhf_sector(m.h, m.U, 2, 2, np.random.default_rng(0))
    ea, Ca, eb, Cb = uhf_orbitals(m.h, m.U, r["Pa"], r["Pb"])
    Fa = m.h + np.diag(m.U * np.diag(r["Pb"]))
    assert np.allclose(Fa @ Ca, Ca * ea[None, :], atol=1e-9)
    assert np.all(np.diff(ea) >= -1e-12) and np.all(np.diff(eb) >= -1e-12)


def test_matches_brute_force_sum():
    rng = np.random.default_rng(7)
    for k in range(12):
        m = rand_model(rng, 3 + k % 4)
        Na, Nb = (m.N_el + 1) // 2, m.N_el // 2
        r = uhf_sector(m.h, m.U, Na, Nb, np.random.default_rng(k))
        got = mp2_correlation(m.h, m.U, r["Pa"], r["Pb"], Na, Nb)
        assert got >= 0.0
        assert abs(got - brute(m.h, m.U, r["Pa"], r["Pb"], Na, Nb)) < 1e-10


def test_zero_without_interaction_and_without_pairs():
    m = rand_model(np.random.default_rng(4), 4)
    r = uhf_sector(m.h, np.zeros(4), 2, 2, np.random.default_rng(0))
    assert mp2_correlation(m.h, np.zeros(4), r["Pa"], r["Pb"], 2, 2) == 0.0
    r = uhf_sector(m.h, m.U, 2, 0, np.random.default_rng(0))
    assert mp2_correlation(m.h, m.U, r["Pa"], r["Pb"], 2, 0) == 0.0


def test_close_to_exact_correlation_energy_at_weak_coupling():
    h = -(np.eye(4, k=1) + np.eye(4, k=-1))
    U = np.full(4, 0.5)
    r = uhf_sector(h, U, 2, 2, np.random.default_rng(0))
    E_c = r["E"] - sector_ground_energy(h, U, 2, 2)
    assert 0.7 * E_c <= mp2_correlation(h, U, r["Pa"], r["Pb"], 2, 2) <= 1.3 * E_c

