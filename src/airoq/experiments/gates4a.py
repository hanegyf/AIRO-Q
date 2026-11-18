import numpy as np
import pandas as pd
from airo_qs.evaluation.protocol import FEATS_STRUCT
from airoq.suite.direct import direct_features
from airoq.evalx3.plus import fit_plus, fit_reg, oof_predict, predict_plus, predict_reg
from airoq.bits4.feedback_ev import feedback_evidence, stream_rank
from airoq.v4.delta_i import delta_i

SIGNALS_A = ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2", "fe"]

def gate_signals(df) -> pd.DataFrame:
    return df.assign(gap_clip=np.maximum(df["gap_sec"], 0.07 * df["n_sites"]), k_gain=df["E_uhf"] - df["e_k"])

def ml_star_predict(train, val, seed, n_jobs=1) -> np.ndarray:
    feats = direct_features()
    sfeats = FEATS_STRUCT + ["quantum_cost"]
    oh = oof_predict(train, feats, "hgb", seed)
    orf = oof_predict(train, feats, "rf", seed)
    os_ = oof_predict(train, sfeats, "hgb", seed)
    ex_tr = {"p_hgb": oh, "p_rf": orf, "p_abs": np.abs(oh - orf), "p_s": os_}
    mh = fit_plus(train, "hgb", seed, n_jobs, ex_tr)
    mr = fit_plus(train, "rf", seed, n_jobs, ex_tr)
    ms = fit_reg(train, sfeats, "hgb", seed, n_jobs)
    bh = predict_reg(mh["base"], val, feats)
    br = predict_reg(mr["base"], val, feats)
    ps = predict_reg(ms, val, sfeats)
    return predict_plus(mh, val, {"p_hgb": bh, "p_rf": br, "p_abs": np.abs(bh - br), "p_s": ps})["plus"]

def run_gates_a(df, seed=20261007, n_boot=1000, n_jobs=1) -> dict:
    train = df[df["split"] == "train"].reset_index(drop=True)
    val = df[df["split"] == "val"].reset_index(drop=True)
    pred = ml_star_predict(train, val, seed, n_jobs)
    c = val["quantum_cost"].to_numpy(float)
    v = gate_signals(val)
    v["res"] = (val["E_c"].to_numpy(float) - pred) / c
    v["ctrl"] = pred / c
    m = v["mat_id"].to_numpy()
    v["fe"] = feedback_evidence(m, v["res"].to_numpy(), stream_rank(m, seed), 3)
    rows = delta_i(v, SIGNALS_A, "res", "ctrl", n_boot, 778)
    d = {r["signal"]: r["delta_i"] for r in rows}
    big = lambda names: bool(any(abs(d[s]) >= 0.10 for s in names))
    gate = {"O3": big(["kf_c", "rmax_c", "kf_j", "rmax_j"]), "O5": big(["p0", "gap_clip"]), "O6": big(["k_gain"]), "O11": big(["fe"])}
    return {"delta_i": rows, "gate_dI": gate, "n_val": int(len(val)), "seed": seed}