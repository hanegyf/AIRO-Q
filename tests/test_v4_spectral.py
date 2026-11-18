import numpy as np

from airo_qs.simulation.exact import sector_hamiltonian
from airo_qs.simulation.mean_field import _energy, occupied_orbitals, uhf_sector
from airoq.bits4.spectral import det_vector, spectral_signals
from bits_util import rand_model


def test_det_vector_is_normalised_and_has_uhf_energy():
    for seed, n, Na, Nb in [(1, 3, 2, 1), (2, 4, 2, 2), (3, 5, 3, 2), (4, 6, 3, 3), (5, 4, 3, 1)]:
        m = rand_model(np.random.default_rng(seed), n)
        r = uhf_sector(m.h, m.U, Na, Nb, np.random.default_rng(0))
        Ca, Cb = occupied_orbitals(r["Pa"], Na), occupied_orbitals(r["Pb"], Nb)
        phi = det_vector(Ca, Cb)
        H = sector_hamiltonian(m.h, m.U, Na, Nb).toarray()
        assert phi.shape == (H.shape[0],)
        assert np.isclose(phi @ phi, 1.0)
        assert np.isclose(phi @ H @ phi, _energy(m.h, m.U, r["Pa"], r["Pb"]), atol=1e-8)


def test_noninteracting_ground_state_overlap_is_one():
    rng = np.random.default_rng(7)
    n = 4
    h = -rng.uniform(0.5, 1.5, (n, n))
    h = (h + h.T) / 2
    h[np.diag_indices(n)] = -rng.uniform(2.0, 4.0, n)
    U = np.zeros(n)
    w, C = np.linalg.eigh(h)
    s = spectral_signals(h, U, C[:, :2], C[:, :1])
    assert np.isclose(s["p0"], 1.0, atol=1e-8)
    assert np.isclose(s["e0_sector"], w[0] + w[1] + w[0], atol=1e-8)
    assert np.isclose(s["gap"], min(w[2] - w[1], w[1] - w[0]), atol=1e-8)


def test_signals_ranges_and_keys():
    for seed in range(6):
        m = rand_model(np.random.default_rng(10 + seed), 5)
        Na, Nb = (m.N_el + 1) // 2, m.N_el // 2
        r = uhf_sector(m.h, m.U, Na, Nb, np.random.default_rng(0))
        s = spectral_signals(m.h, m.U, occupied_orbitals(r["Pa"], Na), occupied_orbitals(r["Pb"], Nb))
        assert set(s) == {"p0", "gap", "e0_sector", "e_phi"}
        assert -1e-12 <= s["p0"] <= 1 + 1e-12
        assert 0 < s["gap"] <= 10.0
        assert s["e_phi"] >= s["e0_sector"] - 1e-9
        H = sector_hamiltonian(m.h, m.U, Na, Nb).toarray()
        assert np.isclose(s["e0_sector"], np.linalg.eigvalsh(H)[0])


def test_one_dimensional_sector_gets_capped_gap():
    h = np.array([[-1.0, -0.5], [-0.5, -1.0]])
    U = np.array([2.0, 2.0])
    C = np.eye(2)
    s = spectral_signals(h, U, C, C)
    assert np.isclose(s["p0"], 1.0) and s["gap"] == 10.0
