"""Hamiltonian, exact diagonalisation, mean-field and quantum-solver checks."""
import numpy as np
import pytest

from airo_qs.quantum.hva import SectorHVA, jw_hamiltonian, run_vqe, run_vqe_qiskit_energy
from airo_qs.quantum.noise_model import (
    break_even_p2q, depolarising_weight, identity_coefficient, quantum_region_error,
)
from airo_qs.simulation.exact import exact_ground, sector_ground_energy
from airo_qs.simulation.mean_field import uhf_ground
from airo_qs.simulation.model import FragmentModel

SCFG = {"uhf_guesses": 4, "uhf_max_iter": 200, "uhf_tol": 1e-9, "max_spin_imbalance": 4}


def dimer(t=1.0, U=4.0, eps=0.0):
    h = np.array([[eps, -t], [-t, eps]])
    return FragmentModel(["Ni", "Ni"], h, np.array([U, U]), 2, [(0, 1, 2.5, t)])


def random_model(n, rng, N_el=None):
    h = rng.normal(0, 1, (n, n))
    h = (h + h.T) / 2
    return FragmentModel(["Ni"] * n, h, rng.uniform(0.5, 4, n), N_el or n, [])


@pytest.mark.parametrize("t,U", [(1.0, 4.0), (0.7, 2.0), (1.3, 8.0)])
def test_hubbard_dimer_matches_analytic_ground_energy(t, U):
    # half-filled Hubbard dimer: E0 = U/2 - sqrt((U/2)^2 + 4 t^2)
    e = exact_ground(dimer(t, U), 4)["E"]
    assert e == pytest.approx(U / 2 - np.sqrt((U / 2) ** 2 + 4 * t**2), abs=1e-10)


def test_uhf_is_exact_without_interaction_and_variational_with_it():
    rng = np.random.default_rng(0)
    m0 = dimer(1.0, 0.0)
    assert uhf_ground(m0, SCFG, rng)["E"] == pytest.approx(exact_ground(m0, 4)["E"], abs=1e-8)
    for n in (3, 4, 5):
        for _ in range(3):
            m = random_model(n, rng)
            ed, uhf = exact_ground(m, 4)["E"], uhf_ground(m, SCFG, rng)["E"]
            assert uhf >= ed - 1e-8            # a single determinant can never beat the exact ground state


def test_jordan_wigner_spectrum_equals_exact_diagonalisation_in_every_sector():
    rng = np.random.default_rng(1)
    n = 3
    m = random_model(n, rng)
    H = jw_hamiltonian(m.h, m.U).to_matrix()
    idx = np.arange(2 ** (2 * n))
    bits = (idx[:, None] >> np.arange(2 * n)) & 1
    nup, ndn = bits[:, :n].sum(1), bits[:, n:].sum(1)
    for Na in range(n + 1):
        for Nb in range(n + 1):
            mask = (nup == Na) & (ndn == Nb)
            e_jw = np.linalg.eigvalsh(H[np.ix_(mask, mask)])[0]
            assert e_jw == pytest.approx(sector_ground_energy(m.h, m.U, Na, Nb), abs=1e-10)


def test_fast_sector_simulator_equals_qiskit_circuit_energy():
    rng = np.random.default_rng(2)
    m = random_model(3, rng)
    sector = (2, 1)
    sim = SectorHVA(m.h, m.U, sector)
    psi0 = sim.init_state(m.h, m.U, sector)
    for L in (1, 2):
        th = rng.normal(0, 0.7, 3 * L)
        assert sim.energy(th, psi0) == pytest.approx(run_vqe_qiskit_energy(m.h, m.U, sector, th, L), abs=1e-9)


def test_vqe_is_variational_and_improves_with_depth():
    rng = np.random.default_rng(3)
    m = random_model(3, rng, N_el=3)
    ed = exact_ground(m, 4)
    errs = []
    for L in (1, 3):
        out = run_vqe(m.h, m.U, ed["sector"], L, seed=0, maxiter=300, restarts=2)
        assert out["E"] >= ed["E"] - 1e-9
        errs.append(out["E"] - ed["E"])
    assert errs[1] <= errs[0] + 1e-9


def test_noise_model_limits():
    rng = np.random.default_rng(4)
    m = random_model(3, rng)
    c_I = identity_coefficient(m.h, m.U)
    H = jw_hamiltonian(m.h, m.U)
    ident = float(np.real(H.coeffs[[p.to_label() == "I" * 6 for p in H.paulis]].sum()))
    assert c_I == pytest.approx(ident, abs=1e-12)
    E_ed, E_c, n_cx = np.array([-5.0]), np.array([0.3]), np.array([100.0])
    assert quantum_region_error(E_ed, E_c, c_I, n_cx, 0.0, 1.0)[0] == pytest.approx(0.0)       # noiseless exact solver
    assert quantum_region_error(E_ed, E_c, c_I, n_cx, 0.0, 0.8)[0] == pytest.approx(0.06)      # 80 % recovered
    assert depolarising_weight(10, 0.0) == 0.0 and depolarising_weight(10, 1.0) == 1.0
    p_star = break_even_p2q(E_ed, E_c, c_I, n_cx, 1.0)
    assert quantum_region_error(E_ed, E_c, c_I, n_cx, float(p_star[0]), 1.0)[0] == pytest.approx(E_c[0], rel=1e-6)
