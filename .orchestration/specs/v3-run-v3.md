<objective>Create src/airoq/experiments/run_v3.py: build the evaluation cells of every v3 area, run each cell and seed in parallel, and save one compressed result file per cell and seed.</objective>
<context>
Available, do not reimplement:
`from airoq.evalx3.cells_core import cells_s1, cells_s2, cells_group_out, cells_s5, cells_s6, cells_s15`
   cells_s1(dev, test, v3); cells_s2(dev, test, v3, seed); cells_group_out(area, col, dev, test, v3); cells_s5(dev, test_large, v3); cells_s6(dev, test, v3); cells_s15(dev, test, v3)
`from airoq.evalx3.cells_mod import cells_s7, cells_s8, cells_s11, cells_s12, cells_x`
   cells_s7(dev, test, v3); cells_s8(dev, test, v3, seed); cells_s11(dev, test, v3); cells_s12(dev, test, v3); cells_x(dev, test, v3)
`from airoq.evalx3.cells_hw import cells_s9, cells_s13, cells_s14`
   cells_s9(dev, test, v3, hw_fit, kappa); cells_s13(dev, test, v3, hw_fit); cells_s14(dev, test, v3, hw_fit)
   each returns a list of cell dicts with keys "area" and "name" (and frames)
`from airoq.evalx3.run_cell import run_cell`      run_cell(cell, cfg, cands, tts, seed, n_jobs=1, keep=None) -> dict of numpy arrays, lists, str, int and float values
`from airoq.spv3.formula import truth_table`      truth_table(tree, names) -> bool array
`from airo_qs.config import load_config`;  `from airo_qs.data.dataset import load_dataset`
cfg["v3"] is the dict called v3 above; kappa = cfg["model"]["kappa"]. The candidate file is YAML with a top-level key "candidates" (dict name -> candidate with "tree" and "names").
</context>
<files>src/airoq/experiments/run_v3.py (create). Nothing else.</files>
<interface>
```python
AREAS = ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9", "S11", "S12", "S13", "S14", "S15", "X")

def build_cells(area, dev, test, test_large, cfg, hw_fit, seed) -> list:
    # v3 = cfg["v3"]. S1 cells_s1; S2 cells_s2(.., seed); S3 cells_group_out("S3", "system", ..); S4 cells_group_out("S4", "prototype", ..)
    # S5: [] if test_large is None else cells_s5(dev, test_large, v3); S6 cells_s6; S7 cells_s7; S8 cells_s8(.., seed); S9 cells_s9(dev, test, v3, hw_fit, cfg["model"]["kappa"])
    # S11 cells_s11; S12 cells_s12; S13 cells_s13(.., hw_fit); S14 cells_s14(.., hw_fit); S15 cells_s15; X cells_x. KeyError for another area.

def load_cands(path, only=None) -> tuple:
    # cands = yaml.safe_load(open(path))["candidates"]; if only is not None: cands = {k: cands[k] for k in only}
    # tts = {k: truth_table(c["tree"], c["names"]) for k, c in cands.items()}; return cands, tts

def run_one(cell, cfg, cands, tts, seed, out_dir, keep, meta):
    # path = Path(out_dir) / f"{cell['area']}__{cell['name']}__{seed}.npz"; if path.exists(): return path        (never recompute, never overwrite)
    # res = run_cell(cell, cfg, cands, tts, seed, 1, keep); res.update(meta)
    # np.savez_compressed(path, **{k: np.asarray(v) for k, v in res.items()}); return path

def load_result(path) -> dict:
    # with np.load(path, allow_pickle=False) as z: d = {k: z[k] for k in z.files}
    # "routers" -> list of str; "area", "name", "commit", "data_sha" -> str; "seed" -> int; "offset" -> float; arrays stay arrays

def run_all(areas, seeds, dev, test, test_large, cfg, hw_fit, cands, tts, out_dir, n_jobs=1, keep=None, meta=None) -> list:
    # Path(out_dir).mkdir(parents=True, exist_ok=True); tasks = [(cell, seed) for seed in seeds for area in areas for cell in build_cells(area, dev, test, test_large, cfg, hw_fit, seed)]
    # return joblib.Parallel(n_jobs=n_jobs)(joblib.delayed(run_one)(cell, cfg, cands, tts, seed, out_dir, keep, meta or {}) for cell, seed in tasks)

def main():
    # argparse: --config (default configs/v3.yaml), --cands (default configs/v3_candidates.yaml), --hw-fit (default configs/v3_hw_fit.json), --dev (required),
    #   --test (optional), --test-large (optional), --out (required), --areas (nargs="+", default all AREAS), --seeds (ints, nargs="+", default 20261007 ... 20261011),
    #   --jobs (int, default 1), --keep (optional path of a text file with one router name per line), --only (optional nargs="+" of candidate names)
    # dev = load_dataset(args.dev); test = load_dataset(args.test) if args.test else dev[dev["split"] == "test"]; test_large = load_dataset(args.test_large) if given else None
    # commit = subprocess git rev-parse HEAD (text, stripped); data_sha = hashlib.sha256 of the bytes of the test file (args.test or args.dev)
    # paths = run_all(...); print(f"files {len(paths)}")

if __name__ == "__main__":
    main()
```
</interface>
<tests>tests/test_v3_run_v3.py (exists, do not edit; several minutes). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_run_v3.py -q</tests>
<constraints>Allowed imports: argparse, hashlib, json, subprocess, pathlib.Path, joblib, numpy, yaml and the imports above. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 85 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed with `ModuleNotFoundError: No module named 'airoq.config'`. The two reference imports come from the package airo_qs (with an underscore and an s), exactly:
    from airo_qs.config import load_config
    from airo_qs.data.dataset import load_dataset
All other imports come from airoq (no underscore) exactly as listed in <context>. Create exactly one file inside the current directory; no scratch or test files.</retry_note>
