import numpy as np

from airoq.evalx3.stats_points import cell_table, boot_weights, boot_points
from airoq.evalx3.stats_area import _base, best, verdict

STACKS = {"CA6", "CA6+", "CA6+4"}  # stacked routers count four tuned parameters (v3 D21)

def n_params4(name, cands) -> int:
    base = _base(name)
    k = len(cands[base]["names"]) if base in cands else (4 if base in STACKS else 1)
    return k + (1 if name.endswith("-F") else 0)

def is_ml4(name, cands) -> bool:
    base = _base(name)
    if base in cands:
        return cands[base]["class"] == "ml"
    return base.startswith("CA") or base.startswith("ML-")

def tables4(cells) -> tuple:
    # (names, metric (R, P_total), void (P_total,)): cell_table of each cell in sorted(cells) order, hstack-ed metric, concatenated void
    names = []
    metrics = []
    voids = []

    for c in sorted(cells):
        table = cell_table(cells[c])
        names.extend(table["routers"])
        metrics.append(table["metric"])
        voids.append(table["void"])

    return (names, np.hstack(metrics), np.concatenate(voids))

def boot_d(cells, a, b, n_boot, boot_seed) -> np.ndarray:
    # np.hstack over c in sorted(cells) of boot_points(cells[c], a, b, boot_weights(len(cells[c][0]["atoms"]), n_boot, boot_seed))
    result = []

    for c in sorted(cells):
        W = boot_weights(len(cells[c][0]["atoms"]), n_boot, boot_seed)
        points = boot_points(cells[c], a, b, W)
        result.append(points)

    return np.hstack(result)

def evaluate4(cells, champion, cands, n_boot, boot_seed, k_cap=None) -> dict:
    names, metric, void = tables4(cells)
    k = n_params4(champion, cands) if k_cap is None else k_cap
    ml_star = best(names, metric, void, [n for n in names if is_ml4(n, cands) and n_params4(n, cands) <= k])
    cus = [n for n in names if n.startswith("CU")]
    cu_star = best(names, metric, void, cus) if cus else None
    boot = boot_d(cells, champion, ml_star, n_boot, boot_seed)
    i, j = names.index(champion), names.index(ml_star)
    d = metric[i] - metric[j]
    v = verdict(d, metric[j], boot, void)
    return {"champion": champion, "k": k, "ml_star": ml_star, "cu_star": cu_star, "d": d.tolist(), "void": void.tolist(), "verdict": v, "boot": boot,
            "champion_metric": metric[i].tolist(), "ml_metric": metric[j].tolist(), "oracle_metric": metric[names.index("Oracle")].tolist() if "Oracle" in names else None}

def t3_price(cells, champion, cands, n_boot, boot_seed, point=1, bound=0.015) -> dict:
    names, metric, void = tables4(cells)
    pool = [n for n in names if is_ml4(n, cands)]
    ml_star = min(pool, key=lambda n: metric[names.index(n), point])  # strongest uncapped member at the test's point (D52)
    m = metric[names.index(ml_star)]
    d = metric[names.index(champion)] - m
    rel = boot_d(cells, champion, ml_star, n_boot, boot_seed)[:, point] / m[point]
    pi = d[point] / m[point]
    upper = float(np.percentile(rel, 95))
    p = max(float(np.mean(rel >= bound)), 1 / (n_boot + 1))
    return {"ml_star": ml_star, "pi": float(pi), "pi_all": (d / m).tolist(), "upper95": upper, "p": p, "supported": bool(upper <= bound)}

def t2_points(cells, champion, members, Q, n_boot, boot_seed, tau=0.005) -> dict:
    names, metric, void = tables4(cells)
    i = names.index(champion)
    P = metric.shape[1]
    bd = {m: boot_d(cells, m, champion, n_boot, boot_seed) / metric[i] for m in members}  # relative cost excess of m over the champion, per replicate and point

    won = []
    p_point = []
    cheaper = []

    for p in range(P):
        rivals = [m for m in members if Q[m][p] <= Q[champion][p] + 1e-6]  # Adv± comes from an SDP (D52)
        reach = metric[i, p] < 1.0
        ok = all(metric[names.index(m), p] > (1 + tau) * metric[i, p] for m in rivals)
        won_point = bool(reach and ok)
        won.append(won_point)

        if won_point:
            p_pt = max((max(float(np.mean(bd[m][:, p] <= tau)), 1 / (n_boot + 1)) for m in rivals), default=0.0)
        else:
            p_pt = 0.0
        p_point.append(p_pt)

        cheaper_points = [float(np.percentile(bd[m][:, p], 95)) < 0 for m in rivals]
        cheaper.append(any(cheaper_points))

    wins = sum(won)
    p_area = max([q for q, w in zip(p_point, won) if w], default=1.0)

    return {"won": won, "p_point": p_point, "wins": int(wins), "p_area": float(p_area), "claim": bool(wins >= 3), "loss": bool(2 * sum(cheaper) > P)}