import json, sys
import numpy as np
sys.path.insert(0, "src")
exec(open("pm_analysis.py").read().split("out = {}")[0])   # reuse setup: data, ML, routers
from airo_qs.evaluation.protocol import interp_cost_at_error, BooleanFunctionRouter
EG = cfg["experiments"]["eps_grid"]; TG = [0.005, 0.010, 0.020, 0.030]
def curve_router(r):
    pts = []
    for e in EG:
        i = r.choose("eps", e); z = r.route(i, ST)
        pts.append((ST.err_w[~z].sum(), ST.cost_w[z].sum() / ST.cost_w.sum()))
    return np.array(pts)
def score_router_curve(fv, ft):
    e, c, t = score_curve(fv, SV.err_w, SV.cost_w, SV.feasible)
    pts = []
    for eps in EG:
        i = select(e, c, "eps", eps); z = (ft >= t[i]) & ST.feasible
        pts.append((ST.err_w[~z].sum(), ST.cost_w[z].sum() / ST.cost_w.sum()))
    return np.array(pts)
def rank_cost(split, kind):
    ehat = split.ml_s["e_hat"].to_numpy() * split.df["n_sites"].to_numpy()
    return {"ehat_per_cost": ehat / split.cost_w, "p_ehat_per_cost": split.ml_s["p"].to_numpy() * ehat / split.cost_w}[kind]
curves = {n: curve_router(R[n]) for n in ("C", "D", "D-coarse", "D-noML", "D-vote", "C+", "Oracle")}
for k in ("ehat_per_cost", "p_ehat_per_cost"):
    curves["CA:" + k] = score_router_curve(rank_cost(SV, k), rank_cost(ST, k))
res = {n: {str(t): float(interp_cost_at_error(c[:, 0], c[:, 1], t)) for t in TG} for n, c in curves.items()}
json.dump(res, open("pm2_out.json", "w"), indent=1)
for n, d in res.items(): print(f"{n:18s}", {k: round(v, 4) for k, v in d.items()})
