import json

import numpy as np

from airoq.evalx3.cells_core import REL_EPS
from airoq.evalx3.cells_hw import cells_s13, cells_s14, cells_s9, with_gain
from airoq.hw.hw_model import attach_hw_columns
from airoq.hw.noise_model import identity_coefficient_from_row, quantum_region_error
from v3_fixture import tiny_aug

FIT = json.load(open("versions/v3/configs/v3_hw_fit.json"))


def frames():
    cfg, df = tiny_aug()
    df = df.assign(v_gain3=0.5 * df.E_c)
    return cfg["v3"], df, df[df.split == "test"].reset_index(drop=True)


def test_with_gain_replaces_the_label_by_the_error_removed_by_routing():
    v3, dev, test = frames()
    out, res = with_gain(test, 1e-4, FIT, 2.0)
    h = attach_hw_columns(test, FIT, 3)
    cI = identity_coefficient_from_row(test.n_sites, test.chi_mean, test.U_mean, 2.0)
    want = quantum_region_error(test.E_ed, test.E_c, cI, h.n_cx, 1e-4, 0.5)
    ok = test.E_c.to_numpy() > 1e-9
    assert np.allclose(res[ok], np.asarray(want)[ok])
    assert np.allclose(out.E_c, test.E_c.to_numpy() - res) and list(out.columns) == list(test.columns)
    out0, res0 = with_gain(test, 0.0, FIT, 2.0)
    assert np.allclose(res0, 0.5 * test.E_c)


def test_s9_cells():
    v3, dev, test = frames()
    cs = cells_s9(dev, test, v3, FIT, 2.0)
    assert [x["name"] for x in cs] == ["p0.0", "p1e-05", "p0.0001", "p0.001"]
    e0 = test.E_c.sum() / test.n_sites.sum()
    for p, x in zip(v3["p2q"], cs):
        _, res = with_gain(test, p, FIT, 2.0)
        assert abs(x["offset"] - res.sum() / test.n_sites.sum()) < 1e-12
        assert np.allclose(x["targets"], [t * e0 for t in v3["s9_targets"]]) and x["eps_rel"] == REL_EPS
        assert abs(x["offset"] + x["test"].E_c.sum() / test.n_sites.sum() - e0) < 1e-12
        tr, _ = with_gain(dev[dev.split == "train"], p, FIT, 2.0)
        assert np.allclose(x["train"].E_c, tr.E_c)


def test_s13_changes_only_the_test_cost():
    v3, dev, test = frames()
    (c,) = cells_s13(dev, test, v3, FIT)
    raw = test.shots_per_eval * attach_hw_columns(test, FIT, 3)["depth"]
    want = raw * (test.quantum_cost.sum() / raw.sum())
    assert np.allclose(c["test"].quantum_cost, want) and c["targets"] == v3["abs_targets"] and c["name"] == "depthnorm"
    assert np.isclose(c["test"].quantum_cost.sum(), test.quantum_cost.sum())
    assert np.allclose(c["train"].quantum_cost, dev[dev.split == "train"].quantum_cost)
    assert c["test"].drop(columns="quantum_cost").equals(test.drop(columns="quantum_cost"))


def test_s14_zeroes_the_label_of_regions_that_cannot_be_routed():
    v3, dev, test = frames()
    cs = cells_s14(dev, test, v3, FIT)
    assert [x["name"] for x in cs] == ["q8", "q10", "d0.5", "d0.75"]
    e0 = test.E_c.sum() / test.n_sites.sum()
    depth_tr = attach_hw_columns(dev[dev.split == "train"], FIT, 3)["depth"]
    masks = [test.q <= 8, test.q <= 10, attach_hw_columns(test, FIT, 3)["depth"] <= depth_tr.quantile(0.5), attach_hw_columns(test, FIT, 3)["depth"] <= depth_tr.quantile(0.75)]
    for ok, x in zip(masks, cs):
        ok = np.asarray(ok)
        assert np.allclose(x["test"].E_c, np.where(ok, test.E_c, 0.0))
        off = test.E_c[~ok].sum() / test.n_sites.sum()
        assert abs(x["offset"] - off) < 1e-12 and np.allclose(x["targets"], [off + f * (e0 - off) for f in v3["s14_fracs"]])
        assert x["eps_rel"] == REL_EPS
    for x in cs[:2]:
        assert (x["train"].E_c[x["train"].q > 10] == 0).all()

