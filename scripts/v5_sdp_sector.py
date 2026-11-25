# v5: S_z-sector PQG SDP lower bound (src/airoq/v5/sdp_sector.py) for a set of regions; resumable, one CSV row per region.
# usage: PYTHONPATH=src python scripts/v5_sdp_sector.py --data DATA --config CFG --out OUT [--max-n 5] [--only-uncert SDPFILE] [--workers 4]
import argparse
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import pandas as pd

COLS = ["mat_id", "frag_id", "n_sites", "e_sec", "sec_time", "sec_status"]
_cfg = {}


def solve(task):
    from airo_qs.config import load_config
    from airo_qs.data.dataset import fragment_models
    import cvxpy as cp
    from airoq.v5.sdp_sector import sdp_lower_bound_sector
    mat_id, fi, b, s, p, cfg_path = task
    if cfg_path not in _cfg:
        _cfg[cfg_path] = load_config(cfg_path)
    m = next(m for mid, f, m in fragment_models(_cfg[cfg_path], int(b), s, p) if mid == mat_id and f == fi)
    try:
        r = sdp_lower_bound_sector(m.h, m.U, m.N_el)
    except cp.error.SolverError:
        r = sdp_lower_bound_sector(m.h, m.U, m.N_el, solver="SCS")
    return [mat_id, fi, m.n, r["e_lb"], r["time"], r["status"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-n", type=int, default=5)
    ap.add_argument("--only-uncert")  # old SDP file: skip regions the PQG bound already certifies (the sector bound is never looser)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    S = pd.read_csv(a.data, usecols=["mat_id", "frag_id", "base_id", "system", "prototype", "n_sites", "N_el", "E_uhf"])
    S = S[S["n_sites"] <= a.max_n]
    if a.only_uncert:
        old = pd.read_csv(a.only_uncert)
        S = S.merge(old[["mat_id", "frag_id", "e_sdp", "sdp_status"]], on=["mat_id", "frag_id"])
        S = S[(S["sdp_status"] != "optimal") | (S["E_uhf"] - S["e_sdp"] + 1e-4 * S["n_sites"] > 0.07 * S["n_sites"])]
    done = set()
    if os.path.exists(a.out):
        prev = pd.read_csv(a.out)
        done = set(zip(prev["mat_id"], prev["frag_id"]))
    else:
        pd.DataFrame(columns=COLS).to_csv(a.out, index=False)
    todo = S[[k not in done for k in zip(S["mat_id"], S["frag_id"])]].sort_values(["n_sites", "N_el"])
    print("regions", len(S), "done", len(done), "to do", len(todo), flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(solve, (r.mat_id, int(r.frag_id), int(r.base_id), r.system, r.prototype, a.config)) for r in todo.itertuples(index=False)]
        for i, f in enumerate(as_completed(futs)):
            pd.DataFrame([f.result()], columns=COLS).to_csv(a.out, mode="a", header=False, index=False)
            if i % 200 == 0:
                print("saved", i + 1, "of", len(futs), "wall %.0f s" % (time.time() - t0), flush=True)
    print("DONE wall %.0f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
