import copy

import numpy as np
import pytest

from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airoq.experiments.run_eval import load_run, make_settings, run_setting, save_run


@pytest.fixture(scope="module")
def df():
    return load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")


def test_make_settings(df):
    dev = df[df["split"] != "test"].reset_index(drop=True)
    test = df[df["split"] == "test"].reset_index(drop=True)
    S = make_settings(dev, test)
    systems = sorted(df["system"].unique())
    assert list(S) == ["indist"] + ["loso:" + s for s in systems] + ["shift:temperature", "shift:vacancy"]
    tr, va, te = S["indist"]
    assert len(tr) == (dev["split"] == "train").sum() and len(va) == (dev["split"] == "val").sum() and len(te) == len(test)
    tr, va, te = S["loso:" + systems[0]]
    assert (tr["system"] != systems[0]).all() and (va["system"] != systems[0]).all() and (te["system"] == systems[0]).all()
    assert (tr["split"] == "train").all() and (va["split"] == "val").all()
    assert len(te) == (test["system"] == systems[0]).sum()
    tr, va, te = S["shift:temperature"]
    assert tr["T"].max() <= 700.0 and va["T"].max() <= 700.0 and te["T"].min() >= 1100.0
    tr, va, te = S["shift:vacancy"]
    assert tr["vac_frac"].max() <= 0.02 and va["vac_frac"].max() <= 0.02 and te["vac_frac"].min() >= 0.04
    for tr, va, te in S.values():
        assert list(tr.index) == list(range(len(tr))) and list(te.index) == list(range(len(te)))


def test_run_setting_and_round_trip(df, tmp_path):
    cfg = copy.deepcopy(load_config())
    cfg["ml"]["n_estimators"] = 20
    tr = df[df["split"] == "train"].sample(1500, random_state=0).reset_index(drop=True)
    va = df[df["split"] == "val"].sample(500, random_state=0).reset_index(drop=True)
    te = df[df["split"] == "test"].sample(400, random_state=0).reset_index(drop=True)
    run = run_setting(tr, va, te, cfg, seed=5, eta=0.035, n_jobs=4, with_knapsack=False)
    assert set(run) == {"Z", "e_c", "n_sites", "cost", "base_id"}
    K = len(cfg["experiments"]["eps_grid"])
    assert {"SP", "SP-F", "CA2", "CA2-F", "CU1", "Oracle", "ABL-mono", "CA6"} <= set(run["Z"])
    for Z in run["Z"].values():
        assert Z.shape == (K, 400) and Z.dtype == bool
    np.testing.assert_allclose(run["e_c"], te["E_c"].to_numpy(float))
    np.testing.assert_allclose(run["cost"], te["quantum_cost"].to_numpy(float))
    path = tmp_path / "x" / "run.npz"
    save_run(run, path)
    back = load_run(path)
    assert set(back["Z"]) == set(run["Z"])
    np.testing.assert_array_equal(back["Z"]["SP-F"], run["Z"]["SP-F"])
    np.testing.assert_allclose(back["n_sites"], run["n_sites"])
    assert [str(b) for b in back["base_id"]] == [str(b) for b in run["base_id"]]
