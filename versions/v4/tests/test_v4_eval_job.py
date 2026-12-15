import importlib.util

import numpy as np
import pandas as pd
import pytest

spec = importlib.util.spec_from_file_location("eval_job", "versions/v4/scripts/v4_eval_job.py")
ej = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ej)


def frame(split, n=4):
    return pd.DataFrame({"mat_id": ["b%04dv0" % i for i in range(n)], "frag_id": [0] * n, "base_id": list(range(n)), "x": np.arange(n, dtype=float), "split": split})


def test_join_ho_relabels_colliding_ids():
    dev = pd.concat([frame("train"), frame("val").assign(mat_id=lambda d: d["mat_id"] + "x", base_id=lambda d: d["base_id"] + 50)])
    ho = frame("whatever")
    out = ej.join_ho(dev, ho)
    te = out[out["split"] == "test"]
    assert len(te) == 4 and te["mat_id"].str.startswith("h").all() and (te["base_id"] >= 10 ** 6).all()
    assert len(out) == 12


def test_join_ho_rejects_missing_column():
    dev = frame("train")
    with pytest.raises(AssertionError):
        ej.join_ho(dev, frame("x").drop(columns=["x"]))


def test_pad_repeats_last_point():
    Z = np.array([[0, 1], [1, 1]], bool)
    P = ej.pad(Z, 4)
    assert P.shape == (4, 2) and (P[2] == Z[-1]).all() and (P[3] == Z[-1]).all()


def test_relabel_pairs_without_base_id():
    p = pd.DataFrame({"mat_id": ["b0000v0"], "i": [0], "j": [1]})
    assert ej.relabel_ho(p)["mat_id"].tolist() == ["hb0000v0"]
