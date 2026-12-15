import numpy as np
import pandas as pd
import yaml

from airo_qs.config import load_config
from airoq.evalx.matched import cost_at_targets, curve
from airoq.experiments.t1_dev import run_seed
from airoq.experiments.t5_dev import run_seed5
from airoq.t5.objective import coupled_curve
from airo_qs.evaluation.protocol import interp_cost_at_error
from v4_small import small_dev

CANDS = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]


def test_t1_returns_decisions_consistent_with_costs():
    dev = small_dev(80)
    res = run_seed(dev, load_config("versions/v3/configs/v3.yaml"), {"F11": CANDS["F11"]}, 20261007, return_z=True)
    n_test = int((dev["split"] == "test").sum())
    te = dev[dev["split"] == "test"].reset_index(drop=True)
    assert set(res["Z"]) == set(res["costs"])
    for name in ("CA5H+4", "F11", "O1:F11"):
        Z = res["Z"][name]
        assert Z.dtype == bool and Z.shape[1] == n_test
        c = cost_at_targets(*curve(Z, te["E_c"].to_numpy(float), te["n_sites"].to_numpy(float), te["quantum_cost"].to_numpy(float)), res["targets"])
        assert np.allclose(c, res["costs"][name])
    assert "Z" not in run_seed(dev, load_config("versions/v3/configs/v3.yaml"), {"F11": CANDS["F11"]}, 20261007)


def test_t5_returns_decisions_and_test_pairs():
    r = pd.read_csv("data/processed/dataset_v4_c4dev.csv.gz")
    r = r[r["base_id"].isin(np.unique(r["base_id"])[:60])].reset_index(drop=True)
    p = pd.read_csv("data/v4/pairs_v4_c4dev.csv.gz")
    p = p[p["mat_id"].isin(set(r["mat_id"]))].reset_index(drop=True)
    res = run_seed5(r, p, 20261007, return_z=True)
    te = r[r["split"] == "test"].reset_index(drop=True)
    g = res["test_pairs"]
    assert set(g) == {"ii", "jj", "kappa"}
    for name in ("CA-NB4", "O4-cl"):
        err, cf = coupled_curve(res["Z"][name], te["E_c"].to_numpy(float), te["n_sites"].to_numpy(float), te["quantum_cost"].to_numpy(float), g["ii"], g["jj"], g["kappa"])
        c = [1.0 if np.isnan(v) else float(v) for v in (interp_cost_at_error(err, cf, t) for t in res["targets"])]
        assert np.allclose(c, res["costs"][name])
