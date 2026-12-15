# T1 development run (W2 gates O1, O2-at-lambda-0 proxy; T3 development price). One JSON file per ML seed (D32); existing files are skipped.
# usage: PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_t1_dev_job.py <seed> [<seed> ...]
import json
import os
import sys

import pandas as pd
import yaml

from airo_qs.config import load_config
from airoq.experiments.t1_dev import run_seed

v3 = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]
v4 = yaml.safe_load(open("versions/v4/configs/v4_candidates.yaml"))["candidates"]
cands = {k: c for k, c in v3.items() if c["class"] == "sp" and not c.get("order")}
cands.update(v4)
cfg = load_config("versions/v3/configs/v3.yaml")
dev = pd.read_csv("data/v4/dataset_default_aug4.csv.gz")
os.makedirs("results/v4/t1_dev", exist_ok=True)
for s in map(int, sys.argv[1:]):
    path = "results/v4/t1_dev/seed_%d.json" % s
    if os.path.exists(path):
        continue
    res = run_seed(dev, cfg, cands, s, n_jobs=4)
    json.dump(res, open(path + ".tmp", "w"))
    os.replace(path + ".tmp", path)
    print("seed", s, "saved", flush=True)
