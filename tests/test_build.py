import copy

import numpy as np
import pytest

from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airoq.evalx.build import ROUTER_SCORES, prepare
from airoq.suite.direct import direct_score, fit_direct, predict_energy


@pytest.fixture(scope="module")
def prep():
    cfg = copy.deepcopy(load_config())
    cfg["ml"]["n_estimators"] = 20
    df = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
    tr = df[df["split"] == "train"].sample(2000, random_state=0).reset_index(drop=True)
    va = df[df["split"] == "val"].sample(600, random_state=0).reset_index(drop=True)
    te = df[df["split"] == "test"].sample(500, random_state=0).reset_index(drop=True)
    return tr, va, te, prepare(tr, va, te, cfg, seed=11, n_jobs=4)


def test_structure(prep):
    tr, va, te, P = prep
    assert ROUTER_SCORES == ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A", "CA5H", "CA5R", "Oracle")
    assert set(P) == {"val", "test"}
    for key, part in (("val", va), ("test", te)):
        D = P[key]
        assert set(D) == {"scores", "g", "i", "e_c", "n_sites", "cost", "err_w", "mat_id", "base_id", "system"}
        assert set(D["scores"]) == set(ROUTER_SCORES)
        assert set(D["g"]) == set(ROUTER_SCORES) - {"Oracle"}
        for v in list(D["scores"].values()) + list(D["g"].values()) + [D["i"], D["e_c"], D["n_sites"], D["cost"], D["err_w"]]:
            assert isinstance(v, np.ndarray) and v.shape == (len(part),) and v.dtype == np.float64
        assert len(D["mat_id"]) == len(part) and len(D["base_id"]) == len(part) and len(D["system"]) == len(part)


def test_values(prep):
    tr, va, te, P = prep
    D = P["test"]
    n = te["n_sites"].to_numpy(float)
    c = te["quantum_cost"].to_numpy(float)
    np.testing.assert_allclose(D["e_c"], te["E_c"].to_numpy(float))
    np.testing.assert_allclose(D["err_w"], te["E_c"].to_numpy(float) / n.sum())
    np.testing.assert_allclose(D["i"], te["spin_contamination"].to_numpy(float) * n / c)
    np.testing.assert_allclose(D["scores"]["Oracle"], te["E_c"].to_numpy(float) / c)
    np.testing.assert_allclose(D["scores"]["CA2"], D["g"]["CA2"] / c)
    np.testing.assert_allclose(D["scores"]["CA1"], D["g"]["CA1"] / c)
    np.testing.assert_allclose(D["g"]["CU3"], D["g"]["CA2"])
    np.testing.assert_allclose(D["g"]["CU1"], D["g"]["CA1"])
    np.testing.assert_allclose(D["scores"]["CU3"], D["g"]["CA2"])
    hgb = fit_direct(tr, "hgb", 11, 4)
    np.testing.assert_allclose(D["g"]["CA5H"], predict_energy(hgb, te))
    np.testing.assert_allclose(D["scores"]["CA5H"], direct_score(hgb, te))
    assert list(D["mat_id"]) == list(te["mat_id"])
