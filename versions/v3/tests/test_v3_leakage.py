import numpy as np
import pandas as pd

from airoq.evalx3.leakage import audit, material_hashes

FEATS = ["a", "b"]


def frame(seed, n=200):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"a": rng.normal(size=n), "b": rng.normal(size=n) * 100, "mat_id": [f"m{seed}_{i // 10}" for i in range(n)]})


def test_material_hash_ignores_row_order_and_names():
    f = frame(0)
    h = material_hashes(f, FEATS)
    assert len(h) == 20 and material_hashes(f.sample(frac=1.0, random_state=1).assign(mat_id=lambda d: "x" + d.mat_id), FEATS) == h
    assert material_hashes(f.assign(a=f.a + 1e-3), FEATS).isdisjoint(h)


def test_clean_sets_pass():
    out = audit(frame(0), frame(1), FEATS)
    assert out["shared_structures"] == 0 and out["duplicates"] == 0 and out["duplicate_share"] == 0.0 and out["passed"] is True
    assert out["mask"].shape == (200,) and not out["mask"].any() and out["n_test"] == 200 and out["nearest_min"] > 1e-6


def test_copied_rows_and_copied_materials_are_found():
    dev, test = frame(0), frame(1)
    test.loc[[3, 7], FEATS] = dev.loc[[110, 120], FEATS].to_numpy()
    out = audit(dev, test, FEATS)
    assert out["duplicates"] == 2 and list(np.flatnonzero(out["mask"])) == [3, 7] and abs(out["duplicate_share"] - 0.01) < 1e-12
    assert out["shared_structures"] == 0 and out["passed"] is False
    test.loc[20:29, FEATS] = dev.loc[50:59, FEATS].to_numpy()[::-1]
    out = audit(dev, test, FEATS)
    assert out["shared_structures"] == 1 and out["duplicates"] == 12
    near = frame(1)
    near.loc[3, FEATS] = dev.loc[10, FEATS].to_numpy() + np.array([1e-9, 1e-7])
    assert audit(dev, near, FEATS)["duplicates"] == 1 and audit(dev, near, FEATS, tol=1e-12)["duplicates"] == 0

