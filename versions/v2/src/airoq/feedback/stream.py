import numpy as np

def material_groups(mat_ids) -> list:
    # list of int index arrays, one per distinct material, materials in order of first appearance, indices ascending
    # example: ["b","a","b","c","a"] -> [array([0, 2]), array([1, 4]), array([3])]
    groups = []
    seen = {}
    for i, mat_id in enumerate(mat_ids):
        if mat_id not in seen:
            seen[mat_id] = len(groups)
            groups.append([])
        groups[seen[mat_id]].append(i)
    return [np.array(group, dtype=int) for group in groups]

def stream_order(n_materials: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).permutation(n_materials)

def route_stream(decide, g, e_c, n_sites, groups, order, eps, eta, m0) -> np.ndarray:
    # decide(idx, lam) -> bool array, the routing of rows idx at multiplier lam (callable supplied by the caller)
    # g: predicted energy per region (N,); e_c: true energy (N,); n_sites: atoms per region (N,)
    # groups: output of material_groups; order: sequence of positions into groups
    # returns z, bool array (N,)
    g = np.asarray(g, dtype=float)
    e_c = np.asarray(e_c, dtype=float)
    n_sites = np.asarray(n_sites, dtype=float)
    lam, rt, rp, up, atoms = 1.0, 0.0, 0.0, 0.0, 0.0
    z = np.zeros(len(g), dtype=bool)
    for m in order:
        idx = groups[m]
        zi = np.asarray(decide(idx, lam), dtype=bool)
        z[idx] = zi
        rt += e_c[idx[zi]].sum()        # true energy of routed regions (the only labels read)
        rp += g[idx[zi]].sum()          # predicted energy of routed regions
        up += g[idx[~zi]].sum()         # predicted energy left unrouted
        atoms += n_sites[idx].sum()
        kappa = (rt + m0) / (rp + m0)   # calibration of predictions from the revealed labels
        lam = lam * np.exp(-eta * (kappa * up / atoms / eps - 1.0))
        lam = min(max(lam, 1e-3), 1e3)
    return z