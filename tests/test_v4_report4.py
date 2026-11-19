import json

from airoq.v4.report4 import markdown, verdicts
from test_v4_verdict4 import BASE, CANDS, cells

Q = {"SPX": [3] * 4, "ML-k3": [3] * 4, "ML-k1": [1] * 4, "CA5H+4": [20] * 4}


def test_verdicts_statuses_and_holm():
    worse = dict(BASE, SPX=1.08)
    data = {"T1": cells(BASE), "T2": cells(BASE), "T4": {"P_lo": cells(worse)["core"], "P_hi": cells(worse)["core"]}, "T5": cells(worse)}
    champs = {"T1": "SPX", "T2": "SPX", "T3": "SPX", "T4": "SPX", "T5": "SPX"}
    rep = verdicts(data, champs, CANDS, Q, ["ML-k3", "ML-k1", "CA5H+4"], 200, 7)
    assert rep["T1"]["status"] == "WIN" and rep["T1"]["ml_star"] == "CA5H+4" and rep["T1"]["p_holm"] <= 0.05
    assert rep["T2"]["status"] == "WIN" and rep["T2"]["wins"] == 4
    assert rep["T3"]["status"] == "SUPPORTED" and rep["T3"]["ml_star"] == "CA6+4"
    assert rep["T4"]["status"] == "LOSS" and rep["T4"]["points"] == 8 and rep["T4"]["p_holm"] is None
    assert rep["T5"]["status"] == "LOSS"
    assert sorted(rep["holm"]) == ["T1", "T2", "T3"]
    json.dumps(rep)
    md = markdown(rep)
    for t in ("T1", "T2", "T3", "T4", "T5", "WIN", "LOSS", "SUPPORTED"):
        assert t in md


def test_missing_tests_are_skipped():
    rep = verdicts({"T1": cells(BASE)}, {"T1": "SPX"}, CANDS, {}, [], 100, 1)
    assert sorted(k for k in rep if k != "holm") == ["T1"] and rep["T1"]["status"] == "WIN"
