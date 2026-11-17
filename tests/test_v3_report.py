import json

import numpy as np
import pytest

from airoq.experiments.report_v3 import COMBINE, SUITE, final_report, incomplete, load_dir, missing_suite, select, to_markdown

CANDS = {"F1": {"class": "sp", "names": ["A", "B"]}, "F2": {"class": "sp", "names": ["A", "B", "C"]}, "H1": {"class": "hybrid", "names": ["A", "B"]},
         "CA-MAT": {"class": "ml", "names": ["A", "S", "X", "Y"]}}
NAMES = ["Oracle", "CU3", "CA5H", "CA-MAT", "F1", "F2", "H1"]


def fake(area, name, seed, qual, G=30, K=8):
    rng = np.random.default_rng([seed, len(name)])
    atoms, e_tot, cost_tot, nreg = rng.integers(20, 40, G).astype(float), rng.uniform(0.5, 1.5, G), rng.uniform(5, 9, G), rng.integers(4, 9, G)
    lv = np.linspace(0.95, 0.05, K)[:, None]
    noise = rng.normal(0, 0.01, (K, G))
    err = np.array([(1 - lv) * e_tot + 0 * noise for _ in NAMES])
    cost = np.array([np.clip(lv ** 1.5 + qual[n] * lv * (1 - lv) + noise * (n != "Oracle"), 0, None) * cost_tot for n in NAMES])
    return {"area": area, "name": name, "seed": seed, "commit": "abc", "data_sha": "123", "routers": np.array(NAMES), "err": err.astype(np.float32),
            "cost": cost.astype(np.float32), "cnt": np.array([lv * nreg for _ in NAMES], np.float32), "atoms": atoms, "e_tot": e_tot, "cost_tot": cost_tot,
            "nreg": nreg, "offset": 0.0, "targets": np.array([0.01, 0.02]), "frac_targets": np.array([]), "eps": np.linspace(0.05, 0.001, K)}


GOOD = {"Oracle": 0.0, "CU3": 0.30, "CA5H": 0.10, "CA-MAT": 0.04, "F1": 0.05, "F2": 0.09, "H1": 0.2}
BAD = {"Oracle": 0.0, "CU3": 0.30, "CA5H": 0.10, "CA-MAT": 0.04, "F1": 0.15, "F2": 0.13, "H1": 0.1}


def write(tmp_path):
    for area, cells, qual in (("S1", ["core"], BAD), ("S2", ["frac0.01", "frac0.03", "frac0.1", "frac0.3", "frac1.0"], GOOD), ("S3", ["Ni-Al", "Ti-V"], GOOD)):
        for c in cells:
            for seed in (1, 2):
                np.savez_compressed(tmp_path / f"{area}__{c}__{seed}.npz", **fake(area, c, seed, qual))
    return tmp_path


def test_load_dir_groups_cells_and_adds_the_low_label_area(tmp_path):
    data = load_dir(write(tmp_path))
    assert sorted(data) == ["S1", "S2", "S2-low", "S3"] and sorted(data["S2-low"]) == ["frac0.01", "frac0.03", "frac0.1"]
    assert [r["seed"] for r in data["S3"]["Ti-V"]] == [1, 2] and data["S1"]["core"][0]["routers"] == NAMES
    assert COMBINE == {"S3": "mean", "S4": "mean"}


def test_select_and_final_report(tmp_path):
    data = load_dir(write(tmp_path))
    champs = select(data, CANDS)
    assert champs["S2"] == {"sp": "F1", "hybrid": "H1"} and champs["S1"] == {"sp": "F2", "hybrid": "H1"} and set(champs) == set(data)
    rep = final_report(data, champs, CANDS, n_boot=300, boot_seed=1)
    assert rep["commit"] == "abc" and rep["data_sha"] == "123" and set(rep["areas"]) == set(data)
    s2 = rep["areas"]["S2"]["sp"]
    assert (s2["champion"], s2["ml_star"], s2["status"]) == ("F1", "CA5H", "WIN") and s2["p_holm"] <= 0.05 and s2["verdict"]["points"] == 10
    assert rep["areas"]["S3"]["sp"]["verdict"]["points"] == 2 and rep["areas"]["S2-low"]["sp"]["verdict"]["points"] == 6
    assert rep["areas"]["S1"]["sp"]["status"] == "LOSS" and rep["areas"]["S1"]["sp"]["p_holm"] is None
    assert rep["areas"]["S2"]["hybrid"]["status"] == "LOSS" and rep["areas"]["S1"]["hybrid"]["status"] in ("TIE", "LOSS", "WIN")
    json.dumps(rep)
    miss = missing_suite(data)
    assert ("S1", "core", 1, "CA5H+") in miss and ("S1", "core", 1, "CA4") in miss and not any(m[3] == "CA5H" for m in miss) and not any(m[0] == "S2-low" for m in miss)
    assert "CA-MAT" in SUITE and "CA6" in SUITE and len(SUITE) == 17 and ("S1", "core", 1, "CAS-F") in miss and not any(m[3] == "CA-CONF-F" for m in miss)
    assert incomplete(data, champs, n_seeds=2) == [] and len(incomplete(data, champs)) == 8
    fewer = {a: c for a, c in data.items() if a != "S3"}
    assert incomplete(fewer, champs, 2) == ["area S3 has no result files"] and incomplete(data, {a: c for a, c in champs.items() if a != "S1"}, 2) == ["area S1 has no champions"]
    with pytest.raises(RuntimeError):
        final_report(data, champs, CANDS, 50, 1, require_suite=True)
    mixed = {a: {c: [dict(r) for r in rs] for c, rs in cells.items()} for a, cells in data.items()}
    mixed["S1"]["core"][0]["commit"] = "zzz"
    with pytest.raises(RuntimeError):
        final_report(mixed, champs, CANDS, n_boot=50, boot_seed=1)
    md = to_markdown(rep)
    assert "| S2 | sp | F1 | CA5H |" in md and "WIN" in md and "LOSS" in md and md.count("\n| S") >= 8

