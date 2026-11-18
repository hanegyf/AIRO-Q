<objective>Create src/airoq/spv4/learned.py: learn the vectors A and target t of a span program (fixed literal structure) to fit a routing target, with a penalty lam * W on the witness size (oracle O2).</objective>
<context>
Existing code to import:
```python
from scipy.optimize import minimize
from airo_qs.span_program import SpanProgram      # SpanProgram(A, t, var, val, n_vars); .witness_sizes() -> (W_plus, W_minus, W); fields A (d, m), t (d,), var (m,), val (m,), n_vars
from airoq.spv4.amplitude import amplitude_scores # amplitude_scores(P, X) -> (rows,) array of 1 / w_plus_soft (0.0 where infinite); X (rows, n_vars) signals in [0, 1]
```
Routing target y > 0 per row (E_c / cost on training rows). Loss = 1 - Pearson correlation of log(score + 1e-12) and log(y).
</context>
<files>src/airoq/spv4/learned.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def pack(A, t) -> np.ndarray:                 # np.concatenate([np.asarray(A, float).ravel(), np.asarray(t, float).ravel()])

def unpack(theta, d, m):                     # return theta[:d * m].reshape(d, m), theta[d * m:d * m + d]

def routing_loss(A, t, var, val, X, y) -> float:
    # if np.linalg.norm(t) < 1e-9: return 2.0
    # P = SpanProgram(A, t, var, val, X.shape[1]); ls = np.log(amplitude_scores(P, X) + 1e-12); ly = np.log(np.maximum(y, 1e-12))
    # if ls.std() < 1e-12: return 2.0
    # return float(1.0 - np.corrcoef(ls, ly)[0, 1])

def witness_W(A, t, var, val, n_vars) -> float:
    # return float(SpanProgram(A, t, var, val, n_vars).witness_sizes()[2]); return np.inf if it raises ValueError or the result is not finite

def fit_geometry(P0, X, y, lam, maxiter=300, seed=0):
    # d, m = P0.A.shape; X = np.asarray(X, float); y = np.asarray(y, float)
    # def objective(theta): A, t = unpack(theta, d, m); W = witness_W(A, t, P0.var, P0.val, P0.n_vars) if lam > 0 else 0.0
    #     value = routing_loss(A, t, P0.var, P0.val, X, y) + lam * W; return value if np.isfinite(value) else 1e12
    # theta0 = pack(P0.A, P0.t); r = minimize(objective, theta0, method="Nelder-Mead", options={"maxiter": maxiter, "xatol": 1e-6, "fatol": 1e-9})
    # theta = r.x if r.fun <= objective(theta0) else theta0
    # A, t = unpack(theta, d, m); return SpanProgram(A, t, P0.var, P0.val, P0.n_vars)
```
seed is accepted for interface stability and not used.
</interface>
<tests>tests/test_v4_learned.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_learned.py -q</tests>
<constraints>numpy and scipy only, plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 60 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/spv4/learned.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
