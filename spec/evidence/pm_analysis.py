"""Postmortem diagnostics for the span-program router D (one seed). Scratch script, not part of the package."""
import json
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from airo_qs.config import load_config, paths
from airo_qs.data.dataset import load_dataset
from airo_qs.evaluation.protocol import (fit_ml, make_split, build_routers, evaluate, truth_tables, BooleanFunctionRouter,
                                         FINE_P, score_curve, select)
from airo_qs.routing.routers import SIGNALS
from airo_qs.span_program import all_inputs

cfg = load_config("configs/default.yaml")
P = paths(cfg)
df = load_dataset(P["dataset"])
hw = P["results"] / "hw_fit.json"
if hw.exists():
    from airo_qs.quantum.hw_model import attach_hw_columns
    df = attach_hw_columns(df, json.loads(hw.read_text()), cfg["quantum_cost"]["hva_layers"])
seed = cfg["seed"]
tr, va, te = [df[df.split == s].reset_index(drop=True) for s in ("train", "val", "test")]
m_s, m_a = fit_ml(tr, cfg, seed, n_jobs=2)
STR, SV, ST = (make_split(d, m_s, m_a) for d in (tr, va, te))
R = build_routers(SV, STR.signals, include_knapsack=False)
print("routers built", flush=True)
out = {}
EPS = [0.005, 0.010, 0.020]
n_at = ST.n_atoms

def summ(z, split=ST):
    e = evaluate(split, z)
    e["cost_frac"] = e["cost"] / split.cost_w.sum()
    return {k: float(e[k]) for k in ("error", "fnr", "precision", "fraction_routed", "cost_frac")}

out["op_points"] = {}
for eps in EPS:
    row = {}
    for n in ("C", "C-grid", "D", "D-coarse", "D-noML", "D-vote"):
        r = R[n]
        i = r.choose("eps", eps)
        z = r.route(i, ST)
        d = summ(z)
        d["val_err"] = float(r.err[i]); d["val_cost_frac"] = float(r.cost[i] / SV.cost_w.sum())
        if hasattr(r, "combos"):
            d["thresholds"] = {nm: float(r.combos[i, k]) for k, nm in enumerate(r.br.active)}
        else:
            d["thresholds"] = {"P": float(r.thr[i])}
        row[n] = d
    out["op_points"][f"{eps}"] = row

out["clauses"] = {}
for eps in EPS:
    r = R["D"]
    i = r.choose("eps", eps)
    th = {nm: float(r.combos[i, k]) for k, nm in enumerate(r.br.active)}
    B = r.br.bits(ST.signals, th).astype(bool)
    I, Pb, C, S, D, U = (B[:, k] for k in range(6))
    gate = C & (S | D | U)
    z = I | Pb | gate
    crit = ST.df["critical"].to_numpy().astype(bool)
    Ec = ST.df["E_c"].to_numpy()
    cost = ST.cost_w
    def part(mask):
        return {"n": int(mask.sum()), "crit": int((mask & crit).sum()), "prec": float((mask & crit).sum() / max(mask.sum(), 1)),
                "Ec_share": float(Ec[mask].sum() / Ec[z].sum()), "cost_share": float(cost[mask].sum() / cost[z].sum())}
    out["clauses"][f"{eps}"] = {
        "thresholds": th, "routed": int(z.sum()),
        "I_only": part(I & ~Pb & ~gate), "P_only": part(Pb & ~I & ~gate), "gate_only": part(gate & ~I & ~Pb),
        "P_and_I": part(Pb & I), "P_and_gate_not_I": part(Pb & gate & ~I), "I_and_gate_not_P": part(I & gate & ~Pb),
        "any_P": part(Pb), "any_I": part(I), "any_gate": part(gate),
        "bit_rates": {nm: float(B[:, k].mean()) for k, nm in enumerate(SIGNALS)},
    }

out["misses"] = {}
eps = 0.010
crit = ST.df["critical"].to_numpy().astype(bool)
zs = {}
for n in ("C", "D"):
    r = R[n]; zs[n] = r.route(r.choose("eps", eps), ST)
for n, z in zs.items():
    miss = crit & ~z
    t = ST.df.assign(miss=miss, crit=crit)
    by_sys = t[t.crit].groupby("system").agg(n=("miss", "size"), miss=("miss", "sum"))
    by_sys["fnr"] = by_sys["miss"] / by_sys["n"]
    by_n = t[t.crit].groupby("n_sites").agg(n=("miss", "size"), miss=("miss", "sum"))
    by_n["fnr"] = by_n["miss"] / by_n["n"]
    out["misses"][n] = {"total_missed": int(miss.sum()), "total_crit": int(crit.sum()),
                        "missed_Ec_per_atom": float(ST.df.loc[miss, "E_c"].sum() / n_at),
                        "by_system": by_sys.round(4).reset_index().to_dict("records"),
                        "by_n_sites": by_n.round(4).reset_index().to_dict("records"),
                        "missed_p_median": float(ST.signals.loc[miss, "P"].median()) if miss.any() else None}
out["misses"]["D_misses_C_catches"] = int((crit & ~zs["D"] & zs["C"]).sum())
out["misses"]["C_misses_D_catches"] = int((crit & ~zs["C"] & zs["D"]).sum())
print("misses done", flush=True)

def tuned_cost(table, active, per_signal, eps_list=EPS):
    br = BooleanFunctionRouter("x", table, active, per_signal=per_signal).fit(SV, STR.signals)
    res = {}
    for e_ in eps_list:
        i = br.choose("eps", e_)
        res[f"{e_}"] = summ(br.route(i, ST))
    return res

X = all_inputs(6)
fD = truth_tables()["full"][1]
fine = {"P": FINE_P}
out["drop_bit"] = {"none": tuned_cost(fD, SIGNALS, fine)}
for b in SIGNALS:
    out["drop_bit"][b] = tuned_cost(fD, tuple(s for s in SIGNALS if s != b), fine)
    print("drop", b, flush=True)
def tbl(fn):
    return np.array([fn(*[bool(v) for v in x]) for x in X], bool)
out["clause_only"] = {
    "P": tuned_cost(tbl(lambda I, P_, C, S, D, U: P_), ("P",), fine),
    "I|P": tuned_cost(tbl(lambda I, P_, C, S, D, U: I or P_), ("I", "P"), fine),
    "P|(C&(S|D|U))": tuned_cost(tbl(lambda I, P_, C, S, D, U: P_ or (C and (S or D or U))), ("P", "C", "S", "D", "U"), fine),
    "P|(C&U)": tuned_cost(tbl(lambda I, P_, C, S, D, U: P_ or (C and U)), ("P", "C", "U"), fine),
    "P|U": tuned_cost(tbl(lambda I, P_, C, S, D, U: P_ or U), ("P", "U"), fine),
    "I|P|C": tuned_cost(tbl(lambda I, P_, C, S, D, U: I or P_ or C), ("I", "P", "C"), fine),
}
print("clause_only done", flush=True)

from sklearn.linear_model import LogisticRegression
def logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4); return np.log(p / (1 - p))
def feats(s):
    return np.column_stack([logit(s.signals["P"].to_numpy()), s.signals["U"], s.signals["I"], s.signals["C"], s.signals["S"], s.signals["D"]])
bases = SV.df["base_id"].unique()
rng = np.random.default_rng(0)
fold = dict(zip(bases, rng.integers(0, 2, len(bases))))
fo = SV.df["base_id"].map(fold).to_numpy()
Xv, yv = feats(SV), SV.df["critical"].to_numpy()
mu, sd = Xv.mean(0), Xv.std(0)
oof = np.zeros(len(yv))
for f in (0, 1):
    m = LogisticRegression(max_iter=2000).fit((Xv[fo != f] - mu) / sd, yv[fo != f])
    oof[fo == f] = m.predict_proba((Xv[fo == f] - mu) / sd)[:, 1]
mfull = LogisticRegression(max_iter=2000).fit((Xv - mu) / sd, yv)
score_t = mfull.predict_proba((feats(ST) - mu) / sd)[:, 1]
e, c, t = score_curve(oof, SV.err_w, SV.cost_w, SV.feasible)
cont = {}
for e_ in EPS:
    i = select(e, c, "eps", e_)
    cont[f"{e_}"] = summ((score_t >= t[i]) & ST.feasible)
out["continuous_logistic"] = {"coef_std": dict(zip(["logitP", "U", "I", "C", "S", "D"], map(float, mfull.coef_[0]))), "test": cont}
def rank_cost(split, kind):
    ehat = split.ml_s["e_hat"].to_numpy() * split.df["n_sites"].to_numpy()
    if kind == "ehat_per_cost":
        return ehat / split.cost_w
    if kind == "p_ehat_per_cost":
        return split.ml_s["p"].to_numpy() * ehat / split.cost_w
    return split.ml_s["p"].to_numpy() / split.cost_w
out["cost_aware_rankings"] = {}
for kind in ("p_per_cost", "ehat_per_cost", "p_ehat_per_cost"):
    e, c, t = score_curve(rank_cost(SV, kind), SV.err_w, SV.cost_w, SV.feasible)
    d = {}
    for e_ in EPS:
        i = select(e, c, "eps", e_)
        d[f"{e_}"] = summ((rank_cost(ST, kind) >= t[i]) & ST.feasible)
    out["cost_aware_rankings"][kind] = d
out["reference"] = {n: {f"{e_}": summ(R[n].route(R[n].choose("eps", e_), ST)) for e_ in EPS} for n in ("C", "C+", "Oracle")}
out["reference"]["B2"] = {f"{e_}": summ(R["B2"].route(R["B2"].choose("eps", e_), ST)) for e_ in EPS}

r = R["D"]
i0 = r.choose("eps", 0.010)
base = r.combos[i0]
frag = []
for k, nm in enumerate(r.br.active):
    lv = np.array(r.br.levels[nm])
    cur = base[k]
    pos = int(np.flatnonzero((lv == cur) | (np.isinf(lv) & np.isinf(cur) & (np.sign(lv) == np.sign(cur))))[0])
    for dpos in (-1, 1):
        if 0 <= pos + dpos < len(lv):
            th = {n2: float(base[j]) for j, n2 in enumerate(r.br.active)}
            th[nm] = float(lv[pos + dpos])
            zf = r.br.route_with(SV.signals, th) & SV.feasible
            d = summ(r.br.route_with(ST.signals, th) & ST.feasible)
            d.update({"bit": nm, "step": dpos, "new_threshold": th[nm], "val_err": float(SV.err_w[~zf].sum())})
            frag.append(d)
out["fragility"] = {"base_test": summ(r.route(i0, ST)), "base_val_err": float(r.err[i0]), "neighbours": frag}
gap = []
for e_ in cfg["experiments"]["eps_grid"]:
    row = {"eps": e_}
    for n in ("C", "D"):
        rr = R[n]; i = rr.choose("eps", e_)
        row[n + "_val_err"] = float(rr.err[i]); row[n + "_test_err"] = summ(rr.route(i, ST))["error"]
    gap.append(row)
out["val_test_gap"] = gap

t = ST.df.assign(cost=ST.cost_w)
g = t.groupby("n_sites").agg(n=("cost", "size"), crit_rate=("critical", "mean"), mean_cost=("cost", "mean"), Ec_sum=("E_c", "sum"))
g["Ec_share"] = g["Ec_sum"] / g["Ec_sum"].sum(); g["cost_share"] = g["n"] * g["mean_cost"] / t["cost"].sum()
out["by_size"] = g.round(4).reset_index().to_dict("records")
gs = t.groupby("system").agg(n=("cost", "size"), crit_rate=("critical", "mean"), Ec_sum=("E_c", "sum"), mean_cost=("cost", "mean"))
out["by_system"] = gs.round(4).reset_index().to_dict("records")
out["cost_spread"] = {"min": float(t.cost.min()), "median": float(t.cost.median()), "max": float(t.cost.max()), "ratio_max_min": float(t.cost.max() / t.cost.min())}
Ecs = np.sort(t["E_c"].to_numpy())[::-1]
out["Ec_concentration"] = {"top10pct_share": float(Ecs[: len(Ecs) // 10].sum() / Ecs.sum()), "top32pct_share": float(Ecs[: int(0.327 * len(Ecs))].sum() / Ecs.sum())}
ec_site = ST.df["E_c_site"].to_numpy()
out["label_boundary"] = {"frac_within_20pct_of_tol": float(np.mean(np.abs(ec_site - 0.07) <= 0.014)),
                         "Ec_share_in_critical_regions": float(ST.df.loc[ST.df.critical == 1, "E_c"].sum() / ST.df["E_c"].sum())}
out["signal_corr"] = ST.signals.corr(method="spearman").round(3).to_dict()
out["signal_spearman_vs_Ec_site"] = {k: float(pd.Series(ST.signals[k]).corr(ST.df["E_c_site"], method="spearman")) for k in SIGNALS}
json.dump(out, open("/tmp/aq/pm_out.json", "w"), indent=1, default=float)
print("done", flush=True)
