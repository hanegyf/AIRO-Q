"""Build the benchmark dataset: structures -> fragments -> UHF & ED -> descriptors -> labels/splits.

    python experiments/build_dataset.py --config configs/default.yaml
"""
import argparse
import json
import time

import numpy as np
import pandas as pd

from airo_qs.config import load_config, paths
from airo_qs.data.dataset import add_labels_and_splits, build_dataset, save_dataset
from airo_qs.data.dataset import _build_base
from airo_qs.data.structures import load_external_structures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--jobs", type=int, default=2)
    args = ap.parse_args()
    cfg = load_config(args.config)
    P = paths(cfg)
    t0 = time.time()
    df = build_dataset(cfg, n_jobs=args.jobs)
    ext = load_external_structures(cfg["data"]["external_dir"])
    if ext:                                                    # real database structures supplied by the user
        n0 = cfg["data"]["n_base"]
        rows = []
        for k, (name, atoms) in enumerate(ext):
            system = "-".join(sorted(set(atoms.get_chemical_symbols())))
            rows += _build_base((cfg, n0 + k, system, "external", atoms))
        ex = pd.DataFrame(rows)
        ex["E_c"] = (ex["E_uhf"] - ex["E_ed"]).clip(lower=0.0)
        ex["E_c_raw"] = ex["E_uhf"] - ex["E_ed"]
        ex["E_c_site"] = ex["E_c"] / ex["n_sites"]
        df = pd.concat([df, ex], ignore_index=True)
        print(f"added {len(ex)} fragments from {len(ext)} external structures")
    df = add_labels_and_splits(df, cfg)
    save_dataset(df, P["dataset"])
    summary = {
        "n_fragments": int(len(df)),
        "n_materials": int(df["mat_id"].nunique()),
        "n_base_structures": int(df["base_id"].nunique()),
        "critical_fraction": float(df["critical"].mean()),
        "critical_fraction_by_system": df.groupby("system")["critical"].mean().round(3).to_dict(),
        "fragments_by_split": df["split"].value_counts().to_dict(),
        "min_raw_correlation_energy": float(df["E_c_raw"].min()),
        "uhf_converged_fraction": float(df["uhf_converged"].mean()),
        "tolerance_per_site": cfg["label"]["tolerance_per_site"],
        "build_seconds": round(time.time() - t0, 1),
    }
    with open(P["results"] / "dataset_summary.json", "w") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
