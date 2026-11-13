import argparse
import hashlib
import subprocess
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

def file_sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def save_run(run, path, meta=None) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    arrays = {"Z__" + name: Z for name, Z in run["Z"].items()}
    arrays.update({"meta__" + key: np.asarray(str(value)) for key, value in (meta or {}).items()})
    np.savez_compressed(path, e_c=run["e_c"], n_sites=run["n_sites"], cost=run["cost"],
                        base_id=np.asarray(run["base_id"]).astype(str), **arrays)

def load_run(path) -> dict:
    out = {"Z": {}, "meta": {}}
    with np.load(path, allow_pickle=False) as d:
        for key in d.files:
            if key.startswith("Z__"):
                out["Z"][key[3:]] = d[key]
            elif key.startswith("meta__"):
                out["meta"][key[6:]] = str(d[key])
            else:
                out[key] = d[key]
    return out

def existing_ok(path, sha256) -> bool:
    if not Path(path).exists():
        return False
    if load_run(path)["meta"].get("sha256") == sha256:
        return True
    raise RuntimeError(f"{path} was produced from a different or unknown dataset")

def _task(name, seed, settings, cfg, jobs, with_knapsack, path, meta=None):
    tr, va, te = settings[name]
    run = run_setting(tr, va, te, cfg, seed, n_jobs=jobs, with_knapsack=with_knapsack)
    save_run(run, path, meta)
    return f"done {name} seed={seed} -> {path}"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", type=str, default="dev")
    ap.add_argument("--out", type=str, required=True)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--no-knapsack", action="store_true")
    args = ap.parse_args()
    if verify_exact() != 0:
        raise RuntimeError("span program truth table is not exact")
    cfg = load_config()
    dev_path = ROOT / "data" / "processed" / "dataset_default.csv.gz"
    full = load_dataset(dev_path)
    dev = _rs(full[full["split"] != "test"])
    if args.test == "dev":
        test = _rs(full[full["split"] == "test"])
    else:
        test = _rs(load_dataset(args.test))
        for col in ("base_id", "mat_id"):
            test[col] = "H" + test[col].astype(str)
            dev[col] = dev[col].astype(str)
    sha = file_sha256(dev_path if args.test == "dev" else args.test)
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip() or "unknown"
    except Exception:
        commit = "unknown"
    meta = {"test": args.test, "sha256": sha, "n_test": str(len(test)), "commit": commit}
    settings = make_settings(dev, test)
    seeds = [cfg["seed"] + k for k in range(args.seeds)]
    tasks = []
    for name in settings:
        for seed in seeds:
            path = ROOT / args.out / f"{name.replace(':', '_')}__{seed}.npz"
            if not existing_ok(path, sha):
                tasks.append(joblib.delayed(_task)(name, seed, settings, cfg, args.jobs, not args.no_knapsack, path, meta))
    for line in joblib.Parallel(n_jobs=args.workers, return_as="generator")(tasks):
        print(line, flush=True)

if __name__ == "__main__":
    main()
