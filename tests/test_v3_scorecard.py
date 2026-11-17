import numpy as np

from airoq.evalx3.risk import risk_metric
from airoq.evalx3.stats_points import cell_table, curves
from airoq.experiments.scorecard_v3 import area_extras, business, mean_curve, query_table, recommend, risk_area, to_markdown

NAMES = ["Oracle", "CU3", "CA5H", "F1"]
QUAL = {"Oracle": 0.0, "CU3": 0.30, "CA5H": 0.10, "F1": 0.05}
EPS = np.array([0.005, 0.01, 0.02, 0.03])
V3 = {"penalties": [0, 1000], "exec_price": [1e-5, 1e-4, 1e-3], "cpu_price": [0.02, 0.05, 0.2], "miss_factor": 1.1, "routed_fractions": [0.01, 0.04]}


def fake(seed, G=30, B=12):
    rng = np.random.default_rng(seed)
    atoms, e_tot, cost_tot, nreg = rng.integers(20, 40, G).astype(float), rng.uniform(0.5, 1.5, G), rng.uniform(5e7, 9e7, G), rng.integers(4, 9, G)
    lv = (1 - EPS / 0.04)[:, None]
    err = np.array([(1 - lv) * e_tot for _ in NAMES])
    cost = np.array([(lv ** 1.5 + QUAL[n] * lv * (1 - lv)) * cost_tot for n in NAMES])
    batoms, btot = np.full(B, atoms.sum() / B), np.full(B, cost_tot.sum() / B)
    berr = np.array([[t * batoms * rng.uniform(0.7, 1.3 + QUAL[n], B) for t in EPS] for n in NAMES])
    bcost = np.array([[cost[i, k].sum() / B * np.ones(B) for k in range(4)] for i in range(4)])
    return {"routers": list(NAMES), "eps": EPS, "err": err, "cost": cost, "cnt": np.array([lv * nreg for _ in NAMES]), "atoms": atoms, "e_tot": e_tot,
            "cost_tot": cost_tot, "nreg": nreg, "offset": 0.0, "targets": np.array([0.01, 0.02]), "frac_targets": np.array([]), "berr": berr, "bcost": bcost,
            "batoms": batoms, "bcost_tot": btot}


CELLS = {"core": [fake(0), fake(1)]}
TWO = {"a": [fake(0), fake(1)], "b": [fake(2), fake(3)]}
ENTRY = {"champion": "F1", "ml_star": "CA5H", "cu_star": "CU3", "k": 2, "status": "WIN", "void": [False, False],
         "champion_metric": [0.50, 0.30], "ml_metric": [0.52, 0.31], "cu_metric": [0.60, 0.40], "oracle_metric": [0.48, 0.29], "verdict": {"stat": -0.035}}


def test_area_extras():
    x = area_extras(ENTRY, CELLS)
    assert np.isclose(x["gap_closed_champion"], np.mean([(0.6 - 0.5) / (0.6 - 0.48), (0.4 - 0.3) / (0.4 - 0.29)]))
    assert np.isclose(x["gap_closed_ml"], np.mean([(0.6 - 0.52) / 0.12, (0.4 - 0.31) / 0.11])) and np.isclose(x["regret_champion"], 0.015)
    t = cell_table(CELLS["core"])
    assert np.isclose(x["seed_sd_champion"], t["per_seed"][:, 3, :].std(axis=0).mean()) and x["seed_sd_ml"] >= 0.0


def test_risk_area_per_penalty_uses_all_cells_and_the_best_ml_for_risk():
    from airoq.evalx3.risk import boot_risk
    out = risk_area(TWO, "F1", ["CA5H", "CU3"], V3, 1e-4, n_boot=200, seed=1)
    assert [r["penalty"] for r in out] == [0, 1000]
    unit = 1e-4 * np.mean([np.mean(r["bcost_tot"]) for rs in TWO.values() for r in rs])
    r = out[1]
    assert np.isclose(r["lam"], 1000 / unit) and r["ml_star"] == "CA5H" and out[0]["ml_star"] == "CA5H"
    rc = np.array([risk_metric(TWO[c], "F1", [0.01, 0.02], r["lam"], 1.1) for c in ("a", "b")])
    rm = np.array([risk_metric(TWO[c], "CA5H", [0.01, 0.02], r["lam"], 1.1) for c in ("a", "b")])
    assert np.allclose(r["champion_risk"], rc.mean(axis=0)) and np.allclose(r["ml_risk"], rm.mean(axis=0))
    v = r["verdict"]
    assert np.isclose(v["stat"], np.mean((rc - rm).mean(axis=0) / rm.mean(axis=0))) and v["points"] == 2
    boot = np.mean([boot_risk(TWO[c], "F1", "CA5H", [0.01, 0.02], r["lam"], 1.1, 200, 1) for c in ("a", "b")], axis=0)
    assert np.isclose(v["lo"], np.percentile((boot / rm.mean(axis=0)).mean(axis=1), 2.5)) and isinstance(v["point_lo"], list)
    assert out[0]["verdict"]["wins"] == 2 and out[0]["verdict"]["claim"] is True
    assert risk_area(TWO, "CA5H", ["F1", "CU3"], V3, 1e-4, 50, 1)[0]["ml_star"] == "F1"
    half = risk_area(TWO, "F1", ["CA5H"], V3, 1e-4, 50, 1, void=[True, False])[0]["verdict"]
    assert half["points"] == 1 and risk_area(TWO, "F1", ["CA5H"], V3, 1e-4, 50, 1, void=[True, True])[0]["verdict"]["void"] is True


def test_query_table_and_recommend():
    q = query_table([0.01, 0.04], 3)
    assert q[0]["verdict"] == "lower" and query_table([0.5], 3)[0]["verdict"] == "higher" and np.isclose(q[0]["quantum_champion"], np.pi / 2 * 0.1 * 6) and np.isclose(q[1]["quantum_single_score"], np.pi / 2 * 0.2 * 2) and q[0]["classical_ml"] == 1.0
    assert recommend(ENTRY)[0] == "F1" and recommend(dict(ENTRY, status="LOSS"))[0] == "CA5H"
    assert recommend(dict(ENTRY, status="TIE", k=2))[0] == "CA5H" and recommend(dict(ENTRY, status="VOID"))[0] == "CA5H"
    assert all(isinstance(recommend(dict(ENTRY, status=s))[1], str) for s in ("WIN", "TIE", "LOSS", "VOID"))


def test_business_and_curves_and_markdown():
    b = business(ENTRY, CELLS, V3)
    per_region = np.mean([r["cost_tot"].sum() / r["nreg"].sum() for r in CELLS["core"]])
    assert np.isclose(b["executions_per_region"], per_region) and len(b["rows"]) == 3
    row = b["rows"][1]
    assert row["exec_price"] == 1e-4 and np.isclose(row["route_all_per_1e6_regions"], per_region * 1e6 * 1e-4)
    assert np.isclose(row["champion_per_1e6_regions"], 0.4 * per_region * 1e6 * 1e-4) and np.isclose(row["ml_per_1e6_regions"], 0.415 * per_region * 1e6 * 1e-4)
    assert np.isclose(row["saving_vs_ml_per_1e6_regions"], 0.015 * per_region * 1e6 * 1e-4)
    e, c = mean_curve(CELLS["core"], "F1")
    assert np.allclose(e, np.mean([curves(r)[0][3] for r in CELLS["core"]], axis=0)) and np.allclose(c, np.mean([curves(r)[1][3] for r in CELLS["core"]], axis=0))
    card = {"areas": {"S1": {"sp": {"entry": ENTRY, "extras": area_extras(ENTRY, CELLS), "recommend": recommend(ENTRY)}}}, "risk": {"S1": {"sp": [dict(r, status="TIE", p_holm=None) for r in risk_area(CELLS, "F1", ["CA5H"], V3, 1e-4, 100, 1)]}},
            "query": query_table([0.01, 0.04], 3), "business": {"S1": {"sp": b}}}
    md = to_markdown(card)
    assert "| S1 | sp | F1 |" in md and "projection" in md.lower() and "exact diagonalisation" in md.lower() and md.count("\n|") > 12

