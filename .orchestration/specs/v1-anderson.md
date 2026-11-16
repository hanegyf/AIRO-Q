<objective>Create src/airoq/bits/anderson.py: a rigorous lower bound on the ground energy of a fragment Hubbard model (Anderson bound with leave-one-site-out clusters and a chemical potential).</objective>
<context>
H = sum_i h[i,i] n_i + sum_{i<j} h[i,j] hop_ij + sum_i U[i] n_i,up n_i,dn on n sites with N_el electrons. Available, do not reimplement:
`from airo_qs.simulation.exact import sector_ground_energy`
`sector_ground_energy(h, U, Na, Nb) -> float`  # exact ground energy with Na up and Nb down electrons; h is (m, m), U is (m,); works for Na = 0 and Nb = 0 (returns 0.0 when both are 0)
Math: for each site k let S_k = all sites except k. Every bond lies in n - 2 clusters and every site in n - 1 clusters, so H = sum_k H_k with H_k built from the sub-matrix of h on S_k with off-diagonal entries divided by (n - 2), diagonal entries divided by (n - 1), and U[S_k] divided by (n - 1). For any mu, E0 >= sum_k min over (Na, Nb) of [e_k(Na, Nb) - mu * (Na + Nb) / (n - 1)] + mu * N_el.
</context>
<files>src/airoq/bits/anderson.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airo_qs.simulation.exact import sector_ground_energy

MU_GRID = np.linspace(-12.0, 12.0, 193)

def cluster_sector_energies(h, U) -> dict:
    # m = len(U); return {(Na, Nb): float(sector_ground_energy(h, U, Na, Nb)) for Na in range(m + 1) for Nb in range(m + 1)}
    # the value for (0, 0) must be exactly 0.0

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

def skip_upper_bound(E_uhf, h, U, N_el) -> float:
    # upper bound on the correlation energy: float(E_uhf - anderson_lower_bound(h, U, N_el))
```
</interface>
<tests>tests/test_bits_anderson.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_bits_anderson.py -q</tests>
<constraints>numpy only, plus the import above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 70 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected only because it created an extra file (test_implementation.py). Create exactly one file, src/airoq/bits/anderson.py. Do not write any test or scratch file. Implement the commented code in the interface literally.</retry_note>
