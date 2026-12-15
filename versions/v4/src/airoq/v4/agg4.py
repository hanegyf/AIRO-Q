import numpy as np

def _sums(A, idx, G) -> np.ndarray:
    # A (K, N) float; return np.stack([np.bincount(idx, weights=row, minlength=G) for row in A])     shape (K, G)
    return np.stack([np.bincount(idx, weights=row, minlength=G) for row in A])

def to_result(Z, extra, test, targets, area, seed, pairs=None, name="core") -> dict:
    bases, bidx = np.unique(test["base_id"].to_numpy(), return_inverse=True)
    G = len(bases)
    e = test["E_c"].to_numpy(float)
    c = test["quantum_cost"].to_numpy(float)
    n = test["n_sites"].to_numpy(float)
    routers = list(Z)
    err, cost, cnt = [], [], []

    for r in routers:
        z = np.asarray(Z[r], bool)
        x = 0.0 if extra.get(r) is None else np.asarray(extra[r], float)
        U = (~z) * e
        err_r = _sums(U, bidx, G)
        if pairs is not None:
            openp = ~(z[:, pairs["ii"]] & z[:, pairs["jj"]])
            err_r = err_r + _sums(openp * pairs["kappa"], bidx[pairs["ii"]], G)
        err.append(err_r)
        cost.append(_sums(z * c + x, bidx, G))
        cnt.append(_sums(z.astype(float), bidx, G))

    e_tot = np.bincount(bidx, weights=e, minlength=G)
    if pairs is not None:
        e_tot = e_tot + np.bincount(bidx[pairs["ii"]], weights=pairs["kappa"], minlength=G)

    return {"area": area, "name": name, "seed": int(seed), "routers": routers, "targets": np.asarray(targets, float), "frac_targets": np.array([], float), "offset": 0.0,
            "base_ids": bases, "err": np.stack(err), "cost": np.stack(cost), "cnt": np.stack(cnt), "atoms": np.bincount(bidx, weights=n, minlength=G),
            "cost_tot": np.bincount(bidx, weights=c, minlength=G), "e_tot": e_tot, "nreg": np.bincount(bidx, minlength=G).astype(float)}