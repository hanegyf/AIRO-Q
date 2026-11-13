from airo_qs.span_program import SpanProgram, all_inputs, And, Leaf, Or
import numpy as np

VARS = ("A", "B", "Q", "I")

def boolean_f(x) -> int:
    # plain Python, no linear algebra: a, b, q, i = (bool(v) for v in x); return int(a or (b and (q or i)))
    a, b, q, i = (bool(v) for v in x)
    return int(a or (b and (q or i)))

def boolean_f_array(X) -> np.ndarray:
    # X: (M, 4) 0/1 or bool array; returns bool (M,): A | (B & (Q | I)) with columns 0..3
    a, b, q, i = X.T
    return a | (b & (q | i))

def tree():
    return Or(Leaf(0, 1, 1.0), And(Leaf(1, 1, 1.0), Or(Leaf(2, 1, 1.0), Leaf(3, 1, 1.0))))

def span_program() -> SpanProgram:
    return tree().to_span_program(4)

# Compute once and cache in a module-level variable.
_truth_table = None

def truth_table() -> np.ndarray:
    global _truth_table
    if _truth_table is None:
        _truth_table = np.array([span_program().accepts(x) for x in all_inputs(4)])
    return _truth_table

def verify_exact() -> int:
    # number of the 16 inputs where truth_table() differs from boolean_f_array(all_inputs(4)); 0 means exact
    return int(np.sum(truth_table() != boolean_f_array(all_inputs(4))))

def bits(r, q, i, thr, lam=1.0) -> np.ndarray:
    # implement exactly: return np.stack([r >= thr[0] * lam, r >= thr[1] * lam, q >= thr[2] * lam, i >= thr[3] * lam], axis=1)
    # (a previous attempt failed test_bits_and_decide because a column used the wrong array or threshold)
    r, q, i, thr = np.asarray(r, dtype=float), np.asarray(q, dtype=float), np.asarray(i, dtype=float), np.asarray(thr, dtype=float)
    return np.stack([r >= thr[0] * lam, r >= thr[1] * lam, q >= thr[2] * lam, i >= thr[3] * lam], axis=1)

def decide(r, q, i, thr, lam=1.0) -> np.ndarray:
    # X = bits(...); k = (X.astype(np.int64) << np.arange(4)).sum(axis=1); return truth_table()[k]
    # (the decision is read from the span program's acceptance table, not from boolean_f)
    X = bits(r, q, i, thr, lam)
    k = (X.astype(np.int64) << np.arange(4)).sum(axis=1)
    return truth_table()[k]