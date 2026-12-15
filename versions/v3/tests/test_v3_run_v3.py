import json

import numpy as np
import pytest

from airoq.experiments.run_v3 import AREAS, build_cells, files_sha, load_cands, load_result, run_all, tree_is_clean
from airoq.spv3.formula import truth_table
from v3_fixture import tiny_aug

FIT = json.load(open("versions/v3/configs/v3_hw_fit.json"))


def frames():
    cfg, df = tiny_aug()
    df = df.assign(v_gain3=0.5 * df.E_c)
    return cfg, df, df[df.split == "test"].reset_index(drop=True)


def test_build_cells_covers_every_area():
    cfg, dev, test = frames()
    assert AREAS == ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9", "S11", "S12", "S13", "S14", "S15", "X")
    big = test.assign(n_sites=7)
    n = {a: len(build_cells(a, dev, test, big, cfg, FIT, 3)) for a in AREAS}
    assert (n["S1"], n["S2"], n["S5"], n["S6"], n["S7"], n["S8"], n["S9"], n["S11"], n["S12"], n["S13"], n["S14"], n["X"]) == (1, 5, 1, 1, 1, 4, 4, 3, 4, 1, 4, 3)
    assert n["S3"] == test.system.nunique() and n["S4"] == test.prototype.nunique()
    assert all(c["area"] == a for a in AREAS for c in build_cells(a, dev, test, big, cfg, FIT, 3))
    assert build_cells("S5", dev, test, None, cfg, FIT, 3) == []


def test_load_cands():
    cands, tts = load_cands("versions/v3/configs/v3_candidates.yaml", only=["F0", "H15"])
    assert list(cands) == ["F0", "H15", "CA-MAT", "CA-ACQ"] and np.array_equal(tts["F0"], truth_table(cands["F0"]["tree"], cands["F0"]["names"]))
    assert len(load_cands("versions/v3/configs/v3_candidates.yaml")[0]) == 30


def test_run_all_writes_one_file_per_cell_and_seed(tmp_path):
    cfg, dev, test = frames()
    cands, tts = load_cands("versions/v3/configs/v3_candidates.yaml", only=["F0", "F13"])
    meta = {"commit": "abc", "data_sha": "123"}
    paths = run_all(["S1", "X"], [3], dev, test, None, cfg, FIT, cands, tts, tmp_path, n_jobs=2, keep=["CA5H+", "F0", "F13", "Oracle"], meta=meta)
    assert sorted(p.name for p in paths) == ["S1__core__3.npz", "X__price0.005__3.npz", "X__price0.02__3.npz", "X__price0.05__3.npz"]
    res = load_result(tmp_path / "S1__core__3.npz")
    assert res["routers"] == ["CA5H+", "F0", "Oracle"] and (res["area"], res["name"], res["seed"], res["commit"], res["data_sha"]) == ("S1", "core", 3, "abc", "123")
    assert res["err"].shape[0] == 3 and isinstance(res["offset"], float) and res["err"].dtype == np.float32
    assert load_result(tmp_path / "X__price0.02__3.npz")["routers"] == ["CA5H+", "F0", "F13", "Oracle"]
    stamp = (tmp_path / "S1__core__3.npz").stat().st_mtime_ns
    again = run_all(["S1"], [3], dev, test, None, cfg, FIT, cands, tts, tmp_path, n_jobs=1, keep=["CA5H+"], meta=meta)
    assert len(again) == 1 and (tmp_path / "S1__core__3.npz").stat().st_mtime_ns == stamp
    with pytest.raises(RuntimeError):
        run_all(["S1"], [3], dev, test, None, cfg, FIT, cands, tts, tmp_path, n_jobs=1, keep=["CA5H+"], meta={"commit": "other", "data_sha": "123"})


def test_a_formula_that_differs_from_its_span_program_is_refused(tmp_path, monkeypatch):
    import airoq.experiments.run_v3 as m
    monkeypatch.setattr(m, "mismatches", lambda tree, names: 1)
    with pytest.raises(ValueError):
        m.load_cands("versions/v3/configs/v3_candidates.yaml", only=["F0"])



def test_file_hash_and_clean_tree_check(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"one")
    b.write_bytes(b"two")
    import hashlib
    assert files_sha([a, b]) == hashlib.sha256(b"onetwo").hexdigest() and files_sha([a]) != files_sha([a, b])
    assert isinstance(tree_is_clean(), bool)
