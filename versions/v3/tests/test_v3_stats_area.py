import numpy as np

from airoq.evalx3.stats_area import best, combine, final, holm, is_ml, members, n_params, score, verdict

CANDS = {"F1": {"class": "sp", "names": ["A", "B", "I", "U", "Tn"]}, "H15": {"class": "hybrid", "names": ["A", "Tn"]},
         "CA-MAT": {"class": "ml", "names": ["A", "S"]}}


def test_parameter_counts_and_classes():
    assert [n_params(n, CANDS) for n in ("CA5H", "CA5H-F", "CA6+", "CA6+-F", "F1", "F1-F", "H15", "CA-MAT-F", "CA4", "Oracle", "CA6", "CA6-F")] == [1, 2, 4, 5, 5, 6, 2, 3, 1, 1, 4, 5]
    assert [is_ml(n, CANDS) for n in ("CA5H", "CA5H+-F", "CA-MAT", "CA-MAT-F", "CAS", "CU3", "F1", "H15-F", "Oracle")] == [True, True, True, True, True, False, False, False, False]
    names = ["CA5H", "F1", "F1-F", "H15", "CA-MAT", "CU1"]
    assert members(names, CANDS, "sp") == ["F1", "F1-F"] and members(names, CANDS, "hybrid") == ["H15"]


def test_combine_score_and_best():
    t1 = {"metric": np.array([[1.0, 2.0], [3.0, 4.0]]), "void": np.array([False, True])}
    t2 = {"metric": np.array([[5.0, 6.0], [7.0, 8.0]]), "void": np.array([False, False])}
    m, v = combine([t1, t2], "concat")
    assert m.tolist() == [[1.0, 2.0, 5.0, 6.0], [3.0, 4.0, 7.0, 8.0]] and v.tolist() == [False, True, False, False]
    m, v = combine([t1, t2], "mean")
    assert m.tolist() == [[3.0, 6.0], [5.0, 8.0]] and v.tolist() == [False, False]
    m, v = combine([t1, dict(t2, void=np.array([False, True]))], "mean")
    assert v.tolist() == [False, True]
    metric = np.array([[0.5, 0.2, 9.0], [0.6, 0.05, 1.0], [0.7, 0.3, 5.0]])
    void = np.array([False, False, True])
    s = score(metric, void)
    assert np.allclose(s, [0.35, 0.325, 0.5])
    assert np.allclose(score(metric, np.array([True, True, True])), metric.mean(axis=1))
    assert best(["a", "b", "c"], metric, void, ["a", "c"]) == "a" and best(["a", "b", "c"], metric, void, ["a", "b", "c"]) == "b"


def test_verdict_fields():
    rng = np.random.default_rng(0)
    m_b = np.array([0.5, 0.4, 0.2, 0.1])
    void = np.array([False, False, False, True])
    d = np.array([-0.01, -0.02, 0.001, 0.5])
    boot = d + rng.normal(0, 0.002, (2000, 4))
    v = verdict(d, m_b, boot, void)
    assert (v["points"], v["wins"], v["void"]) == (3, 2, False)
    assert np.isclose(v["stat"], np.mean(d[:3] / m_b[:3])) and v["lo"] < v["stat"] < v["hi"] < 0
    assert v["p"] == 1 / 2001 and v["sig_loss_points"] == 0 and v["claim"] is True and v["loss"] is False
    assert np.allclose(v["point_lo"], np.percentile(boot, 2.5, axis=0)) and np.allclose(v["point_hi"], np.percentile(boot, 97.5, axis=0))
    worse = verdict(-d, m_b, -boot, void)
    assert worse["claim"] is False and worse["loss"] is True and worse["sig_loss_points"] == 2
    one_bad = verdict(d, m_b, boot + np.array([0.0, 0.0, 0.01, 0.0]), void)
    assert one_bad["sig_loss_points"] == 1 and one_bad["claim"] is False
    assert verdict(d, m_b, boot, np.array([True, True, True, False]))["void"] is True
    noisy = verdict(d, m_b, d + rng.normal(0, 0.05, (2000, 4)), void)
    assert 0.05 < noisy["p"] <= 1.0 and noisy["claim"] is True and noisy["loss"] is False


def test_holm_and_final():
    adj = holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": 0.005})
    assert np.allclose([adj["d"], adj["a"], adj["c"], adj["b"]], [0.02, 0.03, 0.06, 0.06])
    assert holm({}) == {} and holm({"x": 0.9, "y": 0.8}) == {"x": 1.0, "y": 1.0}
    base = {"void": False, "claim": True, "loss": False}
    assert final(base, 0.03) == "WIN" and final(base, 0.06) == "TIE" and final(base, 0.05) == "TIE" and final(dict(base, claim=False, loss=True), 1.0) == "LOSS"
    assert final(dict(base, void=True), 0.0) == "VOID" and final(dict(base, claim=False), 1.0) == "TIE"

