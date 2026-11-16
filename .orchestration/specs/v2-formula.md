<objective>Create src/airoq/spv3/formula.py: turn a monotone AND/OR formula over named bits into a span program and into its acceptance table.</objective>
<context>
A formula tree is either a bit name (str) or a list/tuple whose first item is "or" or "and" and whose other items are trees. names is the list of bit names; bit j is names[j]. Available, do not reimplement:
`from airo_qs.span_program import all_inputs, And, Leaf, Or`
`Leaf(index, 1, 1.0)`  # the literal "bit index equals 1";  `Or(*children)`, `And(*children)`;  every node has `.to_span_program(n_vars)` returning an object P with `P.accepts(x) -> bool` for a 0/1 vector x of length n_vars
`all_inputs(n)`  # array (2**n, n); row k has x_j = (k >> j) & 1
</context>
<files>src/airoq/spv3/formula.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airo_qs.span_program import all_inputs, And, Leaf, Or

def eval_tree(tree, X, names) -> np.ndarray:
    # plain Boolean evaluation, no span program. X: (N, n) 0/1 or bool. Returns bool (N,).
    # str: np.asarray(X)[:, names.index(tree)].astype(bool); "or": logical OR of the children; "and": logical AND of the children

def build(tree, names):
    # str -> Leaf(names.index(tree), 1, 1.0); "or" -> Or(*[build(t, names) for t in tree[1:]]); "and" -> And(*[...])

def truth_table(tree, names) -> np.ndarray:
    # P = build(tree, names).to_span_program(len(names)); return np.array([bool(P.accepts(x)) for x in all_inputs(len(names))], dtype=bool)

def mismatches(tree, names) -> int:
    # number of inputs where truth_table differs from eval_tree(tree, all_inputs(len(names)), names)

def pattern_index(X) -> np.ndarray:
    # X: bool or 0/1 array (..., n); returns int64 (...): sum over j of X[..., j] << j
```
</interface>
<tests>tests/test_v3_formula.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_formula.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 40 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
