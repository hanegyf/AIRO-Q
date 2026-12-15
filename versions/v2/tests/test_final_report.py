import json

import numpy as np
import pytest

from airoq.evalx.criteria import REL_TARGETS, mean_costs, strongest
from airoq.evalx.matched import decisions_from_thresholds
from airoq.experiments.final_report import check_complete, evaluate, load_all, main, to_markdown
from airoq.experiments.run_eval import save_run

NAMES = (("SP-F", 0.1), ("SP", 0.12), ("ABL-mono", 0.12), ("CA2", 0.3), ("CA6", 0.25), ("CA6-F", 0.25), ("CA1-F", 0.5), ("CU1", 0.9))
SETTINGS = ("indist", "loso_Fe-Al", "loso_Ni-Co", "shift_temperature", "shift_vacancy")


def make_run(seed, n=260):
    rng = np.random.default_rng(seed)
    e_c = rng.gamma(1.0, 0.25, n)
    n_sites = rng.integers(3, 7, n).astype(float)
    cost = rng.uniform(2.0, 20.0, n)
    Z = {}
    for name, noise in NAMES:
        s = e_c * rng.uniform(1 - noise, 1 + noise, n) / (cost if name != "CU1" else 1.0)
        Z[name] = decisions_from_thresholds(s, np.quantile(s, np.linspace(1.0, 0.0, 15)))
    return {"Z": Z, "e_c": e_c, "n_sites": n_sites, "cost": cost, "base_id": rng.integers(0, 30, n).astype(str)}


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    d = tmp_path_factory.mktemp("runs")
    for j, s in enumerate(SETTINGS):
        for seed in (20261007, 20261008):
            save_run(make_run(100 * j + seed % 10), d / f"{s}__{seed}.npz", {"test": "t.csv", "sha256": "h1", "n_test": "260", "commit": "c1"})
    return d


def test_load_all(folder):
    R = load_all(folder)
    assert set(R) == set(SETTINGS)
    assert all(len(v) == 2 for v in R.values())
    assert set(R["indist"][0]["Z"]) == {n for n, _ in NAMES}


def test_evaluate(folder):
    R = load_all(folder)
    rep = evaluate(R, n_boot=20)
    mc = mean_costs(R["indist"])
    assert rep["sp"] == "SP-F" and rep["ml_star"] == strongest(mc, "CA") and rep["cu_star"] == "CU1"
    assert set(rep["table_indist"]) == {n for n, _ in NAMES}
    np.testing.assert_allclose(rep["table_indist"]["CA2"], mc["CA2"])
    assert len(rep["table_loso"]["SP-F"]) == 3
    lo = np.mean([mean_costs(R[k], REL_TARGETS)["CA2"] for k in ("loso_Fe-Al", "loso_Ni-Co")], axis=0)
    np.testing.assert_allclose(rep["table_loso"]["CA2"], lo)
    assert set(rep["table_shift"]) == {"shift_temperature", "shift_vacancy"}
    for key in ("criterion_1", "criterion_2"):
        assert isinstance(rep[key]["pass"], bool)
    c3 = rep["criterion_3"]
    assert set(c3) == {"pass", "loso", "shift_temperature", "shift_vacancy"}
    assert c3["pass"] == (c3["loso"]["pass"] and c3["shift_temperature"]["pass"] and c3["shift_vacancy"]["pass"])
    assert c3["loso"]["wins"] + c3["loso"]["losses"] <= 6
    assert set(rep["ablation"]) == {"ABL-mono", "CA6", "CA6-F", "SP"}
    for v in rep["ablation"].values():
        assert set(v) == {"cost", "criterion_1", "criterion_2"}
    assert set(rep["sp_vs_cu"]) == {"criterion_1", "criterion_2"}
    json.dumps(rep)


def test_markdown_and_main(folder, tmp_path):
    md = to_markdown(evaluate(load_all(folder), n_boot=10))
    for text in ("Criterion 1", "Criterion 2", "Criterion 3", "ML*", "SP-F", "CU1", "| router |"):
        assert text in md
    main(["--dir", str(folder), "--out-json", str(tmp_path / "r.json"), "--out-md", str(tmp_path / "r.md"), "--n-boot", "10",
          "--n-settings", "5", "--n-seeds", "2"])
    with pytest.raises(ValueError):
        main(["--dir", str(folder), "--out-json", str(tmp_path / "x.json"), "--out-md", str(tmp_path / "x.md"), "--n-boot", "10"])
    assert json.load(open(tmp_path / "r.json"))["sp"] == "SP-F"
    assert "Criterion 1" in open(tmp_path / "r.md").read()


def test_check_complete(folder):
    R = load_all(folder)
    check_complete(R, n_settings=5, n_seeds=2)
    with pytest.raises(ValueError):
        check_complete(R, n_settings=13, n_seeds=2)
    with pytest.raises(ValueError):
        check_complete(R, n_settings=5, n_seeds=5)
    bad = {k: [dict(r) for r in v] for k, v in R.items()}
    bad["indist"][0]["meta"] = {"sha256": "other"}
    with pytest.raises(ValueError):
        check_complete(bad, n_settings=5, n_seeds=2)


def test_feedback_comparator_and_loso_composition(folder):
    from airoq.evalx.criteria import paired_rel
    R = load_all(folder)
    rep = evaluate(R, n_boot=20)
    mc = mean_costs(R["indist"])
    fb = min((n for n in mc if n.startswith("CA") and n.endswith("-F")), key=lambda n: float(np.mean(mc[n])))
    assert rep["fb_star"] == fb
    assert set(rep["criterion_3_vs_fb"]) == {"pass", "loso", "shift_temperature", "shift_vacancy"}
    assert set(rep["sp_vs_fb"]) == {"criterion_1", "criterion_2"}
    assert rep["meta"] == {"test": "t.csv", "sha256": "h1", "n_test": "260", "commit": "c1"}
    ml = rep["ml_star"]
    rel = np.mean([paired_rel(R[k], "SP-F", ml, REL_TARGETS, 20) for k in ("loso_Fe-Al", "loso_Ni-Co")], axis=0)
    np.testing.assert_allclose(rep["criterion_3"]["loso"]["mean"], rel.mean(axis=0))
    md = to_markdown(rep)
    for text in ("Attribution", rep["fb_star"], "sha256", "h1", "c1"):
        assert text in md
