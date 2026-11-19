import numpy as np
from airoq.spv4.amplitude import column_signals, w_minus_soft, w_plus_soft

QS = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]

def witnesses(P, X):
    S = column_signals(P.var, P.val, X)
    wp = np.array([w_plus_soft(P.A, P.t, s) for s in S])
    wm = np.array([w_minus_soft(P.A, P.t, s) for s in S])
    return wp, wm

def decide3(wp, wm, lam1, lam0):
    acc = wp <= lam1
    rej = ~acc & (wm <= lam0)
    return np.where(acc, 1, np.where(rej, 0, -1))

def decided_metrics(dec, ml_route, e, c):
    D = dec >= 0
    route = dec == 1
    ml_route = np.asarray(ml_route, bool)
    return {"defer_rate": float(np.mean(dec == -1)), "sp_cost": float(c[D & route].sum()), "ml_cost": float(c[D & ml_route].sum()),
            "sp_err": float(e[D & ~route].sum()), "ml_err": float(e[D & ~ml_route].sum())}

def choose_lams(wp, wm, ml_route, e, c, qs=QS):
    fp, fm = wp[np.isfinite(wp)], wm[np.isfinite(wm)]
    if fp.size == 0 or fm.size == 0:
        return None
    best = None
    for l1 in np.quantile(fp, qs):
        for l0 in np.quantile(fm, qs):
            m = decided_metrics(decide3(wp, wm, l1, l0), ml_route, e, c)
            if 0.10 <= m["defer_rate"] <= 0.60 and m["sp_err"] <= m["ml_err"]:
                gain = m["ml_cost"] - m["sp_cost"]
                if best is None or gain > best[0]:
                    best = (gain, l1, l0)
    return None if best is None else (float(best[1]), float(best[2]))