import numpy as np

from airoq.bits4.laplacian import graph_signals, laplacian, resistance_matrix


def path_h(n, t=1.0):
    h = np.zeros((n, n))
    for i in range(n - 1):
        h[i, i + 1] = h[i + 1, i] = -t
    h[np.diag_indices(n)] = -3.0
    return h


def test_laplacian_rows_sum_to_zero():
    W = np.array([[0, 2.0, 0.5], [2.0, 0, 1.0], [0.5, 1.0, 0]])
    L = laplacian(W)
    assert np.allclose(L.sum(axis=1), 0.0)
    assert np.allclose(np.diag(L), [2.5, 3.0, 1.5])
    assert np.allclose(L - np.diag(np.diag(L)), -W)


def test_two_node_resistance_is_inverse_weight():
    R = resistance_matrix(laplacian(np.array([[0, 4.0], [4.0, 0]])))
    assert np.isclose(R[0, 1], 0.25) and np.isclose(R[1, 0], 0.25) and np.isclose(R[0, 0], 0.0)


def test_path_graph_values():
    s = graph_signals(path_h(3), np.ones(3))
    assert np.isclose(s["kf_c"], 4.0) and np.isclose(s["rmax_c"], 2.0)
    assert np.isclose(s["kf_j"], 1.0) and np.isclose(s["rmax_j"], 0.5)
    assert s["n_comp"] == 1


def test_weights_use_mean_u_and_pair_u():
    U = np.array([2.0, 4.0, 6.0])
    s = graph_signals(path_h(3, 0.5), U)
    # c weights: 0.5 / mean(U) = 0.125 on both bonds -> series resistance 8 + 8
    assert np.isclose(s["rmax_c"], 16.0)
    # J weights: 4 * 0.25 / 3 and 4 * 0.25 / 5 -> resistances 3 and 5
    assert np.isclose(s["rmax_j"], 8.0)
    assert np.isclose(s["kf_j"], 3.0 + 5.0 + 8.0)


def test_kirchhoff_equals_sum_of_resistances():
    rng = np.random.default_rng(3)
    for n in (3, 4, 5, 6):
        A = rng.uniform(0.3, 1.5, (n, n)) * (rng.random((n, n)) < 0.7)
        A = np.triu(A, 1)
        for i in range(n - 1):
            A[i, i + 1] = max(A[i, i + 1], 0.4)
        h = -(A + A.T)
        h[np.diag_indices(n)] = -3.0
        U = rng.uniform(1.0, 4.0, n)
        s = graph_signals(h, U)
        W = np.abs(h) * (1 - np.eye(n)) / U.mean()
        R = resistance_matrix(laplacian(W))
        assert np.isclose(s["kf_c"], R[np.triu_indices(n, 1)].sum())
        assert np.isclose(s["rmax_c"], R[np.triu_indices(n, 1)].max())


def test_disconnected_graph_counts_components():
    h = np.zeros((4, 4))
    h[0, 1] = h[1, 0] = -1.0
    h[2, 3] = h[3, 2] = -1.0
    s = graph_signals(h, np.ones(4))
    assert s["n_comp"] == 2
    assert np.isfinite(s["kf_c"]) and np.isfinite(s["rmax_c"])
