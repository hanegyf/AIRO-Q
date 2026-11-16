<objective>Create src/airoq/experiments/report_v3.py: load the result files of a run, select champions per area, apply the win rule with a Holm correction over all claimed wins, and write JSON and Markdown.</objective>
<context>
Result files are named "<area>__<cell>__<seed>.npz" in one directory. Available, do not reimplement:
`from airoq.experiments.run_v3 import load_result`     load_result(path) -> dict with "area", "name" (cell name), "seed", "commit", "data_sha", "routers" (list) and arrays
`from airoq.evalx3.area_eval import tables, pick_champion, evaluate`
   tables(cells, mode) -> (names, metric, void);  pick_champion(names, metric, void, cands, cls) -> name or None
   evaluate(cells, mode, champion, cands, n_boot, boot_seed) -> dict with keys champion, k, ml_star, cu_star, d, void, champion_metric, ml_metric, cu_metric, oracle_metric (lists) and "verdict" (dict with points, wins, stat, lo, hi, p, sig_loss_points, claim, loss, void, and numpy arrays point_lo, point_hi)
   cells = dict cell name -> list of results, one per seed
`from airoq.evalx3.stats_area import holm, final`       holm(dict key -> p) -> dict key -> adjusted p;  final(verdict_dict, p_adj) -> "WIN" | "TIE" | "LOSS" | "VOID"
</context>
<files>src/airoq/experiments/report_v3.py (create). Nothing else.</files>
<interface>
```python
COMBINE = {"S3": "mean", "S4": "mean"}          # every other area uses "concat"
LOW = ("frac0.01", "frac0.03", "frac0.1")

def load_dir(path) -> dict:
    # data[area][cell] = list of results sorted by seed, from every *.npz in the directory (sorted file names)
    # if "S2" is present: data["S2-low"] = {c: data["S2"][c] for c in LOW if c in data["S2"]}

def mode_of(area) -> str:
    # COMBINE.get(area, "concat")

def select(data, cands) -> dict:
    # {area: {"sp": pick_champion(names, metric, void, cands, "sp"), "hybrid": pick_champion(..., "hybrid")}} with names, metric, void = tables(data[area], mode_of(area))

def final_report(data, champs, cands, n_boot, boot_seed) -> dict:
    # for every area in sorted(data) and role in ("sp", "hybrid") with champs[area][role] not None:
    #     e = evaluate(data[area], mode_of(area), champs[area][role], cands, n_boot, boot_seed)
    #     convert e["verdict"]["point_lo"] and ["point_hi"] to lists
    # claims = {(area, role): e["verdict"]["p"] for the entries whose verdict["claim"] is True}; adj = holm(claims)
    # for every entry: e["p_holm"] = adj[(area, role)] if it is a claim else None; e["status"] = final(e["verdict"], e["p_holm"] if it is a claim else 1.0)
    # first = any result of data; return {"commit": first["commit"], "data_sha": first["data_sha"], "n_boot": n_boot, "areas": {area: {role: e}}}       (JSON serialisable)

def to_markdown(rep) -> str:
    # one table, header: | area | role | champion | ML* | CU* | status | points won | mean rel. diff [95% CI] | p (Holm) | champion | ML* | CU* | oracle |
    # one row per area and role, starting exactly with f"| {area} | {role} | {champion} | {ml_star} |"; "points won" = f"{wins}/{points}"; the relative difference and its interval in percent with 2 decimals;
    # the last four columns are the point metrics, 4 decimals, separated by spaces. A first line states the commit, data hash and number of replicates.

def main():
    # argparse: --dir (required), --mode ("select" or "final", required), --champions (path of a JSON file; written in select mode, read in final mode), --cands (default configs/v3_candidates.yaml),
    #   --config (default configs/v3.yaml), --out-json, --out-md (both used in final mode)
    # cands = yaml.safe_load(open(args.cands))["candidates"]; cfg = yaml.safe_load(open(args.config)); n_boot = cfg["experiments"]["n_boot"]; boot_seed = cfg["v3"]["boot_seed"]
    # select mode: json.dump(select(load_dir(args.dir), cands), open(args.champions, "w"), indent=1)
    # final mode: rep = final_report(load_dir(args.dir), json.load(open(args.champions)), cands, n_boot, boot_seed); write JSON (indent=1) and Markdown; print the Markdown

if __name__ == "__main__":
    main()
```
</interface>
<tests>tests/test_v3_report.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_report.py -q</tests>
<constraints>Allowed imports: argparse, json, pathlib.Path, numpy, yaml and the imports above. Do not edit tests or any other file. Write the file with the relative path src/airoq/experiments/report_v3.py inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 85 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed because the file was written outside the working directory, so the test could not import it. Write the file with the relative path src/airoq/experiments/report_v3.py inside the current directory (check with `ls src/airoq/experiments`). Create no other file; no scratch or test scripts.</retry_note>
