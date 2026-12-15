import numpy as np
import yaml

from airo_qs.config import load_config
from airoq.evalx3.stats_points import cell_table
from airoq.experiments.t4_dev import run_seed4
from airoq.v4.ho_core import A2, A4, core_results
from airoq.v4.ho_core import test_frame as frame_of
from v4_small import small_dev

CANDS = yaml.safe_load(open("versions/v4/configs/v4_candidates.yaml"))["candidates"]


def dev_sdp(n_bases):
    d = small_dev(n_bases)
    rng = np.random.default_rng(3)
    d["e_sdp"] = d["E_ed"] - rng.uniform(0, 0.02, len(d)) * d["n_sites"]
    return d


def test_core_results_match_runner():
    d = dev_sdp(60)
    res = run_seed4(d, load_config("versions/v3/configs/v3.yaml"), {"T4b": CANDS["T4b"]}, 20261007, return_z=True)
    te = frame_of(d)
    assert len(te) == res["Z"]["T4b"].shape[1] and "ub7" in te and "gap_clip" in te
    out = core_results(res, te, 20261007)
    assert A4 == [0.005, 0.010, 0.020, 0.030] and A2 == [0.010, 0.020]
    t1 = out["T1"]
    assert list(t1["targets"]) == A4 and t1["area"] == "T1" and "CA-ACQ4" not in t1["routers"]
    tab = cell_table([t1], min_bases=1)
    for n in ("CA5H+4", "T4b", "CAS", "CA-ALL4"):
        assert np.allclose(tab["metric"][tab["routers"].index(n)][1:3], res["route_costs"][n], atol=1e-9), n
    assert sorted(out["T4"]) == sorted(res["prices"])
    for p in res["prices"]:
        r = out["T4"][p]
        assert r["area"] == "T4" and r["name"] == p and list(r["targets"]) == A2 and "CA-ACQ4" in r["routers"]
        tp = cell_table([r], min_bases=1)
        for n in ("CA5H+4", "CA-ACQ4", "T4b", "CAS"):
            assert np.allclose(tp["metric"][tp["routers"].index(n)], res["costs"][p][n], atol=1e-9), (p, n)
