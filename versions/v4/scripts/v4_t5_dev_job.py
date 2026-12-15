# T5 development run on Dev-C4. One JSON file per ML seed (D32); existing files are skipped.
# usage: PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_t5_dev_job.py <seed> [<seed> ...]
import json
import os
import sys

import pandas as pd

from airoq.experiments.t5_dev import run_seed5

regions = pd.read_csv("data/processed/dataset_v4_c4dev.csv.gz")
pairs = pd.read_csv("data/v4/pairs_v4_c4dev.csv.gz")
for s in map(int, sys.argv[1:]):
    path = "results/v4/t5_dev/seed_%d.json" % s
    if os.path.exists(path):
        continue
    json.dump(run_seed5(regions, pairs, s), open(path + ".tmp", "w"))
    os.replace(path + ".tmp", path)
    print("seed", s, "saved", flush=True)
