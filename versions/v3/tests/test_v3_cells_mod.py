import numpy as np

from airoq.evalx3.cells_core import REL_EPS
from airoq.evalx3.cells_mod import TIGHT_EPS, TOP_EPS, UHF_COLS, cells_s11, cells_s12, cells_s7, cells_s8, cells_x
from v3_fixture import tiny_aug


def frames():
    cfg, df = tiny_aug()
    return cfg["v3"], df, df[df.split == "test"].reset_index(drop=True)


def test_s7_s11_s12_x_only_set_options():
    v3, dev, test = frames()
    (c,) = cells_s7(dev, test, v3)
    assert (c["area"], c["targets"], c["frac_targets"], c["eps_grid"], c["eps_rel"]) == ("S7", v3["tight_errors"], v3["routed_fractions"], TIGHT_EPS, TOP_EPS)
    cs = cells_s11(dev, test, v3)
    assert [(x["name"], x["order"]) for x in cs] == [("asc", "asc"), ("desc", "desc"), ("switch", "switch")] and all(x["targets"] == v3["abs2"] for x in cs)
    cs = cells_s12(dev, test, v3)
    assert [x["name"] for x in cs] == ["noise0.25", "noise0.5", "bias0.7", "bias1.3"]
    assert [(x["fb_noise"], x["fb_scale"]) for x in cs] == [(0.25, 1.0), (0.5, 1.0), (0.0, 0.7), (0.0, 1.3)]
    cs = cells_x(dev, test, v3)
    assert [(x["name"], x["price"]) for x in cs] == [("price0.005", 0.005), ("price0.02", 0.02), ("price0.05", 0.05)] and cs[0]["area"] == "X"
    for x in cs:
        assert len(x["test"]) == len(test) and set(x["train"].split) == {"train"} and x["targets"] == v3["abs2"]


def test_s8_corrupts_only_the_uhf_columns_of_the_test_rows():
    v3, dev, test = frames()
    train = dev[dev.split == "train"]
    cs = cells_s8(dev, test, v3, 5)
    assert [x["name"] for x in cs] == ["missing", "noise0.5", "noise0.75", "noise1.0"]
    other = [c for c in test.columns if c not in UHF_COLS]
    for x in cs:
        assert x["test"][other].equals(test[other]) and x["train"].reset_index(drop=True).equals(train.reset_index(drop=True))
    for col in UHF_COLS:
        assert np.allclose(cs[0]["test"][col], train[col].median())
        d1 = cs[1]["test"][col].to_numpy(float) - test[col].to_numpy(float)
        d3 = cs[3]["test"][col].to_numpy(float) - test[col].to_numpy(float)
        sd = train[col].std()
        assert 0.3 * sd < d1.std() < 0.7 * sd and np.allclose(d3, 2.0 * d1)
    again = cells_s8(dev, test, v3, 5)[1]["test"]
    assert again.equals(cs[1]["test"]) and not cells_s8(dev, test, v3, 6)[1]["test"].equals(cs[1]["test"])

