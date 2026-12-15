import numpy as np
import yaml

from airoq.evalx3.cells_core import cells_group_out, cells_s1
from airoq.evalx3.cells_mod import cells_s12, cells_x
from airoq.evalx3.prep import prepare3
from airoq.evalx3.routers import run_routers
from airoq.evalx3.run_cell import aggregate, eps_values, make_order, run_cell
from airoq.feedback.stream import material_groups, stream_order
from airoq.spv3.formula import truth_table
from v3_fixture import tiny_aug

PICK = ("F0", "H15", "F13")


def setup():
    cfg, df = tiny_aug()
    allc = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]
    cands = {k: allc[k] for k in PICK}
    tts = {k: truth_table(c["tree"], c["names"]) for k, c in cands.items()}
    return cfg, df, df[df.split == "test"].reset_index(drop=True), cands, tts


def test_eps_values_and_orders():
    cfg, df, test, _, _ = setup()
    (c,) = cells_s1(df, test, cfg["v3"])
    assert eps_values(c, cfg) == sorted(cfg["experiments"]["eps_grid"])
    g = cells_group_out("S3", "system", df, test, cfg["v3"])[0]
    e0v = g["val"].E_c.sum() / g["val"].n_sites.sum()
    want = sorted(set(cfg["experiments"]["eps_grid"]) | {f * e0v for f in g["eps_rel"]})
    assert np.allclose(eps_values(g, cfg), want)
    mats = np.array(["a", "a", "b", "c", "c", "d"])
    e = np.array([1.0, 1.0, 5.0, 0.1, 0.1, 3.0])
    n = np.ones(6)
    sysm = np.array(["X", "X", "Y", "X", "X", "Y"])
    assert list(make_order(mats, e, n, sysm, "asc", 0)) == [2, 0, 3, 1] and list(make_order(mats, e, n, sysm, "desc", 0)) == [1, 3, 0, 2]
    assert sorted(make_order(mats, e, n, sysm, "switch", 0)[:2]) == [0, 2] and sorted(make_order(mats, e, n, sysm, "switch", 0)[2:]) == [1, 3]
    assert list(make_order(mats, e, n, sysm, "random", 4)) == list(stream_order(4, 4))


def test_aggregate_sums():
    Z = np.array([[True, False, True, False], [False, False, False, True]])
    extra = np.array([[0.5, 0.5, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]])
    e, c = np.array([1.0, 2.0, 3.0, 4.0]), np.array([10.0, 20.0, 30.0, 40.0])
    a = aggregate(Z, extra, e, c, np.array([0, 0, 1, 1]), 2, np.array([0, 1, 1, 1]), 2)
    assert a["err"].tolist() == [[2.0, 4.0], [3.0, 3.0]] and a["cost"].tolist() == [[11.0, 30.0], [0.0, 41.0]]
    assert a["cnt"].tolist() == [[1.0, 1.0], [0.0, 1.0]] and a["berr"].tolist() == [[0.0, 6.0], [1.0, 5.0]]
    assert a["bcost"].tolist() == [[10.5, 30.5], [0.0, 41.0]]
    assert aggregate(Z, None, e, c, np.array([0, 0, 1, 1]), 2, np.array([0, 1, 1, 1]), 2)["cost"].tolist() == [[10.0, 30.0], [0.0, 40.0]]


def test_run_cell_matches_a_direct_run_of_the_routers():
    cfg, df, test, cands, tts = setup()
    (c,) = cells_s1(df, test, cfg["v3"])
    res = run_cell(c, cfg, cands, tts, 3)
    prep = prepare3(c["train"], c["val"], c["test"], cfg, 3)
    T = prep["test"]
    eps = eps_values(c, cfg)
    order = stream_order(len(material_groups(T["mat_id"])), 3)
    direct = run_routers(prep, cands, tts, eps, cfg["v3"]["eta"], order)
    names = list(res["routers"])
    assert set(direct) | {"CA4"} == set(names) and "F13" not in names
    R, K, G = res["err"].shape
    assert (R, K, G) == (len(names), len(eps), test.base_id.nunique()) and res["berr"].shape[:2] == (R, K)
    for name in ("CA5H+", "F0", "H15-F", "Oracle"):
        Z = direct[name][0]
        r = names.index(name)
        assert np.allclose(res["err"][r].sum(axis=1), (~Z) @ T["e_c"], rtol=1e-5) and np.allclose(res["cost"][r].sum(axis=1), Z @ T["cost"], rtol=1e-5)
        assert np.allclose(res["cnt"][r].sum(axis=1), Z.sum(axis=1)) and np.allclose(res["berr"][r].sum(axis=1), res["err"][r].sum(axis=1), rtol=1e-5)
    assert np.isclose(res["atoms"].sum(), T["n_sites"].sum()) and np.isclose(res["cost_tot"].sum(), T["cost"].sum(), rtol=1e-6)
    assert np.isclose(res["e_tot"].sum(), T["e_c"].sum()) and res["nreg"].sum() == len(test) and np.isclose(res["batoms"].sum(), T["n_sites"].sum())
    assert np.isclose(res["bcost_tot"].sum(), T["cost"].sum(), rtol=1e-6) and np.allclose(res["bcost"].sum(axis=2), res["cost"].sum(axis=2), rtol=1e-5)
    assert (res["area"], res["name"], res["seed"], res["offset"]) == ("S1", "core", 3, 0.0) and list(res["targets"]) == cfg["v3"]["abs_targets"]
    assert len(res["base_ids"]) == G and list(res["eps"]) == eps
    assert res["err_min"] == float(np.minimum(T["e_c"], 0.0).sum() / T["n_sites"].sum())
    kept = run_cell(c, cfg, cands, tts, 3, keep=["CA5H+", "F0"])
    assert list(kept["routers"]) == ["CA5H+", "F0"] and np.allclose(kept["err"][1], res["err"][names.index("F0")])


def test_prices_and_feedback_noise_reach_the_routers():
    cfg, df, test, cands, tts = setup()
    x = cells_x(df, test, cfg["v3"])[1]
    res = run_cell(x, cfg, cands, tts, 3)
    names = list(res["routers"])
    assert "F13" in names and "CA4" not in names and not any(n.endswith("-F") for n in names)
    r, o = names.index("CA5H+"), names.index("CAS")
    full = res["cost_tot"].sum() * 0.02
    (plain,) = cells_s1(df, test, cfg["v3"])
    free = run_cell(plain, cfg, {}, {}, 3, keep=["CA5H+", "CAS"])
    assert np.allclose(res["cost"][r].sum(axis=1), free["cost"][0].sum(axis=1) + full, rtol=1e-5)
    assert np.allclose(res["cost"][o].sum(axis=1), free["cost"][1].sum(axis=1), rtol=1e-5)
    a = run_cell(plain, cfg, {}, {}, 3, keep=["CA5H-F"])
    b = run_cell(cells_s12(df, test, cfg["v3"])[1], cfg, {}, {}, 3, keep=["CA5H-F"])
    assert not np.allclose(a["err"], b["err"])

