import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from airoq.suite.direct import direct_features

def neighbour_aggregates(v, nb) -> np.ndarray:
    # v = np.asarray(v, float); rows [sum, max, mean] of v over nb[i], or [0, 0, 0] when nb[i] is empty; return shape (len(nb), 3)
    v = np.asarray(v, float)
    result = np.zeros((len(nb), 3))
    for i, neighbors in enumerate(nb):
        if len(neighbors) > 0:
            neighbor_values = v[neighbors]
            result[i] = [np.sum(neighbor_values), np.max(neighbor_values), np.mean(neighbor_values)]
    return result

def _gain_X(part, nb, p):
    # return np.column_stack([part[direct_features()].to_numpy(float), np.asarray(p, float), neighbour_aggregates(p, nb)])
    return np.column_stack([part[direct_features()].to_numpy(float), np.asarray(p, float), neighbour_aggregates(p, nb)])

def nb_gain_model(train, nb, p, seed):
    # return HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, random_state=seed).fit(_gain_X(train, nb, p), train["E_c"].to_numpy(float))
    return HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, random_state=seed).fit(_gain_X(train, nb, p), train["E_c"].to_numpy(float))

def nb_gain_predict(model, part, nb, p) -> np.ndarray:
    # return np.clip(model.predict(_gain_X(part, nb, p)), 0.0, None)
    return np.clip(model.predict(_gain_X(part, nb, p)), 0.0, None)

def pair_features(part, p, ii, jj) -> np.ndarray:
    # X = part[direct_features()].to_numpy(float); p = np.asarray(p, float)
    # return np.column_stack([X[ii] + X[jj], np.abs(X[ii] - X[jj]), p[ii], p[jj]])
    X = part[direct_features()].to_numpy(float)
    p = np.asarray(p, float)
    return np.column_stack([X[ii] + X[jj], np.abs(X[ii] - X[jj]), p[ii], p[jj]])

def fit_kappa(Xp, kappa, seed):
    # return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=seed).fit(Xp, np.asarray(kappa, float))
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=seed).fit(Xp, np.asarray(kappa, float))

def predict_kappa(model, Xp) -> np.ndarray:
    # return np.clip(model.predict(Xp), 0.0, None)
    return np.clip(model.predict(Xp), 0.0, None)