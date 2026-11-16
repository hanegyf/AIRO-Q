import numpy as np

from airo_qs.evaluation.protocol import select
from airoq.spv3.tune import charge, decide, grid, pattern, tune

INF = float("inf")
CAND = {"names": ["A", "B", "I"], "tree": ["or", "A", ["and", "B", "I"]],
        "bits": {"A": {"signal": "r", "kind": "primary"},
                 "B": {"signal": "r", "kind": "ratio", "ratios": [1.0, 0.5]},
                 "I": {"signal": "i", "kind": "side", "q": [0.5, 0.8], "off": INF}},
        "order": [{"bits": ["I"], "price": "uhf"}]}
GATE = {"names": ["A", "T"], "tree": ["and", "T", "A"],
        "bits": {"A": {"signal": "r", "kind": "primary"}, "T": {"signal": "t", "kind": "side", "q": [0.1, 0.3], "off": -INF}},
        "order": []}


def f(k):
    a, b, i = k & 1, k >> 1 & 1, k >> 2 & 1
    return bool(a or (b and i))


TT = np.array([f(k) for k in range(8)])
TT_GATE = np.array([False, False, False, True])


def data(n=60, seed=0):
    rng = np.random.default_rng(seed)
    sig = {"r": rng.gamma(2.0, 1.0, n), "i": rng.gamma(2.0, 1.0, n), "t": rng.normal(size=n)}
    return sig, rng.uniform(0.0, 0.01, n), rng.uniform(1.0, 3.0, n), {"uhf": rng.uniform(0.01, 0.05, n)}


def test_grid_layout():
    sig, _, _, _ = data()
    C = grid(CAND, sig, n_a=5)
    assert C.shape == (6 * 2 * 3, 3)
    levels = np.concatenate([np.quantile(sig["r"], np.linspace(0, 1, 5)), [INF]])
    assert np.allclose(C[::6, 0], levels) and np.all(C[:6, 0] == C[0, 0])
    assert np.allclose(C[:6, 1], C[0, 0] * np.array([1.0, 1.0, 1.0, 0.5, 0.5, 0.5]))
    side = np.concatenate([np.quantile(sig["i"], [0.5, 0.8]), [INF]])
    assert np.allclose(C[:3, 2], side) and np.allclose(C[3:6, 2], side)
    G = grid(GATE, sig, n_a=5)
    assert G.shape == (18, 2) and G[2, 1] == -INF


def test_pattern_and_decide_scale_only_primary_and_ratio():
    sig, _, _, _ = data()
    thr = np.array([2.0, 1.0, 1.5])
    k = pattern(CAND, sig, thr[None, :], lam=0.5)
    want = (sig["r"] >= 1.0) + 2 * (sig["r"] >= 0.5) + 4 * (sig["i"] >= 1.5)
    assert k.shape == (1, 60) and np.array_equal(k[0], want)
    assert np.array_equal(decide(CAND, TT, sig, thr, lam=0.5), TT[want])
    assert np.array_equal(decide(GATE, TT_GATE, sig, np.array([1.0, -INF])), sig["r"] >= 1.0)


def brute(cand, tt, sig, err_w, cost_w, eps_grid, price, n_a):
    C = grid(cand, sig, n_a)
    err, cost = np.empty(len(C)), np.empty(len(C))
    for m, thr in enumerate(C):
        z = decide(cand, tt, sig, thr)
        extra = charge(cand, tt, sig, thr, price).sum() if price is not None else 0.0
        err[m], cost[m] = err_w[~z].sum(), cost_w[z].sum() + extra
    return np.array([C[select(err, cost, "eps", e)] for e in eps_grid]), err, cost


def test_tune_equals_exhaustive_search_without_and_with_prices():
    sig, err_w, cost_w, price = data()
    eps = [0.02, 0.08, 0.15, 0.4]
    for p in (None, price):
        got = tune(CAND, TT, sig, err_w, cost_w, eps, price=p, n_a=9, chunk=7)
        want, _, _ = brute(CAND, TT, sig, err_w, cost_w, eps, p, 9)
        assert got.shape == (4, 3) and np.array_equal(got, want)
    got = tune(GATE, TT_GATE, sig, err_w, cost_w, eps, n_a=9)
    assert np.array_equal(got, brute(GATE, TT_GATE, sig, err_w, cost_w, eps, None, 9)[0])


def test_charge_is_the_price_where_the_side_bit_must_be_read():
    sig, _, _, price = data()
    thr = np.array([2.0, 1.0, 1.5])
    c = charge(CAND, TT, sig, thr, price)
    need = (sig["r"] < 2.0) & (sig["r"] >= 1.0)
    assert np.allclose(c, need * price["uhf"])
    assert charge(GATE, TT_GATE, sig, np.array([1.0, 0.0]), price).sum() == 0.0

