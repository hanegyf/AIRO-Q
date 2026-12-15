import numpy as np

from airoq.v4.verdict4 import evaluate4, is_ml4, n_params4, t2_points, t3_price

CANDS = {"SPX": {"class": "sp", "names": ["a", "b", "c"]}}
BASE = {"SPX": 0.9, "CA5H+4": 1.0, "CA6+4": 0.95, "ML-k3": 1.1, "ML-k1": 1.2, "Oracle": 0.5}


def res(seed, scales, G=40):
    rng = np.random.default_rng(seed)
    atoms = rng.integers(3, 7, G).astype(float)
    cost_tot = rng.uniform(50, 150, G)
    nreg = rng.integers(5, 10, G).astype(float)
    e_frac = np.array([0.04, 0.02, 0.01, 0.005, 0.0])
    f = np.array([0.1, 0.3, 0.5, 0.7, 1.0])
    noise = rng.uniform(0.97, 1.03, (5, G))
    err = np.stack([np.outer(e_frac, atoms) * noise for _ in scales])
    cost = np.stack([np.outer(np.minimum(f * s, 1.0), cost_tot) * noise for s in scales.values()])
    cnt = np.stack([np.outer(f, nreg) for _ in scales])
    return {"routers": list(scales), "targets": [0.005, 0.01, 0.02, 0.03], "frac_targets": [], "offset": 0.0, "atoms": atoms,
            "err": err, "cost": cost, "cnt": cnt, "cost_tot": cost_tot, "e_tot": 0.05 * atoms, "nreg": nreg, "seed": seed}


def cells(scales):
    return {"core": [res(1, scales), res(2, scales)]}


def test_params_and_membership():
    assert n_params4("CA6+4", CANDS) == 4
    assert n_params4("CA5H+4", CANDS) == 1
    assert n_params4("CA5H+4-F", CANDS) == 2
    assert n_params4("SPX", CANDS) == 3
    assert is_ml4("CA5H+4", CANDS) and is_ml4("ML-k3", CANDS) and is_ml4("ML-tree-b2", CANDS)
    assert not is_ml4("SPX", CANDS) and not is_ml4("Oracle", CANDS)


def test_evaluate4_caps_ml_star_and_wins():
    e = evaluate4(cells(BASE), "SPX", CANDS, 200, 7)
    assert e["k"] == 3 and e["ml_star"] == "CA5H+4" and e["cu_star"] is None
    v = e["verdict"]
    assert v["wins"] == 4 and v["claim"] and -0.13 < v["stat"] < -0.07
    assert e["boot"].shape == (200, 4)
    assert len(e["oracle_metric"]) == 4
    e2 = evaluate4(cells(BASE), "SPX", CANDS, 200, 7, k_cap=10 ** 9)
    assert e2["ml_star"] == "CA6+4"


def test_t3_price_uncapped():
    t = t3_price(cells(BASE), "SPX", CANDS, 200, 7)
    assert t["ml_star"] == "CA6+4"
    assert -0.08 < t["pi"] < -0.03 and t["upper95"] < 0.015 and t["p"] <= 0.01 and t["supported"]
    assert len(t["pi_all"]) == 4
    worse = dict(BASE, SPX=1.05)
    t2 = t3_price(cells(worse), "SPX", CANDS, 200, 7)
    assert t2["pi"] > 0.05 and not t2["supported"] and t2["p"] > 0.5


def test_t2_point_rule():
    Q = {"SPX": [3] * 4, "ML-k3": [3] * 4, "ML-k1": [1] * 4, "CA5H+4": [20] * 4}
    r = t2_points(cells(BASE), "SPX", ["ML-k3", "ML-k1", "CA5H+4"], Q, 200, 7)
    assert r["won"] == [True] * 4 and r["wins"] == 4 and r["claim"] and not r["loss"]
    assert r["p_area"] <= 0.01 and len(r["p_point"]) == 4
    cheap = dict(BASE, **{"ML-k3": 0.8})
    r2 = t2_points(cells(cheap), "SPX", ["ML-k3", "ML-k1", "CA5H+4"], Q, 200, 7)
    assert r2["wins"] == 0 and not r2["claim"] and r2["loss"] and r2["p_area"] == 1.0
    Q0 = dict(Q, SPX=[0] * 4)
    r3 = t2_points(cells(cheap), "SPX", ["ML-k3", "ML-k1", "CA5H+4"], Q0, 200, 7)
    assert r3["won"] == [True] * 4 and r3["p_point"] == [0.0] * 4 and r3["p_area"] == 0.0


def test_t2_rival_tolerance():
    Q = {"SPX": [1 - 1e-9] * 4, "ML-k1": [1.0] * 4}
    r = t2_points(cells(dict(BASE, **{"ML-k1": 0.8})), "SPX", ["ML-k1"], Q, 100, 7)
    assert r["wins"] == 0 and r["loss"]


def test_t3_ml_star_at_the_point():
    sc = dict(BASE, **{"CA-X": np.array([1.3, 1.3, 0.8, 1.3, 1.3])})
    assert evaluate4(cells(sc), "SPX", CANDS, 100, 7, k_cap=10 ** 9)["ml_star"] == "CA6+4"
    t = t3_price(cells(sc), "SPX", CANDS, 100, 7)
    assert t["ml_star"] == "CA-X" and t["pi"] > 0.05 and not t["supported"]
