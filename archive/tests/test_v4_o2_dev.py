import numpy as np
import yaml

from airoq.experiments.o2_dev import O2_CANDS, part_signals, run_o2_seed
from v4_small import small_dev

CANDS = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]


def test_candidate_list():
    assert O2_CANDS == ["F0", "F1", "F3", "F3a", "F4", "F6k2", "F7", "F14"]
    ok = {"r", "q", "u", "i", "m", "g", "c", "tn"}
    for k in O2_CANDS:
        assert {b["signal"] for b in CANDS[k]["bits"].values()} <= ok


def test_part_signals():
    df = small_dev(30)
    n = len(df)
    base, rf = np.full(n, 2.0), np.full(n, 1.0)
    s = part_signals(df, base, rf)
    c = df["quantum_cost"].to_numpy(float)
    assert set(s) == {"r", "q", "u", "i", "m", "g", "c", "tn"}
    assert np.allclose(s["r"], 2.0 / c) and np.allclose(s["u"], 1.0 / c)
    assert np.allclose(s["m"], df["m_mp2"] / c) and np.allclose(s["tn"], df["t_ub"] / c)
    assert np.allclose(s["c"], df["corr_index"] * df["n_sites"] / c)


def test_run_o2_seed_structure():
    res = run_o2_seed(small_dev(80), {k: CANDS[k] for k in ("F0", "F3a")}, 20261007, lams=(0.0, 1.0), n_fit=300, maxiter=40)
    assert res["seed"] == 20261007 and res["targets"] == [0.005, 0.01, 0.02, 0.03]
    assert sorted(res["rows"][0]) == ["W", "cand", "costs", "lam"]
    assert len(res["rows"]) == 4
    for r in res["rows"]:
        assert len(r["costs"]) == 4 and all(0 <= v <= 1.0 for v in r["costs"])
        assert r["W"] > 0 and np.isfinite(r["W"])
