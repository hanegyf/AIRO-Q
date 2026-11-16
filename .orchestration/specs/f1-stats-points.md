<objective>Edit src/airoq/evalx3/stats_points.py: judge void points from the true lowest reachable error, and void every point of a cell with too few test base structures.</objective>
<files>src/airoq/evalx3/stats_points.py (edit). Nothing else.</files>
<interface>
1. point_metrics: replace the two lines that set `void` from the "Oracle" router by:
    if "err_min" in res:
        void[:len(targets)] = np.asarray(targets, dtype=float) < float(res["err_min"]) - 1e-12
    elif "Oracle" in res["routers"]:
        void[:len(targets)] = np.isnan(raw[list(res["routers"]).index("Oracle"), :len(targets)])
2. cell_table gets a second parameter: def cell_table(results, min_bases=30). After computing the combined void array (logical OR over seeds), if len(results[0]["atoms"]) < min_bases set every entry of void to True. The returned dict is unchanged otherwise.
Nothing else changes.
</interface>
<tests>tests/test_v3_stats_points.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_stats_points.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
