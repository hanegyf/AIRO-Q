import numpy as np
import yaml

from airoq.evalx.matched import decisions_from_thresholds, tune_score_router
from airoq.evalx3.prep import prepare3
from airoq.evalx3.routers import SCORE_ROUTERS, UHF_FREE, feedback_g, run_routers
from airoq.feedback.stream import material_groups, route_stream, stream_order
from airoq.spv3.formula import truth_table
from airoq.spv3.tune import charge, decide, tune
from v3_fixture import tiny_aug

EPS = [0.004, 0.01, 0.03]
PICK = ("F0", "F1", "F14", "H15", "CA-MAT", "F13", "CA-ACQ")


def setup():
    cfg, df = tiny_aug()
    tr, va, te = (df[df.split == s].reset_index(drop=True) for s in ("train", "val", "test"))
    prep = prepare3(tr, va, te, cfg, 3)
    allc = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]
    cands = {k: allc[k] for k in PICK}
    tts = {k: truth_table(c["tree"], c["names"]) for k, c in cands.items()}
    order = stream_order(len(material_groups(prep["test"]["mat_id"])), 3)
    return cfg, prep, cands, tts, order


def test_static_and_feedback_routers_without_prices():
    cfg, prep, cands, tts, order = setup()
    V, T = prep["val"], prep["test"]
    out = run_routers(prep, cands, tts, EPS, 0.035, order)
    N = len(T["cost"])
    for name in SCORE_ROUTERS + ("CA6+", "F0", "F1", "F14", "H15", "CA-MAT"):
        Z, extra = out[name]
        assert Z.shape == (3, N) and Z.dtype == bool and extra is None
    for name in ("CA5H-F", "CA5H+-F", "CA6+-F", "CA6", "CA6-F", "F0-F", "H15-F", "CA-MAT-F", "F14-F"):
        assert out[name][0].shape == (3, N)
    assert "CU1-F" not in out and "Oracle-F" not in out and "CA-CONF-F" not in out and "CAS-F" in out and "F13" not in out and "CA-ACQ" not in out
    thr = tune_score_router(V["scores"]["CA5H+"], V["err_w"], V["cost"], EPS)
    assert np.array_equal(out["CA5H+"][0], decisions_from_thresholds(T["scores"]["CA5H+"], thr))
    t1 = tune(cands["F1"], tts["F1"], V["sig"], V["err_w"], V["cost"], EPS)
    assert np.array_equal(out["F1"][0][1], decide(cands["F1"], tts["F1"], T["sig"], t1[1]))
    assert np.allclose(feedback_g(cands["F14"], T), T["sig"]["m"] * T["cost"])
    assert np.allclose(feedback_g(cands["H15"], T), T["g"]["CA5H+"]) and np.allclose(feedback_g(cands["F0"], T), T["g"]["CA5H"])
    groups = material_groups(T["mat_id"])
    thr_f = np.where(np.isfinite(thr), thr, 1.001 * V["scores"]["CA5H+"].max())
    st = T["scores"]["CA5H+"]
    want = route_stream(lambda idx, lam: st[idx] >= thr_f[1] * lam, T["g"]["CA5H+"], T["e_c"], T["n_sites"], groups, order, EPS[1],
                        0.035, 20.0 * V["g"]["CA5H+"].mean())
    assert np.array_equal(out["CA5H+-F"][0][1], want)


def test_feedback_labels_can_be_replaced():
    cfg, prep, cands, tts, order = setup()
    a = run_routers(prep, {}, {}, EPS, 0.035, order)
    b = run_routers(prep, {}, {}, EPS, 0.035, order, fb=prep["test"]["e_c"] * 3.0)
    assert np.array_equal(a["CA5H"][0], b["CA5H"][0])
    assert not np.array_equal(a["CA5H-F"][0], b["CA5H-F"][0])


def test_prices_charge_uhf_readers_and_lazy_candidates():
    cfg, prep, cands, tts, order = setup()
    V, T = prep["val"], prep["test"]
    price = {"val": {"uhf": 0.02 * V["cost"]}, "test": {"uhf": 0.02 * T["cost"]}}
    out = run_routers(prep, cands, tts, EPS, 0.035, order, price=price)
    assert not any(k.endswith("-F") for k in out)
    for name in UHF_FREE + ("Oracle",):
        assert out[name][1] is None
    for name in ("CA5H+", "CA2", "F0", "H15"):
        assert np.allclose(out[name][1], np.tile(price["test"]["uhf"], (3, 1)))
    t = tune(cands["F13"], tts["F13"], V["sig"], V["err_w"], V["cost"], EPS, price=price["val"])
    assert np.array_equal(out["F13"][0][2], decide(cands["F13"], tts["F13"], T["sig"], t[2]))
    assert np.allclose(out["F13"][1][2], charge(cands["F13"], tts["F13"], T["sig"], t[2], price["test"]))
    assert out["CA-ACQ"][1].shape == (3, len(T["cost"]))

