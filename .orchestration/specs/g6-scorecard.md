<objective>Edit src/airoq/experiments/scorecard_v3.py: void points in the risk verdict, cost-unaware routers in the risk pool, and one Holm family that also sets the status of the main areas.</objective>
<files>src/airoq/experiments/scorecard_v3.py (edit). Nothing else.</files>
<interface>
1. risk_area gets a last parameter void=None:  def risk_area(cells, champion, ml_pool, v3, exec_price, n_boot, seed, void=None).
   In the verdict call, replace np.zeros(len(d), dtype=bool) by
       (np.zeros(len(d), dtype=bool) if void is None else np.asarray(void, dtype=bool))
2. In main, the pool for the risk area becomes
       pool = [n for n in names if (is_ml(n, cands) or n.startswith("CU")) and n_params(n, cands) <= entry["k"]]
   and the call passes the void points of the main entry: risk_area(cells, entry["champion"], pool, v3, v3["exec_price"][1], n_boot, v3["boot_seed"], entry["void"]).
3. In main, split the loop over areas and roles in two. First loop: collect the claims of the main entries and compute the risk rows (as now). Then adj = holm(claims). Then, for every area, role, entry of rep["areas"]:
       key = ("main", area, role)
       entry["p_holm"] = adj.get(key)
       entry["status"] = final(entry["verdict"], adj.get(key, 1.0))
   and only AFTER that fill card["areas"][area][role] = {"entry": entry, "extras": area_extras(entry, cells), "recommend": recommend(entry)} and card["business"]. The risk rows get p_holm and status as now.
Nothing else changes.
</interface>
<tests>tests/test_v3_scorecard.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_scorecard.py -q</tests>
<constraints>Edit only the file named in <files>. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, file ends with a newline. Use a relative path inside the current directory.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected: either the edit was not made in the file inside the current directory, or an extra file was created. Make the edit with the Edit tool on the one file named in <files>, using its relative path. Do not create ANY other file (no test_*.py, no *.md summaries). Then run only the acceptance command.</retry_note>
