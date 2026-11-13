import itertools

import numpy as np
import pandas as pd

from airoq.evalx.speed import SIGNALS, best_order, break_even_fraction, lazy_reads, quantum_reads, subset_masks, subset_shares, verdict


def f(a, b, q, i):
    return a or (b and (q or i))


def slow_reads(row, order):
    known = {}
    for n, s in enumerate(order, start=1):
        if s == "r":
            known["a"], known["b"] = row[0], row[1]
        elif s == "q":
            known["q"] = row[2]
        else:
            known["i"] = row[3]
        lo = f(*(known.get(k, False) for k in "abqi"))
        hi = f(*(known.get(k, True) for k in "abqi"))
        if lo == hi:
            return n
    return 3


def test_lazy_reads_matches_slow_reference():
    rng = np.random.default_rng(0)
    X = rng.random((400, 4)) < [0.3, 0.6, 0.4, 0.5]
    X[:, 1] |= X[:, 0]
    assert SIGNALS == ("r", "q", "i")
    for order in itertools.permutations(SIGNALS):
        expect = np.mean([slow_reads(row, order) for row in X])
        assert np.isclose(lazy_reads(X, order), expect)
    best = best_order(X)
    assert best in list(itertools.permutations(SIGNALS))
    assert np.isclose(lazy_reads(X, best), min(lazy_reads(X, o) for o in itertools.permutations(SIGNALS)))
    assert lazy_reads(np.array([[1, 1, 0, 0]], bool), ("r", "q", "i")) == 1.0
    assert lazy_reads(np.array([[0, 1, 0, 0]], bool), ("r", "q", "i")) == 3.0
    assert lazy_reads(np.array([[0, 1, 1, 0]], bool), ("r", "q", "i")) == 2.0


def test_quantum_counts_and_verdict():
    assert np.isclose(quantum_reads(0.25, 1), np.pi / 4)
    assert np.isclose(quantum_reads(0.25, 6), 6 * np.pi / 4)
    fr = break_even_fraction(1.1, 6)
    assert np.isclose(quantum_reads(fr, 6), 1.1)
    assert verdict(1.0, 1.04) == "equal" and verdict(0.9, 1.0) == "lower" and verdict(1.2, 1.0) == "higher"


def test_subsets():
    n = 200
    rng = np.random.default_rng(1)
    df = pd.DataFrame({"E_c_site": rng.uniform(0, 0.2, n), "spin_contamination": np.where(rng.random(n) < 0.5, 0.0, rng.uniform(0.01, 1, n)),
                       "corr_index": rng.uniform(0, 1, n), "q": rng.choice([6, 8, 10, 12], n), "jw_span": rng.integers(1, 40, n)})
    u = rng.uniform(0, 0.5, n)
    M = subset_masks(df, u)
    assert list(M) == ["all", "C1 label boundary", "C2 instability onset", "C3 correlation crossover", "C4 hardest circuits", "C5 ML-flat region"]
    sc, ci = df["spin_contamination"].to_numpy(), df["corr_index"].to_numpy()
    assert M["all"].all()
    np.testing.assert_array_equal(M["C1 label boundary"], np.abs(df["E_c_site"].to_numpy() - 0.07) <= 0.014)
    np.testing.assert_array_equal(M["C2 instability onset"], (sc > 1e-6) & (sc <= np.median(sc[sc > 1e-6])))
    np.testing.assert_array_equal(M["C3 correlation crossover"], (ci >= np.quantile(ci, 0.4)) & (ci <= np.quantile(ci, 0.6)))
    np.testing.assert_array_equal(M["C4 hardest circuits"], (df["q"].to_numpy() == 12) & (df["jw_span"].to_numpy() >= np.quantile(df["jw_span"].to_numpy(), 0.75)))
    np.testing.assert_array_equal(M["C5 ML-flat region"], u <= np.quantile(u, 0.2))
    z = np.array([True, False, True, False])
    e = np.array([1.0, 2.0, 3.0, 4.0])
    c = np.array([1.0, 1.0, 2.0, 4.0])
    m = np.array([True, True, True, False])
    un, ro = subset_shares(z, e, c, m)
    assert np.isclose(un, 2.0 / 6.0) and np.isclose(ro, 3.0 / 4.0)
    w = np.array([2.0, 1.0, 0.0, 1.0])
    un, ro = subset_shares(z, e, c, m, w)
    assert np.isclose(un, 2.0 / 4.0) and np.isclose(ro, 2.0 / 3.0)
