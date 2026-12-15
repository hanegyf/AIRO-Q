"""Fit depth / cx regressions from the transpiled calibration circuits (results/<tag>/hva_resources.csv)."""
import argparse
import json

import numpy as np
import pandas as pd

from airo_qs.config import load_config, paths
from airo_qs.data.dataset import load_dataset
from airo_qs.quantum.hw_model import design


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    a = ap.parse_args()
    cfg = load_config(a.config)
    P = paths(cfg)
    df = load_dataset(P["dataset"]).reset_index(drop=True)
    res = pd.read_csv(P["results"] / "hva_resources.csv")
    res = res.merge(df[["jw_span"]], left_on="row", right_index=True, how="left")
    X = design(res.n_bonds, res.n_sites, res.jw_span, res.L)
    out = {"n_circuits": int(len(res))}
    for key, col in (("depth", "depth"), ("cx", "cx"), ("depth_line", "depth_line"), ("cx_line", "cx_line")):
        y = res[col].to_numpy(float)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        pred = X @ coef
        ss_res, ss_tot = float(((y - pred) ** 2).sum()), float(((y - y.mean()) ** 2).sum())
        out[key] = {"coef": coef.tolist(), "r2": 1 - ss_res / ss_tot, "max_abs_rel_err": float(np.max(np.abs(pred - y) / y))}
    (P["results"] / "hw_fit.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
