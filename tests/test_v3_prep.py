import numpy as np

from airoq.bits.conformal import fit_bounds
from airoq.evalx3.plus import fit_plus, predict_plus
from airoq.evalx3.prep import SIGNALS, prepare3, signals
from v3_fixture import tiny_aug


def run():
    cfg, df = tiny_aug()
    tr, va, te = (df[df.split == s].reset_index(drop=True) for s in ("train", "val", "test"))
    return cfg, tr, va, te, prepare3(tr, va, te, cfg, 3)


def test_signal_formulas():
    cfg, tr, va, te, _ = run()
    n = len(te)
    c = te.quantum_cost.to_numpy(float)
    ns = te.n_sites.to_numpy(float)
    ph = {"base": np.linspace(0.1, 1.0, n), "plus": np.linspace(0.2, 2.0, n), "rmax": np.full(n, 7.0), "smat": np.full(n, 8.0)}
    pr = {"base": np.linspace(1.0, 0.1, n), "plus": np.linspace(2.0, 0.2, n)}
    ps = np.full(n, 0.5)
    s = signals(te, ph, pr, ps, 0.05)
    assert tuple(s) == SIGNALS
    assert np.allclose(s["r"], ph["base"] / c) and np.allclose(s["rp"], ph["plus"] / c) and np.allclose(s["q"], pr["base"] / c)
    assert np.allclose(s["u"], np.abs(ph["base"] - pr["base"]) / c)
    assert np.allclose(s["i"], te.spin_contamination.to_numpy(float) * ns / c)
    assert np.allclose(s["m"], te.m_mp2.to_numpy(float) / c) and np.allclose(s["g"], te.g_spread.to_numpy(float) / c)
    assert np.allclose(s["c"], te.corr_index.to_numpy(float) * ns / c) and np.allclose(s["tn"], te.t_ub.to_numpy(float) / c)
    assert np.allclose(s["k"], (ph["base"] - 0.05) / c) and np.allclose(s["rs"], ps / c)
    assert np.all(s["rmax"] == 7.0) and np.all(s["smat"] == 8.0)
    for size, key in ((3, "r3"), (4, "r4"), (5, "r5")):
        assert np.array_equal(s[key], np.where(ns == size, s["r"], -np.inf))
        assert np.array_equal(s["rp" + key[1:]], np.where(ns == size, s["rp"], -np.inf))
    assert np.array_equal(s["r6"], np.where(ns >= 6, s["r"], -np.inf))
    assert np.array_equal(s["rp6"], np.where(ns >= 6, s["rp"], -np.inf))


def test_prepare3_adds_signals_and_scores_to_the_v2_preparation():
    cfg, tr, va, te, prep = run()
    for key, part in (("val", va), ("test", te)):
        P = prep[key]
        assert tuple(P["sig"]) == SIGNALS and all(len(v) == len(part) for v in P["sig"].values())
        for name in ("CU1", "CU3", "CA2", "CA5H", "CA5R", "Oracle", "CA5H+", "CA5R+", "CAS", "CA-CONF"):
            assert P["scores"][name].shape == (len(part),)
        assert np.allclose(P["scores"]["CA5H"], P["sig"]["r"]) and np.allclose(P["scores"]["CA5H+"], P["sig"]["rp"])
        assert np.allclose(P["scores"]["CAS"], P["sig"]["rs"]) and np.array_equal(P["scores"]["CA-CONF"], P["sig"]["k"])
        assert np.allclose(P["g"]["CA5H+"], P["sig"]["rp"] * P["cost"]) and np.allclose(P["g"]["CAS"], P["sig"]["rs"] * P["cost"])
        assert np.allclose(P["g"]["CA-CONF"], P["g"]["CA5H"]) and "CA5R+" in P["g"]
    mh = fit_plus(tr, "hgb", 3)
    assert not np.allclose(prep["test"]["sig"]["rp"], predict_plus(mh, te)["plus"] / te.quantum_cost.to_numpy(float), rtol=1e-6, atol=0.0)
    q_lo = fit_bounds(predict_plus(mh, va)["base"], va.E_c.to_numpy(float), cfg["v3"]["conformal_alpha"])["q_lo"]
    assert np.allclose(prep["test"]["sig"]["k"], (predict_plus(mh, te)["base"] - q_lo) / te.quantum_cost.to_numpy(float))

