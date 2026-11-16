import numpy as np
from airo_qs.simulation.exact import sector_ground_energy

MU_GRID = np.linspace(-12.0, 12.0, 193)

def cluster_sector_energies(h, U) -> dict:
    # m = len(U); return {(Na, Nb): float(sector_ground_energy(h, U, Na, Nb)) for Na in range(m + 1) for Nb in range(m + 1)}
    # the value for (0, 0) must be exactly 0.0
    m = len(U)
    result = {}
    for Na in range(m + 1):
        for Nb in range(m + 1):
            result[(Na, Nb)] = float(sector_ground_energy(h, U, Na, Nb))
    return result

def anderson_lower_bound(h, U, N_el, mu_grid=None) -> float:
    # h = np.asarray(h, float); U = np.asarray(U, float); n = len(U); if n < 3: raise ValueError
    # mu = MU_GRID if mu_grid is None else np.asarray(mu_grid, float); total = np.zeros(len(mu))
    # for k in range(n):
    #     S = [i for i in range(n) if i != k]
    #     hk = h[np.ix_(S, S)] / (n - 2); hk[np.diag_indices(n - 1)] = np.diag(h)[S] / (n - 1)
    #     e = cluster_sector_energies(hk, U[S] / (n - 1))
    #     vals = np.array([[ev - m_ * (Na + Nb) / (n - 1) for (Na, Nb), ev in e.items()] for m_ in mu])   # shape (len(mu), sectors)
    #     total += vals.min(axis=1)
    # return float((total + mu * N_el).max())
    h = np.asarray(h, float)
    U = np.asarray(U, float)
    n = len(U)
    if n < 3:
        raise ValueError
    mu = MU_GRID if mu_grid is None else np.asarray(mu_grid, float)
    total = np.zeros(len(mu))
    for k in range(n):
        S = [i for i in range(n) if i != k]
        hk = h[np.ix_(S, S)] / (n - 2)
        hk[np.diag_indices(n - 1)] = np.diag(h)[S] / (n - 1)
        e = cluster_sector_energies(hk, U[S] / (n - 1))
        vals = np.array([[ev - m_ * (Na + Nb) / (n - 1) for (Na, Nb), ev in e.items()] for m_ in mu])   # shape (len(mu), sectors)
        total += vals.min(axis=1)
    return float((total + mu * N_el).max())

def skip_upper_bound(E_uhf, h, U, N_el) -> float:
    # upper bound on the correlation energy: float(E_uhf - anderson_lower_bound(h, U, N_el))
    return float(E_uhf - anderson_lower_bound(h, U, N_el))