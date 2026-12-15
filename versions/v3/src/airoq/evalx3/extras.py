import html
import numpy as np
from airoq.evalx3.risk import op_index

COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#7f7f7f"]


def auc(err, cost, e0) -> float:
    err = np.asarray(err, float)
    cost = np.asarray(cost, float)
    order = np.argsort(err, kind="stable")
    err, cost = err[order], cost[order]
    if err[-1] < e0:
        err, cost = np.append(err, e0), np.append(cost, 0.0)
    if err[0] > 0:
        err, cost = np.insert(err, 0, 0.0), np.insert(cost, 0, 1.0)
    return float(np.sum((err[1:] - err[:-1]) * (cost[1:] + cost[:-1]) / 2) / e0)


def op_berr(res, router, target):
    r = list(res["routers"]).index(router)
    k = op_index(np.asarray(res["eps"], float), target)
    return np.asarray(res["berr"], float)[r, k]


def realised(res, router, target) -> float:
    berr = op_berr(res, router, target)
    return float(res["offset"] + berr.sum() / np.asarray(res["batoms"], float).sum())


def block_stats(res, router, target, factor) -> dict:
    blk = res["offset"] + op_berr(res, router, target) / np.asarray(res["batoms"], float)
    p95 = np.percentile(blk, 95)
    return {"blocks": int(blk.size), "realised_over_target": float(blk.mean() / target), "miss_rate": float(np.mean(blk > factor * target)),
            "worst": float(blk.max()), "p95": float(p95), "p99": float(np.percentile(blk, 99)), "cvar95": float(blk[blk >= p95].mean())}


def quantum_reads(frac, reads_per_call) -> float:
    return float((np.pi / 2) * np.sqrt(frac) * reads_per_call)


def gap_closed(x, cu, oracle) -> float:
    return float("nan") if cu == oracle else float((cu - x) / (cu - oracle))


def dollars(cost_frac, ml_frac, executions, exec_price, miss_rate, penalty) -> dict:
    all_ = executions * exec_price
    router = cost_frac * all_
    return {"route_all": all_, "router": router, "saving_vs_all": all_ - router, "saving_vs_ml": ml_frac * all_ - router,
            "risk_weighted": router + penalty * miss_rate}


def pareto_svg(curves, title, width=640, height=420) -> str:
    m = 50
    emax = max(float(np.max(e)) for e, _ in curves.values()) or 1.0
    sx = lambda e: m + e / emax * (width - 2 * m)
    sy = lambda c: height - m - c * (height - 2 * m)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">']
    out.append(f'<text x="{width / 2}" y="20" text-anchor="middle">{html.escape(title)}</text>')
    out.append(f'<line x1="{m}" y1="{height - m}" x2="{width - m}" y2="{height - m}" stroke="black"/>')
    out.append(f'<line x1="{m}" y1="{m}" x2="{m}" y2="{height - m}" stroke="black"/>')
    out.append(f'<text x="{width / 2}" y="{height - 10}" text-anchor="middle">error per atom</text>')
    out.append(f'<text x="14" y="{height / 2}" text-anchor="middle" transform="rotate(-90 14 {height / 2})">cost fraction</text>')
    for i, (label, (err, cost)) in enumerate(curves.items()):
        color = COLORS[i % len(COLORS)]
        err, cost = np.asarray(err, float), np.asarray(cost, float)
        order = np.argsort(err, kind="stable")
        pts = " ".join(f"{sx(e):.1f},{sy(c):.1f}" for e, c in zip(err[order], cost[order]))
        out.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{pts}"/>')
        out.append(f'<text x="{width - m - 10}" y="{m + 16 * i + 10}" text-anchor="end" fill="{color}">{html.escape(label)}</text>')
    out.append("</svg>")
    return "\n".join(out)
