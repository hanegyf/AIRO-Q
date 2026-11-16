import numpy as np
from airo_qs.span_program import all_inputs, And, Leaf, Or

def eval_tree(tree, X, names) -> np.ndarray:
    if isinstance(tree, str):
        return np.asarray(X)[:, names.index(tree)].astype(bool)
    elif tree[0] == "or":
        result = eval_tree(tree[1], X, names)
        for child in tree[1:]:
            result |= eval_tree(child, X, names)
        return result
    elif tree[0] == "and":
        result = eval_tree(tree[1], X, names)
        for child in tree[1:]:
            result &= eval_tree(child, X, names)
        return result

def build(tree, names):
    if isinstance(tree, str):
        return Leaf(names.index(tree), 1, 1.0)
    elif tree[0] == "or":
        children = [build(t, names) for t in tree[1:]]
        return Or(*children)
    elif tree[0] == "and":
        children = [build(t, names) for t in tree[1:]]
        return And(*children)

def truth_table(tree, names) -> np.ndarray:
    P = build(tree, names).to_span_program(len(names))
    return np.array([bool(P.accepts(x)) for x in all_inputs(len(names))], dtype=bool)

def mismatches(tree, names) -> int:
    tt = truth_table(tree, names)
    et = eval_tree(tree, all_inputs(len(names)), names)
    return np.sum(tt != et)

def pattern_index(X) -> np.ndarray:
    X = np.asarray(X)
    if X.ndim == 1:
        X = X.reshape(1, -1)
    n = X.shape[-1]
    return np.sum(X << np.arange(n), axis=-1).astype(np.int64)
