import numpy as np

from airo_qs.simulation.exact import sector_ground_energy
from airo_qs.simulation.model import FragmentModel


def rand_model(rng, n, u_lo=1.0, u_hi=4.0):
    h = np.zeros((n, n))
    for i in range(n - 1):
        h[i, i + 1] = h[i + 1, i] = -rng.uniform(0.6, 1.4)
    for i in range(n - 2):
        if rng.random() < 0.4:
            h[i, i + 2] = h[i + 2, i] = -rng.uniform(0.6, 1.4)
    h[np.diag_indices(n)] = -rng.uniform(2.5, 4.5, n)
    U = rng.uniform(u_lo, u_hi, n)
    N_el = int(np.clip(rng.integers(n - 1, n + 2), 1, 2 * n - 1))
    bonds = [(i, j, 1.0, -h[i, j]) for i in range(n) for j in range(i + 1, n) if h[i, j] != 0.0]
    return FragmentModel(["X"] * n, h, U, N_el, bonds)


def exact_all_sectors(h, U, N_el):
    # ground energy over every (Na, Nb) with Na + Nb = N_el, no imbalance limit
    n = len(U)
    return min(sector_ground_energy(h, U, a, N_el - a) for a in range(max(0, N_el - n), min(n, N_el) + 1))

