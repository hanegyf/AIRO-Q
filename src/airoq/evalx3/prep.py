import numpy as np
from airo_qs.evaluation.protocol import FEATS_STRUCT
from airoq.bits.conformal import fit_bounds
from airoq.evalx.build import prepare
from airoq.evalx3.plus import fit_plus, fit_reg, oof_predict, predict_plus, predict_reg
from airoq.suite.direct import direct_features

SIGNALS = ("r", "rp", "q", "u", "i", "m", "g", "c", "tn", "k", "rmax", "smat", "rs", "r3", "r4", "r5", "r6", "rp3", "rp4", "rp5", "rp6")

def signals(part, ph, pr, ps, q_lo):

    c = part["quantum_cost"].to_numpy(dtype=float)
    n = part["n_sites"].to_numpy(dtype=float)

    r = ph["base"] / c
    rp = ph["plus"] / c
    q = pr["base"] / c
    u = np.abs(ph["base"] - pr["base"]) / c

    i = part["spin_contamination"].to_numpy(dtype=float) * n / c
    m = part["m_mp2"].to_numpy(dtype=float) / c
    g = part["g_spread"].to_numpy(dtype=float) / c
    cc = part["corr_index"].to_numpy(dtype=float) * n / c
    tn = part["t_ub"].to_numpy(dtype=float) / c

    k = (ph["base"] - q_lo) / c
    rmax = ph["rmax"]
    smat = ph["smat"]
    rs = ps / c

    r3 = np.where(n == 3, r, -np.inf)
    r4 = np.where(n == 4, r, -np.inf)
    r5 = np.where(n == 5, r, -np.inf)
    r6 = np.where(n >= 6, r, -np.inf)

    rp3 = np.where(n == 3, rp, -np.inf)
    rp4 = np.where(n == 4, rp, -np.inf)
    rp5 = np.where(n == 5, rp, -np.inf)
    rp6 = np.where(n >= 6, rp, -np.inf)

    return {
        "r": r, "rp": rp, "q": q, "u": u, "i": i, "m": m, "g": g, "c": cc, "tn": tn,
        "k": k, "rmax": rmax, "smat": smat, "rs": rs, "r3": r3, "r4": r4, "r5": r5, "r6": r6,
        "rp3": rp3, "rp4": rp4, "rp5": rp5, "rp6": rp6
    }

def prepare3(train, val, test, cfg, seed, n_jobs=1):
    base = prepare(train, val, test, cfg, seed, n_jobs)
    feats = direct_features()
    sfeats = FEATS_STRUCT + ["quantum_cost"]
    oh = oof_predict(train, feats, "hgb", seed)
    orf = oof_predict(train, feats, "rf", seed)
    os_ = oof_predict(train, sfeats, "hgb", seed)
    ex_tr = {"p_hgb": oh, "p_rf": orf, "p_abs": np.abs(oh - orf), "p_s": os_}
    mh = fit_plus(train, "hgb", seed, n_jobs, ex_tr)
    mr = fit_plus(train, "rf", seed, n_jobs, ex_tr)
    ms = fit_reg(train, sfeats, "hgb", seed, n_jobs)

    def extra(part):
        bh = predict_reg(mh["base"], part, feats)
        br = predict_reg(mr["base"], part, feats)
        ps = predict_reg(ms, part, sfeats)
        return {"p_hgb": bh, "p_rf": br, "p_abs": np.abs(bh - br), "p_s": ps}

    q_lo = fit_bounds(predict_plus(mh, val, extra(val))["base"], val["E_c"].to_numpy(dtype=float), cfg["v3"]["conformal_alpha"])["q_lo"]

    for key, part in (("val", val), ("test", test)):
        ex = extra(part)
        ph = predict_plus(mh, part, ex)
        pr = predict_plus(mr, part, ex)
        ps = ex["p_s"]

        P = base[key]
        s = signals(part, ph, pr, ps, q_lo)
        cost = part["quantum_cost"].to_numpy(dtype=float)

        P["sig"] = s
        P["scores"].update({"CA5H+": s["rp"], "CA5R+": pr["plus"] / cost, "CAS": s["rs"], "CA-CONF": s["k"]})
        P["g"].update({"CA5H+": ph["plus"], "CA5R+": pr["plus"], "CAS": ps, "CA-CONF": ph["base"]})

    return base
