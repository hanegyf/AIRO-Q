<objective>Create src/airoq/bits4/laplacian.py: weighted graph-Laplacian signals (Kirchhoff index and largest effective resistance) of a region's bond graph.</objective>
<context>h is the (n, n) one-body matrix of a Hubbard region: diagonal = on-site energies, off-diagonal h[i, j] = -t_ij for bonded atoms, 0 otherwise. U is the (n,) on-site repulsion. src/airoq/bits4/__init__.py exists (empty).</context>
<files>src/airoq/bits4/laplacian.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def laplacian(W) -> np.ndarray:
    # W symmetric, non-negative, zero diagonal. return np.diag(W.sum(axis=1)) - W

def resistance_matrix(L) -> np.ndarray:
    # Lp = np.linalg.pinv(L, hermitian=True); d = np.diag(Lp)
    # return d[:, None] + d[None, :] - 2 * Lp      (R[i, j] = effective resistance; R[i, i] = 0)

def graph_signals(h, U) -> dict:
    # h = np.asarray(h, float); U = np.asarray(U, float); n = len(U)
    # t = np.abs(h) * (1 - np.eye(n))                       (hopping magnitudes, zero diagonal)
    # Wc = t / U.mean()
    # Ubar = (U[:, None] + U[None, :]) / 2;  Wj = np.where(t > 0, 4 * t ** 2 / Ubar, 0.0)
    # for key, W in (("c", Wc), ("j", Wj)):
    #     L = laplacian(W); Lp = np.linalg.pinv(L, hermitian=True); R = resistance_matrix(L)
    #     out["kf_" + key] = float(n * np.trace(Lp))
    #     out["rmax_" + key] = float(R[np.triu_indices(n, 1)].max())
    # w = np.linalg.eigvalsh(laplacian(Wc)); out["n_comp"] = int(np.sum(w < 1e-9 * max(1.0, w.max())))
    # return out with exactly the keys kf_c, rmax_c, kf_j, rmax_j, n_comp
```
</interface>
<tests>tests/test_v4_laplacian.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_laplacian.py -q</tests>
<constraints>numpy and scipy only (plus the imports named above). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
