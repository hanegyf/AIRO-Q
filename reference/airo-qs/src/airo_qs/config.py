"""Configuration loading and project paths."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(path: str | Path = "configs/default.yaml") -> dict:
    p = Path(path)
    if not p.is_absolute() and not p.exists():
        p = ROOT / p
    with open(p) as fh:
        cfg = yaml.safe_load(fh)
    cfg["_path"] = str(p)
    return cfg


def paths(cfg: dict) -> dict:
    tag = cfg.get("tag", "default")
    out = {
        "dataset": ROOT / "data" / "processed" / f"dataset_{tag}.csv.gz",
        "results": ROOT / "results" / tag,
        "figures": ROOT / "figures" / tag,
    }
    for k in ("results", "figures"):
        out[k].mkdir(parents=True, exist_ok=True)
    return out
