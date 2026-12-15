# v7 probe 7 (development data only): early-stop certificate. The span program reads only the bit C = [ub_site <= tau],
# so the sector SDP can stop at a loose tolerance when its value is far from the decision line, and is re-solved at the
# default tolerance only when the loose value is within a safety margin of the line. Measures time saved and whether any
# decision changes against the stored tight solve (e_sec). Uses the same model build as scripts/v5_sdp_sector.py.
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path[:0] = ["src", "versions/v1/airo-qs/src"]
TAU = 0.07
CFG = "configs/default.yaml"
TOLS = [1e-2, 1e-3]


def solve(task):
    import cvxpy as cp
    from airo_qs.config import load_config
    from airo_qs.data.dataset import fragment_models
    from airoq.v5.sdp_sector import _problem_sector
    mat_id, fi, b, s, p = task
    cfg = load_config(CFG)
    m = next(m for mid, f, m in fragment_models(cfg, int(b), s, p) if mid == mat_id and f == fi)
    prob, hP, uP = _problem_sector(m.n, int(m.N_el))
    hP.value, uP.value = np.kron(np.eye(2), np.asarray(m.h, float)), np.asarray(m.U, float)
    out = {"mat_id": mat_id, "frag_id": fi}
    for tol in TOLS + [1e-6]:
        kw = {"static_regularization_constant": 1e-6, "reduced_tol_gap_abs": tol, "reduced_tol_gap_rel": tol, "reduced_tol_feas": tol,
              "tol_gap_abs": tol, "tol_gap_rel": tol, "tol_feas": tol}
        t0 = time.time()
        try:
            prob.solve(solver="CLARABEL", **kw)
            v, st = prob.value, prob.status
            ts = prob.solver_stats.solve_time  # solver time only (the cvxpy compile is shared by all tolerances)
        except Exception:
            v, st, ts = np.nan, "error", np.nan
        out[f"t_{tol:g}"] = ts
        out[f"e_{tol:g}"] = v
        out[f"s_{tol:g}"] = st
    return out


def main():
    dev = pd.read_pickle(sys.argv[1])
    out = sys.argv[2]
    nper = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    d = dev[dev["e_sec"].notna() & (dev["sec_status"] == "optimal")]
    rng = np.random.default_rng(7)
    pick = pd.concat([g.iloc[rng.permutation(len(g))[:nper]] for _, g in d.groupby("n_sites")])
    tasks = [(r.mat_id, int(r.frag_id), int(r.base_id), r.system, r.prototype) for r in pick.itertuples()]
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(solve, tasks))
    pd.DataFrame(rows).to_csv(out + ".raw", index=False)
    R = pd.DataFrame(rows).merge(pick[["mat_id", "frag_id", "n_sites", "E_uhf", "e_sec", "critical"]], on=["mat_id", "frag_id"])
    R.to_csv(out, index=False)
    n = R["n_sites"].to_numpy(float)
    line = R["E_uhf"].to_numpy() - TAU * n  # certify iff e_lb + 1e-4 n >= E_uhf - tau n
    ref = R["e_sec"].to_numpy() + 1e-4 * n >= line
    res = {"n": len(R)}
    for tol in TOLS:
        e = R[f"e_{tol:g}"].to_numpy(float)
        err = np.abs(e - R["e_1e-06"].to_numpy(float))
        for marg in [0.0, 0.01, 0.02, 0.05]:
            m = marg * n  # safety margin (model-eV) around the decision line; inside it, re-solve tight
            far = np.abs(e + 1e-4 * n - line) > m
            dec = np.where(far, e + 1e-4 * n >= line, ref)
            t = R[f"t_{tol:g}"].to_numpy() + np.where(far, 0.0, R["t_1e-06"].to_numpy())
            res[f"tol{tol:g}_marg{marg}"] = {"time_frac": float(t.sum() / R["t_1e-06"].sum()), "flips": int((dec != ref).sum()),
                                            "unsafe_flips": int((dec & ~ref).sum()), "max_abs_err": float(err.max()), "refine_frac": float((~far).mean())}
            print(tol, marg, res[f"tol{tol:g}_marg{marg}"], flush=True)
    for nn, g in R.groupby("n_sites"):
        print("n", nn, "tight time mean", round(g["t_1e-06"].mean(), 3), "loose 1e-2", round(g["t_0.01"].mean(), 3), "1e-3", round(g["t_0.001"].mean(), 3))
    json.dump(res, open(out.replace(".csv", ".json"), "w"), indent=1)


if __name__ == "__main__":
    main()
