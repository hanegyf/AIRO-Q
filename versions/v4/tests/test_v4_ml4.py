import numpy as np

from airoq.v4.ml4 import V4_FEATS, add_v4, fit_predict_plus4
from v4_small import small_dev


def test_add_v4():
    df = small_dev(20)
    a = add_v4(df)
    assert np.allclose(a["gap_clip"], np.maximum(df["gap_sec"], 0.07 * df["n_sites"]))
    assert np.allclose(a["k_gain"], df["E_uhf"] - df["e_k"])
    assert V4_FEATS == ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2"]


def test_fit_predict_plus4_uses_v4_features():
    df = add_v4(small_dev(70))
    tr, va, te = (df[df["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    out = fit_predict_plus4(tr, va, te, 20261007)
    assert set(out) == {"val", "test", "plus_feats"}
    assert out["val"].shape == (len(va),) and out["test"].shape == (len(te),)
    assert (out["test"] > 0).all() and np.corrcoef(out["test"], te["E_c"])[0, 1] > 0.8
    for f in V4_FEATS + ["p_hgb", "p_rf", "p_abs", "p_s"]:
        assert f in out["plus_feats"]
