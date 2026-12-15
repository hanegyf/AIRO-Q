import numpy as np
import pandas as pd
from scipy.stats import rankdata

def partial_spearman(x, y, z) -> float:
    rx, ry, rz = rankdata(x, method="average"), rankdata(y, method="average"), rankdata(z, method="average")
    X = np.column_stack([np.ones(len(rz)), rz])
    ex = rx - X @ np.linalg.lstsq(X, rx, rcond=None)[0]
    ey = ry - X @ np.linalg.lstsq(X, ry, rcond=None)[0]
    if ex.std() < 1e-12 or ey.std() < 1e-12:
        return 0.0
    return float(np.corrcoef(ex, ey)[0, 1])

def delta_i(df, signal_cols, resid_col, control_col, n_boot=1000, seed=778) -> list:
    rows = []
    for col in signal_cols:
        d = df[["base_id", col, resid_col, control_col]].dropna().reset_index(drop=True)
        point = partial_spearman(d[col], d[resid_col], d[control_col])
        rng = np.random.default_rng(seed)
        groups = d.groupby("base_id").indices
        bases = list(groups)
        reps = []
        for _ in range(n_boot):
            pick = rng.choice(len(bases), len(bases), replace=True)
            idx = np.concatenate([groups[bases[i]] for i in pick])
            reps.append(partial_spearman(d[col].to_numpy()[idx], d[resid_col].to_numpy()[idx], d[control_col].to_numpy()[idx]))
        lo, hi = np.percentile(reps, [2.5, 97.5])
        rows.append({"signal": col, "delta_i": float(point), "lo": float(lo), "hi": float(hi), "n": int(len(d))})
    return rows