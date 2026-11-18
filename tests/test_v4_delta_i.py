import numpy as np
import pandas as pd

from airoq.v4.delta_i import delta_i, partial_spearman


def test_partial_spearman_removes_the_control():
    rng = np.random.default_rng(0)
    z = rng.normal(size=4000)
    x = z + 0.01 * rng.normal(size=4000)
    y = z + rng.normal(size=4000)
    assert abs(partial_spearman(x, y, z)) < 0.1
    assert partial_spearman(x, y, rng.normal(size=4000)) > 0.5


def test_partial_spearman_detects_new_information():
    rng = np.random.default_rng(1)
    z = rng.normal(size=3000)
    s = rng.normal(size=3000)
    y = z + s
    assert partial_spearman(s, y, z) > 0.6
    assert partial_spearman(-s, y, z) < -0.6
    assert partial_spearman(np.ones(3000), y, z) == 0.0


def test_delta_i_table_and_cluster_bootstrap():
    rng = np.random.default_rng(2)
    n = 1200
    df = pd.DataFrame({"base_id": np.repeat(np.arange(120), 10), "z": rng.normal(size=n), "s": rng.normal(size=n)})
    df["noise"] = rng.normal(size=n)
    df["res"] = 0.5 * df["s"] + rng.normal(size=n)
    df.loc[3, "noise"] = np.nan
    out = delta_i(df, ["s", "noise"], "res", "z", n_boot=200, seed=778)
    assert [r["signal"] for r in out] == ["s", "noise"]
    assert out[0]["lo"] < out[0]["delta_i"] < out[0]["hi"] and out[0]["delta_i"] > 0.3
    assert out[1]["n"] == n - 1 and out[1]["lo"] < 0 < out[1]["hi"]
    assert out == delta_i(df, ["s", "noise"], "res", "z", n_boot=200, seed=778)
