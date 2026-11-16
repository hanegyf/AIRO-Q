import numpy as np
import pandas as pd

from airoq.experiments.audit_v3 import run_audit, summary

FEATS = ["a", "b"]


def frame(seed, n=200, split=False):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({"a": rng.normal(size=n), "b": rng.normal(size=n) * 100, "mat_id": [f"m{seed}_{i // 10}" for i in range(n)]})
    if split:
        d["split"] = np.where(np.arange(n) < 100, "train", np.where(np.arange(n) < 150, "val", "test"))
    return d


def test_audit_rows_for_train_val_and_each_test_set():
    dev = frame(0, split=True)
    clean, dirty = frame(1), frame(2)
    dirty.loc[[4, 9], FEATS] = dev.loc[[10, 120], FEATS].to_numpy()
    dirty.loc[5, FEATS] = dev.loc[190, FEATS].to_numpy()
    rows = run_audit(dev, {"clean": clean, "dirty": dirty}, FEATS)
    assert [r["name"] for r in rows] == ["train_vs_val", "clean", "dirty"]
    assert rows[0]["n_test"] == 50 and rows[0]["passed"] is True and rows[1]["passed"] is True
    assert rows[2]["duplicates"] == 2 and list(np.flatnonzero(rows[2]["mask"])) == [4, 9] and rows[2]["passed"] is False
    s = summary(rows)
    assert all("mask" not in r for r in s) and s[2]["duplicates"] == 2 and "mask" in rows[2]
    import json
    json.dumps(s)
