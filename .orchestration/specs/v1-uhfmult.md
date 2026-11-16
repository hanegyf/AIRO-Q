<objective>Create src/airoq/bits/uhfmult.py: count the distinct UHF solutions reached from several starting guesses, and their energy spread.</objective>
<context>
Available, do not reimplement:
`from airo_qs.simulation.mean_field import _occupied_projector, _energy`
`_occupied_projector(F, k) -> (P, w)`  # P = projector on the k lowest eigenvectors of the symmetric matrix F, w = all eigenvalues
`_energy(h, U, Pa, Pb) -> float`      # UHF energy of the two projectors
</context>
<files>src/airoq/bits/uhfmult.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airo_qs.simulation.mean_field import _occupied_projector, _energy

def guess_patterns(n, n_guess, rng) -> list:
    # one array of length n per guess, drawn in this exact order from rng:
    #   g == 0: rng.normal(0.0, 1e-3, n);  g == 1: np.ones(n);  g >= 2: rng.choice([-1.0, 1.0], n)

def scf_from_guess(h, U, Na, Nb, s, max_iter=200, tol=1e-8, damping=0.5) -> tuple:
    # returns (energy: float, converged: bool). Implement exactly:
    #   shift = 0.5 * float(np.mean(U)) * s
    #   Pa, _ = _occupied_projector(h + np.diag(shift), Na); Pb, _ = _occupied_projector(h - np.diag(shift), Nb)
    #   e_old = np.inf; converged = False
    #   for it in range(max_iter):
    #       Pa_new, _ = _occupied_projector(h + np.diag(U * np.diag(Pb)), Na)
    #       Pb_new, _ = _occupied_projector(h + np.diag(U * np.diag(Pa)), Nb)
    #       e_new = _energy(h, U, Pa_new, Pb_new)
    #       dP = max(np.abs(Pa_new - Pa).max(), np.abs(Pb_new - Pb).max())
    #       Pa = (1 - damping) * Pa + damping * Pa_new; Pb = (1 - damping) * Pb + damping * Pb_new
    #       if abs(e_new - e_old) < tol and dP < 1e-6: converged = True; break
    #       e_old = e_new
    #   Pa_f, _ = _occupied_projector(h + np.diag(U * np.diag(Pb)), Na)
    #   Pb_f, _ = _occupied_projector(h + np.diag(U * np.diag(Pa)), Nb)      # uses the damped Pa, not Pa_f
    #   return float(_energy(h, U, Pa_f, Pb_f)), bool(converged)

def multiplicity(h, U, Na, Nb, rng, n_guess=8, etol=1e-6) -> dict:
    # run scf_from_guess for every pattern of guess_patterns(len(U), n_guess, rng), in order
    # energies sorted ascending; n_distinct = 1 + number of consecutive gaps larger than etol
    # return {"n_distinct": int, "spread": float(max - min), "e_min": float(min), "n_converged": int(number of converged runs)}
```
</interface>
<tests>tests/test_bits_uhfmult.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_bits_uhfmult.py -q</tests>
<constraints>numpy only, plus the import above. Convert h and U with np.asarray(..., float) first. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 70 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed with `ValueError: Input must be 1- or 2-d.` raised inside np.diag: a non-1-D value reached np.diag. Requirements: in scf_from_guess start with `h = np.asarray(h, float); U = np.asarray(U, float); s = np.asarray(s, float)`; `shift` must be a 1-D array of length n; every np.diag call gets a 1-D array of length n. guess_patterns returns a Python list of n_guess separate 1-D arrays (not one 2-D array, not a generator). multiplicity, literally:
    pats = guess_patterns(len(U), n_guess, rng)
    runs = [scf_from_guess(h, U, Na, Nb, s) for s in pats]
    e = np.sort(np.array([r[0] for r in runs]))
    n_distinct = 1 + int((np.diff(e) > etol).sum())
    return {"n_distinct": n_distinct, "spread": float(e[-1] - e[0]), "e_min": float(e[0]), "n_converged": int(sum(r[1] for r in runs))}
Create exactly one file. No scratch or test files.</retry_note>
