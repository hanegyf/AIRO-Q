import numpy as np

from airoq.spv3.lazy import group_masks, read_cost, read_counts

NAMES = ["A", "B", "I", "U"]


def f(a, b, i, u):
    return bool(a or (b and (i or u)))


TT = np.array([f(k & 1, k >> 1 & 1, k >> 2 & 1, k >> 3 & 1) for k in range(16)])
CAND = {"names": NAMES, "order": [{"bits": ["I"], "price": "uhf"}, {"bits": ["U"], "price": "rf"}]}


def brute(k, price_i, price_u):
    a, b, i, u = k & 1, k >> 1 & 1, k >> 2 & 1, k >> 3 & 1
    cost = 0.0
    if f(a, b, 0, 0) != f(a, b, 1, 1):
        cost += price_i
        if f(a, b, i, 0) != f(a, b, i, 1):
            cost += price_u
    return cost


def test_group_masks_in_order():
    assert group_masks(CAND) == [(4, "uhf"), (8, "rf")]
    assert group_masks({"names": NAMES, "order": [{"bits": ["A", "B"], "price": "x"}]}) == [(3, "x")]


def test_read_cost_matches_row_by_row_rule():
    rng = np.random.default_rng(0)
    k = rng.integers(0, 16, size=(3, 40))
    price = {"uhf": rng.uniform(1, 2, 40), "rf": rng.uniform(1, 2, 40)}
    got = read_cost(CAND, TT, k, price)
    assert got.shape == k.shape
    for m in range(3):
        for n in range(40):
            assert abs(got[m, n] - brute(int(k[m, n]), price["uhf"][n], price["rf"][n])) < 1e-12


def test_read_counts_and_no_groups():
    k = np.arange(16)
    got = read_counts(CAND, TT, k)
    assert list(got) == [brute(int(x), 1.0, 1.0) for x in k]
    assert read_counts({"names": NAMES, "order": []}, TT, k).sum() == 0.0
    both = read_counts({"names": NAMES, "order": [{"bits": ["A", "B"], "price": "x"}, {"bits": ["I", "U"], "price": "y"}]}, TT, k)
    assert both.min() == 1.0 and both.max() == 2.0

