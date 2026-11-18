<objective>Create src/airoq/experiments/t1_dev.py: one development seed of test T1 (matched-error cost) for the v3 suite, the v4-informed ML routers, Boolean v3 span-program candidates and their O1 amplitude versions.</objective>
<context>
Existing functions to import (do not reimplement them):
```python
from scipy.optimize import nnls
from airoq.evalx3.prep import prepare3          # prepare3(train, val, test, cfg, seed, n_jobs=1) -> prep; prep["val"], prep["test"] are dicts V, T with keys
                                               #   "e_c", "cost", "n_sites", "err_w", "mat_id", "system", "sig" (dict of signal arrays), "scores" (dict), "g" (dict)
from airoq.evalx3.routers import run_routers    # run_routers(prep, cands, tts, eps_grid, eta, order) -> dict name -> (Z, extra); Z bool (K, N) decisions on test rows
from airoq.evalx3.run_cell import make_order    # make_order(mat_ids, e_c, n_sites, system, "random", seed) -> order
from airoq.evalx.matched import tune_score_router, decisions_from_thresholds, curve, cost_at_targets
# tune_score_router(score_val, err_w, cost_w, eps_grid) -> thresholds (K,); decisions_from_thresholds(score_test, thr) -> Z (K, N)
# curve(Z, e_c, n_sites, cost) -> (err (K,), cost_frac (K,)); cost_at_targets(err, cost_frac, targets) -> (len(targets),) costs
from airoq.spv3.formula import truth_table      # truth_table(tree, names) -> bool array of length 2 ** len(names)
from airoq.v4.ml4 import add_v4, fit_predict_plus4   # add_v4(df) -> df with gap_clip, k_gain; fit_predict_plus4(train, val, test, seed) -> {"val": E_c pred, "test": E_c pred, "plus_feats": list}
from airoq.v4.soft import o1_scores             # o1_scores(cand, sig_ref, sig) -> scores
```
cfg = load_config("configs/v3.yaml"): eps grid cfg["experiments"]["eps_grid"], eta cfg["v3"]["eta"], targets cfg["v3"]["abs_targets"].
</context>
<files>src/airoq/experiments/t1_dev.py (create). Nothing else.</files>
<interface>
```python
def run_seed(dev, cfg, cands, seed, n_jobs=1) -> dict:
    # dev = add_v4(dev); tr, va, te = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val", "test"))
    # prep = prepare3(tr, va, te, cfg, seed, n_jobs); V, T = prep["val"], prep["test"]
    # eps = sorted(cfg["experiments"]["eps_grid"]); targets = list(cfg["v3"]["abs_targets"])
    # order = make_order(T["mat_id"], T["e_c"], T["n_sites"], T["system"], "random", seed)
    # tts = {k: truth_table(c["tree"], c["names"]) for k, c in cands.items()}
    # out = run_routers(prep, cands, tts, eps, cfg["v3"]["eta"], order)
    # def add(name, sv, st): thr = tune_score_router(sv, V["err_w"], V["cost"], eps); out[name] = (decisions_from_thresholds(st, thr), None)
    # p4 = fit_predict_plus4(tr, va, te, seed, n_jobs); s4v, s4t = p4["val"] / V["cost"], p4["test"] / T["cost"]
    # add("CA5H+4", s4v, s4t)
    # Av = np.column_stack([V["sig"]["rp"], V["scores"]["CA5R+"], V["sig"]["m"], s4v]); At likewise with T
    # w = nnls(Av, V["e_c"] / V["cost"])[0]; add("CA6+4", Av @ w, At @ w)
    # for k, c in cands.items(): add("O1:" + k, o1_scores(c, V["sig"], V["sig"]), o1_scores(c, V["sig"], T["sig"]))
    # costs = {name: cost_at_targets(*curve(Z, T["e_c"], T["n_sites"], T["cost"]), targets).tolist() for name, (Z, extra) in out.items()}
    # return {"seed": seed, "targets": targets, "costs": costs}

def main():
    # argparse: --data (augmented dev csv), --config (default configs/v3.yaml), --cands (comma list of candidate ids from configs/v3_candidates.yaml, class sp only),
    #           --seeds (ints, default 20261007 20261008 20261009 20261010 20261011), --out (json path), --jobs (int, 1)
    # dev = pd.read_csv(args.data); all_c = yaml.safe_load(open("configs/v3_candidates.yaml"))["candidates"]; cands = {k: all_c[k] for k in args.cands.split(",")}
    # res = [run_seed(dev, cfg, cands, s, args.jobs) for s in args.seeds]; json.dump(res, open(args.out, "w")); print one line per router: name and the 5-seed mean cost at each target
```
End the file with `if __name__ == "__main__": main()`. Use load_config from airo_qs.config.
</interface>
<attempt_1_failure>
Attempt 1 failed at import: "ModuleNotFoundError: No module named 'airoq.matched'". The module is airoq.evalx.matched. The file must start with exactly these imports:
import argparse
import json
import numpy as np
import pandas as pd
import yaml
from scipy.optimize import nnls
from airo_qs.config import load_config
from airoq.evalx.matched import cost_at_targets, curve, decisions_from_thresholds, tune_score_router
from airoq.evalx3.prep import prepare3
from airoq.evalx3.routers import run_routers
from airoq.evalx3.run_cell import make_order
from airoq.spv3.formula import truth_table
from airoq.v4.ml4 import add_v4, fit_predict_plus4
from airoq.v4.soft import o1_scores
</attempt_1_failure>
<tests>tests/test_v4_t1_dev.py (exists, do not edit; it imports tests/v4_small.py). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t1_dev.py -q</tests>
<constraints>numpy, pandas, yaml, json, argparse plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 70 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/experiments/t1_dev.py; never write test_import.py, test_*.py or any helper. Creating or leaving any file other than src/airoq/experiments/t1_dev.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
