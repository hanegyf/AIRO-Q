# O7 viability job (D31): PQG SDP lower bound on a 1,000-region stratified validation sample of Dev-core.
# usage: PYTHONPATH=src python scripts/v4_sdp_sample.py <n_jobs>
# Resumable: each base's rows are appended to data/v4/sdp_sample_dev.csv as soon as they finish; regions already in the file are skipped.
import os
import sys
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from airo_qs.config import load_config
from airo_qs.data.dataset import fragment_models
from airoq.bits4.sdp_rdm import sdp_lower_bound

OUT = "data/v4/sdp_sample_dev.csv"
COLS = ["mat_id", "frag_id", "e_sdp", "sdp_time", "sdp_status"]
cfg = load_config("configs/default.yaml")
df = pd.read_csv("data/processed/dataset_default_aug.csv.gz", usecols=["mat_id", "frag_id", "base_id", "system", "prototype", "split", "n_sites", "critical"])
val = df[df["split"] == "val"]
rng = np.random.default_rng(20261007)
parts = []
for _, g in val.groupby(["n_sites", "critical"]):
    k = int(round(1000 * len(g) / len(val)))
    parts.append(g.iloc[rng.choice(len(g), min(k, len(g)), replace=False)])
S = pd.concat(parts)  # the sample is fixed by the seed, so a restart rebuilds the same 1,000 regions
done = set()
if os.path.exists(OUT):
    prev = pd.read_csv(OUT)
    done = set(zip(prev["mat_id"], prev["frag_id"]))
else:
    pd.DataFrame(columns=COLS).to_csv(OUT, index=False)
keys = set(zip(S["mat_id"], S["frag_id"])) - done
todo = S[[k in keys for k in zip(S["mat_id"], S["frag_id"])]]
bases = todo.drop_duplicates("base_id")[["base_id", "system", "prototype"]]
bases = bases.assign(nmax=bases["base_id"].map(todo.groupby("base_id")["n_sites"].max())).sort_values("nmax", ascending=False)


def run(b, s, p):
    out = []
    for mat_id, fi, m in fragment_models(cfg, int(b), s, p):
        if (mat_id, fi) in keys:
            r = sdp_lower_bound(m.h, m.U, m.N_el)
            out.append({"mat_id": mat_id, "frag_id": fi, "e_sdp": r["e_lb"], "sdp_time": r["time"], "sdp_status": r["status"]})
    return out


t0 = time.time()
print("sample", len(S), "done", len(done), "to do", len(todo), flush=True)
gen = Parallel(n_jobs=int(sys.argv[1]), return_as="generator_unordered")(delayed(run)(b, s, p) for b, s, p, _ in bases.itertuples(index=False))
n = 0
for rows in gen:
    if rows:
        pd.DataFrame(rows, columns=COLS).to_csv(OUT, mode="a", header=False, index=False)  # a crash loses only the bases in flight
        n += len(rows)
        print("saved", n, "of", len(todo), "wall %.0f s" % (time.time() - t0), flush=True)
out = pd.read_csv(OUT)
print("DONE rows", len(out), "of", len(S), "wall %.0f s" % (time.time() - t0))
print(out.groupby("sdp_status")["sdp_time"].agg(["count", "mean", "max"]).to_string())
