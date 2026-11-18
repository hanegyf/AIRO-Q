import numpy as np

def laplacian(W):
    return np.diag(W.sum(axis=1)) - W

def resistance_matrix(L):
    Lp = np.linalg.pinv(L, hermitian=True)
    d = np.diag(Lp)
    return d[:, None] + d[None, :] - 2 * Lp

def graph_signals(h, U):
    h = np.asarray(h, float)
    U = np.asarray(U, float)
    n = len(U)
    t = np.abs(h) * (1 - np.eye(n))
    Wc = t / U.mean()
    Ubar = (U[:, None] + U[None, :]) / 2
    Wj = np.where(t > 0, 4 * t ** 2 / Ubar, 0.0)

    out = {}
    for key, W in (("c", Wc), ("j", Wj)):
        L = laplacian(W)
        Lp = np.linalg.pinv(L, hermitian=True)
        R = resistance_matrix(L)
        out["kf_" + key] = float(n * np.trace(Lp))
        out["rmax_" + key] = float(R[np.triu_indices(n, 1)].max())

    w = np.linalg.eigvalsh(laplacian(Wc))
    out["n_comp"] = int(np.sum(w < 1e-9 * max(1.0, w.max())))
    return out