"""Turn the raw experiment outputs into report tables and the MECHANICAL hypothesis verdicts.

    python experiments/summarize_results.py [--config configs/default.yaml] [--results DIR]

Reads  results/<tag>/*.csv|json  and writes
    results/<tag>/tables/*.csv         one table per report section
    results/<tag>/hypothesis_verdicts.json  and  tables/hypothesis_verdicts.md

Verdict rule (written before the final fine-grid results existed, but after the coarse-grid run had been seen; it operationalises DESIGN.md section 6):
  * A comparison "A better than B" is evaluated at a set of evaluation points (error targets, budgets, held-out systems...).
  * At each point the 95% confidence interval of the paired difference is compared with 0.
        "A wins"  = the whole interval is on A's favourable side;   "A loses" = the whole interval is on the other side.
  * SUPPORTED  if A wins at a strict majority of the points;  REFUTED if A loses at a strict majority;
    otherwise NOT SUPPORTED (mixed or no detectable difference).
Intervals are cluster-bootstrap intervals over base structures (main stage) or over held-out systems (generalisation).
Decided after seeing the generalisation output: the condition-shift summaries average only 2 settings, so they get no verdict (descriptive only).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from airo_qs.config import load_config, paths                                  # noqa: E402


def majority(flags):
    flags = list(flags)
    return sum(flags) > len(flags) / 2


def verdict_from_intervals(ivs, lower_is_better_for_a=True):
    """ivs: list of (lo, hi) paired-difference intervals (a - b).  Returns (verdict, n_win, n_lose, n)."""
    win = [(hi < 0) if lower_is_better_for_a else (lo > 0) for lo, hi in ivs]
    lose = [(lo > 0) if lower_is_better_for_a else (hi < 0) for lo, hi in ivs]
    n = len(ivs)
    if majority(win):
        v = "SUPPORTED"
    elif majority(lose):
        v = "REFUTED"
    else:
        v = "NOT SUPPORTED"
    return v, int(sum(win)), int(sum(lose)), n


def fmt_iv(m, ci, p=3):
    return f"{m:+.{p}f} [{ci[0]:+.{p}f}, {ci[1]:+.{p}f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--results", default=None, help="override the results directory (e.g. results/default/coarse_grid_run)")
    a = ap.parse_args()
    cfg = load_config(a.config)
    P = paths(cfg)
    R = Path(a.results) if a.results else P["results"]
    T = R / "tables"
    T.mkdir(parents=True, exist_ok=True)
    ex = cfg["experiments"]
    V = {}                                              # verdicts
    notes = []

    # ------------------------------------------------------------------ route-all reference (test split is fixed by base_id)
    from run_experiments import load_df
    df = load_df(cfg, P)
    te = df[df.split == "test"]
    ref = {"route_all_cost": float(te.quantum_cost.sum()), "route_all_qubits_total": int(te.q.sum()), "n_test_regions": int(len(te)),
           "n_test_atoms": float(te.n_sites.sum()), "err_classical_only": float(te.E_c.sum() / te.n_sites.sum())}
    if "n_cx" in te:
        ref["route_all_cx_total"] = float(te.n_cx.sum())
        ref["route_all_depth_max"] = float(te.depth.max())
    (T / "reference_test_split.json").write_text(json.dumps(ref, indent=2))

    # ------------------------------------------------------------------ Exp 2 / 3: operating points, mean over seeds
    op = pd.read_csv(R / "exp2_operating_points.csv")
    op["cost_frac"] = op.cost / ref["route_all_cost"]
    op["qubits_frac"] = op.qubits_total / ref["route_all_qubits_total"]
    if "cx_total" in op:
        op["cx_frac"] = op.cx_total / ref["route_all_cx_total"]
    metrics = ["accuracy", "precision", "recall", "f1", "fnr", "fpr", "fraction_routed", "error", "cost_frac", "qubits_frac",
               "qubits_max", "cx_frac", "depth_max"]
    metrics = [m for m in metrics if m in op]
    g = op.groupby(["router", "mode", "value"], dropna=False)[metrics]
    mean, sd = g.mean(), g.std()
    summ = mean.join(sd, rsuffix="_sd").reset_index()
    summ.to_csv(T / "exp2_operating_points_mean_over_seeds.csv", index=False)
    order = ["A", "B1", "B2", "C", "C+", "C-grid", "D", "D-coarse", "D-noML", "D-vote", "Oracle", "D-RA", "RA-nogate"]
    for tag, mode, val in (("eps_0.010", "eps", 0.01), ("eps_0.020", "eps", 0.02), ("budget_0.25", "budget", 0.25)):
        sub = mean.reset_index()
        sub = sub[((sub["mode"] == mode) & np.isclose(sub["value"].astype(float), val)) | (sub["mode"] == "fixed")]
        sub = sub.set_index("router").reindex([r for r in order if r in set(sub.router)])
        sub.drop(columns=["mode", "value"]).to_csv(T / f"exp2_{tag}.csv")
    sc = pd.read_csv(R / "exp2_scores.csv")
    sc.groupby("score").auroc.agg(["mean", "std", "min", "max"]).to_csv(T / "exp2_scores_auroc.csv")

    # ------------------------------------------------------------------ Exp 4: cost at matched error (bootstrap)
    b = json.loads((R / "exp4_bootstrap.json").read_text())
    rows = []
    for r, d in b["cost_at_matched_error"].items():
        for t, v in d.items():
            rows.append({"router": r, "target_error": float(t), "cost_frac_mean": v["mean"], "ci_lo": v["ci"][0], "ci_hi": v["ci"][1]})
    pd.DataFrame(rows).to_csv(T / "exp4_cost_at_matched_error.csv", index=False)
    rows = []
    for pair, d in b["paired_relative_difference"].items():
        for t, v in d.items():
            rows.append({"pair": pair, "target_error": float(t), "mean_rel_diff": v["mean"], "ci_lo": v["ci"][0], "ci_hi": v["ci"][1],
                         "p_a_cheaper": v["p_a_cheaper"]})
    pd.DataFrame(rows).to_csv(T / "exp4_paired_relative_cost_difference.csv", index=False)
    rows = []
    for f, d in b["fnr_at_equal_budget"].items():
        for r, v in d.items():
            rows.append({"budget_frac": float(f), "router": r, "fnr_mean": v["mean"], "ci_lo": v["ci"][0], "ci_hi": v["ci"][1]})
    pd.DataFrame(rows).to_csv(T / "exp4_fnr_at_equal_budget.csv", index=False)
    rows = [{"comparison": k, "mean_fnr_diff": v["mean"], "ci_lo": v["ci"][0], "ci_hi": v["ci"][1], "p_a_lower": v["p_a_lower"]}
            for k, v in b["fnr_difference"].items()]
    pd.DataFrame(rows).to_csv(T / "exp4_fnr_paired_difference.csv", index=False)

    def paired_ivs(pair):
        d = b["paired_relative_difference"].get(pair)
        return None if d is None else [(v["ci"][0], v["ci"][1]) for v in d.values()], d

    # ---- H1: cost at matched error
    h1 = {}
    for cmp_, label in (("D vs C", "vs ML-only (structure features)"), ("D vs C+", "vs ML-only (all features, incl. UHF output)"),
                        ("D vs C-grid", "vs P-threshold on the same fine grid [post-hoc control]"),
                        ("D vs B2", "vs naive tuned single descriptor"), ("D vs D-noML", "vs span program without ML bits")):
        ivs, d = paired_ivs(cmp_)
        if ivs is None:
            continue
        v, nw, nl, n = verdict_from_intervals(ivs)
        h1[cmp_] = {"comparator": label, "verdict": v, "targets_D_cheaper": nw, "targets_D_costlier": nl, "n_targets": n,
                    "by_target": {t: fmt_iv(x["mean"], x["ci"]) for t, x in d.items()}}
    V["H1_cost_at_matched_error"] = h1

    # ---- H2: FNR at equal budget
    h2 = {}
    fd = b["fnr_difference"]
    for other in ("C", "C+", "C-grid", "B2", "D-noML"):
        ks = [k for k in fd if k.startswith(f"D - {other} @")]
        if not ks:
            continue
        ivs = [tuple(fd[k]["ci"]) for k in ks]
        v, nw, nl, n = verdict_from_intervals(ivs)
        h2[f"D vs {other}"] = {"verdict": v, "budgets_D_lower_FNR": nw, "budgets_D_higher_FNR": nl, "n_budgets": n,
                               "by_budget": {k.split("@budget ")[1]: fmt_iv(fd[k]["mean"], fd[k]["ci"]) for k in ks}}
    V["H2_fnr_at_equal_budget"] = h2

    # ------------------------------------------------------------------ ablation table
    ab_rows = []
    labels = {"A": "classical only", "C": "+ ML only", "D-noML": "+ span program, no ML bits", "D": "+ ML + span program (AIRO-QS)",
              "D-vote": "span program with 2-of-6 vote", "Oracle": "oracle (not realisable)"}
    for r, lab in labels.items():
        if r not in b["cost_at_matched_error"] and r != "A":
            continue
        row = {"router": r, "configuration": lab}
        for t in b["targets"]:
            if r == "A":
                row[f"cost_frac@err{t}"] = 0.0
                continue
            v = b["cost_at_matched_error"][r][str(t)]
            row[f"cost_frac@err{t}"] = v["mean"]
            row[f"ci@err{t}"] = f"[{v['ci'][0]:.3f}, {v['ci'][1]:.3f}]"
        for f in ex["budget_fracs"]:
            v = b["fnr_at_equal_budget"][str(f)].get(r)
            if v:
                row[f"FNR@budget{f}"] = v["mean"]
        ab_rows.append(row)
    pd.DataFrame(ab_rows).to_csv(T / "ablation.csv", index=False)

    # ------------------------------------------------------------------ Exp 5 generalisation
    gen_rows = []
    for stem in ("exp5_loso", "exp5_shift"):
        f = R / f"{stem}_summary.json"
        if not f.exists():
            notes.append(f"{stem}_summary.json missing")
            continue
        s = json.loads(f.read_text())
        for prefix, by_rt in s.items():
            for rt, row in by_rt.items():
                for k, v in row.items():
                    if k == "mean_cost_frac":
                        continue
                    gen_rows.append({"stem": stem, "setting": prefix, "rel_target_error": float(rt), "comparison": k,
                                     "mean_rel_cost_diff": v["mean_rel_diff"], "ci_lo": v["ci"][0], "ci_hi": v["ci"][1],
                                     "n_settings": v["n_settings"], "a_cheaper_in": v["a_cheaper_in"]})
    if gen_rows:
        gdf = pd.DataFrame(gen_rows)
        gdf.to_csv(T / "exp5_generalisation_summary.csv", index=False)
        h3 = {}
        for (stem, setting), grp in gdf.groupby(["stem", "setting"]):
            for cmp_ in ("D vs C", "D vs C+", "D vs B2"):
                sub = grp[grp.comparison == cmp_]
                if sub.empty:
                    continue
                ivs = list(zip(sub.ci_lo, sub.ci_hi))
                v, nw, nl, n = verdict_from_intervals(ivs)
                if setting != "LOSO":        # the shift / in-distribution summaries average only 2 settings: an interval over 2 numbers is meaningless
                    v = "DESCRIPTIVE ONLY (2 settings, no meaningful interval)"
                h3[f"{setting}: {cmp_}"] = {"verdict": v, "targets_D_cheaper": nw, "targets_D_costlier": nl, "n_targets": n,
                                           "by_rel_target": {f"{r:.2f}": fmt_iv(m, (lo, hi)) for r, m, lo, hi in
                                                             zip(sub.rel_target_error, sub.mean_rel_cost_diff, sub.ci_lo, sub.ci_hi)},
                                           "regions_of_n": f"D cheaper in {int(sub.a_cheaper_in.sum())} of {int(sub.n_settings.sum())} (system/target) cells"}
        V["H3_generalisation"] = h3
        mc = []
        for stem in ("exp5_loso", "exp5_shift"):
            f = R / f"{stem}_summary.json"
            if f.exists():
                for prefix, by_rt in json.loads(f.read_text()).items():
                    for rt, row in by_rt.items():
                        for r, c in row["mean_cost_frac"].items():
                            mc.append({"stem": stem, "setting": prefix, "rel_target_error": float(rt), "router": r, "mean_cost_frac": c})
        pd.DataFrame(mc).to_csv(T / "exp5_mean_cost_fraction.csv", index=False)

    # ------------------------------------------------------------------ Exp 6: robustness / hardware / noise
    rb = R / "exp6_robustness.csv"
    if rb.exists():
        d = pd.read_csv(rb)
        keep = [c for c in ("test", "router", "level", "error", "fnr", "recall", "precision", "fraction_routed", "cost") if c in d]
        d = d[keep].copy()
        d["cost_frac"] = d["cost"] / ref["route_all_cost"]
        d.to_csv(T / "exp6_robustness_table.csv", index=False)
    qn = R / "exp6_quantum_noise.csv"
    if qn.exists():
        pd.read_csv(qn).to_csv(T / "exp6_quantum_noise_table.csv", index=False)
    hwf = R / "exp6_hardware.csv"
    h4 = None
    if hwf.exists():
        hw = pd.read_csv(hwf)
        hw["cost_frac_of_unconstrained"] = hw.cost / ref["route_all_cost"]
        hw.to_csv(T / "exp6_hardware_table.csv", index=False)
        pv = hw[hw["mode"] == "budget"].pivot_table(index=["setting", "value"], columns="router", values="error")
        pv.to_csv(T / "exp6_hardware_error_at_budget.csv")
        # H4: resource-aware routing vs the same-budget Boolean router D (D routes first; infeasible regions are then dropped)
        cmp_rows = []
        for (setting, val), row in pv.iterrows():
            if "D-RA" in row and "D" in row and np.isfinite(row["D-RA"]) and np.isfinite(row["D"]):
                cmp_rows.append({"setting": setting, "budget_frac": val, "err_D": row["D"], "err_DRA": row["D-RA"],
                                 "rel_diff": (row["D-RA"] - row["D"]) / row["D"], "err_C": row.get("C"), "err_Cplus": row.get("C+")})
        cdf = pd.DataFrame(cmp_rows)
        cdf.to_csv(T / "exp6_hardware_DRA_vs_D.csv", index=False)
        h4 = {"n_pairs": int(len(cdf)), "DRA_lower_error_in": int((cdf.err_DRA < cdf.err_D * (1 - 1e-9)).sum()),
              "DRA_higher_error_in": int((cdf.err_DRA > cdf.err_D * (1 + 1e-9)).sum()),
              "mean_rel_error_diff_DRA_vs_D": float(cdf.rel_diff.mean()),
              "by_setting_mean_rel_diff": {k: float(v) for k, v in cdf.groupby("setting").rel_diff.mean().items()},
              "note": "single ML seed, no confidence interval: counts and means are descriptive"}

    # ---- H4: resource-aware routing.  Primary evidence = cluster-bootstrap matched-error cost (unconstrained hardware);
    #          secondary = hardware-constrained settings (single seed, descriptive).
    ivs, d = paired_ivs("D-RA vs D")
    h4v = {}
    if ivs is not None:
        v, nw, nl, n = verdict_from_intervals(ivs)
        h4v["matched-error cost, D-RA vs D (bootstrap)"] = {"verdict": v, "targets_DRA_cheaper": nw, "targets_DRA_costlier": nl, "n_targets": n,
                                                          "by_target": {t: fmt_iv(x["mean"], x["ci"]) for t, x in d.items()}}
    ivs, d = paired_ivs("D-RA vs RA-nogate")
    if ivs is not None:
        v, nw, nl, n = verdict_from_intervals(ivs)
        h4v["attribution, D-RA vs knapsack without span-program gate"] = {
            "verdict": v, "targets_gate_cheaper": nw, "targets_gate_costlier": nl, "n_targets": n,
            "by_target": {t: fmt_iv(x["mean"], x["ci"]) for t, x in d.items()}}
    if h4:
        h4v["hardware-constrained settings (descriptive)"] = h4
    V["H4_resource_aware"] = h4v

    # ------------------------------------------------------------------ H5 and H6 (exact / theory)
    e1 = R / "exp1_routing_correctness.json"
    if e1.exists():
        e = json.loads(e1.read_text())
        mism = sum(v["mismatches"] for k, v in e.items() if k.startswith("truth_table_")) + e["dataset_level"]["mismatches"]
        V["H5_span_program_equals_f"] = {"verdict": "SUPPORTED" if mism == 0 else "REFUTED",
                                          "truth_table_patterns_checked": 64 * 3,
                                          "dataset_rows_checked": e["dataset_level"]["rows_checked"], "total_mismatches": int(mism),
                                          "consequence": "the span program cannot change a routing decision relative to evaluating f directly; "
                                                         "it contributes zero classification accuracy"}
    qq, qc = R / "quantum_queries.json", R / "quantum_crossover.json"
    if qq.exists() and qc.exists():
        q, c = json.loads(qq.read_text()), json.loads(qc.read_text())
        V["H6_query_model_theory"] = {
            "verdict": "THEORY / EXACT SIMULATION (not an empirical test on data)",
            "SDP_adversary_bound": q["adversary_bound_SDP"], "optimised_witness_size_W": q["optimised_program"]["W"],
            "classical_decision_tree_depth_D": q["classical_measures"]["decision_tree_depth_D"],
            "queries_one_region": {"quantum_QPE_walk": c["M"]["1"]["best_total_queries"][0], "classical_reads": c["M"]["1"]["classical_D"]},
            "queries_M6": {"quantum_QPE_walk": c["M"]["6"]["best_total_queries"][0], "classical_reads": c["M"]["6"]["classical_D"]},
            "first_M_where_quantum_below_classical_worst_case": c["first_M_quantum_below_classical_worst_case"],
        }

    # ------------------------------------------------------------------ write
    out = {"rule": __doc__.split("Verdict rule")[1].split('"""')[0].strip(), "verdicts": V, "notes": notes}
    (R / "hypothesis_verdicts.json").write_text(json.dumps(out, indent=2, default=str))
    md = ["# Hypothesis verdicts (mechanical)\n"]
    for k, v in V.items():
        md.append(f"## {k}\n")
        md.append("```json\n" + json.dumps(v, indent=2, default=str) + "\n```\n")
    (T / "hypothesis_verdicts.md").write_text("\n".join(md))
    print(json.dumps({k: ({kk: vv.get("verdict", "") if isinstance(vv, dict) else "" for kk, vv in v.items()} if k not in ("H5_span_program_equals_f", "H6_query_model_theory") else v.get("verdict")) for k, v in V.items()}, indent=1))


if __name__ == "__main__":
    main()
