<objective>Create src/airoq/bits4/spectral.py: the UHF determinant as a vector in the exact-diagonalisation basis of its spin sector, its ground-state overlap p0 and the spectral gap of that sector.</objective>
<context>
Existing function (import it, do not copy it): `from airo_qs.simulation.exact import spin_operators, sector_hamiltonian`
- spin_operators(n: int, k: int) -> (dets, occ, ops): dets is a list of ints; bit i of a det is set when orbital i is occupied; the list order is the basis order for k same-spin electrons on n orbitals.
- sector_hamiltonian(h, U, Na, Nb) -> scipy.sparse csr matrix of the (Na, Nb) sector; basis index = ia * len(dets_b) + ib (alpha index major), i.e. the basis is the Kronecker product of the alpha and beta det lists.
Ca (n, Na) and Cb (n, Nb) hold orthonormal occupied orbitals in their columns. The amplitude of the determinant with occupied orbital set S (ascending indices) is det(Ca[S, :]) for alpha, likewise for beta; the full amplitude is the product (np.kron of the two amplitude vectors).
</context>
<files>src/airoq/bits4/spectral.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airo_qs.simulation.exact import spin_operators, sector_hamiltonian

def spin_amplitudes(C) -> np.ndarray:
    # n, k = C.shape; dets, _, _ = spin_operators(n, k)
    # for each d in dets: S = [i for i in range(n) if (d >> i) & 1]; amp = np.linalg.det(C[S, :]) if k > 0 else 1.0
    # return np.array of the amplitudes in dets order

def det_vector(Ca, Cb) -> np.ndarray:
    # return np.kron(spin_amplitudes(Ca), spin_amplitudes(Cb))

def spectral_signals(h, U, Ca, Cb, deg_tol=1e-8, gap_cap=10.0) -> dict:
    # h, U = np.asarray(h, float), np.asarray(U, float); Na, Nb = Ca.shape[1], Cb.shape[1]
    # H = sector_hamiltonian(h, U, Na, Nb).toarray(); w, V = np.linalg.eigh(H); phi = det_vector(Ca, Cb)
    # e0 = w[0]; deg = w <= e0 + deg_tol
    # p0 = float(np.sum((V[:, deg].T @ phi) ** 2))
    # rest = w[~deg]; gap = float(rest[0] - e0) if rest.size else gap_cap; gap = min(gap, gap_cap)
    # return {"p0": p0, "gap": gap, "e0_sector": float(e0), "e_phi": float(phi @ H @ phi)}
```
</interface>
<tests>tests/test_v4_spectral.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_spectral.py -q</tests>
<constraints>numpy and scipy only (plus the imports named above). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
