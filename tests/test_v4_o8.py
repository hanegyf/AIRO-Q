import numpy as np

from airo_qs.span_program import all_inputs
from airo_qs.span_program.routing_function import routing_span_program
from airoq.experiments.o8_gate import choose_lams, decide3, decided_metrics, witnesses


def test_decide3():
    wp = np.array([0.5, np.inf, np.inf, 2.0])
    wm = np.array([np.inf, 0.3, 5.0, 0.1])
    assert decide3(wp, wm, 1.0, 1.0).tolist() == [1, 0, -1, 0]


def test_witnesses_match_boolean_program():
    P = routing_span_program()
    X = all_inputs(6).astype(float)
    wp, wm = witnesses(P, X)
    acc = np.array([P.accepts(x) for x in all_inputs(6)])
    assert np.all(np.isfinite(wp[acc])) and np.all(np.isinf(wp[~acc]))
    assert np.allclose(wp[acc], [P.positive_witness(x)[1] for x in all_inputs(6)[acc]])


def test_decided_metrics():
    dec = np.array([1, 0, -1, 1])
    ml = np.array([True, True, False, False])
    e = np.array([1.0, 2.0, 3.0, 4.0])
    c = np.array([10.0, 20.0, 30.0, 40.0])
    m = decided_metrics(dec, ml, e, c)
    assert m == {"defer_rate": 0.25, "sp_cost": 50.0, "ml_cost": 30.0, "sp_err": 2.0, "ml_err": 4.0}


def test_choose_lams_finds_a_dominating_pair():
    rng = np.random.default_rng(0)
    n = 400
    e = rng.uniform(0, 1, n)
    c = np.ones(n)
    wp = np.where(e > 0.5, 0.1 / e, np.inf)
    wm = np.where(e < 0.5, e, np.inf)
    ml = e + 0.3 * rng.normal(size=n) > 0.6
    got = choose_lams(wp, wm, ml, e, c)
    assert got is not None
    lam1, lam0 = got
    m = decided_metrics(decide3(wp, wm, lam1, lam0), ml, e, c)
    assert 0.10 <= m["defer_rate"] <= 0.60 and m["sp_err"] <= m["ml_err"]
    assert choose_lams(np.full(n, np.inf), np.full(n, np.inf), ml, e, c) is None
