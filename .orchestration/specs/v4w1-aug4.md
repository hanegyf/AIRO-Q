<objective>Create src/airoq/experiments/augment4.py: recompute each region's Hamiltonian and UHF solution and add the v4 signals (graph Laplacian, spectral overlap and gap, Krylov moments, optional SDP bound) to a dataset.</objective>
<context>
Existing functions to import:
```python
from airo_qs.config import load_config                       # load_config(path) -> dict
from airo_qs.data.dataset import fragment_models, load_dataset, save_dataset   # fragment_models(cfg, base_idx, system, proto) yields (mat_id, frag_id, model); load_dataset(path) -> DataFrame; save_dataset(df, path)
from airo_qs.simulation.mean_field import uhf_ground, occupied_orbitals   # uhf_ground(model, cfg["solver"], rng) -> dict with "E", "sector" (Na, Nb), "Pa", "Pb"; occupied_orbitals(P, k) -> (n, k)
from airo_qs.simulation.exact import sector_hamiltonian                  # sector_hamiltonian(h, U, Na, Nb) -> sparse matrix
from airoq.bits4.laplacian import graph_signals          # graph_signals(h, U) -> dict kf_c, rmax_c, kf_j, rmax_j, n_comp
from airoq.bits4.spectral import det_vector, spectral_signals   # det_vector(Ca, Cb) -> vector; spectral_signals(h, U, Ca, Cb) -> dict p0, gap, e0_sector, e_phi
from airoq.bits4.krylov import krylov_moments            # krylov_moments(H, phi) -> dict mu, sigma2, m3, a, e_k
from airoq.bits4.sdp_rdm import sdp_lower_bound          # sdp_lower_bound(h, U, N_el) -> dict e_lb, status, time
```
model has fields h, U, N_el and property n. The UHF random stream must be the one of the dataset build: rng = np.random.default_rng([cfg["seed"], base_idx, 1000 + v, frag_id]) with v = int(mat_id[-1]).
</context>
<files>src/airoq/experiments/augment4.py (create). Nothing else.</files>
<interface>
```python
COLS4 = ["E_uhf_rerun4", "kf_c", "rmax_c", "kf_j", "rmax_j", "n_comp", "p0", "gap_sec", "e0_sector", "e_phi",
         "k_mu", "k_sigma2", "k_m3", "k_a", "e_k", "e_sdp", "sdp_time"]

def region_signals4(model, scfg, rng, do_sdp=False) -> dict:
    # u = uhf_ground(model, scfg, rng); Na, Nb = u["sector"]; Ca, Cb = occupied_orbitals(u["Pa"], Na), occupied_orbitals(u["Pb"], Nb)
    # out = {"E_uhf_rerun4": u["E"], **graph_signals(model.h, model.U)}
    # s = spectral_signals(model.h, model.U, Ca, Cb); out.update(p0=s["p0"], gap_sec=s["gap"], e0_sector=s["e0_sector"], e_phi=s["e_phi"])
    # k = krylov_moments(sector_hamiltonian(model.h, model.U, Na, Nb), det_vector(Ca, Cb))
    # out.update(k_mu=k["mu"], k_sigma2=k["sigma2"], k_m3=k["m3"], k_a=k["a"], e_k=k["e_k"])
    # if do_sdp: r = sdp_lower_bound(model.h, model.U, model.N_el); out.update(e_sdp=r["e_lb"], sdp_time=r["time"])
    # else: out.update(e_sdp=np.nan, sdp_time=np.nan)
    # return out

def augment_base4(task) -> list:
    # cfg, base_idx, system, proto, sdp_keys = task
    # for mat_id, fi, model in fragment_models(cfg, base_idx, system, proto): rng as in context; rows.append({"mat_id": mat_id, "frag_id": fi, **region_signals4(model, cfg["solver"], rng, (mat_id, fi) in sdp_keys)})

def augment_dataset4(df, cfg, n_jobs=1, sdp_keys=frozenset()) -> pd.DataFrame:
    # bases = df.drop_duplicates("base_id")[["base_id", "system", "prototype"]]
    # tasks = [(cfg, int(b), s, p, frozenset(sdp_keys)) for b, s, p in bases.itertuples(index=False)]
    # out = joblib.Parallel(n_jobs=n_jobs)(joblib.delayed(augment_base4)(t) for t in tasks)
    # sig = pd.DataFrame([r for rows in out for r in rows])
    # return df.merge(sig, on=["mat_id", "frag_id"], how="left", validate="one_to_one")

def main():
    # argparse: --config, --data, --out, --jobs (int, 1), --sdp-list (optional CSV path with columns mat_id, frag_id), --sdp-all (flag)
    # sdp_keys = all (mat_id, frag_id) of df if --sdp-all; else the pairs of the CSV; else empty
    # out = augment_dataset4(...); print one line: rows, max |E_uhf_rerun4 - E_uhf|, number of rows with e_sdp; save_dataset(out, args.out)
```
End the file with `if __name__ == "__main__": main()`.
</interface>
<tests>tests/test_v4_augment4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_augment4.py -q</tests>
<constraints>No new dependencies (numpy, scipy, pandas, joblib, cvxpy and the project modules named above are installed). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/experiments/augment4.py; never write test_import.py, test_*.py or any helper. Creating or leaving any file other than src/airoq/experiments/augment4.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
