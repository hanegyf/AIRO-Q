import numpy as np

from airoq.t4.acq4 import FREE4, T_SDP, TIER_FEATS, TIERS_ACQ, acq_select, reads_of, t4_signals
from airoq.t4.charges import TIERS
from airoq.v4.ml4 import add_v4, fit_predict_plus4
from v4_small import small_dev


def dev_sdp(n_bases):
    d = small_dev(n_bases)
    rng = np.random.default_rng(3)
    d["e_sdp"] = d["E_ed"] - rng.uniform(0, 0.02, len(d)) * d["n_sites"]
    return add_v4(t4_signals(d))


def test_signals():
    d = dev_sdp(20)
    n = d["n_sites"].to_numpy(float)
    assert np.allclose(d["k6"], (d["E_uhf"] - d["e_k"]) / (0.07 * n))
    assert np.allclose(d["ub7"], (d["E_uhf"] - d["e_sdp"] + 1e-4 * n) / (0.07 * n))
    assert np.allclose(d["sdp_time"], [T_SDP[int(k)] for k in n])
    c = d["quantum_cost"].to_numpy(float)
    lb, ub = np.clip(d["E_uhf"] - d["e_k"], 0, None) / c, np.clip(d["E_uhf"] - d["e_sdp"], 0, None) / c
    assert np.allclose(d["lb"], lb) and np.allclose(d["ub"], ub) and np.allclose(d["mid"], (lb + ub) / 2)
    assert np.allclose(d["lb_raw"], lb * c) and np.allclose(d["ub_raw"], ub * c) and np.allclose(d["mid_raw"], (lb + ub) * c / 2)
    assert T_SDP == {3: 1.504, 4: 0.675, 5: 7.108, 6: 42.021}


def test_reads():
    assert reads_of("CAS") == [] and reads_of("CU1") == [] and reads_of("Oracle") == []
    assert reads_of("CA5H") == ["uhf", "mp2"] and reads_of("CA5H+-F") == ["uhf", "mp2"] and reads_of("F11") == ["uhf", "mp2"]
    assert reads_of("T4c") == ["uhf", "mp2", "krylov", "sdp"] and reads_of("CA-ALL4") == TIERS
    assert TIERS_ACQ == ["krylov", "sdp", "qpe"]
    assert TIER_FEATS["krylov"] == ["k_gain", "k_sigma2", "k6", "lb", "lb_raw"] and TIER_FEATS["sdp"] == ["ub7", "ub", "mid", "ub_raw", "mid_raw"]


def test_acq_select_extremes():
    d = dev_sdp(60)
    tr, va, te = (d[d["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    big = {t: np.full(len(va), 1e9) for t in TIERS}
    cache = {}
    tiers, sv, st = acq_select(tr, va, te, 1, big, cache=cache)
    assert tiers == [] and () in cache
    p = fit_predict_plus4(tr, va, te, 1, feats4=FREE4)
    assert np.allclose(sv, p["val"] / va["quantum_cost"].to_numpy(float)) and np.allclose(st, p["test"] / te["quantum_cost"].to_numpy(float))
    neg = {t: np.full(len(va), -1e9) for t in TIERS}
    tiers2, sv2, st2 = acq_select(tr, va, te, 1, neg, cache=cache)
    assert tiers2 == ["krylov", "sdp", "qpe"] and ("krylov", "sdp", "qpe") in cache
    assert sv2.shape == (len(va),) and st2.shape == (len(te),)
