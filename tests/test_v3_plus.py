import numpy as np

from airoq.evalx3.plus import NEWF, fit_plus, fit_reg, material_agg, oof_predict, predict_plus, predict_reg
from airoq.suite.direct import direct_features, fit_direct, predict_energy
from v3_fixture import tiny_aug


def parts():
    cfg, df = tiny_aug()
    return df[df.split == "train"].reset_index(drop=True), df[df.split == "val"].reset_index(drop=True)


def test_fit_reg_equals_the_v2_direct_regressor_on_the_same_features():
    train, val = parts()
    for kind in ("hgb", "rf"):
        a = predict_reg(fit_reg(train, direct_features(), kind, 3), val, direct_features())
        b = predict_energy(fit_direct(train, kind, 3), val)
        assert np.allclose(a, b)
        assert a.min() >= 1e-6


def test_oof_predictions_never_use_the_own_base_structure():
    train, _ = parts()
    a = oof_predict(train, direct_features(), "hgb", 3)
    assert a.shape == (len(train),) and np.isfinite(a).all()
    b0 = train.base_id.iloc[0]
    changed = train.copy()
    changed.loc[changed.base_id == b0, "E_c"] = 1e3
    b = oof_predict(changed, direct_features(), "hgb", 3)
    assert np.allclose(a[(train.base_id == b0).values], b[(train.base_id == b0).values])
    assert not np.allclose(a, b)


def test_material_agg():
    train, _ = parts()
    pred = np.linspace(0.01, 1.0, len(train))
    agg = material_agg(train, pred)
    assert set(agg) == {"rmax", "smat"}
    m = (train.mat_id == train.mat_id.iloc[5]).values
    assert np.allclose(agg["rmax"][m], (pred[m] / train.quantum_cost.values[m]).max())
    assert np.allclose(agg["smat"][m], pred[m].sum() / train.n_sites.values[m].sum())


def test_fit_plus_and_predict_plus():
    train, val = parts()
    models = fit_plus(train, "hgb", 3)
    assert models["plus_feats"] == direct_features() + NEWF + ["rmax", "smat"]
    out = predict_plus(models, val)
    assert set(out) == {"base", "plus", "rmax", "smat"}
    assert np.allclose(out["base"], predict_energy(fit_direct(train, "hgb", 3), val))
    agg = material_agg(val, out["base"])
    assert np.allclose(out["rmax"], agg["rmax"]) and np.allclose(out["smat"], agg["smat"])
    assert out["plus"].shape == (len(val),) and out["plus"].min() >= 1e-6
    assert not np.allclose(out["plus"], out["base"])


def test_extra_columns_become_plus_features_and_two_bases_are_enough():
    train, val = parts()
    ex_tr = {"p_b": np.linspace(0, 1, len(train)), "p_a": train.E_c.to_numpy()}
    models = fit_plus(train, "hgb", 3, extra=ex_tr)
    assert models["plus_feats"] == direct_features() + NEWF + ["rmax", "smat", "p_a", "p_b"]
    ex_va = {"p_b": np.zeros(len(val)), "p_a": val.E_c.to_numpy()}
    out = predict_plus(models, val, ex_va)
    assert np.corrcoef(out["plus"], val.E_c)[0, 1] > 0.99
    assert np.allclose(out["base"], predict_plus(fit_plus(train, "hgb", 3), val)["base"])
    two = train[train.base_id.isin(train.base_id.unique()[:2])]
    assert np.isfinite(oof_predict(two, direct_features(), "hgb", 3)).all()

