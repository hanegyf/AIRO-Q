import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from airoq.suite.direct import direct_features

NEWF = ["t_ub", "m_mp2", "g_count", "g_spread"]

def fit_reg(df, feats, kind, seed, n_jobs=1):
    if kind == "hgb":
        model = HistGradientBoostingRegressor(max_iter=600, learning_rate=0.05, random_state=seed)
    elif kind == "rf":
        model = RandomForestRegressor(n_estimators=300, min_samples_leaf=3, max_features=0.5, n_jobs=n_jobs, random_state=seed)
    else:
        raise KeyError(f"Unknown model kind: {kind}")

    X = df[feats].to_numpy(dtype=np.float64)
    y = df["E_c"].to_numpy(dtype=np.float64)
    model.fit(X, y)
    return model

def predict_reg(model, df, feats) -> np.ndarray:
    return np.clip(model.predict(df[feats].to_numpy(dtype=np.float64)), 1e-6, None)

def oof_predict(df, feats, kind, seed, n_folds=3) -> np.ndarray:
    out = np.empty(len(df))
    bases = np.unique(df["base_id"])
    np.random.default_rng(seed).shuffle(bases)

    for part in np.array_split(bases, min(n_folds, len(bases))):
        test = df["base_id"].isin(part).to_numpy()
        out[test] = predict_reg(fit_reg(df[~test], feats, kind, seed), df[test], feats)

    return out

def material_agg(df, pred) -> dict:
    import pandas as pd
    mat = df["mat_id"].to_numpy()
    pred = np.asarray(pred, float)
    ratio = pd.Series(pred / df["quantum_cost"].to_numpy(float))
    p = pd.Series(pred)
    n = pd.Series(df["n_sites"].to_numpy(float))
    rmax = ratio.groupby(mat).transform("max").to_numpy()
    smat = (p.groupby(mat).transform("sum") / n.groupby(mat).transform("sum")).to_numpy()
    return {"rmax": rmax, "smat": smat}

def fit_plus(train, kind, seed, n_jobs=1, extra=None) -> dict:
    extra = {} if extra is None else extra
    feats = direct_features()
    plus_feats = feats + NEWF + ["rmax", "smat"] + sorted(extra)
    base = fit_reg(train, feats, kind, seed, n_jobs)
    agg = material_agg(train, oof_predict(train, feats, kind, seed))
    plus = fit_reg(train.assign(**agg, **extra), plus_feats, kind, seed, n_jobs)
    return {"base": base, "plus": plus, "feats": feats, "plus_feats": plus_feats}

def predict_plus(models, df, extra=None) -> dict:
    extra = {} if extra is None else extra
    base = predict_reg(models["base"], df, models["feats"])
    agg = material_agg(df, base)
    plus = predict_reg(models["plus"], df.assign(**agg, **extra), models["plus_feats"])
    return {"base": base, "plus": plus, "rmax": agg["rmax"], "smat": agg["smat"]}
