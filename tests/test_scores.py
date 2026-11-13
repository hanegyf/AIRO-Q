import numpy as np
import pandas as pd
import pytest

from airo_qs.evaluation.protocol import Split
from airoq.suite.scores import SCORE_NAMES, is_cost_aware, score


def make_split(n=40, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "n_sites": rng.integers(3, 7, n),
        "E_c": rng.uniform(0.0, 1.0, n),
        "quantum_cost": rng.uniform(2e6, 2e7, n),
    })
    ml_s = pd.DataFrame({"p": rng.uniform(0, 1, n), "u": rng.uniform(0, 0.5, n), "e_hat": rng.uniform(0, 0.3, n)})
    ml_a = pd.DataFrame({"p": rng.uniform(0, 1, n), "u": rng.uniform(0, 0.5, n), "e_hat": rng.uniform(0, 0.3, n)})
    return Split(df=df, ml_s=ml_s, ml_a=ml_a, signals=pd.DataFrame(index=df.index), feasible=np.ones(n, bool))


def test_names_and_cost_awareness():
    assert SCORE_NAMES == ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A")
    assert [is_cost_aware(n) for n in SCORE_NAMES] == [False, False, False, True, True, True, True]


def test_formulas():
    s = make_split()
    n = s.df["n_sites"].to_numpy(float)
    c = s.df["quantum_cost"].to_numpy(float)
    expect = {
        "CU1": s.ml_s["p"].to_numpy(),
        "CU2": s.ml_a["p"].to_numpy(),
        "CU3": s.ml_a["e_hat"].to_numpy() * n,
        "CA1": s.ml_s["e_hat"].to_numpy() * n / c,
        "CA2": s.ml_a["e_hat"].to_numpy() * n / c,
        "CA3": s.ml_s["p"].to_numpy() * s.ml_s["e_hat"].to_numpy() * n / c,
        "CA3A": s.ml_a["p"].to_numpy() * s.ml_a["e_hat"].to_numpy() * n / c,
    }
    for name in SCORE_NAMES:
        out = score(name, s)
        assert isinstance(out, np.ndarray) and out.dtype == np.float64 and out.shape == (len(s.df),)
        np.testing.assert_allclose(out, expect[name], rtol=1e-12)


def test_unknown_name_raises():
    with pytest.raises(KeyError):
        score("CA99", make_split())


def test_does_not_modify_split():
    s = make_split()
    before = s.df.copy()
    score("CA2", s)
    pd.testing.assert_frame_equal(s.df, before)
