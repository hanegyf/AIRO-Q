import numpy as np

from airoq.bits4.sdp_maps import g_map, pair_list, q_map, trace_map
from bits_util import rand_model
from v4_fock import fock_ground, rdms


def cases():
    out = []
    for seed, n in [(1, 2), (2, 3), (3, 3)]:
        m = rand_model(np.random.default_rng(seed), n)
        out.append((m.h, m.U, m.N_el))
    return out


def test_pair_list_order():
    assert pair_list(3) == [(0, 1), (0, 2), (1, 2)]
    assert len(pair_list(6)) == 15


def test_maps_reproduce_exact_q_and_g():
    for h, U, N in cases():
        psi, a, ad, _ = fock_ground(h, U, N)
        g, D, Q, G = rdms(psi, a, ad)
        K = len(a)
        M = len(pair_list(K))
        xD, xg = D.reshape(-1), g.reshape(-1)
        Aq, Bq, cq = q_map(K)
        assert Aq.shape == (M * M, M * M) and Bq.shape == (M * M, K * K) and cq.shape == (M * M,)
        assert np.allclose((Aq @ xD + Bq @ xg + cq).reshape(M, M), Q, atol=1e-10)
        Ag, Bg = g_map(K)
        assert Ag.shape == (K ** 4, M * M) and Bg.shape == (K ** 4, K * K)
        assert np.allclose((Ag @ xD + Bg @ xg).reshape(K * K, K * K), G, atol=1e-10)


def test_trace_map_gives_scaled_one_rdm():
    for h, U, N in cases():
        psi, a, ad, _ = fock_ground(h, U, N)
        g, D, _, _ = rdms(psi, a, ad)
        K = len(a)
        At = trace_map(K)
        assert At.shape == (K * K, len(pair_list(K)) ** 2)
        assert np.allclose(At @ D.reshape(-1), (N - 1) * g.reshape(-1), atol=1e-10)


def test_exact_matrices_are_psd():
    h, U, N = cases()[1]
    psi, a, ad, _ = fock_ground(h, U, N)
    g, D, Q, G = rdms(psi, a, ad)
    for X in (D, Q, G):
        assert np.linalg.eigvalsh((X + X.T) / 2)[0] > -1e-10
