<objective>Create src/airoq/experiments/augment.py: add the new per-region signal columns to an existing dataset by regenerating each fragment model.</objective>
<context>
Available, do not reimplement:
`from airo_qs.config import load_config`                 `load_config(path) -> dict`  (cfg["seed"] is an int, cfg["solver"] is the solver settings dict)
`from airo_qs.data.dataset import fragment_models, load_dataset, save_dataset`
`fragment_models(cfg, base_idx, system, proto)`  # generator of (mat_id, frag_id, model) for every region of one base structure; mat_id looks like "b0012v2", its last character is the variant number v
`load_dataset(path) -> DataFrame`   `save_dataset(df, path)`
`from airoq.bits.signals import region_signals`
`region_signals(model, scfg, rng_uhf, rng_extra, vqe_layers=(1,)) -> dict`  # keys E_uhf_rerun, t_ub, m_mp2, g_count, g_spread, v_gain1, v_nfev1 (and v_gain2, v_nfev2 when 2 is in vqe_layers)
The dataset has columns mat_id, frag_id, base_id, system, prototype, E_uhf (and more).
</context>
<files>src/airoq/experiments/augment.py (create). Nothing else.</files>
<interface>
```python
import argparse
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from airo_qs.config import load_config
from airo_qs.data.dataset import fragment_models, load_dataset, save_dataset
from airoq.bits.signals import region_signals

def augment_base(task) -> list:
    # cfg, base_idx, system, proto, vqe_layers = task; seed = cfg["seed"]; rows = []
    # for mat_id, fi, model in fragment_models(cfg, base_idx, system, proto):
    #     v = int(mat_id[-1])
    #     sig = region_signals(model, cfg["solver"], np.random.default_rng([seed, base_idx, 1000 + v, fi]),
    #                          np.random.default_rng([seed, base_idx, 1000 + v, fi, 7]), vqe_layers)
    #     rows.append({"mat_id": mat_id, "frag_id": fi, **sig})
    # return rows

def augment_dataset(df, cfg, n_jobs=1, vqe_layers=(1,)) -> pd.DataFrame:
    # bases = df.drop_duplicates("base_id")[["base_id", "system", "prototype"]]
    # out = Parallel(n_jobs=n_jobs)(delayed(augment_base)((cfg, int(b), s, p, tuple(vqe_layers))) for b, s, p in bases.itertuples(index=False))
    # sig = pd.DataFrame([r for rows in out for r in rows])
    # return df.merge(sig, on=["mat_id", "frag_id"], how="left", validate="one_to_one")     # keeps the row order and the columns of df, new columns appended

def main():
    # argparse: --config (required), --data (required), --out (required), --jobs (int, default 1), --layers (ints, nargs="+", default [1])
    # cfg = load_config(args.config); df = load_dataset(args.data); out = augment_dataset(df, cfg, args.jobs, tuple(args.layers))
    # d = (out["E_uhf_rerun"] - out["E_uhf"]).abs()
    # print(f"rows {len(out)} max_uhf_diff {d.max():.3e} rows_above_1e-8 {int((d > 1e-8).sum())} missing {int(out['t_ub'].isna().sum())}")
    # save_dataset(out, args.out)

if __name__ == "__main__":
    main()
```
</interface>
<tests>tests/test_augment.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_augment.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with the relative path src/airoq/experiments/augment.py inside the current directory. Create NO other file anywhere, no scratch or test scripts; the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 45 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed with `ModuleNotFoundError: No module named 'airo_qs.data.fragment_models'`. fragment_models is a function inside the module airo_qs.data.dataset. Use the import lines of the interface block exactly as written, all seven of them, and no others. Create exactly one file.</retry_note>
