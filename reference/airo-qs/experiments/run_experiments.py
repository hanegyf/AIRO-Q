"""Run the AIRO-QS experiments.  Usage:

    python experiments/run_experiments.py --config configs/default.yaml [--only main,loso,shift,robust,hardware]

Stages (each writes its own files under results/<tag>/ and can be re-run alone):
    exp1      routing correctness (exhaustive truth-table + dataset-level agreement, witness sizes)
    main      Exps 2-4 + ablation: 5 seeds x (ML retrain, tune on val, evaluate on test), cluster bootstrap
    loso      Exp 5a: leave-one-chemical-system-out generalisation
    shift     Exp 5b: condition-shift generalisation (temperature, vacancy density)
    robust    Exp 6a-c: threshold perturbation, feature noise, imperfect / noisy quantum solver
    hardware  Exp 6d + H4: qubit / depth limits, resource-aware routing
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import replace

import joblib
import numpy as np
import pandas as pd

from airo_qs.config import load_config, paths
from airo_qs.data.dataset import load_dataset
from airo_qs.evaluation.metrics import ci, cluster_bootstrap_weights
from airo_qs.evaluation.protocol import (
    FEATS_ALL, FEATS_STRUCT, bootstrap_curves, build_routers, evaluate, fit_ml, interp_cost_at_error, make_split,
    truth_tables,
)
from airo_qs.quantum.noise_model import break_even_p2q, identity_coefficient_from_row, quantum_region_error
from airo_qs.span_program import all_inputs, boolean_f_array, boolean_f_noml_array, pattern_index, routing_span_program
from airo_qs.routing.routers import SIGNALS

FRONTIER = ["B2", "C", "C-grid", "C+", "D", "D-coarse", "D-noML", "D-vote", "Oracle", "D-RA", "RA-nogate"]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ----------------------------------------------------------------------------------------------------- helpers
def load_df(cfg, P):
    df = load_dataset(P["dataset"])
    fit_path = P["results"] / "hw_fit.json"
    if fit_path.exists():
        from airo_qs.quantum.hw_model import attach_hw_columns
        df = attach_hw_columns(df, json.loads(fit_path.read_text()), cfg["quantum_cost"]["hva_layers"])
    else:
        log("WARNING: hw_fit.json missing; depth / n_cx columns not available (run experiments/fit_hw_model.py)")
    return df


def models_for_seed(cfg, P, train, seed):
    cache = P["results"] / "cache"
    cache.mkdir(exist_ok=True)
    f = cache / f"ml_seed{seed}.joblib"
    if f.exists():
        return joblib.load(f)
    m = fit_ml(train, cfg, seed)
    joblib.dump(m, f)
    return m


def splits(df, models, feasible=None):
    tr, va, te = [df[df.split == s].reset_index(drop=True) for s in ("train", "val", "test")]
    m_s, m_a = models
    f = {}
    for nm, d in (("train", tr), ("val", va), ("test", te)):
        f[nm] = make_split(d, m_s, m_a, None if feasible is None else feasible(d))
    return f["train"], f["val"], f["test"]


def point_row(split, z, **kw):
    r = evaluate(split, z)
    r.update(kw)
    return r


def route_all_cost(split):
    return float(split.cost_w[split.feasible].sum())


# ----------------------------------------------------------------------------------------------------- Exp 1
def exp1(cfg, P, df):
    """Routing correctness.  (a) all 64 bit patterns; (b) every dataset row; (c) witness sizes."""
    out = {}
    X = all_inputs(6)
    tt = truth_tables()
    for name, (ref, via_sp) in tt.items():
        out[f"truth_table_{name}"] = {"n_patterns": 64, "mismatches": int((ref != via_sp).sum())}
    sp = routing_span_program()
    tab = sp.witness_table()
    acc = np.asarray(tab["accept"], bool)
    Wp, Wm, W = sp.witness_sizes()
    out["witness_size"] = {
        "program_dimension_d_and_columns": list(sp.A.shape),
        "n_accepted_inputs": int(acc.sum()), "n_rejected_inputs": int((~acc).sum()),
        "positive_witness_size_squared_min_max": [float(np.min(tab["w_plus"][acc])), float(np.max(tab["w_plus"][acc]))],
        "negative_witness_size_squared_min_max": [float(np.min(tab["w_minus"][~acc])), float(np.max(tab["w_minus"][~acc]))],
        "W_plus": Wp, "W_minus": Wm, "witness_size_W": W,
        "unweighted_formula_program": True,
    }
    # (b) dataset level: tune the D router on one seed, push EVERY row through span program and through the plain Boolean code
    seed = cfg["seed"]
    tr = df[df.split == "train"]
    models = models_for_seed(cfg, P, tr, seed)
    STR, SV, ST = splits(df, models)
    R = build_routers(SV, STR.signals, include_knapsack=False)
    mism = 0
    n_rows = 0
    for eps in cfg["experiments"]["eps_grid"]:
        i = R["D"].choose("eps", eps)
        th = {n: float(R["D"].combos[i, k]) for k, n in enumerate(R["D"].br.active)}
        for S in (STR, SV, ST):
            bits = R["D"].br.bits(S.signals, th)
            z_sp = R["D"].br.table[pattern_index(bits)]
            z_bool = boolean_f_array(bits)
            mism += int((z_sp != z_bool).sum())
            n_rows += len(z_sp)
    out["dataset_level"] = {"rows_checked": n_rows, "mismatches": mism,
                            "operating_points": len(cfg["experiments"]["eps_grid"])}
    (P["results"] / "exp1_routing_correctness.json").write_text(json.dumps(out, indent=2))
    log("exp1:", json.dumps(out)[:300])


# ----------------------------------------------------------------------------------------------------- main
def run_seed(cfg, P, df, k, with_knapsack=True):
    ex = cfg["experiments"]
    seed = cfg["seed"] + k
    models = models_for_seed(cfg, P, df[df.split == "train"], seed)
    STR, SV, ST = splits(df, models)
    R = build_routers(SV, STR.signals, include_knapsack=with_knapsack, gate_eps=ex["gate_eps"])
    return seed, STR, SV, ST, R


def main_stage(cfg, P, df):
    ex = cfg["experiments"]
    rows, cls_rows = [], []
    Zs, names_all = {}, None
    W = None
    boot = {}
    for k in range(ex["n_seeds"]):
        t0 = time.time()
        ck = P["results"] / "cache" / f"main_seed{cfg['seed'] + k}.joblib"
        if ck.exists():                                   # resume after an interruption: this seed is already finished
            r_k, c_k, b_k = joblib.load(ck)
            rows += r_k
            cls_rows += c_k
            boot[cfg["seed"] + k] = b_k
            log(f"main seed {cfg['seed'] + k} loaded from cache")
            continue
        n_rows0, n_cls0 = len(rows), len(cls_rows)
        seed, STR, SV, ST, R = run_seed(cfg, P, df, k)
        if W is None:
            W = cluster_bootstrap_weights(ST.df["base_id"].to_numpy(), ex["n_boot"], cfg["seed"])
        names = [n for n in FRONTIER if n in R]
        zs = []
        for n in ["A", "B1"] + names:
            r = R[n]
            if n in ("A", "B1"):
                z = r.route(0, ST)
                rows.append(point_row(ST, z, seed=seed, router=n, mode="fixed", value=np.nan, val_err=r.err[0], val_cost=r.cost[0]))
                continue
            for eps in ex["eps_grid"]:
                i = r.choose("eps", eps)
                z = r.route(i, ST)
                ve, vc = _val_point(r, i)
                rows.append(point_row(ST, z, seed=seed, router=n, mode="eps", value=eps, val_err=ve, val_cost=vc))
                zs.append((n, eps, z))
            tot = route_all_cost(SV)
            for f in ex["budget_fracs"]:
                i = r.choose("budget", f * tot)
                z = r.route(i, ST)
                ve, vc = _val_point(r, i)
                rows.append(point_row(ST, z, seed=seed, router=n, mode="budget", value=f, val_err=ve, val_cost=vc))
                zs.append((n, ("b", f), z))
        # AUROC of the continuous scores (threshold-free ranking quality) on test
        from sklearn.metrics import roc_auc_score
        y = ST.df["critical"].to_numpy()
        sc = {"P (ML structure)": ST.signals["P"], "P (ML all features)": ST.ml_a["p"], "I (UHF instability)": ST.signals["I"],
              "C (corr. index)": ST.signals["C"], "S (strain)": ST.signals["S"], "D (defects)": ST.signals["D"], "U (uncertainty)": ST.signals["U"]}
        for nm, v in sc.items():
            cls_rows.append({"seed": seed, "score": nm, "auroc": float(roc_auc_score(y, v))})
        # ML quality: calibration (ECE) and Brier
        for tag, ml in (("structure", ST.ml_s), ("all", ST.ml_a)):
            p = ml["p"].to_numpy()
            bins = np.linspace(0, 1, 11)
            idx = np.clip(np.digitize(p, bins) - 1, 0, 9)
            ece = sum(abs(y[idx == b].mean() - p[idx == b].mean()) * (idx == b).mean() for b in range(10) if (idx == b).any())
            cls_rows.append({"seed": seed, "score": f"ML {tag}: ECE", "auroc": float(ece)})
            cls_rows.append({"seed": seed, "score": f"ML {tag}: Brier", "auroc": float(np.mean((p - y) ** 2))})
        # uncertainty usefulness: is U higher where the ML is wrong?
        wrong = ((ST.ml_s["p"].to_numpy() >= 0.5) != y.astype(bool)).astype(int)
        cls_rows.append({"seed": seed, "score": "U predicts ML error (AUROC)", "auroc": float(roc_auc_score(wrong, ST.signals["U"]))})
        # bootstrap curves for this seed
        keys = [(n, e) for n, e, _ in zs]
        Z = np.stack([z for _, _, z in zs])
        err, cost, fnr, frac = bootstrap_curves(ST, Z, W)
        boot[seed] = {"keys": keys, "err": err, "cost": cost, "fnr": fnr, "frac": frac,
                      "route_all": float(ST.cost_w.sum()),
                      "err_A": float(ST.err_w.sum())}
        joblib.dump((rows[n_rows0:], cls_rows[n_cls0:], boot[seed]), ck)
        log(f"main seed {seed} done in {time.time()-t0:.0f}s")
    pd.DataFrame(rows).to_csv(P["results"] / "exp2_operating_points.csv", index=False)
    pd.DataFrame(cls_rows).to_csv(P["results"] / "exp2_scores.csv", index=False)
    _summarise_bootstrap(cfg, P, boot)


def _val_point(r, i):
    if isinstance(i, tuple):                   # best-single-descriptor router: (descriptor, index)
        e, c, _ = r.curves[i[0]]
        return float(e[i[1]]), float(c[i[1]])
    return float(r.err[i]), float(r.cost[i])


def _stack(boot, router, mode_eps=True):
    """For every seed, (B, K_r) arrays of the router's error / cost / FNR / frac along its eps-frontier."""
    out = []
    for seed, b in boot.items():
        sel = [j for j, (n, e) in enumerate(b["keys"]) if n == router and not isinstance(e, tuple)]
        out.append({k: b[k][:, sel] for k in ("err", "cost", "fnr", "frac")} | {"route_all": b["route_all"], "err_A": b["err_A"]})
    return out


def _cost_at_targets(stacks, targets):
    """Seed-averaged relative cost (fraction of route-everything cost) at each matched error target; (B+1 incl. point est.)."""
    res = {}
    for t in targets:
        per_seed = []
        for s in stacks:
            B = s["err"].shape[0]
            v = np.array([interp_cost_at_error(s["err"][b], s["cost"][b], t) for b in range(B)]) / s["route_all"]
            per_seed.append(v)
        res[t] = np.mean(np.stack(per_seed), axis=0)                     # (B,)
    return res


def _summarise_bootstrap(cfg, P, boot):
    ex = cfg["experiments"]
    targets = ex["targets"]
    routers = [n for n in FRONTIER if any(k[0] == n for k in next(iter(boot.values()))["keys"])]
    stacks = {n: _stack(boot, n) for n in routers}
    cost = {n: _cost_at_targets(stacks[n], targets) for n in routers}
    out = {"targets": targets, "cost_at_matched_error": {}, "paired_relative_difference": {}}
    for n in routers:
        out["cost_at_matched_error"][n] = {str(t): {"mean": float(np.nanmean(cost[n][t])), "ci": ci(cost[n][t])} for t in targets}
    base_pairs = [("D", "C"), ("D", "C-grid"), ("D", "C+"), ("D", "B2"), ("D", "D-noML"), ("C", "B2"), ("D-vote", "D"), ("D-coarse", "C"), ("D-RA", "D"), ("D-RA", "RA-nogate"), ("D", "Oracle")]
    for a, b in base_pairs:
        if a in cost and b in cost:
            d = {}
            for t in targets:
                rel = (cost[a][t] - cost[b][t]) / cost[b][t]
                d[str(t)] = {"mean": float(np.nanmean(rel)), "ci": ci(rel), "p_a_cheaper": float(np.nanmean(rel < 0))}
            out["paired_relative_difference"][f"{a} vs {b}"] = d
    # H2: FNR at equal (validation) budget -- paired over bootstrap replicates, averaged over seeds
    fnr_out, diff_out = {}, {}
    for f in ex["budget_fracs"]:
        per = {}
        for n in routers:
            vals = []
            for seed, b in boot.items():
                j = [i for i, k in enumerate(b["keys"]) if k == (n, ("b", f))]
                if j:
                    vals.append(b["fnr"][:, j[0]])
            if vals:
                per[n] = np.mean(np.stack(vals), axis=0)
        fnr_out[str(f)] = {n: {"mean": float(v.mean()), "ci": ci(v)} for n, v in per.items()}
        for a, b in (("D", "C"), ("D", "C-grid"), ("D", "C+"), ("D", "B2"), ("D", "D-noML"), ("D-coarse", "C")):
            if a in per and b in per:
                d = per[a] - per[b]
                diff_out[f"{a} - {b} @budget {f}"] = {"mean": float(d.mean()), "ci": ci(d), "p_a_lower": float((d < 0).mean())}
    out["fnr_at_equal_budget"] = fnr_out
    out["fnr_difference"] = diff_out
    (P["results"] / "exp4_bootstrap.json").write_text(json.dumps(out, indent=2))
    log("main: summary written")


# ----------------------------------------------------------------------------------------------------- Exp 5a
def _frontier_cost(R, ST, names, eps_grid, targets_abs):
    """Cost (fraction of route-all) at each absolute target error, interpolated along each router's test frontier."""
    out = {}
    for n in names:
        errs, costs = [], []
        for e in eps_grid:
            i = R[n].choose("eps", e)
            z = R[n].route(i, ST)
            ev = evaluate(ST, z)
            errs.append(ev["error"])
            costs.append(ev["cost"])
        errs, costs = np.array(errs), np.array(costs)
        out[n] = [interp_cost_at_error(errs, costs, t) / ST.cost_w.sum() for t in targets_abs]
    return out


def _generalisation(cfg, P, df, tag, train_mask, val_mask, test_mask, seed, names=("B2", "C", "C+", "D", "D-noML", "D-vote")):
    ex = cfg["experiments"]
    tr, va, te = df[train_mask(df)].reset_index(drop=True), df[val_mask(df)].reset_index(drop=True), df[test_mask(df)].reset_index(drop=True)
    m = fit_ml(tr, cfg, seed)
    STR, SV, ST = make_split(tr, *m), make_split(va, *m), make_split(te, *m)
    R = build_routers(SV, STR.signals, include_knapsack=False)
    errA = float(ST.err_w.sum())
    targets = [r * errA for r in ex["rel_targets"]]
    # the eps-grid must cover the held-out error range: use a grid scaled to the validation error, wide enough
    grid = np.geomspace(0.001, 0.8 * float(SV.err_w.sum()), 22)
    costs = _frontier_cost(R, ST, names, grid, targets)
    rows = []
    for n in names:
        for r, t, c in zip(ex["rel_targets"], targets, costs[n]):
            rows.append({"setting": tag, "router": n, "rel_target": r, "target_error": t, "cost_frac": c,
                         "n_train": len(tr), "n_test": len(te), "err_A_test": errA})
    return rows


def loso_stage(cfg, P, df):
    seed = cfg["seed"]
    rows = []
    for s in sorted(df.system.unique()):
        t0 = time.time()
        rows += _generalisation(
            cfg, P, df, f"LOSO:{s}",
            lambda d, s=s: (d.split == "train") & (d.system != s),
            lambda d, s=s: (d.split == "val") & (d.system != s),
            lambda d, s=s: (d.system == s),
            seed,
        )
        log(f"loso {s} done {time.time()-t0:.0f}s")
        pd.DataFrame(rows).to_csv(P["results"] / "exp5_loso.csv", index=False)
    _summarise_generalisation(P, "exp5_loso")


def shift_stage(cfg, P, df):
    seed = cfg["seed"]
    rows = []
    for nm, sh in cfg["experiments"]["shifts"].items():
        col = sh["col"]
        rows += _generalisation(
            cfg, P, df, f"shift:{nm}",
            lambda d, c=col, sh=sh: (d.split == "train") & (d[c] <= sh["train_max"]),
            lambda d, c=col, sh=sh: (d.split == "val") & (d[c] <= sh["train_max"]),
            lambda d, c=col, sh=sh: (d.split == "test") & (d[c] >= sh["test_min"]),
            seed,
        )
        # in-distribution reference for the same model: test rows from the training condition
        rows += _generalisation(
            cfg, P, df, f"indist:{nm}",
            lambda d, c=col, sh=sh: (d.split == "train") & (d[c] <= sh["train_max"]),
            lambda d, c=col, sh=sh: (d.split == "val") & (d[c] <= sh["train_max"]),
            lambda d, c=col, sh=sh: (d.split == "test") & (d[c] <= sh["train_max"]),
            seed,
        )
        pd.DataFrame(rows).to_csv(P["results"] / "exp5_shift.csv", index=False)
        log("shift", nm, "done")
    _summarise_generalisation(P, "exp5_shift")


def _summarise_generalisation(P, stem):
    d = pd.read_csv(P["results"] / f"{stem}.csv")
    rng = np.random.default_rng(0)
    out = {}
    for setting_prefix, g in d.groupby(d.setting.str.split(":").str[0]):
        res = {}
        piv = g.pivot_table(index=["setting", "rel_target"], columns="router", values="cost_frac")
        for rt in sorted(g.rel_target.unique()):
            sub = piv.xs(rt, level="rel_target")
            row = {}
            for a, b in (("D", "C"), ("D", "C+"), ("D", "B2"), ("D", "D-noML"), ("D-vote", "D")):
                if a in sub and b in sub:
                    rel = ((sub[a] - sub[b]) / sub[b]).replace([np.inf, -np.inf], np.nan).dropna().to_numpy()
                    if len(rel) == 0:
                        continue
                    bs = [rng.choice(rel, len(rel)).mean() for _ in range(2000)]
                    row[f"{a} vs {b}"] = {"mean_rel_diff": float(rel.mean()), "ci": ci(np.array(bs)), "n_settings": int(len(rel)),
                                          "a_cheaper_in": int((rel < 0).sum())}
            row["mean_cost_frac"] = {r: float(sub[r].mean()) for r in sub.columns}
            res[str(rt)] = row
        out[setting_prefix] = res
    (P["results"] / f"{stem}_summary.json").write_text(json.dumps(out, indent=2))


# ----------------------------------------------------------------------------------------------------- Exp 6a-c
def robust_stage(cfg, P, df):
    ex = cfg["experiments"]
    seed, STR, SV, ST, R = run_seed(cfg, P, df, 0, with_knapsack=False)
    tr = df[df.split == "train"]
    models = models_for_seed(cfg, P, tr, seed)
    rows = []
    eps = 0.01
    names = ["B2", "C", "C+", "D", "D-noML"]
    sel = {n: R[n].choose("eps", eps) for n in names}
    # (a) threshold perturbation (in training-set-quantile units).  Only for score routers and D.
    for n in ("C", "C+", "D"):
        for delta in [0.0] + ex["threshold_shift"]:
            if n == "D":
                i = sel[n]
                th = {m: float(R[n].combos[i, k]) for k, m in enumerate(R[n].br.active)}
                th2 = {}
                for m, v in th.items():
                    if not np.isfinite(v):
                        th2[m] = v
                        continue
                    q = float((STR.signals[m] <= v).mean())
                    th2[m] = float(np.quantile(STR.signals[m], np.clip(q + delta, 0.001, 0.999)))
                z = R[n].br.route_with(ST.signals, th2) & ST.feasible
            else:
                thr = R[n].thr[sel[n]]
                score = (lambda s: s.ml_s["p"].to_numpy()) if n == "C" else (lambda s: s.ml_a["p"].to_numpy())
                q = float((score(STR) <= thr).mean())
                thr2 = float(np.quantile(score(STR), np.clip(q + delta, 0.001, 0.999)))
                z = (score(ST) >= thr2) & ST.feasible
            rows.append(point_row(ST, z, test="threshold_shift", router=n, level=delta))
    # (b) input-feature noise at test time, thresholds frozen
    std = tr[FEATS_ALL].std()
    rng = np.random.default_rng(cfg["seed"] + 99)
    for s in ex["feature_noise"]:
        noisy = ST.df.copy()
        for c in FEATS_ALL:
            noisy[c] = noisy[c] + s * std[c] * rng.standard_normal(len(noisy))
        STn = make_split(noisy, *models)
        for n in names:
            z = R[n].route(sel[n], STn)
            rows.append(point_row(ST, z, test="feature_noise", router=n, level=s))     # truth labels / E_c are the clean ones
    pd.DataFrame(rows).to_csv(P["results"] / "exp6_robustness.csv", index=False)

    # (c) imperfect quantum solver: finite ansatz depth r(L) and global-depolarising gate noise on the routed regions
    cal_f = P["results"] / "vqe_calibration.csv"
    if cal_f.exists() and "n_cx" in df:
        cal = pd.read_csv(cal_f)
        L = cfg["quantum_cost"]["hva_layers"]
        rL = cal[(cal.L == L) & cal.recovered.notna()].groupby("n_sites").recovered.mean()
        recovered = float(np.clip(cal[(cal.L == L) & cal.recovered.notna()].recovered.mean(), 0, 1))
        te = ST.df
        c_I = identity_coefficient_from_row(te.n_sites, te.chi_mean, te.U_mean, cfg["model"]["kappa"])
        qrows = []
        for n in ("C", "D"):
            z = R[n].route(sel[n], ST)
            for p in ex["noise"]["p2q"]:
                eq = quantum_region_error(te.E_ed.to_numpy(), te.E_c.to_numpy(), c_I, te.n_cx.to_numpy(), p, recovered)
                total = (np.where(z, eq, te.E_c.to_numpy())).sum() / te.n_sites.sum()
                qrows.append({"router": n, "p2q": p, "recovered": recovered, "error": float(total),
                              "error_if_noiseless_exact": float(te.loc[~z, "E_c"].sum() / te.n_sites.sum()),
                              "n_routed": int(z.sum()),
                              "frac_routed_regions_worse_than_uhf": float((eq[z] > te.E_c.to_numpy()[z]).mean()) if z.any() else np.nan})
        pd.DataFrame(qrows).to_csv(P["results"] / "exp6_quantum_noise.csv", index=False)
        pstar = break_even_p2q(df.E_ed.to_numpy(), df.E_c.to_numpy(),
                               identity_coefficient_from_row(df.n_sites, df.chi_mean, df.U_mean, cfg["model"]["kappa"]),
                               df.n_cx.to_numpy(), recovered)
        crit = df.critical.to_numpy().astype(bool)
        summ = {"recovered_fraction_L": {"L": L, "mean": recovered, "by_n_sites": {int(k): float(v) for k, v in rL.items()}},
                "break_even_p2q_critical_regions_quantiles": {str(q): float(np.nanquantile(pstar[crit], q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
                "median_n_cx": float(df.n_cx.median()),
                "fraction_regions_where_noiseless_ansatz_already_worse_than_uhf": float(np.isnan(pstar[crit]).mean())}
        (P["results"] / "exp6_break_even.json").write_text(json.dumps(summ, indent=2))
    log("robust done")


# ----------------------------------------------------------------------------------------------------- Exp 6d / H4
def hardware_stage(cfg, P, df):
    ex = cfg["experiments"]
    if "depth" not in df:
        log("hardware stage needs depth predictions (hw_fit.json)")
        return
    seed = cfg["seed"]
    models = models_for_seed(cfg, P, df[df.split == "train"], seed)
    rows = []
    settings = [("none", None, None)]
    settings += [(f"Q<={q}", q, None) for q in ex["hardware"]["q_max"][:-1]]
    dq = np.quantile(df.depth, ex["hardware"]["depth_quantiles"][:-1])
    settings += [(f"depth<={int(d)}", None, float(d)) for d in dq]
    settings += [(f"Q<=8 & depth<={int(dq[1])}", 8, float(dq[1]))]
    out_csv = P["results"] / "exp6_hardware.csv"
    done_settings = set()
    if out_csv.exists():                                    # resume after an interruption
        prev = pd.read_csv(out_csv)
        rows = prev.to_dict("records")
        done_settings = set(prev.setting.unique())
    for name, qmax, dmax in settings:
        if name in done_settings:
            continue
        def feas(d, qmax=qmax, dmax=dmax):
            ok = np.ones(len(d), bool)
            if qmax is not None:
                ok &= d.q.to_numpy() <= qmax
            if dmax is not None:
                ok &= d.depth.to_numpy() <= dmax
            return ok
        STR, SV, ST = splits(df, models, feasible=feas)
        R = build_routers(SV, STR.signals, include_knapsack=True, gate_eps=ex["gate_eps"])
        tot_val = route_all_cost(SV)
        full_test = float(ST.cost_w[ST.feasible].sum())
        errA = float(ST.err_w.sum())
        min_err = float(ST.err_w[~ST.feasible].sum())            # error that cannot be removed with this hardware
        for n in ("B2", "C", "C+", "D", "D-noML", "D-RA", "Oracle"):
            for f in ex["budget_fracs"]:
                i = R[n].choose("budget", f * float(SV.cost_w.sum()))        # budget as a fraction of route-ALL (unconstrained) cost
                z = R[n].route(i, ST)
                rows.append(point_row(ST, z, setting=name, q_max=qmax, d_max=dmax, router=n, mode="budget", value=f,
                                      frac_feasible=float(ST.feasible.mean()), unremovable_error=min_err, err_A=errA))
            for e in (0.01, 0.02):
                i = R[n].choose("eps", e)
                z = R[n].route(i, ST)
                rows.append(point_row(ST, z, setting=name, q_max=qmax, d_max=dmax, router=n, mode="eps", value=e,
                                      frac_feasible=float(ST.feasible.mean()), unremovable_error=min_err, err_A=errA))
        log("hardware", name, "done")
        pd.DataFrame(rows).to_csv(P["results"] / "exp6_hardware.csv", index=False)


# ----------------------------------------------------------------------------------------------------- driver
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--only", default="exp1,main,loso,shift,robust,hardware")
    args = ap.parse_args()
    cfg = load_config(args.config)
    P = paths(cfg)
    df = load_df(cfg, P)
    stages = {"exp1": exp1, "main": main_stage, "loso": loso_stage, "shift": shift_stage, "robust": robust_stage, "hardware": hardware_stage}
    for s in args.only.split(","):
        t0 = time.time()
        log("== stage", s)
        stages[s](cfg, P, df)
        log(f"== stage {s} finished in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
