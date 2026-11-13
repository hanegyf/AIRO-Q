import numpy as np
import pytest
from scipy.stats import spearmanr

from airo_qs.config import ROOT
from airo_qs.data.dataset import load_dataset
from airo_qs.evaluation.protocol import FEATS_ALL
from airoq.suite.direct import DIRECT_KINDS, direct_features, direct_score, fit_direct, predict_energy


@pytest.fixture(scope="module")
def data():
    df = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
    tr = df[df["split"] == "train"].sample(2500, random_state=0).reset_index(drop=True)
    va = df[df["split"] == "val"].sample(800, random_state=0).reset_index(drop=True)
    return tr, va


def test_constants():
    assert DIRECT_KINDS == ("hgb", "rf")
    assert direct_features() == FEATS_ALL + ["quantum_cost"]


@pytest.mark.parametrize("kind", ["hgb", "rf"])
def test_fit_predict(data, kind):
    tr, va = data
    m = fit_direct(tr, kind, seed=3, n_jobs=4)
    e = predict_energy(m, va)
    assert isinstance(e, np.ndarray) and e.shape == (len(va),) and e.dtype == np.float64
    assert np.all(e >= 1e-6)
    assert spearmanr(e, va["E_c"]).statistic > 0.8
    np.testing.assert_allclose(direct_score(m, va), e / va["quantum_cost"].to_numpy(float))
    m2 = fit_direct(tr, kind, seed=3, n_jobs=4)
    np.testing.assert_allclose(predict_energy(m2, va), e)


def test_unknown_kind(data):
    with pytest.raises(KeyError):
        fit_direct(data[0], "xgb", seed=0)
