import numpy as np
import pandas as pd

from airoq.experiments.gates4a import SIGNALS_A, gate_signals, ml_star_predict, run_gates_a


def small():
    df = pd.read_csv("data/processed/dataset_default_aug.csv.gz")
    keep = df["base_id"].isin(np.unique(df["base_id"])[:90])
    df = df[keep].reset_index(drop=True)
    rng = np.random.default_rng(0)
    c = df["quantum_cost"].to_numpy(float)
    df["kf_c"] = df["E_c"] / c + 1e-9 * rng.normal(size=len(df))
    for col in ("rmax_c", "kf_j", "rmax_j", "p0", "k_sigma2"):
        df[col] = rng.random(len(df))
    df["gap_sec"] = rng.uniform(0.01, 2.0, len(df))
    df["e_k"] = df["E_uhf"] - rng.uniform(0.0, 0.5, len(df))
    return df


def test_signals_a():
    assert SIGNALS_A == ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2", "fe"]
    df = small()
    g = gate_signals(df)
    assert np.allclose(g["gap_clip"], np.maximum(df["gap_sec"], 0.07 * df["n_sites"]))
    assert np.allclose(g["k_gain"], df["E_uhf"] - df["e_k"])


def test_ml_star_predicts_well():
    df = small()
    tr, va = df[df["split"] == "train"], df[df["split"] == "val"]
    p = ml_star_predict(tr, va, 20261007)
    assert p.shape == (len(va),) and (p > 0).all()
    assert np.corrcoef(p, va["E_c"])[0, 1] > 0.8


def test_run_gates_a_structure_and_rule():
    out = run_gates_a(small(), seed=20261007, n_boot=50)
    rows = {r["signal"]: r for r in out["delta_i"]}
    assert list(rows) == SIGNALS_A
    assert rows["kf_c"]["delta_i"] > 0.3
    big = lambda names: any(abs(rows[s]["delta_i"]) >= 0.10 for s in names)
    assert out["gate_dI"] == {"O3": big(["kf_c", "rmax_c", "kf_j", "rmax_j"]), "O5": big(["p0", "gap_clip"]),
                              "O6": big(["k_gain"]), "O11": big(["fe"])}
    assert out["gate_dI"]["O3"] is True
    assert out["n_val"] == int((small()["split"] == "val").sum()) and out["seed"] == 20261007
