"""Routers, resource-aware optimisation, metrics and bootstrap."""
import itertools

import numpy as np
import pandas as pd
import pytest

from airo_qs.evaluation.metrics import classification_metrics, cluster_bootstrap_weights
from airo_qs.evaluation.protocol import Split, bootstrap_curves, evaluate, interp_cost_at_error, score_curve, select, truth_tables
from airo_qs.models.ml import CriticalityModel
from airo_qs.routing.resource_aware import solve_knapsack
from airo_qs.routing.routers import SIGNALS, BooleanRouter, enumerate_boolean_router
from airo_qs.span_program import boolean_f_array, pattern_index


def toy_split(n=60, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "n_sites": rng.integers(3, 7, n), "E_c": rng.gamma(2.0, 0.1, n) * rng.integers(0, 2, n),
        "quantum_cost": rng.uniform(1, 5, n), "q": 2 * rng.integers(3, 7, n), "base_id": np.repeat(np.arange(n // 3), 3),
    })
    df["critical"] = (df.E_c / df.n_sites > 0.05).astype(int)
    sig = pd.DataFrame(rng.random((n, 6)), columns=list(SIGNALS))
    ml = pd.DataFrame({"p": sig["P"], "u": sig["U"], "e_hat": df.E_c / df.n_sites})
    return Split(df=df, ml_s=ml, ml_a=ml, signals=sig, feasible=np.ones(n, bool))


def test_score_curve_is_a_monotone_frontier_and_never_routes_infeasible_regions():
    s = toy_split()
    feas = np.ones(len(s.df), bool)
    feas[::4] = False
    score = np.random.default_rng(1).random(len(s.df))
    err, cost, thr = score_curve(score, s.err_w, s.cost_w, feas)
    assert err[0] == pytest.approx(s.err_w.sum()) and cost[0] == 0.0 and np.isinf(thr[0])
    assert (np.diff(err) <= 1e-15).all() and (np.diff(cost) >= -1e-15).all()
    z = (score >= thr[-1]) & feas
    assert not z[~feas].any()
    assert err[-1] == pytest.approx(s.err_w[~z].sum() , abs=1e-12) or err[-1] <= s.err_w[~z].sum() + 1e-12


def test_select_modes():
    err, cost = np.array([0.5, 0.3, 0.1, 0.0]), np.array([0.0, 1.0, 2.0, 5.0])
    assert select(err, cost, "eps", 0.35) == 1 and select(err, cost, "eps", 0.0) == 3 and select(err, cost, "eps", -1) == 3
    assert select(err, cost, "budget", 2.5) == 2 and select(err, cost, "budget", 0.0) == 0


def test_knapsack_matches_brute_force():
    rng = np.random.default_rng(5)
    for _ in range(5):
        n = 12
        v, c = rng.random(n), rng.random(n) + 0.1
        B = c.sum() * 0.4
        z = solve_knapsack(v, c, B, np.ones(n, bool))
        best = max(sum(v[i] for i in S) for r in range(n + 1) for S in itertools.combinations(range(n), r) if sum(c[i] for i in S) <= B)
        assert c[z].sum() <= B + 1e-9 and v[z].sum() == pytest.approx(best, rel=1e-3)
    allowed = np.ones(12, bool)
    allowed[:6] = False
    assert not solve_knapsack(v, c, c.sum(), allowed)[:6].any()


def test_boolean_router_enumeration_equals_manual_evaluation():
    s = toy_split()
    tab = truth_tables()["full"][1]
    levels = {n: np.array([0.3, 0.7, np.inf]) for n in SIGNALS}
    br = BooleanRouter("t", tab, SIGNALS, levels)
    combos, err, cost = enumerate_boolean_router(br, s.signals, s.err_w, s.cost_w)
    assert len(combos) == 3 ** 6
    for k in (0, 17, 400, 728):
        th = {n: combos[k, j] for j, n in enumerate(SIGNALS)}
        bits = br.bits(s.signals, th)
        z = boolean_f_array(bits)
        assert err[k] == pytest.approx(s.err_w[~z].sum(), rel=1e-5) and cost[k] == pytest.approx(s.cost_w[z].sum(), rel=1e-5)
        assert np.array_equal(br.table[pattern_index(bits)], z)       # span-program table == Boolean implementation


def test_truth_tables_from_span_programs_equal_boolean_functions():
    for name, (ref, via_sp) in truth_tables().items():
        assert np.array_equal(ref, via_sp), name


def test_classification_metrics_hand_computed():
    y = np.array([1, 1, 1, 0, 0, 0, 0, 0])
    z = np.array([1, 1, 0, 1, 0, 0, 0, 0])
    m = classification_metrics(y, z)
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (2, 1, 1, 4)
    assert m["fnr"] == pytest.approx(1 / 3) and m["recall"] == pytest.approx(2 / 3) and m["precision"] == pytest.approx(2 / 3)
    assert m["accuracy"] == pytest.approx(6 / 8)


def test_evaluate_error_and_cost_definitions():
    s = toy_split()
    z = np.zeros(len(s.df), bool)
    assert evaluate(s, z)["error"] == pytest.approx(s.df.E_c.sum() / s.df.n_sites.sum()) and evaluate(s, z)["cost"] == 0.0
    z[:] = True
    assert evaluate(s, z)["error"] == 0.0 and evaluate(s, z)["cost"] == pytest.approx(s.df.quantum_cost.sum())


def test_cluster_bootstrap_resamples_whole_base_structures_and_matches_point_estimate():
    s = toy_split()
    W = cluster_bootstrap_weights(s.df.base_id.to_numpy(), 50, 0)
    for g in np.unique(s.df.base_id):
        cols = np.flatnonzero(s.df.base_id.to_numpy() == g)
        assert (W[:, cols] == W[:, [cols[0]]]).all()                  # variants of a base always move together
    Z = np.random.default_rng(0).random((3, len(s.df))) > 0.5
    err, cost, fnr, frac = bootstrap_curves(s, Z, np.ones((1, len(s.df))))
    for k in range(3):
        e = evaluate(s, Z[k])
        assert err[0, k] == pytest.approx(e["error"]) and cost[0, k] == pytest.approx(e["cost"]) and fnr[0, k] == pytest.approx(e["fnr"])


def test_interpolated_cost_at_error():
    err, cost = np.array([0.4, 0.2, 0.0]), np.array([0.0, 1.0, 3.0])
    assert interp_cost_at_error(err, cost, 0.1) == pytest.approx(2.0)
    assert np.isnan(interp_cost_at_error(err, cost, 0.5))


def test_ml_model_outputs_valid_probabilities_and_uses_only_given_rows():
    rng = np.random.default_rng(0)
    n = 400
    X = rng.normal(size=(n, 3))
    df = pd.DataFrame(X, columns=["a", "b", "c"])
    df["E_c_site"] = np.clip(0.05 + 0.05 * X[:, 0], 0, None)
    df["critical"] = (df.E_c_site > 0.06).astype(int)
    m = CriticalityModel(["a", "b", "c"], n_estimators=60, min_samples_leaf=2, seed=0, n_jobs=1).fit(df.iloc[:300])
    out = m.predict(df.iloc[300:])
    assert out.p.between(0, 1).all() and (out.u >= 0).all() and (out.e_hat >= 0).all()
    assert len(out) == 100 and np.corrcoef(out.p, df.iloc[300:].E_c_site)[0, 1] > 0.5
    iso = m.cal.predict(np.linspace(0, 1, 11))
    assert (np.diff(iso) >= -1e-12).all()                              # calibration map is monotone
