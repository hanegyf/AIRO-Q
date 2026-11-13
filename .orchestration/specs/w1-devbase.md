<objective>Create src/airoq/experiments/dev_baseline.py: matched-error cost of every score router and the oracle ranking on the development dataset.</objective>
<context>
Existing functions to call (do not edit them):
```python
from airo_qs.config import ROOT, load_config          # load_config() -> dict cfg; ROOT is the repo root Path
from airo_qs.data.dataset import load_dataset          # load_dataset(path) -> DataFrame with column "split" in {"train","val","test"}
from airo_qs.evaluation.protocol import fit_ml, make_split
# fit_ml(train_df, cfg, seed, n_jobs=1) -> (m_s, m_a)
# make_split(df_part, m_s, m_a) -> Split with .df, .err_w (E_c / total atoms), .cost_w (quantum_cost)
from airoq.suite.scores import SCORE_NAMES, score     # score(name, split) -> float array (N,), larger = route first
from airoq.evalx.matched import tune_score_router, decisions_from_thresholds, curve, cost_at_targets
# tune_score_router(score_val, err_w, cost_w, eps_grid) -> thresholds (K,)
# decisions_from_thresholds(score, thr) -> bool (K, N)
# curve(Z, e_c, n_sites, cost, w=None) -> (err (K,), cost_frac (K,))
# cost_at_targets(err, cost_frac, targets) -> float array (T,)
```
The eps grid is `cfg["experiments"]["eps_grid"]`. The dataset file is ROOT / "data" / "processed" / "dataset_default.csv.gz".
</context>
<files>src/airoq/experiments/dev_baseline.py (create). Nothing else. Work only inside the current directory with relative paths. A previous attempt was rejected only because it left a scratch file in the repository root: create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
TARGETS = (0.005, 0.010, 0.020, 0.030)
ROUTERS = SCORE_NAMES + ("Oracle",)

def run_seed(df, cfg, seed, n_jobs=1) -> dict:
    # 1. train, val, test = rows of df with split == "train" / "val" / "test" (use .reset_index(drop=True) on each)
    # 2. m_s, m_a = fit_ml(train, cfg, seed, n_jobs=n_jobs)
    # 3. SV = make_split(val, m_s, m_a); ST = make_split(test, m_s, m_a)
    # 4. for each name in ROUTERS: sv, st = the score on SV and on ST.
    #    For "Oracle" the score is split.df["E_c"] / split.df["quantum_cost"] (as numpy float arrays); otherwise score(name, split).
    #    thr = tune_score_router(sv, SV.err_w, SV.cost_w, cfg["experiments"]["eps_grid"])
    #    Z = decisions_from_thresholds(st, thr)
    #    err, cf = curve(Z, ST.df["E_c"].to_numpy(float), ST.df["n_sites"].to_numpy(float), ST.df["quantum_cost"].to_numpy(float))
    #    result[name] = cost_at_targets(err, cf, TARGETS).tolist()
    # returns {router name: list of 4 floats}

def aggregate(per_seed: list) -> dict:
    # implement exactly: return {name: np.mean([d[name] for d in per_seed], axis=0).tolist() for name in per_seed[0]}
    # (iterate over the keys of per_seed[0], NOT over ROUTERS; the previous attempt failed test_aggregate with IndexError)

def main() -> None:
    # argparse: --seeds (int, default 5), --jobs (int, default 20), --out (str, default "results/dev_baseline.json")
    # cfg = load_config(); df = load_dataset(...); seeds are cfg["seed"] + k for k in range(args.seeds)
    # writes JSON {"targets": list(TARGETS), "seeds": [...], "per_seed": [...], "mean": aggregate(per_seed)} to ROOT / args.out
    # (create the parent directory), and prints one line per router: name and the four mean values rounded to 4 decimals
```
End the file with `if __name__ == "__main__": main()`.
</interface>
<tests>tests/test_dev_baseline.py (exists, do not edit). Acceptance command (takes about 1 minute):
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_dev_baseline.py -q</tests>
<constraints>No new dependencies. No refactors. Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 90 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
