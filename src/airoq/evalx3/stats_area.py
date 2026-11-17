import numpy as np

def _base(name):
    return name[:-2] if name.endswith("-F") else name

def n_params(name, cands) -> int:
    base = _base(name)
    if base in cands:
        k = len(cands[base]["names"])
    elif base in ("CA6", "CA6+"):
        k = 4
    else:
        k = 1
    return k + (1 if name.endswith("-F") else 0)

def is_ml(name, cands) -> bool:
    base = _base(name)
    if base in cands:
        return cands[base]["class"] == "ml"
    return base.startswith("CA")

def members(names, cands, cls) -> list:
    return [n for n in names if _base(n) in cands and cands[_base(n)]["class"] == cls]

def combine(tables, mode) -> tuple:
    if mode == "concat":
        return np.hstack([t["metric"] for t in tables]), np.concatenate([t["void"] for t in tables])
    ms = np.array([t["metric"] for t in tables])
    vs = np.array([t["void"] for t in tables])
    w = (~vs)[:, None, :].astype(float)
    all_void = vs.all(axis=0)
    w = np.where(all_void[None, None, :], 1.0, w)
    return (ms * w).sum(axis=0) / w.sum(axis=0), all_void

def score(metric, void) -> np.ndarray:
    nv = ~np.asarray(void, dtype=bool)
    if not nv.any():
        nv = np.ones(len(nv), dtype=bool)
    return np.asarray(metric, dtype=float)[:, nv].mean(axis=1)

def best(names, metric, void, allowed) -> str:
    s = score(metric, void)
    return min(allowed, key=lambda n: s[names.index(n)])

def verdict(d, m_b, boot, void) -> dict:
    nv = ~void
    points = int(nv.sum())
    point_lo, point_hi = np.percentile(boot, 2.5, axis=0), np.percentile(boot, 97.5, axis=0)
    if points == 0:
        return {"points": 0, "wins": 0, "stat": 0.0, "lo": 0.0, "hi": 0.0, "p": 1.0, "point_lo": point_lo, "point_hi": point_hi,
                "sig_loss_points": 0, "claim": False, "loss": False, "void": True}
    wins = int((d[nv] < 0).sum())
    stat = float(np.mean(d[nv] / m_b[nv]))
    sb = (boot[:, nv] / m_b[nv]).mean(axis=1)
    lo, hi = np.percentile(sb, [2.5, 97.5])
    p = min(1.0, max(2 * min(np.mean(sb >= 0), np.mean(sb <= 0)), 1 / (len(sb) + 1)))
    sig_loss_points = int((point_lo[nv] > 0).sum())
    claim = bool(wins * 2 > points and sig_loss_points == 0 and stat < 0)
    return {"points": points, "wins": wins, "stat": stat, "lo": float(lo), "hi": float(hi), "p": float(p), "point_lo": point_lo,
            "point_hi": point_hi, "sig_loss_points": sig_loss_points, "claim": claim, "loss": bool(lo > 0),
            "void": bool(points * 2 < len(void))}

def holm(pvals) -> dict:
    m = len(pvals)
    out = {}
    run = 0.0
    for j, (name, p) in enumerate(sorted(pvals.items(), key=lambda kv: kv[1])):
        run = max(run, (m - j) * p)
        out[name] = min(1.0, run)
    return out

def final(v, p_adj) -> str:
    if v["void"]:
        return "VOID"
    if v["claim"] and p_adj < 0.05:
        return "WIN"
    return "LOSS" if v["loss"] else "TIE"
