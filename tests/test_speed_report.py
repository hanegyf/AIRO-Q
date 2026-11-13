import copy
import json

import numpy as np
import pytest

from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airoq.experiments.speed_report import EPS_INDEX, MODELS_READ, aggregate, physics_decisions, seed_measures, to_markdown


@pytest.fixture(scope="module")
def measures():
    cfg = copy.deepcopy(load_config())
    cfg["ml"]["n_estimators"] = 20
    df = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
    tr = df[df["split"] == "train"].sample(1500, random_state=0).reset_index(drop=True)
    va = df[df["split"] == "val"].sample(600, random_state=0).reset_index(drop=True)
    te = df[df["split"] == "test"].sample(500, random_state=0).reset_index(drop=True)
    return seed_measures(tr, va, te, cfg, seed=3, ml_name="CA5H", n_jobs=4, n_boot=20)


def test_constants():
    assert EPS_INDEX == (3, 5, 8, 10)
    assert MODELS_READ["SP"] == ("hgb", "rf_all") and MODELS_READ["CA5H"] == ("hgb",) and MODELS_READ["PHYS"] == ()
    assert MODELS_READ["CA6"] == ("hgb", "rf_all") and MODELS_READ["CU1"] == ("rf_struct",) and MODELS_READ["CA2"] == ("rf_all",)


def test_physics_decisions():
    rng = np.random.default_rng(0)
    e = rng.gamma(1.0, 0.2, 300)
    iv, cv = e * rng.uniform(0.5, 1.5, 300), e * rng.uniform(0.2, 1.8, 300)
    Z = physics_decisions(iv, cv, e / 1200.0, np.ones(300), iv, cv, [0.0, 0.01, 9.0])
    assert Z.dtype == bool and Z.shape == (3, 300)
    assert Z[0].all() and not Z[2].any()
    assert (e[~Z[1]] / 1200.0).sum() <= 0.01 + 1e-12


def test_seed_measures(measures):
    m = measures
    assert set(m) == {"reads", "time", "subsets", "costs"}
    assert len(m["reads"]) == 4
    for row in m["reads"]:
        assert set(row) == {"eps", "routed_fraction", "read_all", "lazy", "order", "ml_reads", "quantum_ideal", "quantum_realistic",
                            "break_even_ideal", "break_even_realistic"}
        assert row["read_all"] == 3 and 1.0 <= row["lazy"] <= 3.0 and row["ml_reads"] == 1
        assert np.isclose(row["quantum_realistic"], 6 * row["quantum_ideal"])
    assert set(m["time"]) == {"hgb", "rf_all", "rf_struct", "lookup_sp", "threshold", "per_router"}
    assert set(m["time"]["per_router"]) >= {"SP", "SP-F", "CA5H", "PHYS"}
    assert m["time"]["per_router"]["SP"] >= m["time"]["per_router"]["CA5H"] > m["time"]["per_router"]["PHYS"] >= 0.0
    assert list(m["subsets"])[0] == "all" and len(m["subsets"]) == 6
    for s in m["subsets"].values():
        assert set(s) == {"n", "SP", "SP-F", "ML", "PHYS", "diff_mean", "diff_lo", "diff_hi"}
        assert len(s["SP"]) == 2 and s["diff_lo"] <= s["diff_mean"] <= s["diff_hi"]
    assert set(m["costs"]) == {"SP", "SP-F", "ML", "PHYS"} and len(m["costs"]["PHYS"]) == 4
    json.dumps(m)


def test_aggregate_and_markdown(measures):
    agg = aggregate([measures, measures], "CA5H")
    assert agg["ml_star"] == "CA5H" and agg["n_seeds"] == 2
    assert np.isclose(agg["reads"][0]["lazy"], measures["reads"][0]["lazy"])
    assert set(agg["verdicts"]) == {"B1 reads (lazy classical)", "B2 reads (quantum, realistic)", "B3 wall clock"}
    assert all(v in ("lower", "equal", "higher") for v in agg["verdicts"].values())
    md = to_markdown(agg)
    for text in ("Part B", "Part C", "reads per region", "break-even", "wall clock", "C4 hardest circuits", "PHYS"):
        assert text in md
