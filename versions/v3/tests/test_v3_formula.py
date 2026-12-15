import itertools

import numpy as np

from airoq.spv3.formula import eval_tree, mismatches, pattern_index, truth_table

TREES = [
    (["A", "B", "I", "U", "T"], ["and", "T", ["or", "A", ["and", "B", ["or", "I", "U"]]]]),
    (["A", "Q", "M", "U"], ("or", ("and", "A", "Q"), ("and", "A", "M"), ("and", "Q", "M"), ("and", "A", "U"))),
    (["M", "B", "I"], ["or", "M", ["and", "B", "I"]]),
    (["A"], "A"),
]


def py_eval(tree, bits):
    if isinstance(tree, str):
        return bool(bits[tree])
    vals = [py_eval(t, bits) for t in tree[1:]]
    return any(vals) if tree[0] == "or" else all(vals)


def test_truth_table_equals_python_evaluation_on_all_inputs():
    for names, tree in TREES:
        tt = truth_table(tree, names)
        assert tt.dtype == bool and tt.shape == (2 ** len(names),)
        for x in itertools.product([0, 1], repeat=len(names)):
            k = sum(b << j for j, b in enumerate(x))
            assert tt[k] == py_eval(tree, dict(zip(names, x)))
        assert mismatches(tree, names) == 0


def test_eval_tree_on_arrays():
    names, tree = TREES[0]
    X = np.random.default_rng(0).integers(0, 2, size=(50, 5))
    got = eval_tree(tree, X, names)
    assert got.dtype == bool
    assert list(got) == [py_eval(tree, dict(zip(names, row))) for row in X]
    assert list(eval_tree(tree, X.astype(bool), names)) == list(got)


def test_pattern_index_for_two_and_three_dimensions():
    X = np.array([[1, 0, 1], [0, 1, 1]], dtype=bool)
    assert list(pattern_index(X)) == [5, 6]
    assert pattern_index(np.stack([X, ~X])).tolist() == [[5, 6], [2, 1]]

