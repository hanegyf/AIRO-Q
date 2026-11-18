import numpy as np

from airoq.v4.mlk import cost_at_error, forward_select, primitive_inputs
from v4_small import small_dev


def test_primitive_inputs_exclude_scores_and_labels():
    df = small_dev(10)
    p = primitive_inputs(df)
    assert "quantum_cost" in p and "m_mp2" in p and "kf_c" in p
    for bad in ("E_c", "E_ed", "E_c_site", "critical", "split", "base_id", "mat_id", "E_c_raw", "sector_ed", "ed_time"):
        assert bad not in p
    assert len(p) == len(set(p))


def test_cost_at_error_matches_oracle_ordering():
    rng = np.random.default_rng(0)
    e = rng.uniform(0, 1, 500)
    c = rng.uniform(1, 2, 500)
    n = np.full(500, 4.0)
    perfect = cost_at_error(e / c, e, n, c, 0.02)
    noisy = cost_at_error(rng.random(500), e, n, c, 0.02)
    assert 0 < perfect < noisy <= 1.0
    assert cost_at_error(e / c, e, n, c, -1.0) == 1.0


def test_forward_select_greedy_path():
    df = small_dev(70)
    tr, va = df[df["split"] == "train"], df[df["split"] == "val"]
    cands = ["quantum_cost", "m_mp2", "U_mean", "t_mean", "kf_c", "p0"]
    path = forward_select(tr, va, cands, k_max=3, seed=20261007, target=0.010)
    assert [len(p["feats"]) for p in path] == [1, 2, 3]
    assert path[0]["feats"][0] in cands and len(set(path[2]["feats"])) == 3
    assert path[1]["feats"][:1] == path[0]["feats"] and path[2]["feats"][:2] == path[1]["feats"]
    assert all(0 < p["val_cost"] <= 1.0 for p in path)
