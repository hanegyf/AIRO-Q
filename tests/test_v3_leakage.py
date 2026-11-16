import numpy as np
import pandas as pd

from airoq.evalx3.leakage import audit, signature

FEATS = ["a", "b"]


def frame(seed, n=200):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"a": rng.normal(size=n), "b": rng.normal(size=n) * 100, "system": rng.choice(["X-Y", "X-Z"], n), "prototype": "A1",
                         "x_B": rng.uniform(0.1, 0.5, n), "n_atoms_material": rng.integers(40, 60, n), "split": rng.choice(["train", "val"], n)})


def test_signature_is_one_tuple_per_row():
    f = frame(0, 5)
    s = signature(f)
    assert len(s) == 5 and s[0] == (f.system[0], f.prototype[0], round(float(f.x_B[0]), 6), int(f.n_atoms_material[0]))


def test_clean_sets_pass():
    out = audit(frame(0), frame(1), FEATS)
    assert out["shared_structures"] == 0 and out["duplicates"] == 0 and out["duplicate_share"] == 0.0 and out["passed"] is True
    assert out["mask"].shape == (200,) and not out["mask"].any() and out["n_test"] == 200 and out["nearest_min"] > 1e-6


def test_copied_rows_and_shared_structures_are_found():
    dev, test = frame(0), frame(1)
    test.loc[[3, 7], FEATS] = dev.loc[[10, 20], FEATS].to_numpy()
    test.loc[5, ["system", "prototype", "x_B", "n_atoms_material"]] = dev.loc[0, ["system", "prototype", "x_B", "n_atoms_material"]].to_numpy()
    out = audit(dev, test, FEATS)
    assert out["duplicates"] == 2 and list(np.flatnonzero(out["mask"])) == [3, 7] and abs(out["duplicate_share"] - 0.01) < 1e-12
    assert out["shared_structures"] == 1 and out["passed"] is False
    near = frame(1)
    near.loc[3, FEATS] = dev.loc[10, FEATS].to_numpy() + np.array([1e-9, 1e-7])
    assert audit(dev, near, FEATS)["duplicates"] == 1 and audit(dev, near, FEATS, tol=1e-12)["duplicates"] == 0

