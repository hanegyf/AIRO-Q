import numpy as np
import yaml

from airoq.v4.soft import ecdf_apply, o1_scores, soft_matrix

CANDS = yaml.safe_load(open("versions/v3/configs/v3_candidates.yaml"))["candidates"]


def test_ecdf_apply():
    ref = np.array([3.0, 1.0, 2.0, 2.0])
    assert np.allclose(ecdf_apply(ref, np.array([0.5, 1.0, 2.0, 2.5, 9.0])), [0.0, 0.25, 0.75, 0.75, 1.0])
    assert np.allclose(ecdf_apply(ref, np.array([-np.inf, np.inf, np.nan])), [0.0, 1.0, 0.0])
    assert np.allclose(ecdf_apply(np.array([1.0, -np.inf, np.inf]), np.array([1.0])), [1.0])


def test_soft_matrix_columns_follow_names():
    rng = np.random.default_rng(0)
    ref = {k: rng.normal(size=200) for k in ("r", "q", "i")}
    sig = {k: rng.normal(size=50) for k in ("r", "q", "i")}
    cand = CANDS["F0"]
    X = soft_matrix(cand, ref, sig)
    assert X.shape == (50, len(cand["names"]))
    for j, b in enumerate(cand["names"]):
        assert np.allclose(X[:, j], ecdf_apply(ref[cand["bits"][b]["signal"]], sig[cand["bits"][b]["signal"]]))


def test_o1_scores_monotone_in_primary_signal():
    rng = np.random.default_rng(1)
    ref = {k: rng.normal(size=300) for k in ("r", "q", "i")}
    sig = {k: rng.normal(size=80) for k in ("r", "q", "i")}
    s0 = o1_scores(CANDS["F0"], ref, sig)
    up = dict(sig, r=sig["r"] + 0.5)
    s1 = o1_scores(CANDS["F0"], ref, up)
    assert s0.shape == (80,) and np.all(s0 >= 0) and np.all(s1 >= s0 - 1e-12) and np.any(s1 > s0)
