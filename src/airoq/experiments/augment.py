import argparse
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from airo_qs.config import load_config
from airo_qs.data.dataset import fragment_models, load_dataset, save_dataset
from airoq.bits.signals import region_signals


def augment_base(task) -> list:
    cfg, base_idx, system, proto, vqe_layers = task
    seed = cfg["seed"]
    rows = []
    for mat_id, fi, model in fragment_models(cfg, base_idx, system, proto):
        v = int(mat_id[-1])
        rng_uhf = np.random.default_rng([seed, base_idx, 1000 + v, fi])
        rng_extra = np.random.default_rng([seed, base_idx, 1000 + v, fi, 7])
        sig = region_signals(model, cfg["solver"], rng_uhf, rng_extra, vqe_layers)
        rows.append({"mat_id": mat_id, "frag_id": fi, **sig})
    return rows


def augment_dataset(df, cfg, n_jobs=1, vqe_layers=(1,)) -> pd.DataFrame:
    bases = df.drop_duplicates("base_id")[["base_id", "system", "prototype"]]
    tasks = [(cfg, int(b), s, p, tuple(vqe_layers)) for b, s, p in bases.itertuples(index=False)]
    out = Parallel(n_jobs=n_jobs)(delayed(augment_base)(t) for t in tasks)
    sig = pd.DataFrame([r for rows in out for r in rows])
    return df.merge(sig, on=["mat_id", "frag_id"], how="left", validate="one_to_one")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--layers", type=int, nargs="+", default=[1])
    args = ap.parse_args()
    cfg = load_config(args.config)
    df = load_dataset(args.data)
    out = augment_dataset(df, cfg, args.jobs, tuple(args.layers))
    d = (out["E_uhf_rerun"] - out["E_uhf"]).abs()
    print(f"rows {len(out)} max_uhf_diff {d.max():.3e} rows_above_1e-8 {int((d > 1e-8).sum())} missing {int(out['t_ub'].isna().sum())}")
    save_dataset(out, args.out)


if __name__ == "__main__":
    main()
