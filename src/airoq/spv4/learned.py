import numpy as np
from scipy.optimize import minimize
from airo_qs.span_program import SpanProgram
from airoq.spv4.amplitude import amplitude_scores

def pack(A, t):
    return np.concatenate([np.asarray(A, float).ravel(), np.asarray(t, float).ravel()])

def unpack(theta, d, m):
    return theta[:d * m].reshape(d, m), theta[d * m:d * m + d]

def routing_loss(A, t, var, val, X, y):
    if np.linalg.norm(t) < 1e-9:
        return 2.0
    P = SpanProgram(A, t, var, val, X.shape[1])
    ls = np.log(amplitude_scores(P, X) + 1e-12)
    ly = np.log(np.maximum(y, 1e-12))
    if ls.std() < 1e-12:
        return 2.0
    return float(1.0 - np.corrcoef(ls, ly)[0, 1])

def witness_W(A, t, var, val, n_vars):
    try:
        W = SpanProgram(A, t, var, val, n_vars).witness_sizes()[2]
        return float(W) if np.isfinite(W) else np.inf
    except (ValueError, IndexError):
        return np.inf

def fit_geometry(P0, X, y, lam, maxiter=300, seed=0):
    d, m = P0.A.shape
    X = np.asarray(X, float)
    y = np.asarray(y, float)

    def objective(theta):
        A, t = unpack(theta, d, m)
        W = witness_W(A, t, P0.var, P0.val, P0.n_vars) if lam > 0 else 0.0
        value = routing_loss(A, t, P0.var, P0.val, X, y) + lam * W
        return value if np.isfinite(value) else 1e12

    theta0 = pack(P0.A, P0.t)
    r = minimize(objective, theta0, method="Nelder-Mead", options={"maxiter": maxiter, "xatol": 1e-6, "fatol": 1e-9})

    theta = r.x if r.fun <= objective(theta0) else theta0
    A, t = unpack(theta, d, m)
    return SpanProgram(A, t, P0.var, P0.val, P0.n_vars)