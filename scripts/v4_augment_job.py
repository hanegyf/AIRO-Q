# J1 driver (D32): v4 signals for a dataset, resumable. Bases are processed in chunks; each chunk is saved to
# <out>.parts/chunk_XXXX.csv.gz as soon as it finishes, existing chunks are skipped, and the parts are merged at the end.
# usage: PYTHONPATH=src python scripts/v4_augment_job.py --config C --data IN --out OUT --jobs 12 [--chunk 25]
import argparse
import glob
import os

import pandas as pd

from airo_qs.config import load_config
from airo_qs.data.dataset import load_dataset, save_dataset
from airoq.experiments.augment4 import augment_dataset4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--chunk", type=int, default=25)
    a = ap.parse_args()
    cfg = load_config(a.config)
    df = load_dataset(a.data)
    parts = a.out + ".parts"
    os.makedirs(parts, exist_ok=True)
    bases = sorted(df["base_id"].unique())
    for k in range(0, len(bases), a.chunk):
        path = os.path.join(parts, "chunk_%04d.csv.gz" % (k // a.chunk))
        if os.path.exists(path):
            continue
        sub = df[df["base_id"].isin(bases[k:k + a.chunk])]
        tmp = path + ".tmp"
        augment_dataset4(sub, cfg, n_jobs=a.jobs).to_csv(tmp, index=False, compression="gzip")
        os.replace(tmp, path)  # a chunk counts as done only when it is complete
        print("chunk", k // a.chunk, "bases", len(bases[k:k + a.chunk]), flush=True)
    out = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(os.path.join(parts, "chunk_*.csv.gz")))], ignore_index=True)
    out = df[["mat_id", "frag_id"]].merge(out, on=["mat_id", "frag_id"], how="left", validate="one_to_one")
    d = (out["E_uhf_rerun4"] - out["E_uhf"]).abs()
    print("rows", len(out), "missing", int(out["kf_c"].isna().sum()), "max_uhf_diff %.2e" % d.max(), flush=True)
    save_dataset(out, a.out)


if __name__ == "__main__":
    main()
