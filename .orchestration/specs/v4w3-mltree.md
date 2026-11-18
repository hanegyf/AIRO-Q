<objective>Create src/airoq/v4/mltree.py: the ML-tree-b comparator of tests T2 and T3, a cost-aware regression tree with at most b threshold bits whose routing decision is a Boolean function with a computable adversary bound.</objective>
<context>
Existing functions to import:
```python
from sklearn.tree import DecisionTreeRegressor
from airo_qs.span_program import all_inputs                     # all_inputs(n) -> (2**n, n) int array of every 0/1 input, in truth-table order
from airo_qs.span_program.adversary import adversary_bound       # adversary_bound(tt, n) -> float (0.0 for a constant function)
```
sklearn tree internals: m.tree_.feature[node] (feature index, negative for a leaf), m.tree_.threshold[node], m.tree_.children_left[node], m.tree_.children_right[node], m.tree_.value[node, 0, 0] (leaf prediction). A sample goes left when x[feature] <= threshold. Bit (f, thr) is True when df[f] > thr.
</context>
<files>src/airoq/v4/mltree.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def fit_tree(train, feats, b, seed):
    # X = train[feats].to_numpy(float); y = train["E_c"].to_numpy(float) / train["quantum_cost"].to_numpy(float)
    # return DecisionTreeRegressor(max_leaf_nodes=b + 1, random_state=seed).fit(X, y)

def tree_bits(m, feats) -> list:
    # bits = []; for node in range(m.tree_.node_count): if m.tree_.feature[node] >= 0: key = (feats[m.tree_.feature[node]], float(m.tree_.threshold[node])); append if not already in bits
    # return bits      (list of (feature name, threshold) tuples)

def bit_matrix(df, bits) -> np.ndarray:
    # return np.column_stack([df[f].to_numpy(float) > thr for f, thr in bits]).astype(bool)

def leaf_values(m, feats, bits, B) -> np.ndarray:
    # index = {bit: j for j, bit in enumerate(bits)}; out = np.empty(len(B))
    # for each row r: node = 0; while m.tree_.feature[node] >= 0: j = index[(feats[m.tree_.feature[node]], float(m.tree_.threshold[node]))]
    #     node = m.tree_.children_right[node] if B[r, j] else m.tree_.children_left[node]
    #   out[r] = m.tree_.value[node, 0, 0]
    # return out

def truth_table_at(m, feats, bits, theta) -> np.ndarray:
    # X = all_inputs(len(bits)).astype(bool); return leaf_values(m, feats, bits, X) >= theta

def adv_count(m, feats, bits, theta) -> float:
    # tt = truth_table_at(m, feats, bits, theta); if tt.all() or not tt.any(): return 0.0
    # return float(adversary_bound(tt, len(bits)))
```
</interface>
<tests>tests/test_v4_mltree.py (exists, do not edit; it imports tests/v4_small.py). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_mltree.py -q</tests>
<constraints>numpy plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 50 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/v4/mltree.py; never write test_import.py, test_*.py or any helper. Creating or leaving any file other than src/airoq/v4/mltree.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
