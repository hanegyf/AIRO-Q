import numpy as np

from airoq.bits4.feedback_ev import feedback_evidence, stream_rank


def test_stream_rank_is_a_permutation_within_each_material():
    mats = np.array(["a", "b", "a", "a", "b", "c"])
    r = stream_rank(mats, 5)
    assert sorted(r[mats == "a"]) == [0, 1, 2]
    assert sorted(r[mats == "b"]) == [0, 1]
    assert r[mats == "c"][0] == 0
    assert np.array_equal(r, stream_rank(mats, 5))
    assert r.dtype.kind == "i"


def test_feedback_evidence_uses_the_k_most_recent_earlier_regions():
    mats = np.array(["a"] * 5 + ["b"] * 2)
    rank = np.array([0, 1, 2, 3, 4, 1, 0])
    res = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 10.0, 20.0])
    fe = feedback_evidence(mats, res, rank, k=3)
    assert np.allclose(fe, [0.0, 1.0, 1.5, 2.0, 3.0, 20.0, 0.0])
    fe1 = feedback_evidence(mats, res, rank, k=1)
    assert np.allclose(fe1, [0.0, 1.0, 2.0, 3.0, 4.0, 20.0, 0.0])


def test_order_of_rows_does_not_matter():
    rng = np.random.default_rng(0)
    mats = rng.choice(list("abcd"), 40)
    res = rng.normal(size=40)
    rank = stream_rank(mats, 11)
    p = rng.permutation(40)
    assert np.allclose(feedback_evidence(mats, res, rank)[p], feedback_evidence(mats[p], res[p], rank[p]))
