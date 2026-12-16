import argparse
import json
import numpy as np
from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airo_qs.evaluation.protocol import fit_ml, make_split
from airoq.suite.scores import SCORE_NAMES, score
from airoq.evalx.matched import tune_score_router, decisions_from_thresholds, curve, cost_at_targets

TARGETS = (0.005, 0.010, 0.020, 0.030)
ROUTERS = SCORE_NAMES + ("Oracle",)

def run_seed(df, cfg, seed, n_jobs=1):
    # 1. train, val, test = rows of df with split == "train" / "val" / "test" (use .reset_index(drop=True) on each)
    train = df[df["split"] == "train"].reset_index(drop=True)
    val = df[df["split"] == "val"].reset_index(drop=True)
    test = df[df["split"] == "test"].reset_index(drop=True)

    # 2. m_s, m_a = fit_ml(train, cfg, seed, n_jobs=n_jobs)
    m_s, m_a = fit_ml(train, cfg, seed, n_jobs=n_jobs)

    # 3. SV = make_split(val, m_s, m_a); ST = make_split(test, m_s, m_a)
    SV = make_split(val, m_s, m_a)
    ST = make_split(test, m_s, m_a)

    # 4. for each name in ROUTERS: sv, st = the score on SV and on ST.
    result = {}
    for name in ROUTERS:
        if name == "Oracle":
            sv = SV.df["E_c"] / SV.df["quantum_cost"]
            st = ST.df["E_c"] / ST.df["quantum_cost"]
        else:
            sv = score(name, SV)
            st = score(name, ST)

        # tune_score_router(sv, SV.err_w, SV.cost_w, cfg["experiments"]["eps_grid"])
        thr = tune_score_router(sv, SV.err_w, SV.cost_w, cfg["experiments"]["eps_grid"])

        # decisions_from_thresholds(st, thr)
        Z = decisions_from_thresholds(st, thr)

        # curve(Z, ST.df["E_c"].to_numpy(float), ST.df["n_sites"].to_numpy(float), ST.df["quantum_cost"].to_numpy(float))
        err, cf = curve(Z, ST.df["E_c"].to_numpy(float), ST.df["n_sites"].to_numpy(float), ST.df["quantum_cost"].to_numpy(float))

        # cost_at_targets(err, cf, TARGETS)
        result[name] = cost_at_targets(err, cf, TARGETS).tolist()

    return result

def aggregate(per_seed):
    # implement exactly: return {name: np.mean([d[name] for d in per_seed], axis=0).tolist() for name in per_seed[0]}
    # (iterate over the keys of per_seed[0], NOT over ROUTERS; the previous attempt failed test_aggregate with IndexError)
    return {name: np.mean([d[name] for d in per_seed], axis=0).tolist() for name in per_seed[0]}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--jobs", type=int, default=20)
    parser.add_argument("--out", type=str, default="results/v2/dev_baseline.json")
    args = parser.parse_args()

    cfg = load_config()
    df = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")

    seeds = [cfg["seed"] + k for k in range(args.seeds)]
    per_seed = []

    for seed in seeds:
        result = run_seed(df, cfg, seed, n_jobs=args.jobs)
        per_seed.append(result)

    mean_result = aggregate(per_seed)

    output = {
        "targets": list(TARGETS),
        "seeds": seeds,
        "per_seed": per_seed,
        "mean": mean_result
    }

    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)

    for name in ROUTERS:
        print(f"{name}: {[round(v, 4) for v in mean_result[name]]}")

if __name__ == "__main__":
    main()