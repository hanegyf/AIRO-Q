import argparse
import json
import time
from pathlib import Path

import numpy as np
from scipy.optimize import nnls
from threadpoolctl import threadpool_limits

from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airo_qs.evaluation.metrics import cluster_bootstrap_weights
from airo_qs.evaluation.protocol import fit_ml, select
from airoq.evalx.build import prepare
from airoq.evalx.criteria import TARGETS, abs_targets, point_costs
from airoq.evalx.decide import all_decisions
from airoq.evalx.matched import tune_score_router
from airoq.evalx.speed import best_order, break_even_fraction, lazy_reads, quantum_reads, subset_masks, subset_shares, verdict
from airoq.experiments.run_eval import ETA, file_sha256
from airoq.spstar.function import bits, decide
from airoq.spstar.tune import tune
from airoq.suite.direct import fit_direct, predict_energy

EPS_INDEX = (3, 5, 8, 10)  # positions in the eps grid: 0.006, 0.010, 0.020, 0.030
MODELS_READ = {"SP": ("hgb", "rf_all"), "SP-F": ("hgb", "rf_all"), "CA6": ("hgb", "rf_all"), "CA6-F": ("hgb", "rf_all"),
               "CA5H": ("hgb",), "CA5H-F": ("hgb",), "CA5R": ("rf_direct",), "CA5R-F": ("rf_direct",), "CA2": ("rf_all",), "CA2-F": ("rf_all",),
               "CA4": ("rf_all",), "CA1": ("rf_struct",), "CA1-F": ("rf_struct",), "CA3": ("rf_struct",), "CA3-F": ("rf_struct",),
               "CA3A": ("rf_all",), "CA3A-F": ("rf_all",), "CU1": ("rf_struct",), "CU2": ("rf_all",), "CU3": ("rf_all",), "PHYS": ()}
LABELS = ("SP", "SP-F", "ML", "CU", "PHYS")  # reported routers; ML is ml_name and CU is cu_name
SOLVER_REFERENCE = {"cheap_solver": 354.0 / 15816, "exact_solver": 110.0 / 15816}  # seconds per region, reference dataset build
TREES = {"hgb": 600, "rf_all": 600, "rf_struct": 600, "rf_direct": 300}  # nominal trees per model in the default configuration
EPS_POINT = 5  # position of eps 0.010 in the eps grid, used for the hard-subset tables
WORDS = {"lower": "lower than", "equal": "equal to (within 5%)", "higher": "higher than"}


def n_signals(name) -> int:
    if name.startswith("SP") or name.startswith("CA6"):
        return 3
    return 2 if name == "PHYS" else 1


def model_size(name) -> dict:
    if name.startswith("SP") or name.startswith("CA6"):
        params = 4
    elif name == "PHYS":
        params = 2
    else:
        params = 1
    params += 1 if name.endswith("-F") else 0
    return {"tuned_parameters": params, "trees": sum(TREES[m] for m in MODELS_READ[name])}


def lazy_stack_reads(terms, bounds, thr) -> float:
    terms, bounds = np.asarray(terms, dtype=float), np.asarray(bounds, dtype=float)
    partial = np.concatenate([np.zeros((len(terms), 1)), np.cumsum(terms, axis=1)], axis=1)  # sum after n reads, n = 0..3
    rest = np.concatenate([np.cumsum(bounds[::-1])[::-1], [0.0]])  # largest possible sum of the unread terms
    settled = (partial >= thr) | (partial + rest[None, :] < thr)
    settled[:, -1] = True  # everything is read after 3 reads
    return float(np.argmax(settled, axis=1).mean())  # first n at which the decision is settled


def physics_decisions(i_val, c_val, errw_val, cost_val, i_test, c_test, eps_grid, n_levels=31, return_thresholds=False):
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
    chosen = np.empty((len(eps_grid), 2))
    for k, eps in enumerate(eps_grid):
        j = select(err, cost, "eps", eps)
        out[k] = (i_test >= a[j]) | (c_test >= b[j])
        chosen[k] = (a[j], b[j])
    return (out, chosen) if return_thresholds else out


def _best_time(fn, n, repeats=3) -> float:
    best = np.inf
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return float(best / n)


def _single_thread(m_s, m_a, rf) -> None:
    for m in (m_s, m_a):
        m.clf.n_jobs = 1
        m.reg.n_jobs = 1
    rf.n_jobs = 1


def _boot_unrouted(z, e_c, mask, W) -> np.ndarray:
    # unrouted error share of the subset for every bootstrap replicate at once
    num = W @ (e_c * (mask & ~z))
    den = W @ (e_c * mask)
    return np.divide(num, den, out=np.full(len(W), np.nan), where=den > 0)


def seed_measures(train, val, test, cfg, seed, ml_name, cu_name, n_jobs=1, n_boot=1000) -> dict:
    eps_grid = cfg["experiments"]["eps_grid"]
    prep = prepare(train, val, test, cfg, seed, n_jobs=n_jobs)
    V, T = prep["val"], prep["test"]
    Z = all_decisions(prep, eps_grid, ETA, stream_seed=seed, with_knapsack=(ml_name == "CA4"))
    rv, qv, iv = V["scores"]["CA5H"], V["scores"]["CA2"], V["i"]
    rt, qt, it = T["scores"]["CA5H"], T["scores"]["CA2"], T["i"]
    thr4 = tune(rv, qv, iv, V["err_w"], V["cost"], eps_grid)
    c_val = val["corr_index"].to_numpy(dtype=float) * V["n_sites"] / V["cost"]
    c_test = test["corr_index"].to_numpy(dtype=float) * T["n_sites"] / T["cost"]
    Z["PHYS"], phys_thr = physics_decisions(iv, c_val, V["err_w"], V["cost"], it, c_test, eps_grid, return_thresholds=True)
    Av, At = np.column_stack([rv, qv, iv]), np.column_stack([rt, qt, it])
    w = nnls(Av, V["e_c"] / V["cost"])[0]  # CA6 weights, built as in all_decisions
    thr6 = tune_score_router(Av @ w, V["err_w"], V["cost"], eps_grid)
    names = {"SP": "SP", "SP-F": "SP-F", "ML": ml_name, "CU": cu_name, "PHYS": "PHYS"}

    def classical(name, k, order) -> float:
        if name in ("SP", "SP-F"):
            return float(lazy_reads(bits(rt, qt, it, thr4[k]), order))  # static thresholds, validation-best order
        if name.startswith("CA6"):
            return lazy_stack_reads(At * w, Av.max(axis=0) * w, thr6[k])  # bounds from the validation maxima
        if name == "PHYS":
            return float(1 + np.mean(it < phys_thr[k, 0]))  # read i first, read c only if the i bit is off
        return 1.0

    reads = []
    for k in EPS_INDEX:
        order = best_order(bits(rv, qv, iv, thr4[k]))
        routers = {}
        for label, name in names.items():
            frac, sig, cl = float(np.mean(Z[name][k])), n_signals(name), classical(name, k, order)
            routers[label] = {"routed_fraction": frac, "signals": sig, "classical": cl,
                              "quantum_ideal": float(quantum_reads(frac, 1)), "quantum_realistic": float(quantum_reads(frac, 2 * sig)),
                              "break_even_ideal": float(break_even_fraction(cl, 1)), "break_even_realistic": float(break_even_fraction(cl, 2 * sig))}
        reads.append({"eps": float(eps_grid[k]), "order": list(order), "routers": routers})

    m_s, m_a = fit_ml(train, cfg, seed, n_jobs=n_jobs)  # separate copies, switched to one process below for timing and for u
    hgb = fit_direct(train, "hgb", seed, n_jobs)
    rf = fit_direct(train, "rf", seed, n_jobs)
    _single_thread(m_s, m_a, rf)
    n = len(test)
    thr = thr4[EPS_POINT]
    with threadpool_limits(1):
        t = {"hgb": _best_time(lambda: predict_energy(hgb, test), n),
             "rf_all": _best_time(lambda: m_a.predict(test), n),
             "rf_struct": _best_time(lambda: m_s.predict(test), n),
             "rf_direct": _best_time(lambda: predict_energy(rf, test), n),
             "lookup_sp": _best_time(lambda: decide(rt, qt, it, thr), n),
             "threshold": _best_time(lambda: rt >= thr[0], n)}
        u = m_a.predict(test)["u"].to_numpy()
    t["per_router"] = {name: float(sum(t[m] for m in MODELS_READ[name]) + (t["lookup_sp"] if name.startswith("SP") else t["threshold"]))
                       for name in Z if name in MODELS_READ}
    t["solver_reference"] = dict(SOLVER_REFERENCE)

    W = cluster_bootstrap_weights(T["base_id"], n_boot, 777).astype(np.float64)
    subsets, boot = {}, {}
    for label, mask in subset_masks(test, u).items():
        shares = {name: [float(x) for x in subset_shares(Z[name][EPS_POINT], T["e_c"], T["cost"], mask)] for name in Z}
        subsets[label] = {"n": int(mask.sum()), "routers": shares}
        boot[label] = _boot_unrouted(Z["SP-F"][EPS_POINT], T["e_c"], mask, W) - _boot_unrouted(Z[ml_name][EPS_POINT], T["e_c"], mask, W)

    run = {"Z": {label: Z[name] for label, name in names.items()}, "e_c": T["e_c"], "n_sites": T["n_sites"], "cost": T["cost"], "base_id": T["base_id"]}
    costs = {label: [float(x) for x in c] for label, c in point_costs(run, abs_targets(run)).items()}
    size = {label: model_size(name) for label, name in names.items()}
    return {"reads": reads, "time": t, "size": size, "subsets": subsets, "boot": boot, "costs": costs}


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


def aggregate(per_seed, ml_name, cu_name) -> dict:
    agg = _mean([{k: v for k, v in x.items() if k != "boot"} for x in per_seed])
    agg["ml_star"] = ml_name
    agg["cu_star"] = cu_name
    agg["n_seeds"] = len(per_seed)
    for label in agg["subsets"]:
        d = np.mean([x["boot"][label] for x in per_seed], axis=0)  # seed-averaged replicates, then percentiles
        agg["subsets"][label].update({"diff_mean": float(np.nanmean(d)), "diff_lo": float(np.nanpercentile(d, 2.5)), "diff_hi": float(np.nanpercentile(d, 97.5))})
    rows = [r["routers"] for r in agg["reads"]]
    per_router = agg["time"]["per_router"]
    agg["verdicts"] = {"B1 classical reads": verdict(np.mean([r["SP-F"]["classical"] for r in rows]), np.mean([r["ML"]["classical"] for r in rows])),
                       "B2 quantum reads": verdict(np.mean([r["SP-F"]["quantum_realistic"] for r in rows]), np.mean([r["ML"]["quantum_realistic"] for r in rows])),
                       "B3 wall clock": verdict(per_router["SP-F"], per_router[agg["ml_star"]])}
    return agg


def _table(header, rows) -> list:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]


def _verdict_values(agg) -> dict:
    rows = [r["routers"] for r in agg["reads"]]
    per_router, ml = agg["time"]["per_router"], agg["ml_star"]
    return {"B1 classical reads": (np.mean([r["SP-F"]["classical"] for r in rows]), np.mean([r["ML"]["classical"] for r in rows]), "{:.2f} reads per region"),
            "B2 quantum reads": (np.mean([r["SP-F"]["quantum_realistic"] for r in rows]), np.mean([r["ML"]["quantum_realistic"] for r in rows]),
                                 "{:.3f} quantum reads per region"),
            "B3 wall clock": (1e6 * per_router["SP-F"], 1e6 * per_router[ml], "{:.2f} microseconds per region")}


def to_markdown(agg) -> str:
    ml, cu = agg["ml_star"], agg["cu_star"]
    shown = {"SP": "SP", "SP-F": "SP-F", "ML": f"ML* ({ml})", "CU": f"CU* ({cu})", "PHYS": "PHYS"}
    ref = agg["time"]["solver_reference"]
    out = ["## Part B: which router is faster", "",
           f"Averages over {agg['n_seeds']} seeds. SP is the span-program router, SP-F is the same router with runtime feedback, ML* is {ml}, the strongest cost-aware "
           f"machine-learning router, CU* is {cu}, the strongest cost-unaware router, and PHYS is a physics-only span program. "
           "Each error target eps is in model-eV per atom: the correlation energy per atom the router may leave uncomputed.", "",
           "### Signal reads per region", ""]
    rows = []
    for r in agg["reads"]:
        for label in LABELS:
            x = r["routers"][label]
            rows.append([f"{r['eps']:.3f}", shown[label], f"{100 * x['routed_fraction']:.1f}%", f"{x['signals']:.0f}", f"{x['classical']:.2f}",
                         f"{x['quantum_ideal']:.3f}", f"{x['quantum_realistic']:.3f}", f"{100 * x['break_even_ideal']:.1f}%", f"{100 * x['break_even_realistic']:.1f}%"])
    out += _table(["error target eps (model-eV per atom)", "router", "routed fraction", "signals available", "classical reads per region",
                   "quantum reads per region (1 read per call)", "quantum reads per region (compute and uncompute of all signals)",
                   "break-even routed fraction (1 read per call)", "break-even routed fraction (compute and uncompute)"], rows)
    orders = ", ".join(f"eps {r['eps']:.3f}: {' '.join(r['order'])}" for r in agg["reads"])
    out += ["", f"Read order of the span program at each target (the order with the fewest expected reads on validation data): {orders}.", "",
            "How the read counts are made. A signal is one of r, q and i. The span program reads the signals one at a time and stops as soon as the decision is settled. "
            "SP and SP-F read counts both use the static thresholds of the span program at the same eps and the validation-best order, "
            "so they are identical; only the routed fraction of SP-F differs because it comes from the feedback decisions. "
            "The stacked router CA6, when it is ML* or CU*, is credited with lazy reading: it reads its three weighted terms in turn and stops once the sum is settled "
            "against its threshold given the largest value each remaining term had on validation data. "
            "PHYS reads the spin-contamination bit first and the correlation bit only when the first is off. Every other router reads one score, counted as one read. "
            "A count can fall below 1 when the decision is settled before any read.", "",
            "The break-even routed fraction is the routed fraction below which the quantum count is lower than the classical count of the same router. "
            "Quantum counts are (pi / 2) times the square root of the routed fraction times the reads per call, per region, from amplitude-amplified search. "
            "They assume coherent access to the signals and count compute plus uncompute for the realistic column.", "",
            "### Decision time (wall clock)", "",
            "Measured on this machine, every model and decision step single-threaded, best of 3 runs, in microseconds per region. "
            "A router's time includes every model whose output it reads and one decision step. "
            "Every router also needs the cheap solver output for the region, which is not included in these times. "
            f"Reference from the earlier development dataset build (reported in spec/BENCHMARK_REPORT.md, not re-measured here): cheap solver {1e3 * ref['cheap_solver']:.2f} ms per region, exact solver {1e3 * ref['exact_solver']:.2f} ms per region.", ""]
    per_router = agg["time"]["per_router"]
    out += _table(["router", "wall clock time per region (microseconds)"], [[name, f"{1e6 * v:.2f}"] for name, v in sorted(per_router.items(), key=lambda kv: kv[1])])
    out += ["", "Model inference alone, in microseconds per region: " + ", ".join(f"{k} {1e6 * agg['time'][k]:.2f}" for k in ("hgb", "rf_all", "rf_struct", "rf_direct", "lookup_sp", "threshold")) + ".", "",
            "### Model size", ""]
    out += _table(["router", "tuned parameters", "trees"], [[shown[label], f"{agg['size'][label]['tuned_parameters']:.0f}", f"{agg['size'][label]['trees']:.0f}"] for label in LABELS])
    out += ["", "Tuned parameters are the values fitted on validation data: four thresholds for SP, one threshold for a single-score router, three weights and a threshold for CA6, "
            "two thresholds for PHYS, plus one for each feedback variant. Trees are the nominal counts of the fitted models a router reads (600 for each boosted or all-features or "
            "structure-only forest, 300 for the direct forest).", "",
            "### Verdicts", "",
            "Each verdict compares SP-F with ML* on the same measure, in the realistic quantum column for B2. No overall pass or fail is derived from Part B."]
    values = _verdict_values(agg)
    for key, v in agg["verdicts"].items():
        a, b, fmt = values[key]
        out.append(f"- {key}: SP-F ({fmt.format(a)}) is {WORDS[v]} {ml} ({fmt.format(b)}).")
    out += ["", "## Part C: hard subsets", "",
            "PHYS is an OR of two threshold bits, spin contamination per cost and correlation index per cost, evaluated directly with no machine learning. "
            "Its thresholds are tuned on validation data like those of the other routers.", "",
            "### Cost at matched error targets", "",
            "Fraction of the full computation cost a router needs to reach each absolute error target (in model-eV per atom). "
            "This is a cost at matched error, not the cost of one operating point.", ""]
    cost_rows = [[shown[label]] + [f"{100 * x:.1f}%" for x in agg["costs"][label]] for label in LABELS]
    out += _table(["router"] + [f"cost at error {t:.3f}" for t in TARGETS], cost_rows)
    out += ["", "### Hard subsets", "",
            "At the operating point tuned for eps = 0.010 model-eV per atom. Each router cell shows the share of the subset's correlation energy left unrouted, "
            "then the share of the subset's cost routed. C1 is defined from the label and is a diagnostic; the other subsets use features only.", ""]
    sub_rows = []
    for label, s in agg["subsets"].items():
        cells = [f"{100 * s['routers'][name][0]:.1f}% / {100 * s['routers'][name][1]:.1f}%" for name in ("SP", "SP-F", ml, cu, "PHYS")]
        sub_rows.append([label, f"{s['n']:.0f}"] + cells + [f"{100 * s['diff_mean']:+.2f}% [{100 * s['diff_lo']:+.2f}%, {100 * s['diff_hi']:+.2f}%]"])
    out += _table(["subset", "regions"] + [f"{shown[label]} unrouted / routed cost" for label in LABELS] + ["unrouted share, SP-F minus ML*: mean and 95% interval"], sub_rows)
    out += ["", "A negative difference means the span program with feedback leaves less correlation energy uncomputed than ML* on that subset. "
            "The interval is the 2.5th to 97.5th percentile of the cluster-bootstrap replicates of that difference after averaging the replicates over seeds; "
            "it reflects resampling of the test structures, not variation between seeds."]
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
    report = json.loads(Path(args.report_json).read_text())
    ml_name, cu_name = report["ml_star"], report["cu_star"]
    dev_path = ROOT / "data" / "processed" / "dataset_default.csv.gz"
    if file_sha256(dev_path if args.test == "dev" else args.test) != report.get("meta", {}).get("sha256"):
        raise RuntimeError("the criteria report was built from a different dataset than the one given here")
    cfg = load_config()
    full = load_dataset(dev_path)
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
        per_seed.append(seed_measures(tr, va, test, cfg, cfg["seed"] + k, ml_name, cu_name, n_jobs=args.jobs, n_boot=args.n_boot))
        print(f"done seed {cfg['seed'] + k}", flush=True)
    agg = aggregate(per_seed, ml_name, cu_name)
    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_json).write_text(json.dumps(agg, indent=2))
    Path(args.out_md).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_md).write_text(to_markdown(agg))


if __name__ == "__main__":
    main()
