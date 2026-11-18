<objective>Create src/airoq/spv4/amplitude.py: the soft (amplitude) witness sizes of a span program on continuous column signals s in [0, 1], and routing scores 1 / w_plus.</objective>
<context>
A span program P (class airo_qs.span_program.SpanProgram) has fields A (d, m) float array of column vectors, t (d,) target, var (m,) int variable index of each column, val (m,) int literal value (column j is available when x[var[j]] == val[j]), n_vars.
Soft column signal: s_j = X[:, var_j] when val_j == 1, else 1 - X[:, var_j], where X holds per-variable signals in [0, 1]. At s in {0, 1} the soft sizes must equal the Boolean witness sizes.
- w_plus(s) = t^T (A S^2 A^T)^+ t with S = diag(s): the squared norm of the minimum-norm w with (A S) w = t; infinite when t is not in the range of A S.
- w_minus(s) = 1 / (t^T N^+ t) with N = A diag((1 - s)^2 + mu * s^2) A^T (mu large): a relaxed negative witness; it is 0 when t is not in the range of N.
</context>
<files>src/airoq/spv4/amplitude.py (create). Nothing else. src/airoq/spv4/__init__.py exists.</files>
<interface>
```python
import numpy as np

def column_signals(var, val, X) -> np.ndarray:
    # X = np.asarray(X, float) (rows, n_vars); S = X[:, var]; return np.where(np.asarray(val)[None, :] == 1, S, 1.0 - S)   shape (rows, m)

def w_plus_soft(A, t, s, tol=1e-9) -> float:
    # B = A * s[None, :]; M = B @ B.T; y = np.linalg.pinv(M, hermitian=True) @ t
    # if np.linalg.norm(M @ y - t) > tol * max(1.0, np.linalg.norm(t)): return np.inf
    # return float(t @ y)

def w_minus_soft(A, t, s, mu=1e8, tol=1e-6) -> float:
    # wts = (1.0 - s) ** 2 + mu * s ** 2; N = (A * wts[None, :]) @ A.T; y = np.linalg.pinv(N, hermitian=True) @ t
    # if np.linalg.norm(N @ y - t) > tol * max(1.0, np.linalg.norm(t)): return 0.0
    # v = float(t @ y); return 1.0 / v if v > 0 else np.inf

def amplitude_scores(P, X) -> np.ndarray:
    # S = column_signals(P.var, P.val, X); for each row s: w = w_plus_soft(P.A, P.t, s); score = 0.0 if w == np.inf else 1.0 / w
    # return np.array of scores (rows,)
```
</interface>
<tests>tests/test_v4_amplitude.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_amplitude.py -q</tests>
<constraints>numpy only, plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 60 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/spv4/amplitude.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
