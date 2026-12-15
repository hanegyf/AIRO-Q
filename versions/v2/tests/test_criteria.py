import numpy as np

from airoq.evalx.criteria import (REL_TARGETS, TARGETS, abs_targets, criterion_1, criterion_2, criterion_3, mean_costs,
                                  paired_rel, point_costs, strongest)
from airoq.evalx.matched import cost_at_targets, curve, decisions_from_thresholds, paired_bootstrap


def make_run(seed, n=300):
    rng = np.random.default_rng(seed)
    e_c = rng.gamma(1.0, 0.25, n)
    n_sites = rng.integers(3, 7, n).astype(float)
    cost = rng.uniform(2.0, 20.0, n)
    Z = {}
    for name, noise in (("SP-F", 0.1), ("CA2", 0.3), ("CA1-F", 0.5), ("CU1", 0.9)):
        s = e_c * rng.uniform(1 - noise, 1 + noise, n) / (cost if name != "CU1" else 1.0)
        Z[name] = decisions_from_thresholds(s, np.quantile(s, np.linspace(1.0, 0.0, 15)))
    return {"Z": Z, "e_c": e_c, "n_sites": n_sites, "cost": cost, "base_id": rng.integers(0, 30, n).astype(str)}


def test_targets():
    run = make_run(0)
    assert TARGETS == (0.005, 0.010, 0.020, 0.030) and REL_TARGETS == (0.10, 0.20, 0.40)
    np.testing.assert_allclose(abs_targets(run), TARGETS)
    np.testing.assert_allclose(abs_targets(run, REL_TARGETS), np.array(REL_TARGETS) * run["e_c"].sum() / run["n_sites"].sum())


def test_costs_and_strongest():
    runs = [make_run(0), make_run(1)]
    pc = point_costs(runs[0], abs_targets(runs[0]))
    assert set(pc) == {"SP-F", "CA2", "CA1-F", "CU1"}
    np.testing.assert_allclose(pc["CA2"], cost_at_targets(*curve(runs[0]["Z"]["CA2"], runs[0]["e_c"], runs[0]["n_sites"], runs[0]["cost"]), TARGETS))
    mc = mean_costs(runs)
    np.testing.assert_allclose(mc["CA2"], (pc["CA2"] + point_costs(runs[1], abs_targets(runs[1]))["CA2"]) / 2)
    assert strongest(mc, "CA") == "CA2" and strongest(mc, "CU") == "CU1"
    mr = mean_costs(runs, REL_TARGETS)
    assert mr["CA2"].shape == (3,)


def test_paired_rel_is_seed_average():
    runs = [make_run(0), make_run(1)]
    rel = paired_rel(runs, "SP-F", "CA2", n_boot=30, seed=777)
    parts = [paired_bootstrap(r["Z"]["SP-F"], r["Z"]["CA2"], r["e_c"], r["n_sites"], r["cost"], r["base_id"], TARGETS, 30, 777)["rel"] for r in runs]
    np.testing.assert_allclose(rel, (parts[0] + parts[1]) / 2)
    assert paired_rel(runs, "SP-F", "CA2", REL_TARGETS, n_boot=10).shape == (10, 3)


def test_criterion_1():
    ml = np.array([0.6, 0.5, 0.3, 0.2])
    assert criterion_1(ml - 0.01, ml)["pass"] is True
    c = criterion_1(ml + np.array([-0.01, -0.01, -0.01, 0.005]), ml)
    assert c["pass"] is True and c["wins"] == 3
    assert criterion_1(ml + np.array([-0.01, -0.01, -0.01, 0.02]), ml)["pass"] is False
    assert criterion_1(ml + np.array([-0.01, -0.01, 0.001, 0.001]), ml)["pass"] is False
    assert criterion_1(ml.copy(), ml)["wins"] == 0


def test_criterion_2():
    rng = np.random.default_rng(0)
    rel = rng.normal([-0.03, -0.03, 0.0, 0.0], 0.005, (400, 4))
    c = criterion_2(rel)
    assert c["pass"] is True and c["sig_sp"] == 2 and c["sig_ml"] == 0 and len(c["mean"]) == 4 and len(c["lo"]) == 4 and len(c["hi"]) == 4
    assert criterion_2(rng.normal([-0.03, -0.03, -0.03, 0.03], 0.005, (400, 4)))["pass"] is False
    assert criterion_2(rng.normal([-0.03, 0.0, 0.0, 0.0], 0.005, (400, 4)))["pass"] is False


def test_criterion_3():
    rng = np.random.default_rng(1)
    ml = np.full((10, 3), 0.5)
    sp = ml + np.where(np.arange(30).reshape(10, 3) % 2 == 0, -0.01, 0.01)
    ok = criterion_3(sp, ml, rng.normal(0.0, 0.01, (300, 3)))
    assert ok["pass"] is True and ok["wins"] == 15 and ok["losses"] == 15
    assert criterion_3(ml + 0.01, ml, rng.normal(0.0, 0.01, (300, 3)))["pass"] is False
    assert criterion_3(sp, ml, rng.normal([0.0, 0.05, 0.0], 0.01, (300, 3)))["pass"] is False


def test_criterion_1_boundary_and_tie():
    ml = np.array([0.30, 0.5, 0.4, 0.3])
    assert criterion_1(np.array([0.31, 0.4, 0.3, 0.2]), ml)["pass"] is True
    tie = criterion_1(np.array([0.30, 0.4, 0.3, 0.2]), ml)
    assert tie["wins"] == 3 and tie["pass"] is True
