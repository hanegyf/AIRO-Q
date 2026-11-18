<objective>Create src/airoq/bits4/krylov.py: energy moments of a state and the two-step Lanczos (Krylov) energy estimate.</objective>
<context>H is a real symmetric matrix, either a numpy array or a scipy sparse matrix; use only `H @ x` products. phi is a real vector, not necessarily normalised.</context>
<files>src/airoq/bits4/krylov.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def krylov_moments(H, phi, tiny=1e-14) -> dict:
    # phi = np.asarray(phi, float); phi = phi / np.linalg.norm(phi)
    # v = np.asarray(H @ phi).ravel(); mu = float(phi @ v); r = v - mu * phi; s2 = float(r @ r)
    # if s2 < tiny: return {"mu": mu, "sigma2": s2, "m3": 0.0, "a": 0.0, "e_k": mu}
    # m3 = float(r @ np.asarray(H @ r).ravel()) - mu * s2
    # a = m3 / s2
    # e_k = mu + (a - np.sqrt(a * a + 4 * s2)) / 2
    # return {"mu": mu, "sigma2": s2, "m3": m3, "a": a, "e_k": float(e_k)}
```
mu = <H>, sigma2 = <(H - mu)^2>, m3 = <(H - mu)^3>; e_k is the lowest eigenvalue of [[mu, sigma], [sigma, mu + a]].
</interface>
<tests>tests/test_v4_krylov.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_krylov.py -q</tests>
<constraints>numpy and scipy only (plus the imports named above). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/bits4/krylov.py (for example test_krylov.py or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
