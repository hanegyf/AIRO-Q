<objective>Create src/airoq/t5/pair_build.py: solve every bonded fragment pair (UHF and exact diagonalisation) for the bases of a dataset and return one row per pair.</objective>
<context>
Existing functions to import:
```python
from airo_qs.config import load_config
from airo_qs.data.dataset import load_dataset, save_dataset
from airo_qs.simulation.mean_field import uhf_ground        # uhf_ground(model, scfg, rng) -> dict with "E"
from airo_qs.simulation.exact import exact_ground           # exact_ground(model, max_imbalance) -> dict with "E"
from airoq.t5.pairs import fragment_pairs                   # fragment_pairs(cfg, base_idx, system, proto, max_sites=10) yields (mat_id, fi, fj, model)
```
model has fields N_el and property n. scfg = cfg["solver"], which has the key "max_spin_imbalance".
</context>
<files>src/airoq/t5/pair_build.py (create). Nothing else.</files>
<interface>
```python
COLS = ["mat_id", "fi", "fj", "n_sites", "N_el", "E_uhf", "E_ed", "E_c_pair", "t_pair"]

def solve_pair(model, scfg, rng) -> dict:
    # t0 = time.perf_counter(); u = uhf_ground(model, scfg, rng); e = exact_ground(model, scfg["max_spin_imbalance"])
    # return {"n_sites": model.n, "N_el": int(model.N_el), "E_uhf": float(u["E"]), "E_ed": float(e["E"]), "E_c_pair": float(u["E"] - e["E"]), "t_pair": time.perf_counter() - t0}

def pairs_of_base(task) -> list:
    # cfg, base_idx, system, proto, max_sites = task
    # for mat_id, fi, fj, model in fragment_pairs(cfg, base_idx, system, proto, max_sites):
    #     rng = np.random.default_rng([cfg["seed"], base_idx, 5000 + int(mat_id[-1]), fi, fj])
    #     rows.append({"mat_id": mat_id, "fi": fi, "fj": fj, **solve_pair(model, cfg["solver"], rng)})

def build_pairs(df, cfg, n_jobs=1, max_sites=10) -> pd.DataFrame:
    # bases = df.drop_duplicates("base_id")[["base_id", "system", "prototype"]]
    # out = joblib.Parallel(n_jobs=n_jobs)(joblib.delayed(pairs_of_base)((cfg, int(b), s, p, max_sites)) for b, s, p in bases.itertuples(index=False))
    # return pd.DataFrame([r for rows in out for r in rows], columns=COLS)

def main():
    # argparse: --config, --data, --out, --jobs (int, 1), --max-bases (int, optional: keep only the first k distinct base_id values)
    # res = build_pairs(...); print one line: pairs, mean t_pair, min E_c_pair; save_dataset(res, args.out)
```
End the file with `if __name__ == "__main__": main()`.
</interface>
<tests>tests/test_v4_pair_build.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_pair_build.py -q</tests>
<constraints>No new dependencies (numpy, scipy, pandas, joblib, cvxpy and the project modules named above are installed). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/t5/pair_build.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
