import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from airo_qs.evaluation.protocol import FEATS_ALL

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