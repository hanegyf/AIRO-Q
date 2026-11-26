import importlib.util
import json

import numpy as np
import pandas as pd
import pytest

from airoq.v5 import certified as C

spec = importlib.util.spec_from_file_location("v5_eval", "scripts/v5_eval.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)

DERIVED = {"gap_clip", "k_gain", "ub_site", "lb_site", "ub", "lb"}


def frame(n=240, seed=0):
    rng = np.random.default_rng(seed)
    i = np.arange(n)
    ns = rng.integers(3, 6, n).astype(float)
    ec_site = rng.uniform(0.0, 0.15, n)
    e_uhf = -10.0 - rng.uniform(0, 1, n)
    e0 = e_uhf - ec_site * ns
    df = pd.DataFrame({"mat_id": [f"m{k // 3}" for k in i], "frag_id": i, "base_id": i // 6,
                       "system": np.array(["A-B", "C-D", "E-F"])[i % 3], "split": np.array(["train", "train", "val", "test"])[(i // 3) % 4],
                       "n_sites": ns, "E_uhf": e_uhf, "E_ed": e0, "E_c": ec_site * ns, "E_c_site": ec_site, "critical": (ec_site > 0.07).astype(int),
                       "quantum_cost": rng.uniform(1, 5, n), "e_k": e0 + rng.uniform(0, 0.5, n), "gap_sec": rng.uniform(0, 1, n),
                       "e_sec": e0 - rng.uniform(0, 0.05, n) * ns, "sec_status": "optimal", "e_sdp": e0 - 0.1 * ns, "sdp_status": "optimal"})
    for c in C.features():
        if c not in df.columns and c not in DERIVED:
            df[c] = rng.normal(size=n) + (ec_site if c == "corr_index" else 0.0)  # one informative feature
    return df


@pytest.fixture(scope="module")
def run():
    dev = ev.with_signals(frame(240, 0), "dev")
    test = ev.with_signals(ev.relabel(frame(120, 1)), "test")
    res = ev.run_test(dev, test, [7], 1)
    return dev, test, res, ev.summarise(res, test, 50)


def test_run_and_summarise_keys(run):
    dev, test, res, s = run
    names = {f"{k}-{m}" for k in C.KINDS for m in ("pooled", "loso")}
    assert set(res["members"]) == names
    for m in res["members"].values():
        assert len(m["routed"]) == 1 and m["routed"][0].shape == (len(test),) and m["routed"][0].dtype == bool
        assert set(m) >= {"outcome", "hindsight", "routed", "score", "thr"}
    assert set(s) >= {"sp", "members", "oracle", "context", "verdict", "seeds_used", "p_win", "label"}
    assert set(s["members"]) == names
    for m in s["members"].values():
        assert set(m) >= {"cost", "miss_all_seeds", "max_miss", "hindsight", "mean", "lo", "hi", "p", "seedavg"}
        assert 0.0 <= m["cost"] <= 1.0 and 0.0 <= m["hindsight"] <= 1.0 and 0.0 <= m["p"] <= 1.0
        assert m["lo"] <= m["mean"] + 1e-12 and m["mean"] <= m["hi"] + 1e-12
    assert s["sp"]["miss"] == 0  # the bounds of frame() are valid
    assert 0.0 <= s["sp"]["cost"] <= 1.0 and 0.0 <= s["oracle"] <= s["sp"]["cost"]
    assert all(0.0 <= v <= 1.0 for k, v in s["context"].items() if k != "eps")
    assert s["verdict"]["status"] in {"WIN", "TIE", "LOSS"} and s["seeds_used"] == [7]


def test_boot_matches_certified(run):
    dev, test, res, s = run
    r = res["members"]["reg-pooled"]["routed"][0]
    b = C.boot_cost_diff(r, test["route_sp"].to_numpy(), test, 50, ev.BOOT_SEED)
    m = s["members"]["reg-pooled"]
    assert (m["mean"], m["lo"], m["hi"]) == pytest.approx((b["mean"], b["lo"], b["hi"]))
    assert (m["seedavg"]["lo"], m["seedavg"]["hi"]) == pytest.approx((b["lo"], b["hi"]))  # one seed: both variants agree


def test_relabel_disjoint():
    a = frame(60, 0)
    h = ev.relabel(a)
    ev.assert_disjoint(a, h)
    assert h["mat_id"].str.startswith("h").all() and (h["base_id"] == a["base_id"] + 10 ** 6).all()
    with pytest.raises(AssertionError):
        ev.assert_disjoint(a, a)


def test_missing_feature_fails():
    with pytest.raises(AssertionError, match="t_ub"):
        ev.with_signals(frame(60, 0).drop(columns=["t_ub"]), "x")
    assert set(C.features()) <= set(ev.with_signals(frame(60, 0), "x").columns)


def test_holm():
    s = {"T6": {"p_win": 0.01}, "T7": {"p_win": 0.04}}
    h = ev.holm(s)
    assert h["T6"]["reject"] and h["T7"]["reject"]
    h = ev.holm({"T6": {"p_win": 0.03}, "T7": {"p_win": 0.04}})
    assert not h["T6"]["reject"] and not h["T7"]["reject"]
    h = ev.holm({"T6": {"p_win": None}, "T7": {"p_win": 0.04}})
    assert not h["T6"]["in_family"] and h["T7"]["reject"]


def test_markdown_and_json(run):
    dev, test, res, s = run
    h = ev.holm({"T7-dev": s})
    md = ev.markdown({"T7-dev": s}, h, "dev")
    assert "| SP-C |" in md and "reg-loso" in md and "Status:" in md
    json.dumps(ev._clean({"t": s, "holm": h}), allow_nan=False)


def test_t6_dev_reassembles_folds():
    dev = ev.with_signals(frame(240, 2), "dev")
    res = ev.run_t6_dev(dev, 7, 1)
    m = res["members"]["reg-pooled"]
    own = (dev["system"] == "C-D").to_numpy()
    thr, f = C.calibrate("reg", dev[~own], 7, "pooled")
    (sc,) = f([dev[own]])
    assert np.allclose(m["score"][0][own], sc) and (m["routed"][0][own] == (sc >= thr)).all()
    assert m["thr"][0]["C-D"] == pytest.approx(thr) and np.isfinite(m["score"][0]).all()
    s = ev.summarise(res, dev, 50)
    assert s["seeds_used"] == [7] and s["n"] == len(dev) and s["verdict"]["status"] in {"WIN", "TIE", "LOSS"}
