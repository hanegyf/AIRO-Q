import numpy as np

from airoq.evalx3.stats_points import cell_table, boot_weights, boot_points
from airoq.evalx3.stats_area import n_params, is_ml, members, combine, score, best, verdict

def subset(res, names):
    idx = [res["routers"].index(n) for n in names]
    out = dict(res)
    out["routers"] = list(names)
    for key in ("err", "cost", "cnt"):
        out[key] = np.asarray(res[key])[idx]
    return out

def tables(cells, mode):
    names = list(cells[next(iter(cells))][0]["routers"])
    metric, void = combine([cell_table(cells[c]) for c in sorted(cells)], mode)
    return names, metric, void

def pick_champion(names, metric, void, cands, cls):
    pool = members(names, cands, cls)
    if not pool:
        return None
    s = score(metric, void)
    low = min(s[names.index(n)] for n in pool)
    close = [n for n in pool if s[names.index(n)] <= low + 0.0005]
    return min(close, key=lambda n: n_params(n, cands))

def evaluate(cells, mode, champion, cands, n_boot, boot_seed):
    names, metric, void = tables(cells, mode)
    k = n_params(champion, cands)
    ml_star = best(names, metric, void, [n for n in names if is_ml(n, cands) and n_params(n, cands) <= k])
    cu_star = best(names, metric, void, [n for n in names if n.startswith("CU")])
    boots = []
    for c in sorted(cells):
        rs = [subset(r, [champion, ml_star, "Oracle"]) for r in cells[c]]
        W = boot_weights(len(rs[0]["atoms"]), n_boot, boot_seed)
        boots.append(boot_points(rs, champion, ml_star, W))
    if mode == "concat":
        boot = np.hstack(boots)
    else:
        keep = np.array([~cell_table(cells[c])["void"] for c in sorted(cells)], dtype=float)
        keep = np.where(keep.sum(axis=0) == 0, 1.0, keep)
        boot = np.einsum("cbp,cp->bp", np.array(boots), keep) / keep.sum(axis=0)
    i, j = names.index(champion), names.index(ml_star)
    d = metric[i] - metric[j]
    v = verdict(d, metric[j], boot, void)
    return {"champion": champion, "k": k, "ml_star": ml_star, "cu_star": cu_star, "d": d.tolist(), "void": void.tolist(), "verdict": v,
            "champion_metric": metric[i].tolist(), "ml_metric": metric[j].tolist(), "cu_metric": metric[names.index(cu_star)].tolist(),
            "oracle_metric": metric[names.index("Oracle")].tolist()}
