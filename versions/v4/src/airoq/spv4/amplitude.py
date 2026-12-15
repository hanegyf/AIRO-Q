import numpy as np

def column_signals(var, val, X):
    X = np.asarray(X, float)
    S = X[:, var]
    return np.where(np.asarray(val)[None, :] == 1, S, 1.0 - S)

def w_plus_soft(A, t, s, tol=1e-9):
    B = A * s[None, :]
    M = B @ B.T
    try:
        y = np.linalg.pinv(M, hermitian=True) @ t
        if np.linalg.norm(M @ y - t) > tol * max(1.0, np.linalg.norm(t)):
            return np.inf
        return float(t @ y)
    except np.linalg.LinAlgError:
        return np.inf

def w_minus_soft(A, t, s, mu=1e8, tol=1e-6):
    wts = (1.0 - s) ** 2 + mu * s ** 2
    N = (A * wts[None, :]) @ A.T
    try:
        y = np.linalg.pinv(N, hermitian=True) @ t
        if np.linalg.norm(N @ y - t) > tol * max(1.0, np.linalg.norm(t)):
            return 0.0
        v = float(t @ y)
        return 1.0 / v if v > 0 else np.inf
    except np.linalg.LinAlgError:
        return 0.0

def amplitude_scores(P, X):
    S = column_signals(P.var, P.val, X)
    scores = []
    for s in S:
        w = w_plus_soft(P.A, P.t, s)
        score = 0.0 if w == np.inf else 1.0 / w
        scores.append(score)
    return np.array(scores)