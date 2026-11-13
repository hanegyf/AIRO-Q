"""Calibrate the quantum-solver component on a stratified sample of fragments.

Outputs  results/<tag>/vqe_calibration.csv   per (fragment, L): variational error, recovered fraction r(L), nfev
         results/<tag>/hva_resources.csv      per (fragment, L): qubits, transpiled depth, cx count (all-to-all and line)
Everything is noiseless statevector simulation: this measures what the ansatz CAN represent, not what hardware would return.
"""
from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd
from qiskit.transpiler import CouplingMap

from airo_qs.config import load_config, paths
from airo_qs.data.dataset import fragment_models, load_dataset
from airo_qs.quantum.hva import hva_resources, run_vqe, best_initial_determinant
from airo_qs.simulation.exact import exact_ground
from airo_qs.simulation.mean_field import uhf_in_sector


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--n_vqe", type=int, default=60)
    ap.add_argument("--n_res", type=int, default=16)
    ap.add_argument("--Ls", default="1,2,3,4")
    ap.add_argument("--skip_resources", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config)
    P = paths(cfg)
    df = load_dataset(P["dataset"])
    rng = np.random.default_rng(cfg["seed"] + 77)
    Ls = [int(x) for x in args.Ls.split(",")]

    # stratified sample: equal numbers per fragment size n, drawn from the TEST split's critical and non-critical regions
    pool = df[(df.split == "train") & (df.E_c > 1e-3)]
    pick = []
    for n in (3, 4, 5, 6):
        sub = pool[pool.n_sites == n]
        pick += list(rng.choice(sub.index.to_numpy(), size=min(len(sub), args.n_vqe // 4), replace=False))
    sample = df.loc[pick]
    print("calibration sample:", len(sample), "fragments", flush=True)

    by_base = {}
    for idx, r in sample.iterrows():
        by_base.setdefault((int(r.base_id), r.system, r.prototype), []).append((r.mat_id, int(r.frag_id), idx))
    models = {}
    for (b, s, pr), items in by_base.items():
        want = {(m, f): i for m, f, i in items}
        for mat, fi, model in fragment_models(cfg, b, s, pr):
            if (mat, fi) in want:
                models[want[(mat, fi)]] = model

    out_vqe = P["results"] / "vqe_calibration.csv"
    rows, res_rows = [], []
    done = set()
    if out_vqe.exists():                                    # resume after an interrupted run
        prev = pd.read_csv(out_vqe)
        rows = prev.to_dict("records")
        done = set(prev.row.unique())
        print("resuming; already done:", len(done), flush=True)
    t0 = time.time()
    for k, (idx, model) in enumerate(models.items()):
        if idx in done:
            continue
        r = df.loc[idx]
        ed = exact_ground(model, cfg["solver"]["max_spin_imbalance"])
        assert abs(ed["E"] - r.E_ed) < 1e-9
        # start from the best UHF determinant IN THE EXACT GROUND-STATE SECTOR (the sector is assumed known to the quantum solver)
        ini = uhf_in_sector(model, ed["sector"], cfg["solver"], np.random.default_rng(int(idx)))
        for L in Ls:
            out = run_vqe(model.h, model.U, ed["sector"], L, seed=int(idx), init=(ini["Ca"], ini["Cb"]))
            gap_sector = ini["E"] - ed["E"]
            rows.append({
                "row": idx, "mat_id": r.mat_id, "frag_id": r.frag_id, "system": r.system, "n_sites": r.n_sites, "L": L,
                "n_params": out["n_params"], "E_ed": ed["E"], "E_uhf": r.E_uhf, "E_start": out["E_start"], "E_vqe": out["E"],
                "same_sector": bool(r.sector_ed == r.sector_uhf), "nfev": out["nfev"],
                "vqe_err": out["E"] - ed["E"], "E_c": r.E_c,
                "recovered": (r.E_uhf - out["E"]) / r.E_c if r.E_c > 1e-6 else np.nan,            # relative to the dataset's classical answer
                "recovered_sector": (ini["E"] - out["E"]) / gap_sector if gap_sector > 1e-6 else np.nan,   # relative to the same-sector UHF start
            })
        pd.DataFrame(rows).to_csv(out_vqe, index=False)
        if k % 10 == 0:
            print(f"  VQE {k+1}/{len(models)}  {time.time()-t0:.0f}s", flush=True)

    if args.skip_resources:
        print("done (VQE only)", time.time() - t0)
        return
    # circuit resources on a smaller sample (transpilation is slow for 12 qubits)
    res_idx = list(models)[: args.n_res * 4]
    chosen = {}
    for idx in res_idx:
        chosen.setdefault(models[idx].n, []).append(idx)
    for n, idxs in chosen.items():
        for idx in idxs[: args.n_res // 4 or 1]:
            model = models[idx]
            Na, Nb = exact_ground(model, cfg["solver"]["max_spin_imbalance"])["sector"]
            init = best_initial_determinant(model.h, model.U, Na, Nb)
            line = CouplingMap.from_line(2 * n)
            n_bonds = len(model.bonds)
            for L in Ls:
                a = hva_resources(model.h, model.U, L, init)
                b = hva_resources(model.h, model.U, L, init, coupling_map=line)
                res_rows.append({"row": idx, "n_sites": n, "n_bonds": n_bonds, "L": L, "qubits": a["qubits"],
                                 "depth": a["depth"], "cx": a["cx"], "depth_line": b["depth"], "cx_line": b["cx"]})
        print(f"  resources n={n} done {time.time()-t0:.0f}s", flush=True)
    pd.DataFrame(res_rows).to_csv(P["results"] / "hva_resources.csv", index=False)
    print("done", time.time() - t0)


if __name__ == "__main__":
    main()
