import numpy as np

from airoq.v4.mltree import adv_count, bit_matrix, fit_tree, leaf_values, tree_bits, truth_table_at
from v4_small import small_dev

FEATS = ["quantum_cost", "m_mp2", "U_mean", "t_mean", "kf_c"]


def model_and_data(b=3):
    df = small_dev(60)
    tr = df[df["split"] == "train"].reset_index(drop=True)
    return fit_tree(tr, FEATS, b, 20261007), tr


def test_bits_and_leaf_values_reproduce_predict():
    m, tr = model_and_data(4)
    bits = tree_bits(m, FEATS)
    assert 1 <= len(bits) <= 4 and len(set(bits)) == len(bits)
    assert all(f in FEATS for f, _ in bits)
    B = bit_matrix(tr, bits)
    assert B.shape == (len(tr), len(bits)) and B.dtype == bool
    assert np.allclose(leaf_values(m, FEATS, bits, B), m.predict(tr[FEATS].to_numpy(float)))


def test_truth_table_and_adversary_count():
    m, tr = model_and_data(3)
    bits = tree_bits(m, FEATS)
    vals = np.unique(m.tree_.value.ravel()[m.tree_.feature < 0])
    tt = truth_table_at(m, FEATS, bits, vals[-1])
    assert tt.shape == (2 ** len(bits),) and tt.any() and not tt.all()
    a = adv_count(m, FEATS, bits, vals[-1])
    assert 1.0 - 1e-4 <= a <= len(bits) + 1e-3
    assert adv_count(m, FEATS, bits, vals[0] - 1.0) == 0.0
