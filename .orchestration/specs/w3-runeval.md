<objective>Create src/airoq/experiments/run_eval.py: run every router on every evaluation setting and seed, and save the decisions.</objective>
<context>
Existing functions to call (do not edit):
```python
from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset                 # load_dataset(path) -> DataFrame
from airoq.evalx.build import prepare                          # prepare(train, val, test, cfg, seed, n_jobs=1) -> prep dict; prep["test"] has "e_c","n_sites","cost","base_id"
from airoq.evalx.decide import all_decisions                   # all_decisions(prep, eps_grid, eta, stream_seed, with_knapsack=True) -> dict name -> bool (K, N_test)
```
DataFrame columns: `split` ("train"/"val"/"test"), `system` (string), `T` (float), `vac_frac` (float).
`dev` is the development data without its test rows; `test` is the evaluation data (development test rows, or the whole held-out dataset).
</context>
<files>src/airoq/experiments/run_eval.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
ETA = 0.035

def make_settings(dev, test) -> dict:
    # ordered dict name -> (train, val, test_part), every frame with .reset_index(drop=True)
    # "indist": dev rows with split == "train"; dev rows with split == "val"; all test rows
    # for s in sorted(dev["system"].unique()):  "loso:" + s : dev train rows with system != s; dev val rows with system != s; test rows with system == s
    # "shift:temperature": dev train rows with T <= 700.0; dev val rows with T <= 700.0; test rows with T >= 1100.0
    # "shift:vacancy": dev train rows with vac_frac <= 0.02; dev val rows with vac_frac <= 0.02; test rows with vac_frac >= 0.04

def run_setting(train, val, test, cfg, seed, eta=ETA, n_jobs=1, with_knapsack=True) -> dict:
    # prep = prepare(train, val, test, cfg, seed, n_jobs=n_jobs)
    # Z = all_decisions(prep, cfg["experiments"]["eps_grid"], eta, stream_seed=seed, with_knapsack=with_knapsack)
    # T = prep["test"]; return {"Z": Z, "e_c": T["e_c"], "n_sites": T["n_sites"], "cost": T["cost"], "base_id": T["base_id"]}

def save_run(run, path) -> None:
    # create the parent directory; np.savez_compressed(path, e_c=..., n_sites=..., cost=..., base_id=run["base_id"].astype(str),
    #                                                  **{"Z__" + name: Z for name, Z in run["Z"].items()})

def load_run(path) -> dict:
    # inverse of save_run: returns {"Z": {name: bool array}, "e_c", "n_sites", "cost", "base_id"} (keys starting with "Z__" go into "Z")

def main() -> None:
    # argparse: --test (str, default "dev"), --out (str, default "results/dev_eval"), --seeds (int, default 5),
    #           --jobs (int, default 4), --workers (int, default 5), --no-knapsack (flag)
    # cfg = load_config(); full = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
    # dev = full rows with split != "test" (reset_index(drop=True))
    # test = full rows with split == "test" if args.test == "dev" else load_dataset(args.test); if not "dev", prefix its base_id and
    #        mat_id values with "H" (as strings) and convert dev base_id and mat_id to strings too
    # settings = make_settings(dev, test); seeds = [cfg["seed"] + k for k in range(args.seeds)]
    # one task per (setting name, seed): run = run_setting(...); save_run(run, ROOT / args.out / f"{name.replace(':', '_')}__{seed}.npz")
    # skip a task whose output file already exists; run tasks with joblib.Parallel(n_jobs=args.workers)(joblib.delayed(...)...)
    # print one line per finished task
```
End the file with `if __name__ == "__main__": main()`.
</interface>
Two things a previous attempt got wrong (both failed tests):
1. In make_settings EVERY returned frame (train, val and test part, in every setting, including "indist") must end with `.reset_index(drop=True)`, so its index is 0..len-1.
2. save_run must start with `Path(path).parent.mkdir(parents=True, exist_ok=True)` before np.savez_compressed.
In load_run use `np.load(path, allow_pickle=False)`.
<tests>tests/test_run_eval.py (exists, do not edit). Acceptance command (about 2 minutes):
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_run_eval.py -q</tests>
<constraints>No new dependencies (joblib is installed). Do not edit tests or any other file. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 110 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
