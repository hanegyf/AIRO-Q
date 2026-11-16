<objective>Create src/airoq/experiments/scorecard_v3.py: technical extras, the risk area R, the query-model table, business numbers and a recommendation per area, from the final report and the result files.</objective>
<context>
entry = one (area, role) entry of the final report: keys "champion", "ml_star", "cu_star", "k", "status" ("WIN", "TIE", "LOSS", "VOID"), "void" (list of bool per point), "champion_metric", "ml_metric", "cu_metric", "oracle_metric" (lists per point), "verdict" (dict with "stat").
cells = dict cell name -> list of result dicts (one per seed); a result has "routers", "targets", "cost_tot" (per base), "nreg" (per base), "bcost_tot" (per block) and more.
Available, do not reimplement:
`from airoq.evalx3.stats_points import cell_table, curves`     cell_table(results) -> {"routers", "per_seed" (S, R, P), "metric", "void"};  curves(res) -> (err, cost, frac), each (R, K)
`from airoq.evalx3.risk import risk_metric, boot_risk`         risk_metric(results, router, targets, lam, factor) -> (P,);  boot_risk(results, a, b, targets, lam, factor, n_boot, seed) -> (n_boot, P), a minus b
`from airoq.evalx3.extras import gap_closed, quantum_reads, pareto_svg`   gap_closed(x, cu, oracle) -> float;  quantum_reads(frac, reads_per_call) -> float;  pareto_svg(curves_dict, title) -> str
`from airoq.experiments.report_v3 import load_dir`             load_dir(path) -> data[area][cell] = list of results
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

def risk_area(cells, champion, ml, v3, exec_price, n_boot, seed) -> list:
    # one dict per penalty in v3["penalties"]. unit = exec_price * mean over all results of all cells of mean(res["bcost_tot"]); lam = penalty / unit; factor = v3["miss_factor"]
    # per cell: targets = list(results[0]["targets"]); rc = risk_metric(results, champion, targets, lam, factor); rm = the same for ml; bd = boot_risk(results, champion, ml, targets, lam, factor, n_boot, seed)
    # champion_risk, ml_risk = mean over cells (lists per point); mean_diff = mean over cells and points of rc - rm; b = mean over cells and points of bd per replicate; lo, hi = np.percentile(b, [2.5, 97.5])
    # status = "better" if hi < 0 else "worse" if lo > 0 else "equal"
    # {"penalty": penalty, "lam": lam, "champion_risk": [...], "ml_risk": [...], "mean_diff": float, "lo": float, "hi": float, "status": status}

def query_table(fracs, n_signals) -> list:
    # per routed fraction f: {"routed_fraction": f, "classical_ml": 1.0, "classical_champion_read_all": float(n_signals),
    #   "quantum_single_score": quantum_reads(f, 2.0), "quantum_champion": quantum_reads(f, 2.0 * n_signals)}

def recommend(entry) -> tuple:
    # (router, reason): WIN -> (champion, "cheaper than the strongest ML router at matched error, significant after correction");
    # LOSS -> (ml_star, "the ML router is significantly cheaper"); VOID -> (ml_star, "targets not reachable; no evidence for the span-program router");
    # TIE -> (ml_star, "no significant difference; the ML router needs no extra bits")

def mean_curve(results, router) -> tuple:
    # (err, cost): mean over the results of curves(res)[0][r] and curves(res)[1][r], r = index of the router

def business(entry, cells, v3, miss_champion, miss_ml) -> dict:
    # per_region = mean over all results of all cells of res["cost_tot"].sum() / res["nreg"].sum()      (circuit executions to route one region)
    # cf, mf = mean over the non-void points of champion_metric and ml_metric
    # rows: one per exec_price p in v3["exec_price"]: all_ = per_region * 1e6 * p
    #   {"exec_price": p, "route_all_per_1e6_regions": all_, "champion_per_1e6_regions": cf * all_, "ml_per_1e6_regions": mf * all_,
    #    "saving_vs_route_all_per_1e6_regions": (1 - cf) * all_, "saving_vs_ml_per_1e6_regions": (mf - cf) * all_}
    # {"executions_per_region": per_region, "champion_cost_fraction": cf, "ml_cost_fraction": mf, "miss_champion": miss_champion, "miss_ml": miss_ml, "rows": rows}

def to_markdown(card) -> str:
    # card = {"areas": {area: {role: {"entry", "extras", "recommend"}}}, "risk": {area: {role: list from risk_area}}, "query": list, "business": {area: {role: dict from business}}}
    # First a paragraph that says: dollar figures are a projection from a cost model; in this benchmark exact diagonalisation is cheaper than UHF, so no real saving is claimed.
    # Table 1, one row per area and role, starting f"| {area} | {role} | {champion} |": ML*, status, oracle gap closed (champion, ML*), regret, seed SD, recommended router, reason.
    # Table 2 (risk): area, role, penalty, champion risk (mean), ML* risk (mean), difference [interval], status.
    # Table 3 (query model): the rows of card["query"], with a sentence that coherent access is an assumption and that the same search applies to an ML threshold.
    # Table 4 (business): area, role, price per execution, route everything, champion, ML*, saving against ML*, all per 1e6 regions in dollars.

def main():
    # argparse: --dir, --report (final report JSON), --config (default configs/v3.yaml), --cands (default configs/v3_candidates.yaml), --out-json, --out-md, --out-svg, --jobs (unused, default 1)
    # data = load_dir(dir); rep = json.load(report); for each area, role in rep["areas"]: entry; cells = data[area]; extras, recommend;
    #   risk only for areas "S1", "S3", "S6" (exec_price = the middle value of v3["exec_price"], n_boot = 2000, seed = v3["boot_seed"]);
    #   miss rates for business: 0.0 for both unless risk was computed (then leave 0.0; the risk table carries the miss information)
    #   n_signals for the query table = number of distinct signals in the bits of the S7 sp champion (from the candidates file; strip a trailing "-F"), fractions v3["routed_fractions"]
    # SVG: pareto_svg({name: mean_curve(data["S1"]["core"], name) for name in the S1 sp champion, the S1 hybrid champion, their ML*, CU* and "Oracle"}, "S1 core: cost against error")
    # write JSON (numpy converted to plain types), Markdown and SVG.

if __name__ == "__main__":
    main()
```
</interface>
<tests>tests/test_v3_scorecard.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_scorecard.py -q</tests>
<constraints>Allowed imports: argparse, json, numpy, yaml and the imports above. Do not edit tests or any other file. Write the file with the relative path src/airoq/experiments/scorecard_v3.py inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 passed two tests and failed test_risk_area_per_penalty and test_business_and_curves_and_markdown. Keep what passed. Check these points literally against the interface:
- risk_area: unit = exec_price * np.mean([np.mean(res["bcost_tot"]) for results in cells.values() for res in results]); lam = penalty / unit; "mean_diff" = float(np.mean([rc - rm for each cell])); "champion_risk" and "ml_risk" are lists with one value per target; status "better" when hi < 0.
- business: cf and mf are means over the non-void points of entry["champion_metric"] and entry["ml_metric"]; row keys exactly as in the interface; one row per value of v3["exec_price"] in that order.
- mean_curve returns (err, cost) for the named router as numpy arrays.
- to_markdown: the first paragraph contains the words "projection" and "exact diagonalisation"; each row of table 1 starts with f"| {area} | {role} | {champion} |"; four tables.
Write the file with the relative path src/airoq/experiments/scorecard_v3.py; create no other file.</retry_note>
