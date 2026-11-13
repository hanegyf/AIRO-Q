import copy
import json

import numpy as np
import pytest

from airo_qs.config import ROOT, load_config
from airo_qs.data.dataset import load_dataset
from airoq.experiments.speed_report import (EPS_INDEX, LABELS, MODELS_READ, SOLVER_REFERENCE, aggregate, lazy_stack_reads, model_size,
                                            n_signals, physics_decisions, seed_measures, to_markdown)


@pytest.fixture(scope="module")
def measures():
    cfg = copy.deepcopy(load_config())
    cfg["ml"]["n_estimators"] = 20
    df = load_dataset(ROOT / "data" / "processed" / "dataset_default.csv.gz")
    tr = df[df["split"] == "train"].sample(1500, random_state=0).reset_index(drop=True)
    va = df[df["split"] == "val"].sample(600, random_state=0).reset_index(drop=True)
    te = df[df["split"] == "test"].sample(500, random_state=0).reset_index(drop=True)
    return seed_measures(tr, va, te, cfg, seed=3, ml_name="CA6", cu_name="CU3", n_jobs=4, n_boot=20)


def test_constants_and_helpers():
    assert EPS_INDEX == (3, 5, 8, 10) and LABELS == ("SP", "SP-F", "ML", "CU", "PHYS")
    assert MODELS_READ["SP"] == ("hgb", "rf_all") and MODELS_READ["CA5H"] == ("hgb",) and MODELS_READ["PHYS"] == ()
    assert MODELS_READ["CA5R"] == ("rf_direct",) and MODELS_READ["CU1"] == ("rf_struct",)
    assert np.isclose(SOLVER_REFERENCE["cheap_solver"], 354.0 / 15816) and np.isclose(SOLVER_REFERENCE["exact_solver"], 110.0 / 15816)
    assert n_signals("SP") == 3 and n_signals("SP-F") == 3 and n_signals("CA6-F") == 3 and n_signals("PHYS") == 2 and n_signals("CA5H") == 1
    assert model_size("SP") == {"tuned_parameters": 4, "trees": 1200} and model_size("SP-F") == {"tuned_parameters": 5, "trees": 1200}
    assert model_size("CA6") == {"tuned_parameters": 4, "trees": 1200} and model_size("CA5H-F") == {"tuned_parameters": 2, "trees": 600}
    assert model_size("PHYS") == {"tuned_parameters": 2, "trees": 0} and model_size("CA5R") == {"tuned_parameters": 1, "trees": 300}
    assert model_size("CU1") == {"tuned_parameters": 1, "trees": 600}


def test_lazy_stack_reads():
    terms = np.array([[5.0, 1.0, 1.0], [1.0, 1.0, 1.0], [1.0, 3.0, 0.0], [2.0, 1.5, 1.0]])
    bounds = np.array([6.0, 3.0, 1.0])
    # threshold 4: row 0 decided after 1 read (5 >= 4); row 1: 1 + 3 + 1 = 5 could reach, after 2 reads 2 + 1 < 4 decided;
    # row 2: after 2 reads 4 >= 4 decided; row 3: after 2 reads 3.5, 3.5 + 1 >= 4 undecided, 3 reads
    assert np.isclose(lazy_stack_reads(terms, bounds, 4.0), (1 + 2 + 2 + 3) / 4)
    assert lazy_stack_reads(terms, bounds, 100.0) == 0.0 or lazy_stack_reads(terms, bounds, 100.0) == 1.0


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
    assert set(m) == {"reads", "time", "size", "subsets", "boot", "costs"}
    assert len(m["reads"]) == 4
    for row in m["reads"]:
        assert set(row) == {"eps", "order", "routers"} and set(row["routers"]) == set(LABELS)
        for label, r in row["routers"].items():
            assert set(r) == {"routed_fraction", "signals", "classical", "quantum_ideal", "quantum_realistic", "break_even_ideal", "break_even_realistic"}
            assert 0.0 <= r["classical"] <= r["signals"]
            assert np.isclose(r["quantum_realistic"], 2 * r["signals"] * r["quantum_ideal"])
        assert row["routers"]["SP"]["signals"] == 3 and row["routers"]["ML"]["signals"] == 3 and row["routers"]["CU"]["signals"] == 1
        assert row["routers"]["CU"]["classical"] == 1.0 and 1.0 <= row["routers"]["PHYS"]["classical"] <= 2.0
        assert 1.0 <= row["routers"]["ML"]["classical"] <= 3.0
    assert set(m["time"]) == {"hgb", "rf_all", "rf_struct", "rf_direct", "lookup_sp", "threshold", "per_router", "solver_reference"}
    assert m["time"]["per_router"]["SP"] >= m["time"]["per_router"]["CA5H"] > m["time"]["per_router"]["PHYS"] >= 0.0
    assert set(m["size"]) == set(LABELS)
    assert list(m["subsets"])[0] == "all" and len(m["subsets"]) == 6
    for label, s in m["subsets"].items():
        assert set(s) == {"n", "routers"} and {"SP", "SP-F", "CA6", "CU3", "PHYS", "CA5H", "CU1"} <= set(s["routers"])
        assert m["boot"][label].shape == (20,)
    assert set(m["costs"]) == set(LABELS) and len(m["costs"]["PHYS"]) == 4


def test_aggregate_and_markdown(measures):
    other = copy.deepcopy(measures)
    other["boot"] = {k: v + 0.1 for k, v in measures["boot"].items()}
    agg = aggregate([measures, other], "CA6", "CU3")
    assert agg["ml_star"] == "CA6" and agg["cu_star"] == "CU3" and agg["n_seeds"] == 2 and "boot" not in agg
    json.dumps(agg)
    r0 = agg["reads"][0]["routers"]["SP"]
    assert np.isclose(r0["classical"], measures["reads"][0]["routers"]["SP"]["classical"])
    d = (measures["boot"]["all"] + other["boot"]["all"]) / 2      # seed-averaged replicates, then percentiles
    s = agg["subsets"]["all"]
    assert np.isclose(s["diff_mean"], np.nanmean(d)) and np.isclose(s["diff_lo"], np.nanpercentile(d, 2.5)) and np.isclose(s["diff_hi"], np.nanpercentile(d, 97.5))
    assert set(agg["verdicts"]) == {"B1 classical reads", "B2 quantum reads", "B3 wall clock"}
    assert all(v in ("lower", "equal", "higher") for v in agg["verdicts"].values())
    md = to_markdown(agg)
    for text in ("Part B", "Part C", "reads per region", "break-even", "wall clock", "C4 hardest circuits", "PHYS", "coherent access",
                 "cheap solver", "tuned parameters", "model-eV per atom"):
        assert text in md
