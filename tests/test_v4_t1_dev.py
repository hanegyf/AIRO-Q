import numpy as np
import yaml

from airo_qs.config import load_config
from airoq.experiments.t1_dev import run_seed
from v4_small import small_dev

CANDS = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]


def test_run_seed_routers_and_costs():
    cfg = load_config("versions/v3/configs/v3.yaml")
    cands = {k: CANDS[k] for k in ("F0", "F11")}
    res = run_seed(small_dev(80), cfg, cands, 20261007)
    assert res["targets"] == [0.005, 0.01, 0.02, 0.03] and res["seed"] == 20261007
    costs = res["costs"]
    for name in ("CA5H+", "CA6+", "CU1", "Oracle", "CA5H+4", "CA6+4", "F0", "F11", "O1:F0", "O1:F11"):
        assert name in costs, name
        c = np.asarray(costs[name])
        assert c.shape == (4,) and np.all((c >= 0) & (c <= 1.0))
    assert np.mean(costs["Oracle"]) <= np.mean(costs["CU1"])
    assert all(isinstance(v, list) for v in costs.values())
