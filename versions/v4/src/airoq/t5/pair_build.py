import time
import numpy as np
import pandas as pd
from airo_qs.config import load_config
from airo_qs.data.dataset import load_dataset, save_dataset
from airo_qs.simulation.mean_field import uhf_ground
from airo_qs.simulation.exact import exact_ground
from airoq.t5.pairs import fragment_pairs
from joblib import Parallel, delayed
import argparse

COLS = ["mat_id", "fi", "fj", "n_sites", "N_el", "E_uhf", "E_ed", "E_c_pair", "t_pair"]

def solve_pair(model, scfg, rng) -> dict:
    t0 = time.perf_counter()
    u = uhf_ground(model, scfg, rng)
    e = exact_ground(model, scfg["max_spin_imbalance"])
    return {"n_sites": model.n, "N_el": int(model.N_el), "E_uhf": float(u["E"]), "E_ed": float(e["E"]), "E_c_pair": float(u["E"] - e["E"]), "t_pair": time.perf_counter() - t0}

def pairs_of_base(task) -> list:
    cfg, base_idx, system, proto, max_sites = task
    rows = []
    for mat_id, fi, fj, model in fragment_pairs(cfg, base_idx, system, proto, max_sites):
        rng = np.random.default_rng([cfg["seed"], base_idx, 5000 + int(mat_id[-1]), fi, fj])
        rows.append({"mat_id": mat_id, "fi": fi, "fj": fj, **solve_pair(model, cfg["solver"], rng)})
    return rows

def build_pairs(df, cfg, n_jobs=1, max_sites=10) -> pd.DataFrame:
    bases = df.drop_duplicates("base_id")[["base_id", "system", "prototype"]]
    out = Parallel(n_jobs=n_jobs)(delayed(pairs_of_base)((cfg, int(b), s, p, max_sites)) for b, s, p in bases.itertuples(index=False))
    return pd.DataFrame([r for rows in out for r in rows], columns=COLS)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--max-bases", type=int)
    args = parser.parse_args()

    cfg = load_config(args.config)
    df = load_dataset(args.data)

    if args.max_bases:
        df = df.head(args.max_bases)

    res = build_pairs(df, cfg, n_jobs=args.jobs)
    print(f"pairs: {len(res)}, mean t_pair: {res['t_pair'].mean():.4f}, min E_c_pair: {res['E_c_pair'].min():.6f}")
    save_dataset(res, args.out)

if __name__ == "__main__":
    main()