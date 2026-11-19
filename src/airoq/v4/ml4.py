import numpy as np

from airo_qs.evaluation.protocol import FEATS_STRUCT
from airoq.evalx3.plus import fit_plus, fit_reg, oof_predict, predict_plus, predict_reg
from airoq.suite.direct import direct_features

V4_FEATS = ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2"]


def add_v4(df):
    return df.assign(gap_clip=np.maximum(df["gap_sec"], 0.07 * df["n_sites"]), k_gain=df["E_uhf"] - df["e_k"])


def v4_extra(part, feats=None):
    return {f: part[f].to_numpy(float) for f in (V4_FEATS if feats is None else feats)}


def fit_predict_plus4(train, val, test, seed, n_jobs=1, feats4=None):
    feats = direct_features()
    sfeats = FEATS_STRUCT + ["quantum_cost"]
    oh = oof_predict(train, feats, "hgb", seed)
    orf = oof_predict(train, feats, "rf", seed)
    os_ = oof_predict(train, sfeats, "hgb", seed)
    ex_tr = {"p_hgb": oh, "p_rf": orf, "p_abs": np.abs(oh - orf), "p_s": os_, **v4_extra(train, feats4)}
    mh = fit_plus(train, "hgb", seed, n_jobs, ex_tr)
    mr = fit_plus(train, "rf", seed, n_jobs, ex_tr)
    ms = fit_reg(train, sfeats, "hgb", seed, n_jobs)

    def extra(part):
        bh = predict_reg(mh["base"], part, feats)
        br = predict_reg(mr["base"], part, feats)
        ps = predict_reg(ms, part, sfeats)
        return {"p_hgb": bh, "p_rf": br, "p_abs": np.abs(bh - br), "p_s": ps, **v4_extra(part, feats4)}

    return {"val": predict_plus(mh, val, extra(val))["plus"], "test": predict_plus(mh, test, extra(test))["plus"], "plus_feats": list(mh["plus_feats"])}
