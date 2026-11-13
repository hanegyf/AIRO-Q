import numpy as np

from airo_qs.evaluation.protocol import select

_CACHE = {}


def monotone_tables(n=4):
    if n in _CACHE:
        return _CACHE[n]
    size = 2 ** n
    codes = np.arange(2 ** size, dtype=np.int64)
    # enumerate every truth table by its integer code, then keep the monotone ones with a vectorised check
    T = ((codes[:, None] >> np.arange(size)) & 1).astype(bool)
    keep = np.ones(len(codes), bool)
    for k in range(size):
        for j in range(n):
            if not (k >> j) & 1:
                keep &= T[:, k] <= T[:, k | (1 << j)]
    _CACHE[n] = T[keep]
    return _CACHE[n]


def pattern(X):
    X = np.asarray(X).astype(np.int64)
    return (X << np.arange(X.shape[1])).sum(axis=1)


def best_monotone(X_val, err_w, cost_w, eps):
    T = monotone_tables(X_val.shape[1])
    Zv = T[:, pattern(X_val)]
    err = (~Zv) @ err_w
    cost = Zv @ cost_w
    j = select(err, cost, "eps", eps)
    return T[j]


def ablation_decisions(X_val_list, X_test_list, err_w, cost_w, eps_grid):
    rows = [best_monotone(Xv, err_w, cost_w, e)[pattern(Xt)] for Xv, Xt, e in zip(X_val_list, X_test_list, eps_grid)]
    return np.array(rows, dtype=bool).reshape(len(eps_grid), -1)
