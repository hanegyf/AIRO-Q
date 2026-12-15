import numpy as np

from airoq.spv4.region_graph import cluster_route, neighbour_or, region_graph_route


def test_neighbour_or():
    nb = [[1], [0, 2], [1], []]
    A = np.array([False, False, True, True])
    assert neighbour_or(A, nb).tolist() == [False, True, False, False]


def test_region_graph_rule():
    nb = [[1], [0, 2], [1, 3], [2]]
    s = np.array([0.9, 0.5, 0.2, 0.6])
    # A = s >= 0.8 -> region 0; B = s >= 0.4 -> 0, 1, 3; f = A or (B and some neighbour in A) -> 0, 1
    assert region_graph_route(s, nb, 0.8, 0.4).tolist() == [True, True, False, False]
    assert region_graph_route(s, nb, 0.8, 0.95).tolist() == [True, False, False, False]


def test_cluster_route_spreads_through_b_regions():
    nb = [[1], [0, 2], [1, 3], [2]]
    s = np.array([0.9, 0.5, 0.45, 0.1])
    # B-subgraph 0-1-2 is connected and contains the A region 0, so 0, 1, 2 are routed; 3 is not B
    assert cluster_route(s, nb, 0.8, 0.4).tolist() == [True, True, True, False]
    assert cluster_route(s, nb, 0.95, 0.4).tolist() == [False, False, False, False]
    s2 = np.array([0.9, 0.3, 0.45, 0.5])
    assert cluster_route(s2, nb, 0.8, 0.4).tolist() == [True, False, False, False]
