import numpy as np

from airoq.evalx3.stats_area import final, holm
from airoq.v4.verdict4 import evaluate4, t2_points, t3_price


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return plain(x.tolist())
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x)
    return x


def verdicts(data, champs, cands, Q, members_t2, n_boot, boot_seed) -> dict:
    rep = {}
    for t in ("T1", "T4", "T5"):
        if t not in data:
            continue
        e = evaluate4(data[t], champs[t], cands, n_boot, boot_seed)
        v = e["verdict"]
        rep[t] = {"champion": e["champion"], "ml_star": e["ml_star"], "cu_star": e["cu_star"], "k": e["k"], "d": e["d"], "stat": v["stat"], "lo": v["lo"], "hi": v["hi"],
                  "p": v["p"], "wins": v["wins"], "points": v["points"], "claim": v["claim"], "loss": v["loss"], "void": v["void"],
                  "point_lo": np.asarray(v["point_lo"]).tolist(), "point_hi": np.asarray(v["point_hi"]).tolist(),
                  "champion_metric": e["champion_metric"], "ml_metric": e["ml_metric"]}
    if "T2" in data:
        rep["T2"] = dict(t2_points(data["T2"], champs["T2"], members_t2, Q, n_boot, boot_seed), champion=champs["T2"])
    if "T3" in champs and "T1" in data:
        rep["T3"] = dict(t3_price(data["T1"], champs["T3"], cands, n_boot, boot_seed), champion=champs["T3"])
    family = {}  # only tests that claim enter the Holm family
    for t in ("T1", "T4", "T5"):
        if t in rep and rep[t]["claim"]:
            family[t] = rep[t]["p"]
    if "T2" in rep and rep["T2"]["claim"]:
        family["T2"] = rep["T2"]["p_area"]
    if "T3" in rep and rep["T3"]["supported"]:
        family["T3"] = rep["T3"]["p"]
    adj = holm(family)
    rep["holm"] = adj
    for t in [k for k in rep if k != "holm"]:
        rep[t]["p_holm"] = adj.get(t)
    for t in ("T1", "T4", "T5"):
        if t in rep:
            rep[t]["status"] = final({"void": rep[t]["void"], "claim": rep[t]["claim"], "loss": rep[t]["loss"]}, adj.get(t, 1.0))
    if "T2" in rep:
        if rep["T2"]["claim"] and adj["T2"] < 0.05:
            rep["T2"]["status"] = "WIN"
        else:
            rep["T2"]["status"] = "LOSS" if rep["T2"]["loss"] else "TIE"
    if "T3" in rep:
        rep["T3"]["status"] = "SUPPORTED" if rep["T3"]["supported"] and adj["T3"] < 0.05 else "NOT SUPPORTED"
    return plain(rep)


def fmt(x):
    return "-" if x is None else f"{float(x):.4f}"


def markdown(rep) -> str:
    lines = ["| test | champion | comparator | status | statistic | p | p (Holm) |", "|---|---|---|---|---|---|---|"]
    for t, r in rep.items():
        if t == "holm":
            continue
        if t == "T2":
            stat, p = f"{r.get('wins')}/4", r.get("p_area")
        elif t == "T3":
            stat, p = fmt(r.get("pi")), r.get("p")
        else:
            stat, p = fmt(r.get("stat")), r.get("p")
        lines.append(f"| {t} | {r.get('champion', '-')} | {r.get('ml_star') or '-'} | {r.get('status', '-')} | {stat} | {fmt(p)} | {fmt(r.get('p_holm'))} |")
    return "\n".join(lines)
