import copy

import numpy as np
import pytest

from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airoq.experiments.dev_baseline import ROUTERS, TARGETS, aggregate, run_seed
from airoq.suite.scores import SCORE_NAMES


@pytest.fixture(scope="module")
def result():
    cfg = copy.deepcopy(load_config())
    cfg["ml"]["n_estimators"] = 20
    df = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
    return run_seed(df, cfg, 20261007, n_jobs=4)


def test_names_and_targets():
    assert TARGETS == (0.005, 0.010, 0.020, 0.030)
    assert ROUTERS == SCORE_NAMES + ("Oracle",)


def test_run_seed_shape_and_range(result):
    assert set(result) == set(ROUTERS)
    for name in ROUTERS:
        v = np.asarray(result[name])
        assert v.shape == (4,) and np.all(v > 0.0) and np.all(v <= 1.0)
        assert np.all(np.diff(v) < 0)


def test_oracle_is_the_floor_and_cost_awareness_helps(result):
    for name in SCORE_NAMES:
        assert np.all(np.asarray(result["Oracle"]) <= np.asarray(result[name]) + 0.01)
    assert np.mean(result["CA1"]) < np.mean(result["CU1"])


def test_aggregate():
    per_seed = [{"A": [0.2, 0.4], "B": [1.0, 1.0]}, {"A": [0.4, 0.8], "B": [1.0, 0.0]}]
    out = aggregate(per_seed)
    np.testing.assert_allclose(out["A"], [0.3, 0.6])
    np.testing.assert_allclose(out["B"], [1.0, 0.5])
