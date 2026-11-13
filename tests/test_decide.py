import numpy as np
from scipy.optimize import nnls

from airoq.evalx.ablation import ablation_decisions
from airoq.evalx.build import ROUTER_SCORES
from airoq.evalx.decide import all_decisions
from airoq.evalx.matched import decisions_from_thresholds, tune_score_router
from airoq.spstar.function import bits, decide
from airoq.spstar.tune import tune

EPS = [0.004, 0.01, 0.02, 0.04]


def part(n, seed):
    rng = np.random.default_rng(seed)
    e_c = rng.gamma(1.0, 0.25, n)
    n_sites = rng.integers(3, 7, n).astype(float)
    cost = rng.uniform(2.0, 20.0, n)
    g = {k: e_c * rng.uniform(0.6, 1.4, n) + 1e-4 for k in ROUTER_SCORES if k != "Oracle"}
    scores = {k: (g[k] if k.startswith("CU") else g[k] / cost) for k in g}
    scores["Oracle"] = e_c / cost
    return {"scores": scores, "g": g, "i": e_c * rng.uniform(0.0, 2.0, n) / cost, "e_c": e_c, "n_sites": n_sites, "cost": cost,
            "err_w": e_c / n_sites.sum(), "mat_id": rng.integers(0, n // 8, n), "base_id": rng.integers(0, n // 20, n),
            "system": np.array(["X"] * n)}


def make():
    return {"val": part(500, 0), "test": part(400, 1)}


def test_names_shapes_and_static_rules():
    P = make()
    V, T = P["val"], P["test"]
    out = all_decisions(P, EPS, eta=0.05, stream_seed=3, with_knapsack=False)
    ca = [k for k in ROUTER_SCORES if k.startswith("CA")]
    expect = set(ROUTER_SCORES) | {k + "-F" for k in ca} | {"CA6", "CA6-F", "SP", "SP-F", "ABL-mono"}
    assert set(out) == expect
    for Z in out.values():
        assert Z.dtype == bool and Z.shape == (4, 400)
    for name in ROUTER_SCORES:
        thr = tune_score_router(V["scores"][name], V["err_w"], V["cost"], EPS)
        np.testing.assert_array_equal(out[name], decisions_from_thresholds(T["scores"][name], thr))
    r, q, i = "CA5H", "CA2", "i"
    thr4 = tune(V["scores"][r], V["scores"][q], V[i], V["err_w"], V["cost"], EPS)
    for k in range(4):
        np.testing.assert_array_equal(out["SP"][k], decide(T["scores"][r], T["scores"][q], T[i], thr4[k]))
    Xv = [bits(V["scores"][r], V["scores"][q], V[i], t) for t in thr4]
    Xt = [bits(T["scores"][r], T["scores"][q], T[i], t) for t in thr4]
    np.testing.assert_array_equal(out["ABL-mono"], ablation_decisions(Xv, Xt, V["err_w"], V["cost"], EPS))
    A = np.column_stack([V["scores"][r], V["scores"][q], V[i]])
    w = nnls(A, V["e_c"] / V["cost"])[0]
    sv, st = A @ w, np.column_stack([T["scores"][r], T["scores"][q], T[i]]) @ w
    np.testing.assert_array_equal(out["CA6"], decisions_from_thresholds(st, tune_score_router(sv, V["err_w"], V["cost"], EPS)))


def test_feedback_off_equals_static_and_on_differs():
    P = make()
    off = all_decisions(P, EPS, eta=0.0, stream_seed=3, with_knapsack=False)
    for name in ("CA1", "CA2", "CA5H", "CA6", "SP"):
        np.testing.assert_array_equal(off[name + "-F"], off[name])
    on = all_decisions(P, EPS, eta=0.3, stream_seed=3, with_knapsack=False)
    assert any((on[n + "-F"] != on[n]).any() for n in ("CA2", "SP"))
    again = all_decisions(P, EPS, eta=0.3, stream_seed=3, with_knapsack=False)
    np.testing.assert_array_equal(on["SP-F"], again["SP-F"])


def test_knapsack_member():
    P = {"val": part(120, 5), "test": part(90, 6)}
    out = all_decisions(P, [0.01, 0.03], eta=0.0, stream_seed=0, with_knapsack=True)
    assert "CA4" in out and out["CA4"].shape == (2, 90) and out["CA4"].dtype == bool
