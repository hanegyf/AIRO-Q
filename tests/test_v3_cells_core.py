import math

import numpy as np

from airoq.evalx3.cells_core import REL_EPS, cell, cells_group_out, cells_s1, cells_s15, cells_s2, cells_s5, cells_s6, rel_targets, split2
from v3_fixture import tiny_aug

KEYS = {"area", "name", "train", "val", "test", "targets", "offset", "order", "fb_scale", "fb_noise", "price", "eps_grid", "eps_rel", "frac_targets"}


def frames():
    cfg, df = tiny_aug()
    return cfg["v3"], df, df[df.split == "test"]


def test_cell_defaults_and_overrides():
    v3, dev, test = frames()
    tr, va = split2(dev)
    assert set(tr.split) == {"train"} and set(va.split) == {"val"}
    c = cell("S1", "core", tr.iloc[5:], va, test, [0.01])
    assert set(c) == KEYS
    assert (c["offset"], c["order"], c["fb_scale"], c["fb_noise"], c["price"], c["eps_grid"], c["eps_rel"], c["frac_targets"]) == (0.0, "random", 1.0, 0.0, None, None, None, [])
    assert list(c["train"].index[:3]) == [0, 1, 2] and list(c["test"].index[:2]) == [0, 1]
    assert cell("X", "p", tr, va, test, [0.01], price=0.02, order="asc")["price"] == 0.02
    e0 = test.E_c.sum() / test.n_sites.sum()
    assert np.allclose(rel_targets(test, [0.1, 0.4]), [0.1 * e0, 0.4 * e0])


def test_s1_and_s2():
    v3, dev, test = frames()
    (c,) = cells_s1(dev, test, v3)
    assert (c["area"], c["name"], c["targets"]) == ("S1", "core", v3["abs_targets"]) and len(c["test"]) == len(test)
    cs = cells_s2(dev, test, v3, 7)
    assert [x["name"] for x in cs] == ["frac0.01", "frac0.03", "frac0.1", "frac0.3", "frac1.0"]
    nb_tr = dev[dev.split == "train"].base_id.nunique()
    prev = set()
    for f, x in zip(v3["label_fractions"], cs):
        b = set(x["train"].base_id)
        assert len(b) == max(2, math.ceil(f * nb_tr)) and prev <= b and x["targets"] == v3["abs2"]
        assert x["val"].base_id.nunique() >= 2 and len(x["test"]) == len(test)
        prev = b
    assert {tuple(sorted(set(x["train"].base_id))) for x in cells_s2(dev, test, v3, 8)} != {tuple(sorted(set(x["train"].base_id))) for x in cs}


def test_group_out_cells():
    v3, dev, test = frames()
    cs = cells_group_out("S3", "system", dev, test, v3)
    assert [x["name"] for x in cs] == sorted(test.system.unique())
    for x in cs:
        assert x["area"] == "S3" and set(x["test"].system) == {x["name"]}
        assert x["name"] not in set(x["train"].system) | set(x["val"].system)
        assert np.allclose(x["targets"], rel_targets(x["test"], v3["rel_targets"])) and x["eps_rel"] == REL_EPS
    assert all(x["area"] == "S4" for x in cells_group_out("S4", "prototype", dev, test, v3))


def test_shift_size_and_single_system_cells():
    v3, dev, test = frames()
    (c,) = cells_s6(dev, test.assign(T=1300.0, vac_frac=0.05), v3)
    assert c["train"]["T"].max() <= 600 and c["train"].vac_frac.max() <= 0.02 and c["val"]["T"].max() <= 600
    assert c["test"]["T"].min() >= 1200 and c["test"].vac_frac.min() >= 0.04 and c["eps_rel"] == REL_EPS
    assert c["test"]["T"].max() <= 1500 and c["test"].vac_frac.max() <= 0.06
    wide = test.assign(vac_frac=np.where(np.arange(len(test)) % 2 == 0, 0.07, 0.05), T=1300.0)
    assert len(cells_s6(dev, wide, v3)[0]["test"]) == (len(test) + 1) // 2 * 0 + int((np.arange(len(test)) % 2 == 1).sum())
    big = test.assign(n_sites=np.where(np.arange(len(test)) % 2 == 0, 7, test.n_sites))
    (c,) = cells_s5(dev, big, v3)
    assert c["test"].n_sites.min() >= 7 and set(c["train"].split) == {"train"} and c["area"] == "S5"
    cs = cells_s15(dev, test, v3)
    assert [x["name"] for x in cs] == [s for s in ("Ni-Co", "Ti-V") if (test.system == s).any()]
    for x in cs:
        assert set(x["train"].system) <= {x["name"]} and set(x["val"].system) <= {x["name"]} and set(x["test"].system) == {x["name"]}

