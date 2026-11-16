import numpy as np
from airoq.evalx3.prep import prepare3
from airoq.evalx3.routers import run_routers
from airoq.feedback.stream import material_groups, stream_order
from airoq.suite.knapsack import knapsack_decisions

def eps_values(cell, cfg) -> list:
    base = cell["eps_grid"] if cell["eps_grid"] is not None else cfg["experiments"]["eps_grid"]
    e0v = cell["val"]["E_c"].sum() / cell["val"]["n_sites"].sum()
    rel = [f * e0v for f in (cell["eps_rel"] or [])]
    return sorted(float(x) for x in set(base) | set(rel) if x > 0)

def make_order(mat_ids, e_c, n_sites, system, kind, seed) -> np.ndarray:
    groups = material_groups(mat_ids)
    M = len(groups)
    if kind == "random":
        return stream_order(M, seed)
    if kind in ("asc", "desc"):
        d = np.array([e_c[g].sum() / n_sites[g].sum() for g in groups])
        asc = np.argsort(d, kind="stable")
        return asc if kind == "asc" else asc[::-1].copy()
    system = np.asarray(system)
    dens = {s: e_c[system == s].sum() / n_sites[system == s].sum() for s in set(system.tolist())}
    ranked = sorted(dens, key=dens.get)
    low = set(ranked[:len(ranked) // 2])  # lowest-density systems stream first
    perm = stream_order(M, seed)
    is_low = np.array([system[groups[m][0]] in low for m in perm])
    return np.concatenate([perm[is_low], perm[~is_low]])

def sums(A, idx, n):
    return np.stack([np.bincount(idx, weights=row, minlength=n) for row in A]).astype(np.float32)  # avoids a dense one-hot

def aggregate(Z, extra, e_c, cost, base_idx, G, block_idx, B) -> dict:
    U = (~Z) * e_c
    C = Z * cost + (extra if extra is not None else 0.0)
    return {"err": sums(U, base_idx, G), "cost": sums(C, base_idx, G), "cnt": sums(Z.astype(float), base_idx, G),
            "berr": sums(U, block_idx, B), "bcost": sums(C, block_idx, B)}

def run_cell(cell, cfg, cands, tts, seed, n_jobs=1, keep=None) -> dict:
    eps = eps_values(cell, cfg)
    prep = prepare3(cell["train"], cell["val"], cell["test"], cfg, seed, n_jobs)
    V, T = prep["val"], prep["test"]
    N = len(T["e_c"])
    groups = material_groups(T["mat_id"])
    order = make_order(T["mat_id"], T["e_c"], T["n_sites"], T["system"], cell["order"], seed)
    fb = T["e_c"] * cell["fb_scale"] * (1.0 + cell["fb_noise"] * np.random.default_rng([seed, 12]).normal(size=N))
    price = None if cell["price"] is None else {"val": {"uhf": cell["price"] * V["cost"]}, "test": {"uhf": cell["price"] * T["cost"]}}
    out = run_routers(prep, cands, tts, eps, cfg["v3"]["eta"], order, fb, price)
    if price is None:
        out["CA4"] = (knapsack_decisions(V["g"]["CA2"], V["cost"], V["err_w"], T["g"]["CA2"], T["cost"], eps, n_budgets=32, time_limit=5.0), None)
    names = list(out) if keep is None else [n for n in keep if n in out]
    bases, base_idx = np.unique(T["base_id"], return_inverse=True)
    G = len(bases)
    pos = np.empty(len(groups), dtype=int)
    pos[order] = np.arange(len(groups))  # stream position of each material
    block_of_mat = pos // cfg["v3"]["block_materials"]
    block_idx = np.empty(N, dtype=int)
    for m, g in enumerate(groups):
        block_idx[g] = block_of_mat[m]
    B = int(block_of_mat.max()) + 1
    agg = [aggregate(out[n][0], out[n][1], T["e_c"], T["cost"], base_idx, G, block_idx, B) for n in names]
    res = {"area": cell["area"], "name": cell["name"], "seed": seed, "routers": names, "eps": np.array(eps),
           "targets": np.array(cell["targets"], float), "frac_targets": np.array(cell["frac_targets"], float),
           "offset": float(cell["offset"]), "base_ids": bases}
    for k in ("err", "cost", "cnt", "berr", "bcost"):
        res[k] = np.stack([a[k] for a in agg])
    res["atoms"] = np.bincount(base_idx, weights=T["n_sites"], minlength=G)
    res["cost_tot"] = np.bincount(base_idx, weights=T["cost"], minlength=G)
    res["e_tot"] = np.bincount(base_idx, weights=T["e_c"], minlength=G)
    res["nreg"] = np.bincount(base_idx, minlength=G)
    res["batoms"] = np.bincount(block_idx, weights=T["n_sites"], minlength=B)
    res["bcost_tot"] = np.bincount(block_idx, weights=T["cost"], minlength=B)
    res["err_min"] = float(cell["offset"] + np.minimum(T["e_c"], 0.0).sum() / T["n_sites"].sum())
    return res
