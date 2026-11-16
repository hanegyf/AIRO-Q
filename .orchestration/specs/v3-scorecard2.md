<objective>Create (or fully replace) src/airoq/experiments/scorecard_v3.py: technical extras, the risk area R, the query-model table, business numbers and a recommendation per area, from the final report and the result files.</objective>
<context>
entry = one (area, role) entry of the final report: keys "champion", "ml_star", "cu_star", "k", "status" ("WIN", "TIE", "LOSS", "VOID"), "void" (list of bool per point), "champion_metric", "ml_metric", "cu_metric", "oracle_metric" (lists per point), "verdict" (dict with "stat").
cells = dict cell name -> list of result dicts (one per seed); a result has "routers", "targets", "cost_tot" (per base), "nreg" (per base), "bcost_tot" (per block) and more.
Available, do not reimplement:
`from airoq.evalx3.stats_points import cell_table, curves`     cell_table(results) -> {"routers", "per_seed" (S, R, P), "metric", "void"};  curves(res) -> (err, cost, frac), each (R, K)
`from airoq.evalx3.risk import risk_metric, boot_risk`         risk_metric(results, router, targets, lam, factor) -> (P,);  boot_risk(results, a, b, targets, lam, factor, n_boot, seed) -> (n_boot, P), a minus b
`from airoq.evalx3.extras import gap_closed, quantum_reads, pareto_svg`   gap_closed(x, cu, oracle) -> float;  quantum_reads(frac, reads_per_call) -> float;  pareto_svg(curves_dict, title) -> str
`from airoq.experiments.report_v3 import load_dir`             load_dir(path) -> data[area][cell] = list of results
`from airoq.evalx3.stats_area import verdict, holm, final, is_ml, n_params`   verdict(d, m_b, boot, void) -> dict with points, wins, stat, lo, hi, p, claim, loss, void, sig_loss_points, point_lo, point_hi;  holm(dict key -> p) -> dict;  final(verdict_dict, p_adj) -> "WIN" | "TIE" | "LOSS" | "VOID";  is_ml(name, cands) -> bool;  n_params(name, cands) -> int
v3 = cfg["v3"] with "penalties", "exec_price" (3 values), "cpu_price", "miss_factor", "routed_fractions".
</context>
<files>src/airoq/experiments/scorecard_v3.py (create). Nothing else.</files>
<interface>
```python
def area_extras(entry, cells) -> dict:
    # nv = points where entry["void"] is False (all points if none is left). Means below are over nv.
    # "gap_closed_champion": mean of gap_closed(champion_metric[p], cu_metric[p], oracle_metric[p]); "gap_closed_ml": the same for ml_metric (np.nanmean)
    # "regret_champion": mean of champion_metric - oracle_metric; "regret_ml": mean of ml_metric - oracle_metric
    # "seed_sd_champion", "seed_sd_ml": for each cell, t = cell_table(cells[c]); sd over seeds of t["per_seed"][:, index of the router, :] (axis 0), mean over points; then mean over cells

def risk_area(cells, champion, ml_pool, v3, exec_price, n_boot, seed) -> list:
    # one dict per penalty in v3["penalties"]. unit = exec_price * np.mean([np.mean(res["bcost_tot"]) for results in cells.values() for res in results]); lam = penalty / unit; factor = v3["miss_factor"]
    # cell order: sorted(cells). targets of a cell = list(results[0]["targets"]).
    # risk(name) = array (cells, P): risk_metric(cells[c], name, targets_c, lam, factor) for each cell
    # ml = the name in ml_pool with the lowest risk(name).mean()        (the strongest ML router for THIS metric and penalty)
    # rc, rm = risk(champion), risk(ml); d = (rc - rm).mean(axis=0)  (P,); boots = [boot_risk(cells[c], champion, ml, targets_c, lam, factor, n_boot, seed) for c in sorted(cells)]
    # boot = np.mean(np.stack(boots), axis=0)   (n_boot, P)      (mean over ALL cells, not the last one)
    # v = verdict(d, rm.mean(axis=0), boot, np.zeros(len(d), dtype=bool)); convert v["point_lo"], v["point_hi"] to lists
    # {"penalty": penalty, "lam": lam, "ml_star": ml, "champion_risk": rc.mean(axis=0).tolist(), "ml_risk": rm.mean(axis=0).tolist(), "verdict": v}

def query_table(fracs, n_signals) -> list:
    # per routed fraction f: {"routed_fraction": f, "classical_ml": 1.0, "classical_champion_read_all": float(n_signals),
    #   "quantum_single_score": quantum_reads(f, 2.0), "quantum_champion": quantum_reads(f, 2.0 * n_signals),
    #   "verdict": "lower" if quantum_champion < classical_ml else "higher"}        (query model only)

def recommend(entry) -> tuple:
    # (router, reason): WIN -> (champion, "cheaper than the strongest ML router at matched error, significant after correction");
    # LOSS -> (ml_star, "the ML router is significantly cheaper"); VOID -> (ml_star, "targets not reachable; no evidence for the span-program router");
    # TIE -> (ml_star, "no significant difference; the ML router needs no extra bits")

def mean_curve(results, router) -> tuple:
    # (err, cost): mean over the results of curves(res)[0][r] and curves(res)[1][r], r = index of the router

def business(entry, cells, v3) -> dict:
    # per_region = mean over all results of all cells of res["cost_tot"].sum() / res["nreg"].sum()      (circuit executions to route one region)
    # cf, mf = mean over the non-void points of champion_metric and ml_metric
    # rows: one per exec_price p in v3["exec_price"]: all_ = per_region * 1e6 * p
    #   {"exec_price": p, "route_all_per_1e6_regions": all_, "champion_per_1e6_regions": cf * all_, "ml_per_1e6_regions": mf * all_,
    #    "saving_vs_route_all_per_1e6_regions": (1 - cf) * all_, "saving_vs_ml_per_1e6_regions": (mf - cf) * all_}
    # {"executions_per_region": per_region, "champion_cost_fraction": cf, "ml_cost_fraction": mf, "rows": rows}

def to_markdown(card) -> str:
    # card = {"areas": {area: {role: {"entry", "extras", "recommend"}}}, "risk": {area: {role: list from risk_area}}, "query": list, "business": {area: {role: dict from business}}}
    # First a paragraph that says: dollar figures are a projection from a cost model; in this benchmark exact diagonalisation is cheaper than UHF, so no real saving is claimed.
    # Table 1, one row per area and role, starting f"| {area} | {role} | {champion} |": ML*, status, oracle gap closed (champion, ML*), regret, seed SD, recommended router, reason.
    # Table 2 (risk): area, role, penalty, ML* for this penalty, champion risk (mean), ML* risk (mean), mean relative difference [interval] in percent, points won, status (the entry's "status" if present, else "-").
    # Table 3 (query model): the rows of card["query"], with a sentence that coherent access is an assumption and that the same search applies to an ML threshold.
    # Table 4 (business): area, role, price per execution, route everything, champion, ML*, saving against ML*, all per 1e6 regions in dollars.

def main():
    # argparse: --dir, --report (final report JSON), --config (default configs/v3.yaml), --cands (default configs/v3_candidates.yaml), --out-json, --out-md, --out-svg
    # data = load_dir(dir); rep = json.load(report); cands = the "candidates" of the candidate file; v3 = cfg["v3"]; n_boot = cfg["experiments"]["n_boot"]
    # for each area, role in rep["areas"]: entry; cells = data[area]; extras = area_extras(entry, cells); recommend(entry); business(entry, cells, v3)
    # risk for areas "S1", "S3", "S6" when present: names = routers of the first result; ml_pool = [n for n in names if is_ml(n, cands) and n_params(n, cands) <= entry["k"]]
    #     risk_area(cells, entry["champion"], ml_pool, v3, v3["exec_price"][1], n_boot, v3["boot_seed"])
    # Holm over ALL claims together: claims = {("main", area, role): entry["verdict"]["p"] for report entries with verdict["claim"]} plus {("risk", area, role, penalty): r["verdict"]["p"] for risk rows with verdict["claim"]}
    #     adj = holm(claims); every risk row gets r["p_holm"] = adj.get(key) and r["status"] = final(r["verdict"], adj.get(key, 1.0))
    # query table: n_signals = number of distinct signals in the bits of the S7 sp champion (candidate name without a trailing "-F"); fractions v3["routed_fractions"]
    # SVG: pareto_svg({name: mean_curve(data["S1"]["core"], name) for name in the S1 sp champion, the S1 hybrid champion, their ML*, CU* and "Oracle" (no duplicates)}, "S1 core: cost against error")
    # write JSON (numpy converted to plain types), Markdown and SVG.

if __name__ == "__main__":
    main()
```
</interface>
<tests>tests/test_v3_scorecard.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_scorecard.py -q</tests>
<constraints>Allowed imports: argparse, json, numpy, yaml and the imports above. Do not edit tests or any other file. Write the file with the relative path src/airoq/experiments/scorecard_v3.py inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
