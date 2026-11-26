import numpy as np
import pandas as pd
import pytest

from airoq.v5 import certified as C


def frame(n=60, seed=0):
    rng = np.random.default_rng(seed)
    ns = rng.integers(3, 6, n).astype(float)
    ec_site = rng.uniform(0.0, 0.15, n)
    e_uhf = -10.0 - rng.uniform(0, 1, n)
    e0 = e_uhf - ec_site * ns
    df = pd.DataFrame({"mat_id": [f"m{i // 3}" for i in range(n)], "frag_id": np.arange(n), "base_id": np.arange(n) // 6,
                       "system": np.where(np.arange(n) % 2 == 0, "A-B", "C-D"), "split": np.array(["train", "val", "test"])[np.arange(n) % 3],
                       "n_sites": ns, "E_uhf": e_uhf, "E_ed": e0, "E_c": ec_site * ns, "E_c_site": ec_site, "critical": (ec_site > 0.07).astype(int),
                       "quantum_cost": rng.uniform(1, 5, n), "e_k": e0 + rng.uniform(0, 0.5, n), "gap_sec": rng.uniform(0, 1, n),
                       "e_sec": e0 - rng.uniform(0, 0.05, n) * ns, "sec_status": "optimal", "e_sdp": e0 - 0.1 * ns, "sdp_status": "optimal"})
    return df


def test_signals_certificates_are_safe():
    d = C.add_v5_signals(frame())
    assert (d["ub_site"] >= d["E_c_site"] - 1e-12).all()
    assert not (d["critical"].astype(bool) & ~d["route_sp"]).any()
    assert np.allclose(d["e_best"], np.maximum(d["e_sec"], d["e_sdp"]))


def test_signals_missing_or_bad_bounds_never_certify():
    df = frame()
    df.loc[0, "sec_status"] = "optimal_inaccurate"
    df.loc[0, "sdp_status"] = "infeasible"
    df = df.drop(columns=[])
    d = C.add_v5_signals(df)
    assert np.isinf(d.loc[0, "ub_site"]) and not d.loc[0, "cert"] and d.loc[0, "route_sp"]
    d2 = C.add_v5_signals(frame().drop(columns=["e_sec", "sec_status"]))
    assert np.allclose(d2["e_best"], d2["e_sdp"])


def test_kcert_forces_route():
    df = frame()
    df.loc[1, "e_k"] = df.loc[1, "E_uhf"] - 0.5 * df.loc[1, "n_sites"]  # lb_site = 0.5 > TAU
    df.loc[1, "e_sec"] = df.loc[1, "E_uhf"] - 0.01 * df.loc[1, "n_sites"]  # would certify safe
    d = C.add_v5_signals(df)
    assert d.loc[1, "kcert"] and d.loc[1, "route_sp"]


def test_thr_and_outcome():
    df = frame()
    s = df["E_c_site"].to_numpy()
    thr = C.thr_zero_miss(s, df["critical"].to_numpy())
    r = s >= thr
    o = C.outcome(r, df)
    assert o["miss"] == 0 and o["max_miss"] == 0.0 and o["miss_energy"] == 0.0
    assert o["cost"] == pytest.approx(df["quantum_cost"][r].sum() / df["quantum_cost"].sum())
    assert C.thr_zero_miss(s, np.zeros(len(s))) == np.inf
    o2 = C.outcome(np.zeros(len(s), bool), df)
    assert o2["miss"] == int(df["critical"].sum()) and o2["cost"] == 0.0
    assert o2["max_miss"] == pytest.approx(df.loc[df["critical"] == 1, "E_c_site"].max())


def test_hindsight_and_matched():
    df = frame()
    s = df["E_c_site"].to_numpy()
    assert C.hindsight_cost(s, df) == pytest.approx(C.outcome(s >= s[df["critical"] == 1].min(), df)["cost"])
    assert C.matched_cost(s, df, 1e9) == 0.0
    assert C.matched_cost(s, df, 0.0) == pytest.approx(C.outcome(s > 0, df)["cost"])
    x = C.matched_cost(df["E_c"].to_numpy() / df["quantum_cost"].to_numpy(), df, 0.01)
    assert 0.0 <= x <= 1.0


def test_boot_diff_sign_and_zero():
    df = frame()
    a = np.ones(len(df), bool)
    b = df["critical"].astype(bool).to_numpy()
    r = C.boot_cost_diff(a, b, df, 200, 1)
    assert r["mean"] > 0 and r["lo"] > 0 and r["lo"] <= r["mean"] <= r["hi"]
    z = C.boot_cost_diff(b, b, df, 50, 1)
    assert z["mean"] == 0 and z["lo"] == 0 and z["hi"] == 0


def test_fit_and_calibrate():
    df = C.add_v5_signals(frame(240, 3))
    for kind in C.KINDS:
        (s,) = C.fit_score(kind, df[df["split"] == "train"], [df], 7)
        assert s.shape == (len(df),) and np.isfinite(s).all()
        for mode in ("pooled", "loso"):
            thr, f = C.calibrate(kind, df, 7, mode)
            (st,) = f([df])
            assert np.isfinite(thr) and st.shape == (len(df),)
    thr_p, f_p = C.calibrate("reg", df, 7, "pooled")
    (sv,) = C.fit_score("reg", df[df["split"] == "train"], [df[df["split"] == "val"]], 7)
    v = df[df["split"] == "val"]
    assert thr_p == pytest.approx(sv[v["critical"].to_numpy(bool)].min())


def test_features_include_bounds():
    f = C.features()
    assert len(f) == len(set(f)) and "ub_site" in f and "quantum_cost" in f and "m_mp2" in f


def test_verdict_rules():
    sp = {"miss": 0}
    assert C.verdict({"miss": 1}, {})["status"] == "LOSS"
    assert C.verdict(sp, {"a": {"miss_all_seeds": 3, "lo": -1, "hi": -0.5}})["status"] == "WIN"
    assert C.verdict(sp, {"a": {"miss_all_seeds": 0, "lo": 0.01, "hi": 0.02}})["status"] == "WIN"
    assert C.verdict(sp, {"a": {"miss_all_seeds": 0, "lo": -0.01, "hi": 0.02}})["status"] == "TIE"
    v = C.verdict(sp, {"a": {"miss_all_seeds": 0, "lo": -0.03, "hi": -0.01}, "b": {"miss_all_seeds": 2, "lo": 1, "hi": 2}})
    assert v["status"] == "LOSS" and v["safe"] == ["a"]
