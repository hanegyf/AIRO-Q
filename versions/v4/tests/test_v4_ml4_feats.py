import numpy as np

from airoq.v4.ml4 import V4_FEATS, add_v4, fit_predict_plus4, v4_extra
from v4_small import small_dev


def test_v4_extra_feature_subset():
    d = add_v4(small_dev(20))
    assert sorted(v4_extra(d)) == sorted(V4_FEATS)
    ex = v4_extra(d, ["p0", "kf_c"])
    assert sorted(ex) == ["kf_c", "p0"] and ex["p0"].dtype == float and len(ex["p0"]) == len(d)


def test_fit_predict_plus4_feats4():
    d = add_v4(small_dev(60))
    tr, va, te = (d[d["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    p = fit_predict_plus4(tr, va, te, 1, feats4=["kf_c", "k_sigma2"])
    assert "kf_c" in p["plus_feats"] and "k_sigma2" in p["plus_feats"] and "p0" not in p["plus_feats"]
    assert p["val"].shape == (len(va),) and np.all(np.isfinite(p["test"]))
    q = fit_predict_plus4(tr, va, te, 1)
    assert all(f in q["plus_feats"] for f in V4_FEATS)
