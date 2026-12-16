import gzip
import io
import json
import math
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
HO7 = os.environ.get("AIROQ_HO7_DIR", os.path.join(ROOT, "data", "heldout", "v7"))
HAVE_HO7 = os.path.exists(os.path.join(HO7, "ho_new_aug4.csv.gz")) and os.path.exists(os.path.join(HO7, "sec_ho_new.csv"))


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    from prototype.engine import Store
    return Store(root=ROOT, models_path=str(tmp_path_factory.mktemp("m") / "models.joblib"), ho7_dir=HO7)


def router(summary, name):
    (r,) = [r for r in summary["routers"] if r["name"] == name]
    return r


def test_dev_frame():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from v7_build_dev import build_dev_frame
    dev = build_dev_frame(ROOT)
    assert len(dev) == 12118
    assert int(dev["critical"].astype(bool).sum()) == 4125
    te = dev["split"] == "test"
    t = (dev["pqg_time"].fillna(0) + dev["sec_time"].fillna(0))[te].sum() / 3600
    assert abs(t - 6.96) < 0.01


@pytest.mark.skipif(not HAVE_HO7, reason="HO7-new files not available")
def test_ho7_frozen_numbers(store):
    ids = [d["id"] for d in store.list_datasets()]
    assert ids[:2] == ["ho7-new", "dev-test"]
    s = store.summary("ho7-new")
    json.dumps(s, allow_nan=False)
    assert s["n_regions"] == 4080 and s["n_critical"] == 841 and s["has_labels"]
    assert [r["name"] for r in s["routers"]] == ["AND", "IND", "full-clf-loso", "full-clf-pooled", "SP-C", "oracle", "all-quantum"]
    expect = {"AND": 0.24415315, "IND": 0.69032208, "full-clf-loso": 0.24697135, "full-clf-pooled": 0.24734396, "SP-C": 0.25385350, "all-quantum": 1.0}
    for k, v in expect.items():
        assert abs(router(s, k)["total_cost"] - v) < 1e-7, k
    assert router(s, "AND")["misses_per_seed"] == [0, 0, 0, 0, 0]
    assert router(s, "IND")["misses_per_seed"] == [0, 1, 2, 0, 1]
    assert abs(router(s, "AND")["sdp_cpu_h"] - 2.39) < 0.01
    assert s["edge"]["near_threshold"] == 297 and s["edge"]["near_threshold_and_missed"] == 0
    nw = [p for p in s["per_system"] if p["system"] == "Ni-W"][0]
    assert nw["routers"]["IND"]["misses"] == 4 and nw["routers"]["AND"]["misses"] == 0


@pytest.mark.skipif(not HAVE_HO7, reason="HO7-new files not available")
def test_ho7_regions_consistent(store):
    m = store.meta()
    assert m["tau"] == 0.07 and len(m["thresholds"]["m"]) == 5 and len(m["thresholds"]["ind"]) == 5
    regs = store.regions("ho7-new")
    json.dumps(regs[:50], allow_nan=False)
    assert len(regs) == 4080
    crit_and_miss = 0
    for r in regs:
        assert r["id"] == f"{r['mat_id']}:{r['frag_id']}"
        for s in range(5):
            mb = r["m_score"][s] >= m["thresholds"]["m"][s]
            assert r["m_bit"][s] == mb
            assert r["and"][s] == ((not r["C"]) and (r["K"] or mb))
            assert r["ind"][s] == (r["ind_score"][s] >= m["thresholds"]["ind"][s])
        if r["critical"]:
            assert not r["C"]
            crit_and_miss += sum(1 for s in range(5) if not r["and"][s])
        else:
            assert not r["K"]
    assert crit_and_miss == 0
    ind_miss = [r["id"] for r in regs if "ind_miss" in r["flags"]]
    assert sorted(ind_miss) == ["hb0027v0:3", "hb0129v0:3"]


@pytest.mark.skipif(not HAVE_HO7, reason="HO7-new files not available")
def test_export_upload_roundtrip(store):
    regs = store.regions("ho7-new")
    pick = [r["id"] for r in regs[:30]] + ["hb0027v0:3", "hb0129v0:3"]
    csv = store.export_csv("ho7-new", pick)
    entry = store.upload("edited.csv.gz", gzip.compress(csv.encode()))
    assert entry["kind"] == "upload" and entry["n_regions"] == 32 and entry["has_labels"]
    up = {r["id"]: r for r in store.regions(entry["id"])}
    base = {r["id"]: r for r in regs}
    for i in pick:
        for f in ("C", "K", "spc", "m_bit", "and", "ind", "fcp", "critical"):
            assert up[i][f] == base[i][f], (i, f)
        assert np.allclose(up[i]["m_score"], base[i]["m_score"], atol=1e-12)
    assert entry["id"] in [d["id"] for d in store.list_datasets()]


@pytest.mark.skipif(not HAVE_HO7, reason="HO7-new files not available")
def test_unlabeled_and_bad_upload(store):
    csv = store.export_csv("ho7-new", None)
    df = pd.read_csv(io.StringIO(csv))
    assert len(df) == 4080
    df = df.drop(columns=[c for c in ("E_ed", "E_c_site", "critical") if c in df.columns]).head(40)
    entry = store.upload("nolabels.csv", df.to_csv(index=False).encode())
    s = store.summary(entry["id"])
    assert not s["has_labels"] and s["n_critical"] is None
    assert "oracle" not in [r["name"] for r in s["routers"]]
    assert router(s, "AND")["misses_per_seed"] is None
    assert all(r["critical"] is None for r in store.regions(entry["id"]))
    with pytest.raises(ValueError, match="missing columns"):
        store.upload("bad.csv", df.drop(columns=["e_sec", "quantum_cost"]).to_csv(index=False).encode())
    with pytest.raises(KeyError):
        store.summary("nope")


def test_dev_test_dataset(store):
    s = store.summary("dev-test")
    assert s["n_regions"] == 3072 and s["has_labels"]
    a = router(s, "AND")
    assert a["misses_per_seed"] == [0, 0, 0, 0, 0]
    assert abs(a["total_cost"] - 0.3506) < 5e-4
    assert not math.isnan(router(s, "IND")["total_cost"])
