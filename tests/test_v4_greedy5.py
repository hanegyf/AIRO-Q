import numpy as np

from airoq.t5.greedy5 import greedy_order, prefix_decisions, tune_prefix


def test_greedy_order_uses_pair_bonus():
    gain = np.array([1.0, 0.5, 0.45, 0.0])
    cost = np.ones(4)
    ii, jj = np.array([0, 2]), np.array([1, 3])
    k = np.array([0.0, 2.0])
    # first 0 (1.0); then 1 (0.5) vs 2 (0.45): 1; then 2 (0.45) vs 3 (0.0): 2; then 3 gets the bonus 2.0 from routed 2
    assert greedy_order(gain, cost, ii, jj, k).tolist() == [0, 1, 2, 3]
    k2 = np.array([1.0, 0.0])
    # after 0, region 1 gains 0.5 + 1.0
    assert greedy_order(gain, cost, ii, jj, k2).tolist()[:2] == [0, 1]
    assert sorted(greedy_order(gain, cost, ii, jj, k2).tolist()) == [0, 1, 2, 3]


def test_cost_division_and_prefixes():
    gain = np.array([1.0, 1.0, 1.0])
    cost = np.array([1.0, 4.0, 2.0])
    o = greedy_order(gain, cost, np.array([], int), np.array([], int), np.array([]))
    assert o.tolist() == [0, 2, 1]
    Z = prefix_decisions(o, cost, np.array([0.0, 0.2, 0.5, 1.0]))
    assert Z.tolist() == [[False, False, False], [True, False, False], [True, False, True], [True, True, True]]


def test_tune_prefix_picks_cheapest_fraction_meeting_eps():
    err = np.array([0.5, 0.3, 0.1, 0.0])
    fr = np.array([0.0, 0.2, 0.5, 1.0])
    assert tune_prefix(err, fr, [0.4, 0.1, -1.0]).tolist() == [0.2, 0.5, 1.0]
