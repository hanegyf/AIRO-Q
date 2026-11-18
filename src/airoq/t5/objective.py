import numpy as np

def pair_index(regions, pairs):
    pos = {(m, f): k for k, (m, f) in enumerate(zip(regions["mat_id"], regions["frag_id"]))}
    ii = np.array([pos[(m, f)] for m, f in zip(pairs["mat_id"], pairs["fi"])], dtype=np.int64)
    jj = np.array([pos[(m, f)] for m, f in zip(pairs["mat_id"], pairs["fj"])], dtype=np.int64)
    return ii, jj

def pair_kappa(regions, pairs) -> np.ndarray:
    ii, jj = pair_index(regions, pairs)
    e = regions["E_c"].to_numpy(float)
    return np.clip(pairs["E_c_pair"].to_numpy(float) - e[ii] - e[jj], 0.0, None)

def neighbours(n, ii, jj) -> list:
    nb = [[] for _ in range(n)]
    for a, b in zip(ii, jj):
        nb[a].append(int(b))
        nb[b].append(int(a))
    return [sorted(x) for x in nb]

def coupled_error(Z, e_c, n_sites, ii, jj, kappa) -> np.ndarray:
    Z = np.atleast_2d(np.asarray(Z, bool))
    open_pair = ~(Z[:, ii] & Z[:, jj])
    return ((~Z).astype(float) @ np.asarray(e_c, float) + open_pair.astype(float) @ np.asarray(kappa, float)) / np.asarray(n_sites, float).sum()

def coupled_curve(Z, e_c, n_sites, cost, ii, jj, kappa):
    Z = np.atleast_2d(np.asarray(Z, bool))
    cost = np.asarray(cost, float)
    return coupled_error(Z, e_c, n_sites, ii, jj, kappa), Z.astype(float) @ cost / cost.sum()