import numpy as np
import pandas as pd
from airo_qs.config import load_config
from airo_qs.data.dataset import fragment_models, load_dataset, save_dataset
from airo_qs.simulation.mean_field import uhf_ground, occupied_orbitals
from airo_qs.simulation.exact import sector_hamiltonian
from airoq.bits4.laplacian import graph_signals
from airoq.bits4.spectral import det_vector, spectral_signals
from airoq.bits4.krylov import krylov_moments
from airoq.bits4.sdp_rdm import sdp_lower_bound
import joblib
import argparse

COLS4 = ["E_uhf_rerun4", "kf_c", "rmax_c", "kf_j", "rmax_j", "n_comp", "p0", "gap_sec", "e0_sector", "e_phi",
         "k_mu", "k_sigma2", "k_m3", "k_a", "e_k", "e_sdp", "sdp_time"]

def region_signals4(model, scfg, rng, do_sdp=False) -> dict:
    u = uhf_ground(model, scfg, rng)
    Na, Nb = u["sector"]
    Ca, Cb = occupied_orbitals(u["Pa"], Na), occupied_orbitals(u["Pb"], Nb)
    out = {"E_uhf_rerun4": u["E"], **graph_signals(model.h, model.U)}
    s = spectral_signals(model.h, model.U, Ca, Cb)
    out.update(p0=s["p0"], gap_sec=s["gap"], e0_sector=s["e0_sector"], e_phi=s["e_phi"])
    k = krylov_moments(sector_hamiltonian(model.h, model.U, Na, Nb), det_vector(Ca, Cb))
    out.update(k_mu=k["mu"], k_sigma2=k["sigma2"], k_m3=k["m3"], k_a=k["a"], e_k=k["e_k"])
    if do_sdp:
        r = sdp_lower_bound(model.h, model.U, model.N_el)
        out.update(e_sdp=r["e_lb"], sdp_time=r["time"])
    else:
        out.update(e_sdp=np.nan, sdp_time=np.nan)
    return out

def augment_base4(task) -> list:
    cfg, base_idx, system, proto, sdp_keys = task
    rows = []
    for mat_id, fi, model in fragment_models(cfg, base_idx, system, proto):
        v = int(mat_id[-1])
        rng = np.random.default_rng([cfg["seed"], base_idx, 1000 + v, fi])
        rows.append({"mat_id": mat_id, "frag_id": fi, **region_signals4(model, cfg["solver"], rng, (mat_id, fi) in sdp_keys)})
    return rows

def augment_dataset4(df, cfg, n_jobs=1, sdp_keys=frozenset()) -> pd.DataFrame:
    bases = df.drop_duplicates("base_id")[["base_id", "system", "prototype"]]
    tasks = [(cfg, int(b), s, p, frozenset(sdp_keys)) for b, s, p in bases.itertuples(index=False)]
    out = joblib.Parallel(n_jobs=n_jobs)(joblib.delayed(augment_base4)(t) for t in tasks)
    sig = pd.DataFrame([r for rows in out for r in rows])
    return df.merge(sig, on=["mat_id", "frag_id"], how="left", validate="one_to_one")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--sdp-list", help="CSV file with mat_id, frag_id columns")
    parser.add_argument("--sdp-all", action="store_true", help="Compute SDP bounds for all fragments")

    args = parser.parse_args()

    cfg = load_config(args.config)
    df = load_dataset(args.data)

    if args.sdp_all:
        sdp_keys = frozenset(df[["mat_id", "frag_id"]].itertuples(index=False))
    elif args.sdp_list:
        sdp_df = pd.read_csv(args.sdp_list)
        sdp_keys = frozenset(sdp_df[["mat_id", "frag_id"]].itertuples(index=False))
    else:
        sdp_keys = frozenset()

    out = augment_dataset4(df, cfg, n_jobs=args.jobs, sdp_keys=sdp_keys)
    print(f"{len(out)} rows, max |E_uhf_rerun4 - E_uhf| = {out['E_uhf_rerun4'].sub(out['E_uhf']).abs().max()}, number of rows with e_sdp = {out['e_sdp'].notna().sum()}")
    save_dataset(out, args.out)

if __name__ == "__main__":
    main()