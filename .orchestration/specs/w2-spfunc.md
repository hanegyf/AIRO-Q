<objective>Create src/airoq/spstar/function.py: the SP* routing function f(A,B,Q,I) = A or (B and (Q or I)), its span program, and the bit and decision helpers.</objective>
<context>
Existing code to use (do not edit):
```python
from airo_qs.span_program import SpanProgram, all_inputs, And, Leaf, Or
# all_inputs(n) -> int array (2**n, n); row k has x_i = (k >> i) & 1
# Leaf(var: int, val: int = 1, weight: float = 1.0); Or(*children); And(*children)
# tree.to_span_program(n_vars) -> SpanProgram;  SpanProgram.accepts(x) -> bool for one input x (length n_vars, 0/1)
```
Bits: A = [r >= thr[0] * lam], B = [r >= thr[1] * lam], Q = [q >= thr[2] * lam], I = [i >= thr[3] * lam], where r, q, i are float arrays (N,) of per-cost scores, thr is a float array (4,) (entries may be inf), lam > 0 is a multiplier.
</context>
<files>src/airoq/spstar/function.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
VARS = ("A", "B", "Q", "I")

def boolean_f(x) -> int:
    # plain Python, no linear algebra: a, b, q, i = (bool(v) for v in x); return int(a or (b and (q or i)))

def boolean_f_array(X) -> np.ndarray:
    # X: (M, 4) 0/1 or bool array; returns bool (M,): A | (B & (Q | I)) with columns 0..3

def tree():
    return Or(Leaf(0, 1, 1.0), And(Leaf(1, 1, 1.0), Or(Leaf(2, 1, 1.0), Leaf(3, 1, 1.0))))

def span_program() -> SpanProgram:
    return tree().to_span_program(4)

def truth_table() -> np.ndarray:
    # bool (16,): entry k = span_program().accepts(all_inputs(4)[k]). Compute once and cache in a module-level variable.

def verify_exact() -> int:
    # number of the 16 inputs where truth_table() differs from boolean_f_array(all_inputs(4)); 0 means exact

def bits(r, q, i, thr, lam=1.0) -> np.ndarray:
    # implement exactly: return np.stack([r >= thr[0] * lam, r >= thr[1] * lam, q >= thr[2] * lam, i >= thr[3] * lam], axis=1)
    # (a previous attempt failed test_bits_and_decide because a column used the wrong array or threshold)

def decide(r, q, i, thr, lam=1.0) -> np.ndarray:
    # X = bits(...); k = (X.astype(np.int64) << np.arange(4)).sum(axis=1); return truth_table()[k]
    # (the decision is read from the span program's acceptance table, not from boolean_f)
```
Convert r, q, i, thr with np.asarray(..., dtype=float).
</interface>
<tests>tests/test_spstar_function.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_spstar_function.py -q</tests>
<constraints>numpy and the imports above only. Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 70 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
