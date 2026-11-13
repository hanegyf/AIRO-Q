"""Hamiltonian, exact diagonalisation, mean-field and quantum-solver checks."""
import numpy as np
import pytest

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


