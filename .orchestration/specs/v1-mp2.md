<objective>Create src/airoq/bits/mp2.py: second-order (MP2-type) correlation energy estimate from a UHF solution of a Hubbard model.</objective>
<context>
Inputs: h (n, n) one-body matrix, U (n,) on-site repulsion, Pa and Pb (n, n) UHF density projectors for up and down spin, Na and Nb electron counts. Fock matrices: Fa = h + diag(U * diag(Pb)), Fb = h + diag(U * diag(Pa)). The interaction is on-site and acts only between opposite spins, so only up-down double excitations contribute.
</context>
<files>src/airoq/bits/mp2.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def uhf_orbitals(h, U, Pa, Pb):
    # ea, Ca = np.linalg.eigh(h + np.diag(U * np.diag(Pb))); eb, Cb = np.linalg.eigh(h + np.diag(U * np.diag(Pa)))
    # return ea, Ca, eb, Cb     (eigenvalues ascending, eigenvectors in columns)

def mp2_correlation(h, U, Pa, Pb, Na, Nb, denom_floor=1e-6) -> float:
    # returns a non-negative float: sum over i < Na, a >= Na (up orbitals), j < Nb, b >= Nb (down orbitals) of
    #   v_iajb ** 2 / max(ea[a] + eb[b] - ea[i] - eb[j], denom_floor)
    # with v_iajb = sum_s U[s] * Ca[s, i] * Ca[s, a] * Cb[s, j] * Cb[s, b]
    # n = len(U); if Na == 0 or Nb == 0 or Na == n or Nb == n: return 0.0
    # Vectorised: Xa = Ca[:, :Na, None] * Ca[:, None, Na:]   (s, i, a);  Xb = Cb[:, :Nb, None] * Cb[:, None, Nb:]   (s, j, b)
    # v = np.einsum("s,sia,sjb->iajb", U, Xa, Xb)
    # d = (ea[Na:][None, :, None, None] - ea[:Na][:, None, None, None]) + (eb[Nb:][None, None, None, :] - eb[:Nb][None, None, :, None])
    # return float((v ** 2 / np.maximum(d, denom_floor)).sum())
```
</interface>
<tests>tests/test_bits_mp2.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_bits_mp2.py -q</tests>
<constraints>numpy only. Convert h, U, Pa, Pb with np.asarray(..., float) first. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 70 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
