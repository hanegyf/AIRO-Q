import numpy as np
import pandas as pd


def small_dev(n_bases=60, seed=0):
    df = pd.read_csv("data/processed/dataset_default_aug.csv.gz")
    df = df[df["base_id"].isin(np.unique(df["base_id"])[:n_bases])].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    c = df["quantum_cost"].to_numpy(float)
    df["kf_c"] = df["E_c"] / c * np.exp(0.3 * rng.normal(size=len(df)))
    for col in ("rmax_c", "kf_j", "rmax_j", "p0", "k_sigma2"):
        df[col] = rng.random(len(df))
    df["gap_sec"] = rng.uniform(0.01, 2.0, len(df))
    df["e_k"] = df["E_uhf"] - rng.uniform(0.0, 0.5, len(df))
    return df
