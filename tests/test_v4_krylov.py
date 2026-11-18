import numpy as np
import scipy.sparse as sp

from airoq.bits4.krylov import krylov_moments


def rand_sym(rng, d):
    A = rng.normal(size=(d, d))
    return (A + A.T) / 2


def ritz_two(H, phi):
    Q, _ = np.linalg.qr(np.column_stack([phi, H @ phi]))
    return np.linalg.eigvalsh(Q.T @ H @ Q)[0]


def test_matches_two_step_rayleigh_ritz():
    rng = np.random.default_rng(0)
    for d in (3, 6, 20, 50):
        H = rand_sym(rng, d)
        phi = rng.normal(size=d)
        k = krylov_moments(H, phi)
        assert np.isclose(k["e_k"], ritz_two(H, phi / np.linalg.norm(phi)), atol=1e-9)
        assert k["e_k"] >= np.linalg.eigvalsh(H)[0] - 1e-9
        assert k["e_k"] <= k["mu"] + 1e-12


def test_moments_definitions():
    rng = np.random.default_rng(1)
    H = rand_sym(rng, 8)
    phi = rng.normal(size=8)
    phi /= np.linalg.norm(phi)
    k = krylov_moments(H, 3.0 * phi)
    mu = phi @ H @ phi
    M = H - mu * np.eye(8)
    assert np.isclose(k["mu"], mu)
    assert np.isclose(k["sigma2"], phi @ M @ M @ phi)
    assert np.isclose(k["m3"], phi @ M @ M @ M @ phi)
    assert np.isclose(k["a"], k["m3"] / k["sigma2"])
    a, s2 = k["a"], k["sigma2"]
    assert np.isclose(k["e_k"], mu + (a - np.sqrt(a * a + 4 * s2)) / 2)


def test_sparse_input_and_eigenvector():
    rng = np.random.default_rng(2)
    H = rand_sym(rng, 10)
    w, V = np.linalg.eigh(H)
    k = krylov_moments(sp.csr_matrix(H), V[:, 3])
    assert np.isclose(k["e_k"], w[3]) and k["sigma2"] < 1e-12 and k["a"] == 0.0 and k["m3"] == 0.0
    phi = rng.normal(size=10)
    assert np.isclose(krylov_moments(sp.csr_matrix(H), phi)["e_k"], krylov_moments(H, phi)["e_k"])
