# v7 core model code: the ML feature list and direct models, the certificate span program OR(K, NOT C),
# the ML leaf calibration, the costs and the verdict.
# Structure refactor (2026-12-15): this module joins 2 modules. The code of each module follows unchanged,
# under a header with its old path. Only the import lines moved to the top; the import between these modules was removed.

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

from airo_qs.evaluation.protocol import FEATS_ALL
from airo_qs.evaluation.metrics import cluster_bootstrap_weights


# ----- from src/airoq/suite/direct.py (was module airoq.suite.direct) -----
DIRECT_KINDS = ("hgb", "rf")

def direct_features() -> list:
    return FEATS_ALL + ["quantum_cost"]

def fit_direct(train_df, kind, seed, n_jobs=1):
    if kind not in DIRECT_KINDS:
        raise KeyError(kind)
    X = train_df[direct_features()].to_numpy(dtype=np.float64)
    y = train_df["E_c"].to_numpy(dtype=np.float64)
    if kind == "hgb":
        model = HistGradientBoostingRegressor(max_iter=600, learning_rate=0.05, random_state=seed)
    else:  # kind == "rf"
        model = RandomForestRegressor(n_estimators=300, min_samples_leaf=3, max_features=0.5, n_jobs=n_jobs, random_state=seed)
    return model.fit(X, y)

def predict_energy(model, df) -> np.ndarray:
    X = df[direct_features()].to_numpy(dtype=np.float64)
    return np.clip(model.predict(X), 1e-6, None).astype(np.float64)

def direct_score(model, df) -> np.ndarray:
    return predict_energy(model, df) / df["quantum_cost"].to_numpy(dtype=np.float64)


# ----- from src/airoq/v5/certified.py (was module airoq.v5.certified) -----
TAU = 0.07
MARGIN = 1e-4  # per-site numerical margin of the SDP value
V5_EXTRA = ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2", "m_mp2", "g_count", "g_spread", "t_ub", "ub_site", "lb_site", "ub", "lb"]
KINDS = ("reg", "q95", "clf")
OPTIONAL = ("m_mp2", "g_count", "g_spread", "t_ub")
BOUNDS = (("e_sec", "sec_status"), ("e_sdp", "sdp_status"))


def _valid_bound(df, col, status):
    # a bound counts only when present, finite and solved to "optimal"
    if col not in df.columns or status not in df.columns:
        return np.full(len(df), -np.inf)
    e = df[col].to_numpy(float)
    ok = np.isfinite(e) & (df[status].astype(str).to_numpy() == "optimal")
    return np.where(ok, e, -np.inf)


def add_v5_signals(df) -> pd.DataFrame:
    d = df.copy()
    for c in OPTIONAL:
        if c not in d.columns:
            d[c] = 0.0
    e_best = np.full(len(d), -np.inf)
    for col, status in BOUNDS:
        e_best = np.maximum(e_best, _valid_bound(d, col, status))
    n = d["n_sites"].to_numpy(float)
    e_uhf = d["E_uhf"].to_numpy(float)
    e_k = d["e_k"].to_numpy(float)
    qc = d["quantum_cost"].to_numpy(float)
    gain = np.maximum(e_uhf - e_k, 0.0)
    d["e_best"] = e_best
    d["ub_site"] = (e_uhf - e_best + MARGIN * n) / n  # +inf when e_best is -inf
    d["lb_site"] = gain / n
    d["ub"] = np.maximum(e_uhf - e_best, 0.0) / qc
    d["lb"] = gain / qc
    d["gap_clip"] = np.maximum(d["gap_sec"].to_numpy(float), 0.07 * n)
    d["k_gain"] = e_uhf - e_k
    d["cert"] = d["ub_site"] <= TAU
    d["kcert"] = d["lb_site"] > TAU
    d["route_sp"] = d["kcert"] | ~d["cert"]  # OR(K, NOT C)
    return d


def features() -> list:
    return list(dict.fromkeys(direct_features() + V5_EXTRA))


def _matrix(df):
    # absent feature columns are filled with 0.0 (an all-NaN column breaks HGB binning)
    return df.reindex(columns=features(), fill_value=0.0).to_numpy(float)


def _fit(kind, train, seed):
    X = _matrix(train)
    if kind == "clf":
        y = train["critical"].to_numpy(int)
        w = np.where(y == 1, 10.0, 1.0)
        m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_features=0.8, random_state=seed)
        return m.fit(X, y, sample_weight=w)
    y = train["E_c_site"].to_numpy(float)
    if kind == "reg":
        m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_features=0.8, random_state=seed)
    elif kind == "q95":
        m = HistGradientBoostingRegressor(loss="quantile", quantile=0.95, max_iter=300, learning_rate=0.05, max_features=0.8, random_state=seed)
    else:
        raise KeyError(kind)
    return m.fit(X, y)


def _score(kind, model, df):
    X = _matrix(df)
    if kind == "clf":
        return model.predict_proba(X)[:, 1]
    return model.predict(X)


def fit_score(kind, train, parts, seed) -> list:
    m = _fit(kind, train, seed)
    return [_score(kind, m, p) for p in parts]


def thr_zero_miss(score, critical) -> float:
    crit = np.asarray(critical).astype(bool)
    if not crit.any():
        return np.inf
    return float(np.min(np.asarray(score, float)[crit]))


def calibrate(kind, dev, seed, mode):
    split = dev["split"]
    if mode == "pooled":
        m = _fit(kind, dev[split == "train"], seed)
        val = dev[split == "val"]
        thr = thr_zero_miss(_score(kind, m, val), val["critical"].to_numpy())
    elif mode == "loso":
        fitrows = split.isin(["train", "val"])
        thr = np.inf
        for j in pd.unique(dev["system"]):
            own = dev["system"] == j
            mj = _fit(kind, dev[fitrows & ~own], seed)
            part = dev[own]
            thr = min(thr, thr_zero_miss(_score(kind, mj, part), part["critical"].to_numpy()))
        m = _fit(kind, dev[fitrows], seed)
    else:
        raise KeyError(mode)

    def f(parts):
        return [_score(kind, m, p) for p in parts]

    return float(thr), f


def outcome(routed, df) -> dict:
    r = np.asarray(routed).astype(bool)
    c = df["quantum_cost"].to_numpy(float)
    missed = df["critical"].to_numpy().astype(bool) & ~r
    ec_site = df["E_c_site"].to_numpy(float)
    return {"cost": float(c[r].sum() / c.sum()), "miss": int(missed.sum()),
            "max_miss": float(ec_site[missed].max()) if missed.any() else 0.0,
            "miss_energy": float(df["E_c"].to_numpy(float)[missed].sum() / df["n_sites"].to_numpy(float).sum())}


def hindsight_cost(score, df) -> float:
    s = np.asarray(score, float)
    thr = thr_zero_miss(s, df["critical"].to_numpy())
    return outcome(s >= thr, df)["cost"]


def matched_cost(score, df, eps) -> float:
    order = np.argsort(-np.asarray(score, float), kind="stable")
    c = df["quantum_cost"].to_numpy(float)[order]
    ec = df["E_c"].to_numpy(float)[order]
    # unrouted energy after routing a prefix of length k, for k = 0..N
    err = np.append(np.cumsum(ec[::-1])[::-1], 0.0) / df["n_sites"].to_numpy(float).sum()
    k = int(np.argmax(err <= eps))  # err[N] == 0, so a prefix exists for eps >= 0
    return float(c[:k].sum() / c.sum())


def boot_cost_diff(routed_a, routed_b, df, n_boot, seed) -> dict:
    a = np.asarray(routed_a).astype(float)
    b = np.asarray(routed_b).astype(float)
    c = df["quantum_cost"].to_numpy(float)
    W = cluster_bootstrap_weights(df["base_id"].to_numpy(), n_boot, seed).astype(float)
    tot = W @ c
    diff = (W @ (c * a)) / tot - (W @ (c * b)) / tot
    mean = float((c * a).sum() / c.sum() - (c * b).sum() / c.sum())
    return {"mean": mean, "lo": float(np.percentile(diff, 2.5)), "hi": float(np.percentile(diff, 97.5))}


def verdict(sp, ml) -> dict:
    safe = sorted(k for k, v in ml.items() if v["miss_all_seeds"] == 0)
    if sp["miss"] > 0:
        return {"status": "LOSS", "safe": safe, "reason": "SP missed a critical region"}
    if any(ml[k]["hi"] < 0 for k in safe):
        return {"status": "LOSS", "safe": safe, "reason": "a safe ML router is significantly cheaper"}
    if all(ml[k]["lo"] > 0 for k in safe):
        reason = "no ML router is safe" if not safe else "every safe ML router is significantly costlier"
        return {"status": "WIN", "safe": safe, "reason": reason}
    return {"status": "TIE", "safe": safe, "reason": "cost difference not significant"}
