import numpy as np

from airoq.evalx3.area_eval import evaluate, pick_champion, subset, tables

CANDS = {"F1": {"class": "sp", "names": ["A", "B"]}, "F2": {"class": "sp", "names": ["A", "B", "C"]}, "H1": {"class": "hybrid", "names": ["A"]},
         "CA-MAT": {"class": "ml", "names": ["A", "S", "X", "Y"]}}
NAMES = ["Oracle", "CU3", "CA5H", "CA5H-F", "CA-MAT", "F1", "F2", "H1"]
QUAL = {"Oracle": 0.0, "CU3": 0.30, "CA5H": 0.10, "CA5H-F": 0.12, "CA-MAT": 0.04, "F1": 0.07, "F2": 0.07, "H1": 0.2}


def fake(seed, G=30, K=8, qual=QUAL):
    rng = np.random.default_rng(seed)
    atoms, e_tot, cost_tot, nreg = rng.integers(20, 40, G).astype(float), rng.uniform(0.5, 1.5, G), rng.uniform(5, 9, G), rng.integers(4, 9, G)
    lv = np.linspace(0.95, 0.05, K)[:, None]
    noise = rng.normal(0, 0.01, (K, G))
    err = np.array([(1 - lv) * e_tot + 0 * noise for _ in NAMES])
    cost = np.array([np.clip(lv ** 1.5 + qual[n] * lv * (1 - lv) + noise * (n != "Oracle"), 0, None) * cost_tot for n in NAMES])
    return {"routers": list(NAMES), "err": err.astype(np.float32), "cost": cost.astype(np.float32), "cnt": np.array([lv * nreg for _ in NAMES], np.float32),
            "atoms": atoms, "e_tot": e_tot, "cost_tot": cost_tot, "nreg": nreg, "offset": 0.0, "targets": np.array([0.01, 0.02]), "frac_targets": np.array([])}


CELLS = {"a": [fake(0), fake(1)], "b": [fake(2), fake(3)]}


def test_subset_and_tables():
    s = subset(CELLS["a"][0], ["F1", "Oracle"])
    assert s["routers"] == ["F1", "Oracle"] and s["err"].shape[0] == 2 and np.array_equal(s["cost"][0], CELLS["a"][0]["cost"][5]) and s["atoms"] is CELLS["a"][0]["atoms"]
    names, metric, void = tables(CELLS, "concat")
    assert names == NAMES and metric.shape == (8, 4) and void.shape == (4,)
    assert tables(CELLS, "mean")[1].shape == (8, 2)


def test_pick_champion_prefers_fewer_parameters_on_ties():
    names, metric, void = tables(CELLS, "concat")
    assert pick_champion(names, metric, void, CANDS, "hybrid") == "H1"
    m = metric.copy()
    m[names.index("F2")] = m[names.index("F1")] + 1e-5
    assert pick_champion(names, m, void, CANDS, "sp") == "F1"
    m[names.index("F2")] = m[names.index("F1")] - 1e-5
    assert pick_champion(names, m, void, CANDS, "sp") == "F1"
    m[names.index("F2")] = m[names.index("F1")] * 0.9
    assert pick_champion(names, m, void, CANDS, "sp") == "F2"
    assert pick_champion(["Oracle", "CA5H"], metric[:2], void, CANDS, "sp") is None


def test_evaluate_uses_the_strongest_ml_router_within_the_parameter_cap():
    out = evaluate(CELLS, "concat", "F1", CANDS, n_boot=300, boot_seed=1)
    assert out["champion"] == "F1" and out["k"] == 2 and out["ml_star"] == "CA5H" and out["cu_star"] == "CU3"
    assert out["verdict"]["points"] == 4 and out["verdict"]["wins"] == 4 and out["verdict"]["claim"] is True and out["verdict"]["hi"] < 0
    assert len(out["d"]) == 4 and np.all(np.array(out["d"]) < 0) and len(out["champion_metric"]) == 4 and len(out["oracle_metric"]) == 4
    big = evaluate(CELLS, "concat", "F2", dict(CANDS, F2={"class": "sp", "names": list("ABCD")}), n_boot=300, boot_seed=1)
    assert big["k"] == 4 and big["ml_star"] == "CA-MAT" and big["verdict"]["loss"] is True and big["verdict"]["claim"] is False
    mean = evaluate(CELLS, "mean", "H1", CANDS, n_boot=200, boot_seed=1)
    assert mean["verdict"]["points"] == 2 and mean["ml_star"] == "CA5H" and mean["verdict"]["loss"] is True
    again = evaluate(CELLS, "concat", "F1", CANDS, n_boot=300, boot_seed=1)
    assert again["verdict"]["stat"] == out["verdict"]["stat"] and again["verdict"]["lo"] == out["verdict"]["lo"]


def test_mean_mode_ignores_void_cells_in_estimate_and_bootstrap():
    hidden = {"a": CELLS["a"], "b": [dict(r, err_min=1.0) for r in CELLS["b"]]}
    both = evaluate(hidden, "mean", "F1", CANDS, n_boot=200, boot_seed=1)
    alone = evaluate({"a": CELLS["a"]}, "mean", "F1", CANDS, n_boot=200, boot_seed=1)
    assert np.allclose(both["d"], alone["d"]) and both["void"] == [False, False]
    assert np.isclose(both["verdict"]["lo"], alone["verdict"]["lo"]) and np.isclose(both["verdict"]["hi"], alone["verdict"]["hi"])

