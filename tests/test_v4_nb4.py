import numpy as np
import pandas as pd

from airoq.t5.nb4 import fit_kappa, nb_gain_model, nb_gain_predict, neighbour_aggregates, pair_features, predict_kappa
from airoq.suite.direct import direct_features


def test_neighbour_aggregates():
    nb = [[1, 2], [0], [0], []]
    v = np.array([1.0, 2.0, 4.0, 8.0])
    A = neighbour_aggregates(v, nb)
    assert A.shape == (4, 3)
    assert np.allclose(A, [[6.0, 4.0, 3.0], [1.0, 1.0, 1.0], [1.0, 1.0, 1.0], [0.0, 0.0, 0.0]])


def small():
    df = pd.read_csv("data/processed/dataset_v4_c4dev.csv.gz")
    return df[df["base_id"].isin(np.unique(df["base_id"])[:40])].reset_index(drop=True)


def test_gain_model_and_pair_features():
    df = small()
    n = len(df)
    nb = [[(i + 1) % n] for i in range(n)]
    p = df["E_c"].to_numpy(float) * 0.9
    m = nb_gain_model(df, nb, p, 20261007)
    g = nb_gain_predict(m, df, nb, p)
    assert g.shape == (n,) and (g >= 0).all() and np.corrcoef(g, df["E_c"])[0, 1] > 0.8
    ii, jj = np.arange(n - 1), np.arange(1, n)
    Xp = pair_features(df, p, ii, jj)
    F = len(direct_features())
    assert Xp.shape == (n - 1, 2 * F + 2)
    assert np.allclose(Xp[:, -2], p[ii]) and np.allclose(Xp[:, -1], p[jj])
    k = np.abs(p[ii] - p[jj])
    km = fit_kappa(Xp, k, 20261007)
    kh = predict_kappa(km, Xp)
    assert kh.shape == (n - 1,) and (kh >= 0).all() and np.corrcoef(kh, k)[0, 1] > 0.8
