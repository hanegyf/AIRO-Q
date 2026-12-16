# O7 viability job (D31, D32, D33): PQG SDP lower bound on a 1,000-region stratified validation sample of Dev-core.
# usage: PYTHONPATH=src:versions/v2/src:versions/v3/src:versions/v4/src python versions/v4/scripts/v4_sdp_sample.py --max-workers 16 --max-big 4 --reserve-gb 8 [--scope sample|all]
#        held-out (D58): --scope all --config versions/v4/configs/v4_ho_core.yaml --data data/heldout/v4/dataset_v4_ho_core_aug.csv.gz --out data/heldout/v4/sdp_ho_core.csv
# --scope all: every Dev-core region into data/v4/sdp_dev_full.csv; rows already in the sample file are copied, not recomputed.
# Resumable: one row is appended to data/v4/sdp_sample_dev.csv per finished region; regions already in the file are skipped.
# Memory-aware admission: a region starts only when MemAvailable covers its measured peak (by size) plus a reserve,
# and at most --max-big 6-site regions run at once. Each worker keeps one compiled cvxpy problem: the cache is cleared
# when (n, N) changes, and tasks are sorted by (n, N) so that this rarely happens.
import argparse
import os
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

import numpy as np
import pandas as pd

SAMPLE_OUT = "data/v4/sdp_sample_dev.csv"
FULL_OUT = "data/v4/sdp_dev_full.csv"
COLS = ["mat_id", "frag_id", "n_sites", "e_sdp", "sdp_time", "sdp_status"]
NEED_GB = {3: 0.3, 4: 0.5, 5: 0.8, 6: 1.2}  # spin-block solver: 6-site peak 0.8 GB (D37); full solver needed 7.5 GB
_last = [None]


def mem_available_gb():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable"):
                return int(line.split()[1]) / 1048576


def solve(task):
    from airo_qs.config import load_config
    from airo_qs.data.dataset import fragment_models
    import cvxpy as cp
    from airoq import sdp as sdp_block
    mat_id, fi, b, s, p, cfg_path = task
    cfg = load_config(cfg_path)  # the Hamiltonians are rebuilt from the data set's own config (seed, structures)
    m = next(m for mid, f, m in fragment_models(cfg, int(b), s, p) if mid == mat_id and f == fi)
    key = (m.n, int(m.N_el))
    if _last[0] != key:
        sdp_block._problem_block.cache_clear()  # keep one compiled problem per worker
        _last[0] = key
    try:
        r = sdp_block.sdp_lower_bound_block(m.h, m.U, m.N_el)  # same optimum as the full PQG bound (D33, D37)
    except cp.error.SolverError:
        r = sdp_block.sdp_lower_bound_block(m.h, m.U, m.N_el, solver="SCS")  # D60 (user, after the freeze): retry only a Clarabel failure
    return {"mat_id": mat_id, "frag_id": fi, "n_sites": m.n, "e_sdp": r["e_lb"], "sdp_time": r["time"], "sdp_status": r["status"]}


def sample():
    df = pd.read_csv("data/processed/dataset_default_aug.csv.gz", usecols=["mat_id", "frag_id", "base_id", "system", "prototype", "split", "n_sites", "critical", "N_el"])
    val = df[df["split"] == "val"]
    rng = np.random.default_rng(20261007)
    parts = []
    for _, g in val.groupby(["n_sites", "critical"]):
        k = int(round(1000 * len(g) / len(val)))
        parts.append(g.iloc[rng.choice(len(g), min(k, len(g)), replace=False)])
    return pd.concat(parts)  # fixed by the seed, so a restart rebuilds the same 1,000 regions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-workers", type=int, default=16)
    ap.add_argument("--max-big", type=int, default=4)
    ap.add_argument("--reserve-gb", type=float, default=8.0)
    ap.add_argument("--scope", choices=["sample", "all"], default="sample")
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--data", default="data/processed/dataset_default_aug.csv.gz")
    ap.add_argument("--out")
    a = ap.parse_args()
    S = sample()
    OUT = SAMPLE_OUT
    if a.scope == "all":
        OUT = a.out or FULL_OUT
        S = pd.read_csv(a.data, usecols=["mat_id", "frag_id", "base_id", "system", "prototype", "n_sites", "N_el"])
        if OUT == FULL_OUT and not os.path.exists(OUT) and os.path.exists(SAMPLE_OUT):
            pd.read_csv(SAMPLE_OUT)[COLS].to_csv(OUT, index=False)  # seed the full file with the finished sample rows
    if os.path.exists(OUT):
        prev = pd.read_csv(OUT)
        done = set(zip(prev["mat_id"], prev["frag_id"]))
        if "n_sites" not in prev.columns:  # file from the per-base version of this job
            prev.insert(2, "n_sites", prev.merge(S, on=["mat_id", "frag_id"], how="left")["n_sites"].to_numpy())
            prev[COLS].to_csv(OUT, index=False)
    else:
        done = set()
        pd.DataFrame(columns=COLS).to_csv(OUT, index=False)
    todo = S[[k not in done for k in zip(S["mat_id"], S["frag_id"])]].sort_values(["n_sites", "N_el"], ascending=[False, True])
    queue = [(int(r.n_sites), (r.mat_id, int(r.frag_id), int(r.base_id), r.system, r.prototype, a.config)) for r in todo.itertuples(index=False)]
    print("sample", len(S), "done", len(done), "to do", len(queue), flush=True)
    t0 = time.time()
    budget = mem_available_gb() - a.reserve_gb  # fixed at start: running tasks are charged their peak before they reach it
    print("memory budget %.1f GB" % budget, flush=True)
    running = {}
    n_done = 0
    with ProcessPoolExecutor(max_workers=a.max_workers) as ex:
        while queue or running:
            while queue and len(running) < a.max_workers and mem_available_gb() > a.reserve_gb / 2:
                big = sum(1 for n in running.values() if n == 6)
                used = sum(NEED_GB[n] for n in running.values())
                pick = next((i for i, (n, _) in enumerate(queue) if (n < 6 or big < a.max_big) and used + NEED_GB[n] <= budget), None)
                if pick is None:
                    break
                n, task = queue.pop(pick)
                running[ex.submit(solve, task)] = n
            fin, _ = wait(list(running), timeout=10, return_when=FIRST_COMPLETED)
            for f in fin:
                running.pop(f)
                pd.DataFrame([f.result()], columns=COLS).to_csv(OUT, mode="a", header=False, index=False)
                n_done += 1
                if n_done % 10 == 0 or not queue:
                    print("saved", n_done, "running", len(running), "queued", len(queue), "mem_avail %.1f GB" % mem_available_gb(), "wall %.0f s" % (time.time() - t0), flush=True)
    out = pd.read_csv(OUT)
    print("DONE rows", len(out), "of", len(S), "wall %.0f s" % (time.time() - t0), flush=True)
    print(out.groupby(["n_sites", "sdp_status"])["sdp_time"].agg(["count", "mean", "max"]).to_string(), flush=True)


if __name__ == "__main__":
    main()
