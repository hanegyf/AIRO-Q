import numpy as np

from airoq.evalx3.extras import auc, block_stats, dollars, gap_closed, pareto_svg, quantum_reads, realised


def res():
    K, B = 4, 10
    eps = np.array([0.005, 0.01, 0.02, 0.03])
    batoms = np.full(B, 100.0)
    berr = np.array([[[t * 100 * (0.5 + 0.1 * b) for b in range(B)] for t in eps]])
    return {"routers": ["A"], "eps": eps, "offset": 0.001, "berr": berr, "batoms": batoms, "bcost": np.ones((1, K, B)), "bcost_tot": np.full(B, 2.0)}


def test_auc_is_the_normalised_area_under_the_lower_curve():
    err = np.array([0.0, 0.01, 0.02, 0.04])
    cost = np.array([1.0, 0.5, 0.25, 0.0])
    want = (0.75 * 0.01 + 0.375 * 0.01 + 0.125 * 0.02) / 0.04
    assert np.isclose(auc(err, cost, 0.04), want) and np.isclose(auc(err[::-1], cost[::-1], 0.04), want)
    assert np.isclose(auc(np.array([0.01, 0.02]), np.array([0.5, 0.25]), 0.04), (1.0 + 0.5) / 2 * 0.01 / 0.04 + 0.375 * 0.01 / 0.04 + 0.125 * 0.02 / 0.04)


def test_block_stats_at_the_operating_point():
    s = block_stats(res(), "A", 0.01, 1.10)
    blk = 0.001 + 0.01 * (0.5 + 0.1 * np.arange(10))
    assert np.isclose(s["realised_over_target"], blk.mean() / 0.01) and np.isclose(s["miss_rate"], np.mean(blk > 0.011))
    assert np.isclose(s["worst"], blk.max()) and np.isclose(s["p95"], np.percentile(blk, 95)) and np.isclose(s["p99"], np.percentile(blk, 99))
    assert np.isclose(s["cvar95"], blk[blk >= np.percentile(blk, 95)].mean()) and s["blocks"] == 10
    assert np.isclose(realised(res(), "A", 0.01), blk.mean())


def test_small_formulas():
    assert np.isclose(quantum_reads(0.04, 2.0), np.pi / 2 * 0.2 * 2.0) and quantum_reads(0.0, 6.0) == 0.0
    assert np.isclose(gap_closed(0.50, 0.60, 0.48), (0.60 - 0.50) / (0.60 - 0.48)) and np.isnan(gap_closed(0.5, 0.5, 0.5))
    d = dollars(0.4, 0.5, 1.0e9, 1.0e-4, 0.25, 1000.0)
    assert np.isclose(d["route_all"], 1.0e5) and np.isclose(d["router"], 4.0e4) and np.isclose(d["saving_vs_all"], 6.0e4)
    assert np.isclose(d["saving_vs_ml"], 1.0e4) and np.isclose(d["risk_weighted"], 4.0e4 + 250.0)


def test_pareto_svg_is_a_self_contained_drawing():
    curves = {"ML*": (np.array([0.0, 0.01, 0.03]), np.array([1.0, 0.5, 0.2])), "SP <champion>": (np.array([0.0, 0.01, 0.03]), np.array([1.0, 0.52, 0.21]))}
    svg = pareto_svg(curves, "S1 core")
    assert svg.startswith("<svg") and svg.rstrip().endswith("</svg>") and svg.count("<polyline") == 2
    assert "S1 core" in svg and "ML*" in svg and "SP &lt;champion&gt;" in svg and "error" in svg and "cost" in svg

