import numpy as np
import yaml

from airo_qs.config import load_config
from airoq.experiments.t4_dev import PRICES, TARGETS4, run_seed4
from airoq.t4.acq4 import t4_signals
from airoq.t4.charges import tier_charges
from v4_small import small_dev

CANDS = yaml.safe_load(open("versions/v4/configs/v4_candidates.yaml"))["candidates"]


def dev_sdp(n_bases):
    d = small_dev(n_bases)
    rng = np.random.default_rng(3)
    d["e_sdp"] = d["E_ed"] - rng.uniform(0, 0.02, len(d)) * d["n_sites"]
    return d


def test_run_seed4():
    d = dev_sdp(60)
    res = run_seed4(d, load_config("versions/v3/configs/v3.yaml"), {k: CANDS[k] for k in ("T4a", "T4b", "T4c", "B1", "B7")}, 20261007, return_z=True)
    assert res["targets"] == TARGETS4 == [0.010, 0.020] and res["prices"] == PRICES == ["P_lo", "P_mid", "P_hi"]
    te = t4_signals(d)
    te = te[te["split"] == "test"].reset_index(drop=True)
    tot = te["quantum_cost"].sum()
    for p in PRICES:
        c, rd = res["costs"][p], res["reads"][p]
        for name in ("CA5H+", "CA6+", "CAS", "CU1", "CA5H+4", "CA6+4", "CA-ALL4", "CA-ACQ4", "T4a", "T4b", "T4c", "B1", "B7", "Oracle"):
            assert name in c and len(c[name]) == 2, name
        assert rd["CA-ACQ4"] == ["uhf", "mp2"] + res["acq"][p] and set(res["acq"][p]) <= {"krylov", "sdp", "qpe"}
        ch = tier_charges(te, p)
        for name in ("CA5H+4", "T4c", "CAS"):
            frac = sum(ch[t].sum() for t in rd[name]) / tot
            assert np.allclose(np.array(c[name]) - np.array(res["route_costs"][name]), frac), name
        assert res["Z_acq"][p].dtype == bool and res["Z_acq"][p].shape[1] == len(te)
    assert res["costs"]["P_lo"]["CAS"] == res["costs"]["P_hi"]["CAS"] == res["route_costs"]["CAS"]
    assert res["Z"]["T4c"].dtype == bool and res["Z"]["T4c"].shape[1] == len(te)
