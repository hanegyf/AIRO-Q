import numpy as np
from sklearn.tree import DecisionTreeRegressor
from airo_qs.span_program import all_inputs
from airo_qs.span_program.adversary import adversary_bound

def fit_tree(train, feats, b, seed):
    X = train[feats].to_numpy(float)
    y = train["E_c"].to_numpy(float) / train["quantum_cost"].to_numpy(float)
    return DecisionTreeRegressor(max_leaf_nodes=b + 1, random_state=seed).fit(X, y)

def tree_bits(m, feats) -> list:
    bits = []
    for node in range(m.tree_.node_count):
        if m.tree_.feature[node] >= 0:
            key = (feats[m.tree_.feature[node]], float(m.tree_.threshold[node]))
            if key not in bits:
                bits.append(key)
    return bits

def bit_matrix(df, bits) -> np.ndarray:
    return np.column_stack([df[f].to_numpy(float) > thr for f, thr in bits]).astype(bool)

def leaf_values(m, feats, bits, B) -> np.ndarray:
    index = {bit: j for j, bit in enumerate(bits)}
    out = np.empty(len(B))
    for r in range(len(B)):
        node = 0
        while m.tree_.feature[node] >= 0:
            j = index[(feats[m.tree_.feature[node]], float(m.tree_.threshold[node]))]
            node = m.tree_.children_right[node] if B[r, j] else m.tree_.children_left[node]
        out[r] = m.tree_.value[node, 0, 0]
    return out

def truth_table_at(m, feats, bits, theta) -> np.ndarray:
    X = all_inputs(len(bits)).astype(bool)
    return leaf_values(m, feats, bits, X) >= theta

def adv_count(m, feats, bits, theta) -> float:
    tt = truth_table_at(m, feats, bits, theta)
    if tt.all() or not tt.any():
        return 0.0
    return float(adversary_bound(tt, len(bits)))