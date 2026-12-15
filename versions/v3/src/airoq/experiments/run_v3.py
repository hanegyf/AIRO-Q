import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import joblib
import numpy as np
import yaml

from airo_qs.config import load_config
from airo_qs.data.dataset import load_dataset
from airoq.evalx3.cells_core import cells_s1, cells_s2, cells_group_out, cells_s5, cells_s6, cells_s15
from airoq.evalx3.cells_hw import cells_s9, cells_s13, cells_s14
from airoq.evalx3.cells_mod import cells_s7, cells_s8, cells_s11, cells_s12, cells_x
from airoq.evalx3.run_cell import run_cell
from airoq.spv3.formula import mismatches, truth_table

AREAS = ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9", "S11", "S12", "S13", "S14", "S15", "X")

def files_sha(paths) -> str:
    """Calculate SHA256 hash of the contents of multiple files."""
    sha = hashlib.sha256()
    for path in paths:
        sha.update(Path(path).read_bytes())
    return sha.hexdigest()

def tree_is_clean() -> bool:
    """Check if the git working tree is clean (no uncommitted changes)."""
    def out(*args):
        return subprocess.run(["git", "status", "--porcelain", *args], capture_output=True, text=True).stdout.strip()
    return out("--untracked-files=no") == "" and out("--", "src", "configs", "scripts") == ""

def build_cells(area, dev, test, test_large, cfg, hw_fit, seed) -> list:
    v3 = cfg["v3"]
    table = {
        "S1": lambda: cells_s1(dev, test, v3), "S2": lambda: cells_s2(dev, test, v3, seed),
        "S3": lambda: cells_group_out("S3", "system", dev, test, v3),
        "S4": lambda: cells_group_out("S4", "prototype", dev, test, v3),
        "S5": lambda: [] if test_large is None else cells_s5(dev, test_large, v3),
        "S6": lambda: cells_s6(dev, test, v3), "S7": lambda: cells_s7(dev, test, v3),
        "S8": lambda: cells_s8(dev, test, v3, seed),
        "S9": lambda: cells_s9(dev, test, v3, hw_fit, cfg["model"]["kappa"]),
        "S11": lambda: cells_s11(dev, test, v3), "S12": lambda: cells_s12(dev, test, v3),
        "S13": lambda: cells_s13(dev, test, v3, hw_fit), "S14": lambda: cells_s14(dev, test, v3, hw_fit),
        "S15": lambda: cells_s15(dev, test, v3), "X": lambda: cells_x(dev, test, v3),
    }
    if area not in table:
        raise KeyError(area)
    return table[area]()

def load_cands(path, only=None) -> tuple:
    with open(path) as f:
        cands = yaml.safe_load(f)["candidates"]
    if only is not None:
        cands = {k: c for k, c in cands.items() if k in only or c["class"] == "ml"}
    if any(mismatches(c["tree"], c["names"]) != 0 for c in cands.values()):
        raise ValueError("a candidate formula differs from its span program")
    return cands, {k: truth_table(c["tree"], c["names"]) for k, c in cands.items()}

def run_one(cell, cfg, cands, tts, seed, out_dir, keep, meta):
    path = Path(out_dir) / f"{cell['area']}__{cell['name']}__{seed}.npz"
    if path.exists():
        old = load_result(path)
        if any(str(old.get(k)) != str(v) for k, v in meta.items()):
            raise RuntimeError(f"{path} was produced by another commit or dataset")
        return path
    res = run_cell(cell, cfg, cands, tts, seed, 1, keep)
    res.update(meta)
    np.savez_compressed(path, **{k: np.asarray(v) for k, v in res.items()})
    return path

def load_result(path) -> dict:
    with np.load(path, allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    return {k: v.item() if v.ndim == 0 else v.tolist() if v.dtype.kind == "U" else v for k, v in d.items()}

def run_all(areas, seeds, dev, test, test_large, cfg, hw_fit, cands, tts, out_dir, n_jobs=1, keep=None, meta=None) -> list:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    tasks = [(cell, seed) for seed in seeds for area in areas for cell in build_cells(area, dev, test, test_large, cfg, hw_fit, seed)]
    return joblib.Parallel(n_jobs=n_jobs)(joblib.delayed(run_one)(cell, cfg, cands, tts, seed, out_dir, keep, meta or {}) for cell, seed in tasks)

def main():
    if not tree_is_clean():
        raise RuntimeError("working tree is not clean; commit or stash changes before running")

    ap = argparse.ArgumentParser()
    for name, kw in [("--config", {"default": "versions/v3/configs/v3.yaml"}), ("--cands", {"default": "versions/v3/configs/v3_candidates.yaml"}),
                     ("--hw-fit", {"default": "versions/v3/configs/v3_hw_fit.json"}), ("--dev", {"required": True}), ("--test", {}),
                     ("--test-large", {}), ("--out", {"required": True}), ("--areas", {"nargs": "+", "default": list(AREAS)}),
                     ("--seeds", {"nargs": "+", "type": int, "default": list(range(20261007, 20261012))}),
                     ("--jobs", {"type": int, "default": 1}), ("--keep", {}), ("--only", {"nargs": "+"})]:
        ap.add_argument(name, **kw)
    args = ap.parse_args()
    cfg = load_config(args.config)
    with open(args.hw_fit) as f:
        hw_fit = json.load(f)
    dev = load_dataset(args.dev)
    test = load_dataset(args.test) if args.test else dev[dev["split"] == "test"]
    test_large = load_dataset(args.test_large) if args.test_large else None
    cands, tts = load_cands(args.cands, args.only)
    keep = Path(args.keep).read_text().split() if args.keep else None
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    # Calculate data_sha from the files that were used in the run
    files_to_hash = [args.dev]
    if args.test:
        files_to_hash.append(args.test)
    if args.test_large:
        files_to_hash.append(args.test_large)
    sha = hashlib.sha256()
    for file_path in files_to_hash:
        sha.update(Path(file_path).read_bytes())
    meta = {"commit": commit, "data_sha": sha.hexdigest()}
    paths = run_all(args.areas, args.seeds, dev, test, test_large, cfg, hw_fit, cands, tts, args.out, args.jobs, keep, meta)
    print(f"files {len(paths)}")

if __name__ == "__main__":
    main()
