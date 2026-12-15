import numpy as np

from airoq.evalx.ablation import ablation_decisions, best_monotone, monotone_tables, pattern


def test_monotone_tables():
    T = monotone_tables(4)
    assert T.dtype == bool and T.shape == (168, 16)
    assert len({tuple(t) for t in T.tolist()}) == 168
    assert any(not t.any() for t in T) and any(t.all() for t in T)
    for t in T:
        for x in range(16):
            for j in range(4):
                assert t[x] <= t[x | (1 << j)]
    k = np.arange(16)
    a, b, q, i = [(k >> j) & 1 == 1 for j in range(4)]
    f = a | (b & (q | i))
    assert any(np.array_equal(t, f) for t in T)
    assert monotone_tables(2).shape == (6, 4) and monotone_tables(3).shape == (20, 8)


def test_pattern():
    X = np.array([[1, 0, 0, 0], [0, 1, 0, 1], [1, 1, 1, 1]], bool)
    assert pattern(X).tolist() == [1, 10, 15]


def test_best_monotone_is_optimal_and_decisions():
    rng = np.random.default_rng(0)
    Xv = rng.random((300, 4)) < 0.4
    Xt = rng.random((200, 4)) < 0.4
    err_w = rng.gamma(1.0, 0.01, 300) * (1 + 3 * Xv[:, 0] + 2 * (Xv[:, 1] & Xv[:, 3]))
    cost = rng.uniform(1.0, 9.0, 300)
    T = monotone_tables(4)
    for eps in (0.0, 0.5, 1.5, 100.0):
        t = best_monotone(Xv, err_w, cost, eps)
        z = t[pattern(Xv)]
        errs = np.array([err_w[~u[pattern(Xv)]].sum() for u in T])
        costs = np.array([cost[u[pattern(Xv)]].sum() for u in T])
        assert err_w[~z].sum() <= eps + 1e-15
        assert np.isclose(cost[z].sum(), costs[errs <= eps + 1e-15].min())
    Z = ablation_decisions([Xv, Xv], [Xt, Xt], err_w, cost, [0.5, 100.0])
    assert Z.dtype == bool and Z.shape == (2, 200)
    np.testing.assert_array_equal(Z[0], best_monotone(Xv, err_w, cost, 0.5)[pattern(Xt)])
    assert not Z[1].any()
