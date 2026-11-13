import argparse
from collections import OrderedDict
from pathlib import Path

import joblib
import numpy as np

from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airoq.evalx.build import prepare
from airoq.evalx.decide import all_decisions
from airoq.spstar.function import verify_exact

ETA = 0.035

def _rs(df):
    return df.reset_index(drop=True)

def make_settings(dev, test) -> dict:
    tr = dev[dev["split"] == "train"]
    va = dev[dev["split"] == "val"]
    S = OrderedDict()
    S["indist"] = (_rs(tr), _rs(va), _rs(test))
    for s in sorted(dev["system"].unique()):
        S["loso:" + s] = (_rs(tr[tr["system"] != s]), _rs(va[va["system"] != s]), _rs(test[test["system"] == s]))
    S["shift:temperature"] = (_rs(tr[tr["T"] <= 700.0]), _rs(va[va["T"] <= 700.0]), _rs(test[test["T"] >= 1100.0]))
    S["shift:vacancy"] = (_rs(tr[tr["vac_frac"] <= 0.02]), _rs(va[va["vac_frac"] <= 0.02]), _rs(test[test["vac_frac"] >= 0.04]))
    return S

def run_setting(train, val, test, cfg, seed, eta=ETA, n_jobs=1, with_knapsack=True) -> dict:
    prep = prepare(train, val, test, cfg, seed, n_jobs=n_jobs)
    Z = all_decisions(prep, cfg["experiments"]["eps_grid"], eta, stream_seed=seed, with_knapsack=with_knapsack)
    T = prep["test"]
    return {"Z": Z, "e_c": T["e_c"], "n_sites": T["n_sites"], "cost": T["cost"], "base_id": T["base_id"]}

def save_run(run, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    arrays = {"Z__" + name: Z for name, Z in run["Z"].items()}
    np.savez_compressed(path, e_c=run["e_c"], n_sites=run["n_sites"], cost=run["cost"],
                        base_id=np.asarray(run["base_id"]).astype(str), **arrays)

def load_run(path) -> dict:
    out = {"Z": {}}
    with np.load(path, allow_pickle=False) as d:
        for key in d.files:
            if key.startswith("Z__"):
                out["Z"][key[3:]] = d[key]
            else:
                out[key] = d[key]
    return out

def _task(name, seed, settings, cfg, jobs, with_knapsack, path):
    tr, va, te = settings[name]
    run = run_setting(tr, va, te, cfg, seed, n_jobs=jobs, with_knapsack=with_knapsack)
    save_run(run, path)
    return f"done {name} seed={seed} -> {path}"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", type=str, default="dev")
    ap.add_argument("--out", type=str, default="results/dev_eval")
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--no-knapsack", action="store_true")
    args = ap.parse_args()
    if verify_exact() != 0:
        raise RuntimeError("span program truth table is not exact")
    cfg = load_config()
    full = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
    dev = _rs(full[full["split"] != "test"])
    if args.test == "dev":
        test = _rs(full[full["split"] == "test"])
    else:
        test = _rs(load_dataset(args.test))
        for col in ("base_id", "mat_id"):
            test[col] = "H" + test[col].astype(str)
            dev[col] = dev[col].astype(str)
    settings = make_settings(dev, test)
    seeds = [cfg["seed"] + k for k in range(args.seeds)]
    tasks = []
    for name in settings:
        for seed in seeds:
            path = ROOT / args.out / f"{name.replace(':', '_')}__{seed}.npz"
            if not path.exists():
                tasks.append(joblib.delayed(_task)(name, seed, settings, cfg, args.jobs, not args.no_knapsack, path))
    for line in joblib.Parallel(n_jobs=args.workers, return_as="generator")(tasks):
        print(line, flush=True)

if __name__ == "__main__":
    main()
