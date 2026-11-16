import numpy as np

from airoq.evalx3.risk import boot_risk, op_index, risk_metric, risk_points

EPS = np.array([0.005, 0.01, 0.02, 0.03])


def fake(seed, B=40):
    rng = np.random.default_rng(seed)
    batoms = rng.integers(400, 600, B).astype(float)
    bcost_tot = rng.uniform(80, 120, B)
    berr, bcost = [], []
    for bias in (0.8, 1.2):
        e = np.array([bias * t * batoms * rng.uniform(0.6, 1.4, B) for t in EPS])
        berr.append(e)
        bcost.append(np.array([(0.9 - 10 * t) * bcost_tot for t in EPS]))
    return {"routers": ["A", "B"], "eps": EPS, "offset": 0.0, "berr": np.array(berr, np.float32), "bcost": np.array(bcost, np.float32), "batoms": batoms, "bcost_tot": bcost_tot}


def test_op_index_is_the_largest_eps_not_above_the_target():
    assert [op_index(EPS, t) for t in (0.005, 0.0099, 0.01, 0.025, 0.5, 0.001)] == [0, 0, 1, 2, 3, 0]


def test_risk_points_cost_and_miss_rate():
    res = fake(0)
    cost, miss = risk_points(res, "B", [0.01, 0.02], 1.10)
    k = 1
    blk = res["berr"][1, k] / res["batoms"]
    assert np.isclose(cost[0], res["bcost"][1, k].sum() / res["bcost_tot"].sum()) and np.isclose(miss[0], np.mean(blk > 0.011))
    assert miss[0] > risk_points(res, "A", [0.01, 0.02], 1.10)[1][0]
    off = dict(res, offset=0.004)
    assert risk_points(off, "A", [0.01], 1.10)[1][0] >= risk_points(res, "A", [0.01], 1.10)[1][0]
    w = np.zeros(40)
    w[:5] = 2.0
    cw, mw = risk_points(res, "B", [0.01], 1.10, w)
    assert np.isclose(cw[0], res["bcost"][1, k][:5].sum() / res["bcost_tot"][:5].sum()) and np.isclose(mw[0], np.mean(blk[:5] > 0.011))


def test_risk_metric_and_bootstrap():
    rs = [fake(0), fake(1)]
    m0 = risk_metric(rs, "A", [0.01, 0.02], 0.0, 1.10)
    m1 = risk_metric(rs, "A", [0.01, 0.02], 0.5, 1.10)
    c = np.mean([risk_points(r, "A", [0.01, 0.02], 1.10)[0] for r in rs], axis=0)
    ms = np.mean([risk_points(r, "A", [0.01, 0.02], 1.10)[1] for r in rs], axis=0)
    assert np.allclose(m0, c) and np.allclose(m1, c + 0.5 * ms)
    d = boot_risk(rs, "B", "A", [0.01, 0.02], 0.5, 1.10, 300, 3)
    assert d.shape == (300, 2) and np.allclose(boot_risk(rs, "A", "A", [0.01, 0.02], 0.5, 1.10, 50, 3), 0.0)
    assert d.mean() > 0 and np.array_equal(d, boot_risk(rs, "B", "A", [0.01, 0.02], 0.5, 1.10, 300, 3))
    assert abs(d.mean(axis=0)[0] - (risk_metric(rs, "B", [0.01, 0.02], 0.5, 1.10) - m1)[0]) < 0.05

