import numpy as np

from airo_qs.evaluation.protocol import interp_cost_at_error
from airoq.evalx3.stats_points import boot_points, boot_weights, cell_table, curves, point_metrics


def fake(seed, G=12, K=6, shift=0.0):
    rng = np.random.default_rng(seed)
    atoms = rng.integers(20, 40, G).astype(float)
    e_tot = rng.uniform(0.5, 1.5, G)
    cost_tot = rng.uniform(5, 9, G)
    nreg = rng.integers(4, 9, G)
    lv = np.linspace(0.9, 0.1, K)
    err, cost, cnt = [], [], []
    for r, q in enumerate((0.0, 0.08 + shift, 0.2)):
        route = np.clip(lv[:, None] + q + rng.normal(0, 0.02, (K, G)), 0, 1)
        err.append((1 - route) * e_tot)
        cost.append(route ** (1.0 + 0.3 * r) * cost_tot if r else route ** 1.6 * cost_tot)
        cnt.append(route * nreg)
    return {"routers": ["Oracle", "A", "B"], "err": np.array(err, np.float32), "cost": np.array(cost, np.float32), "cnt": np.array(cnt, np.float32),
            "atoms": atoms, "e_tot": e_tot, "cost_tot": cost_tot, "nreg": nreg, "offset": 0.001, "eps": lv,
            "targets": np.array([0.012, 0.02, 1e-9]), "frac_targets": np.array([0.3])}


def test_curves_with_and_without_weights():
    res = fake(0)
    err, cost, frac = curves(res)
    assert err.shape == (3, 6)
    assert np.allclose(err[1], 0.001 + res["err"][1].sum(axis=1) / res["atoms"].sum())
    assert np.allclose(cost[2], res["cost"][2].sum(axis=1) / res["cost_tot"].sum()) and np.allclose(frac[0], res["cnt"][0].sum(axis=1) / res["nreg"].sum())
    w = np.arange(12.0)
    err_w, cost_w, _ = curves(res, w)
    assert np.allclose(err_w[1], 0.001 + res["err"][1] @ w / (res["atoms"] @ w)) and np.allclose(cost_w[1], res["cost"][1] @ w / (res["cost_tot"] @ w))


def test_point_metrics_and_void_points():
    res = fake(0)
    m, void = point_metrics(res)
    err, cost, frac = curves(res)
    assert m.shape == (3, 4) and void.tolist() == [False, False, True, False]
    assert np.isclose(m[1, 0], interp_cost_at_error(err[1], cost[1], 0.012)) and np.isclose(m[2, 1], interp_cost_at_error(err[2], cost[2], 0.02))
    assert np.all(m[:, 2] == 1.0)
    assert np.isclose(m[1, 3], interp_cost_at_error(frac[1], err[1], 0.3))
    low = dict(res, frac_targets=np.array([1e-9]))
    m2, void2 = point_metrics(low)
    assert np.allclose(m2[:, 3], 0.001 + res["e_tot"].sum() / res["atoms"].sum()) and bool(void2[3]) is False


def test_cell_table_averages_seeds():
    rs = [fake(0), fake(1), fake(2)]
    t = cell_table(rs, min_bases=5)
    assert cell_table(rs)["void"].all() and cell_table(rs, 12)["void"].tolist() == [False, False, True, False]
    assert t["routers"] == ["Oracle", "A", "B"] and t["per_seed"].shape == (3, 3, 4)
    assert np.allclose(t["metric"], t["per_seed"].mean(axis=0)) and t["void"].tolist() == [False, False, True, False]


def test_bootstrap_is_paired_and_seed_averaged():
    rs = [fake(0), fake(1)]
    W = boot_weights(12, 200, 5)
    assert W.shape == (200, 12) and np.all(W.sum(axis=1) == 12) and np.array_equal(W, boot_weights(12, 200, 5))
    d = boot_points(rs, "A", "B", W)
    assert d.shape == (200, 4)
    one = np.mean([point_metrics(r, W[7])[0][1] - point_metrics(r, W[7])[0][2] for r in rs], axis=0)
    assert np.allclose(d[7], one)
    assert np.allclose(boot_points(rs, "A", "A", W), 0.0)


def test_void_comes_from_the_lowest_reachable_error_when_it_is_stored():
    res = dict(fake(0), err_min=0.015)
    assert point_metrics(res)[1].tolist() == [True, False, True, False]
    assert point_metrics(dict(res, err_min=0.0))[1].tolist() == [False, False, False, False]

