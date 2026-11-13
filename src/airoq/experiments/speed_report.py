import argparse
import json
import time
from pathlib import Path

import numpy as np

from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airo_qs.evaluation.metrics import cluster_bootstrap_weights
from airo_qs.evaluation.protocol import fit_ml, select
from airoq.evalx.build import prepare
from airoq.evalx.criteria import TARGETS, abs_targets, point_costs
from airoq.evalx.decide import all_decisions
from airoq.evalx.speed import best_order, break_even_fraction, lazy_reads, quantum_reads, subset_masks, subset_shares, verdict
from airoq.experiments.run_eval import ETA
from airoq.spstar.function import bits, decide
from airoq.spstar.tune import tune
from airoq.suite.direct import fit_direct, predict_energy

EPS_INDEX = (3, 5, 8, 10)  # positions in the eps grid: 0.006, 0.010, 0.020, 0.030
MODELS_READ = {"SP": ("hgb", "rf_all"), "SP-F": ("hgb", "rf_all"), "CA6": ("hgb", "rf_all"), "CA6-F": ("hgb", "rf_all"),
               "CA5H": ("hgb",), "CA5H-F": ("hgb",), "CA5R": ("rf_direct",), "CA5R-F": ("rf_direct",), "CA2": ("rf_all",), "CA2-F": ("rf_all",),
               "CA4": ("rf_all",), "CA1": ("rf_struct",), "CA1-F": ("rf_struct",), "CA3": ("rf_struct",), "CA3-F": ("rf_struct",),
               "CA3A": ("rf_all",), "CA3A-F": ("rf_all",), "CU1": ("rf_struct",), "CU2": ("rf_all",), "CU3": ("rf_all",), "PHYS": ()}
EPS_POINT = 5  # position of eps 0.010 in the eps grid, used for the hard-subset tables
WORDS = {"lower": "lower than", "equal": "equal to (within 5%)", "higher": "higher than"}


def physics_decisions(i_val, c_val, errw_val, cost_val, i_test, c_test, eps_grid, n_levels=31) -> np.ndarray:
    i_val, c_val, i_test, c_test = (np.asarray(x, dtype=float) for x in (i_val, c_val, i_test, c_test))
    errw_val, cost_val = np.asarray(errw_val, dtype=float), np.asarray(cost_val, dtype=float)
    a_levels = np.concatenate([np.quantile(i_val, np.linspace(0, 1, n_levels)), [np.inf]])
    b_levels = np.concatenate([np.quantile(c_val, np.linspace(0, 1, n_levels)), [np.inf]])
    a, b = np.meshgrid(a_levels, b_levels, indexing="ij")
    a, b = a.ravel(), b.ravel()  # all (a, b) pairs
    Z = (i_val[None, :] >= a[:, None]) | (c_val[None, :] >= b[:, None])  # (pairs, N_val)
    err = (~Z) @ errw_val
    cost = Z @ cost_val
    out = np.empty((len(eps_grid), len(i_test)), dtype=bool)
    for k, eps in enumerate(eps_grid):
        j = select(err, cost, "eps", eps)
        out[k] = (i_test >= a[j]) | (c_test >= b[j])
    return out


def _best_time(fn, n, repeats=3) -> float:
    best = np.inf
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return float(best / n)


def _single_thread(m_s, m_a) -> None:
    for m in (m_s, m_a):
        m.clf.n_jobs = 1
        m.reg.n_jobs = 1


def _boot_unrouted(z, e_c, mask, W) -> np.ndarray:
    # unrouted error share of the subset for every bootstrap replicate at once
    num = W @ (e_c * (mask & ~z))
    den = W @ (e_c * mask)
    return np.divide(num, den, out=np.full(len(W), np.nan), where=den > 0)


def seed_measures(train, val, test, cfg, seed, ml_name, n_jobs=1, n_boot=1000) -> dict:
    eps_grid = cfg["experiments"]["eps_grid"]
    prep = prepare(train, val, test, cfg, seed, n_jobs=n_jobs)
    V, T = prep["val"], prep["test"]
    Z = all_decisions(prep, eps_grid, ETA, stream_seed=seed, with_knapsack=(ml_name == "CA4"))
    rv, qv, iv = V["scores"]["CA5H"], V["scores"]["CA2"], V["i"]
    rt, qt, it = T["scores"]["CA5H"], T["scores"]["CA2"], T["i"]
    thr4 = tune(rv, qv, iv, V["err_w"], V["cost"], eps_grid)
    c_val = val["corr_index"].to_numpy(dtype=float) * V["n_sites"] / V["cost"]
    c_test = test["corr_index"].to_numpy(dtype=float) * T["n_sites"] / T["cost"]
    Z["PHYS"] = physics_decisions(iv, c_val, V["err_w"], V["cost"], it, c_test, eps_grid)

    reads = []
    for k in EPS_INDEX:
        frac = float(np.mean(Z["SP"][k]))
        order = best_order(bits(rv, qv, iv, thr4[k]))
        lazy = lazy_reads(bits(rt, qt, it, thr4[k]), order)
        reads.append({"eps": float(eps_grid[k]), "routed_fraction": frac, "read_all": 3, "lazy": float(lazy), "order": list(order),
                      "ml_reads": 3 if ml_name.startswith("CA6") else 1,
                      "quantum_ideal": float(quantum_reads(frac, 1)), "quantum_realistic": float(quantum_reads(frac, 6)),
                      "break_even_ideal": float(break_even_fraction(lazy, 1)), "break_even_realistic": float(break_even_fraction(lazy, 6))})

    m_s, m_a = fit_ml(train, cfg, seed, n_jobs=n_jobs)  # separate copies, switched to one process below for timing and for u
    hgb = fit_direct(train, "hgb", seed, n_jobs)
    _single_thread(m_s, m_a)
    n = len(test)
    thr = thr4[EPS_POINT]
    t = {"hgb": _best_time(lambda: predict_energy(hgb, test), n),
         "rf_all": _best_time(lambda: m_a.predict(test), n),
         "rf_struct": _best_time(lambda: m_s.predict(test), n),
         "lookup_sp": _best_time(lambda: decide(rt, qt, it, thr), n),
         "threshold": _best_time(lambda: rt >= thr[0], n)}
    t["per_router"] = {name: float(sum(t["rf_all" if m == "rf_direct" else m] for m in MODELS_READ[name])
                                   + (t["lookup_sp"] if name.startswith("SP") else t["threshold"]))
                       for name in Z if name in MODELS_READ}

    u = m_a.predict(test)["u"].to_numpy()
    W = cluster_bootstrap_weights(T["base_id"], n_boot, 777).astype(np.float64)
    subsets = {}
    for label, mask in subset_masks(test, u).items():
        shares = {key: list(subset_shares(Z[name][EPS_POINT], T["e_c"], T["cost"], mask))
                  for key, name in (("SP", "SP"), ("SP-F", "SP-F"), ("ML", ml_name), ("PHYS", "PHYS"))}
        d = _boot_unrouted(Z["SP-F"][EPS_POINT], T["e_c"], mask, W) - _boot_unrouted(Z[ml_name][EPS_POINT], T["e_c"], mask, W)
        subsets[label] = {"n": int(mask.sum()), **shares, "diff_mean": float(np.nanmean(d)),
                          "diff_lo": float(np.nanpercentile(d, 2.5)), "diff_hi": float(np.nanpercentile(d, 97.5))}

    run = {"Z": {"SP": Z["SP"], "SP-F": Z["SP-F"], "ML": Z[ml_name], "PHYS": Z["PHYS"]},
           "e_c": T["e_c"], "n_sites": T["n_sites"], "cost": T["cost"], "base_id": T["base_id"]}
    costs = {name: [float(x) for x in c] for name, c in point_costs(run, abs_targets(run)).items()}
    return {"reads": reads, "time": t, "subsets": subsets, "costs": costs}


def _mean(items, key=None):
    first = items[0]
    if isinstance(first, dict):
        return {k: _mean([x[k] for x in items], k) for k in first}
    if key == "order":
        return first
    if isinstance(first, list) and first and isinstance(first[0], dict):
        return [_mean([x[j] for x in items]) for j in range(len(first))]
    if isinstance(first, list):
        return np.mean(np.asarray(items, dtype=float), axis=0).tolist()
    return float(np.mean(items))


def aggregate(per_seed, ml_name) -> dict:
    agg = _mean(per_seed)
    agg["ml_star"] = ml_name
    agg["n_seeds"] = len(per_seed)
    rows = agg["reads"]
    per_router = agg["time"]["per_router"]
    agg["verdicts"] = {"B1 reads (lazy classical)": verdict(np.mean([r["lazy"] for r in rows]), np.mean([r["ml_reads"] for r in rows])),
                       "B2 reads (quantum, realistic)": verdict(np.mean([r["quantum_realistic"] for r in rows]), np.mean([r["ml_reads"] for r in rows])),
                       "B3 wall clock": verdict(per_router["SP-F"], per_router[ml_name])}
    return agg


def _table(header, rows) -> list:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]


def to_markdown(agg) -> str:
    ml = agg["ml_star"]
    out = ["## Part B: which router is faster", "",
           f"Averages over {agg['n_seeds']} seeds. SP is the span-program router (SP-F adds feedback) and {ml} is the strongest cost-aware machine-learning router. "
           "Each row is one error target (eps), the share of correlation energy the router may leave uncomputed.", "",
           "### Signal reads per region", ""]
    rows = [[f"{r['eps']:.3f}", f"{100 * r['routed_fraction']:.1f}%", f"{r['read_all']:.2f}", f"{r['lazy']:.2f}", f"{r['ml_reads']:.2f}",
             f"{r['quantum_ideal']:.3f}", f"{r['quantum_realistic']:.3f}", f"{100 * r['break_even_ideal']:.1f}%", f"{100 * r['break_even_realistic']:.1f}%",
             " ".join(r["order"])] for r in agg["reads"]]
    out += _table(["error target eps", "routed fraction", "reads per region: read all signals", "reads per region: lazy classical span program",
                   "reads per region: ML router", "reads per region: quantum, 1 read per call", "reads per region: quantum, 6 reads per call",
                   "break-even routed fraction (1 read per call)", "break-even routed fraction (6 reads per call)", "lazy read order"], rows)
    out += ["", "The span program reads the signals r, q and i one at a time and stops as soon as the decision is settled. "
            "The break-even routed fraction is the fraction below which the quantum count is lower than the lazy classical count. "
            "Quantum read counts assume coherent access to the signals.", "",
            "### Decision time (wall clock)", "",
            "Measured on this machine, single process, best of 3 runs, in microseconds per region. A router's time includes every model whose output it reads.", ""]
    per_router = agg["time"]["per_router"]
    out += _table(["router", "wall clock time per region (microseconds)"], [[name, f"{1e6 * v:.2f}"] for name, v in sorted(per_router.items(), key=lambda kv: kv[1])])
    out += ["", "Model inference alone, in microseconds per region: " + ", ".join(f"{k} {1e6 * agg['time'][k]:.2f}" for k in ("hgb", "rf_all", "rf_struct", "lookup_sp", "threshold")) + ".", "",
            "### Verdicts", ""]
    for key, v in agg["verdicts"].items():
        out.append(f"- {key}: the span program is {WORDS[v]} the ML router {ml}.")
    out += ["", "## Part C: hard subsets", "",
            "Operating point eps = 0.010. Cost of reaching each absolute error target (fraction of the full computation cost):", ""]
    cost_rows = [[label if label != "ML" else f"ML ({ml})"] + [f"{100 * x:.1f}%" for x in agg["costs"][label]] for label in ("SP", "SP-F", "ML", "PHYS")]
    out += _table(["router"] + [f"cost at error {t:.3f}" for t in TARGETS], cost_rows)
    out += ["", "PHYS is a physics-only span program (spin contamination and correlation index per cost, no machine learning). "
            "For each hard subset, each router cell shows the share of the subset's correlation energy left unrouted, then the share of the subset's cost routed.", ""]
    sub_rows = []
    for label, s in agg["subsets"].items():
        cells = [f"{100 * s[k][0]:.1f}% / {100 * s[k][1]:.1f}%" for k in ("SP", "SP-F", "ML", "PHYS")]
        sub_rows.append([label, f"{s['n']:.0f}"] + cells + [f"{100 * s['diff_mean']:+.2f}% [{100 * s['diff_lo']:+.2f}%, {100 * s['diff_hi']:+.2f}%]"])
    out += _table(["subset", "regions", "SP unrouted / routed cost", "SP-F unrouted / routed cost", f"ML ({ml}) unrouted / routed cost", "PHYS unrouted / routed cost",
                   "unrouted share, SP-F minus ML: mean and 95% interval"], sub_rows)
    out += ["", "A negative difference means the span program with feedback leaves less correlation energy uncomputed than the ML router on that subset."]
    return "\n".join(out) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", type=str, default="dev")
    ap.add_argument("--report-json", type=str, required=True)
    ap.add_argument("--out-json", type=str, required=True)
    ap.add_argument("--out-md", type=str, required=True)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=20)
    ap.add_argument("--n-boot", type=int, default=1000)
    args = ap.parse_args(argv)
    ml_name = json.loads(Path(args.report_json).read_text())["ml_star"]
    cfg = load_config()
    full = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
    dev = full[full["split"] != "test"].reset_index(drop=True)
    if args.test == "dev":
        test = full[full["split"] == "test"].reset_index(drop=True)
    else:
        test = load_dataset(args.test).reset_index(drop=True)
        for col in ("base_id", "mat_id"):
            test[col] = "H" + test[col].astype(str)
            dev[col] = dev[col].astype(str)
    tr = dev[dev["split"] == "train"].reset_index(drop=True)
    va = dev[dev["split"] == "val"].reset_index(drop=True)
    per_seed = []
    for k in range(args.seeds):
        per_seed.append(seed_measures(tr, va, test, cfg, cfg["seed"] + k, ml_name, n_jobs=args.jobs, n_boot=args.n_boot))
        print(f"done seed {cfg['seed'] + k}", flush=True)
    agg = aggregate(per_seed, ml_name)
    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_json).write_text(json.dumps(agg, indent=2))
    Path(args.out_md).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_md).write_text(to_markdown(agg))


if __name__ == "__main__":
    main()
