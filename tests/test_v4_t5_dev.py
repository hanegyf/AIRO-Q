import numpy as np
import pandas as pd

from airoq.experiments.t5_dev import part_graph, run_seed5


def data(n_bases=60):
    r = pd.read_csv("data/processed/dataset_v4_c4dev.csv.gz")
    r = r[r["base_id"].isin(np.unique(r["base_id"])[:n_bases])].reset_index(drop=True)
    p = pd.read_csv("data/v4/pairs_v4_c4dev.csv.gz")
    return r, p[p["mat_id"].isin(set(r["mat_id"]))].reset_index(drop=True)


def test_part_graph_keeps_pairs_inside_the_part():
    r, p = data(20)
    part = r[r["split"] == "train"].reset_index(drop=True)
    g = part_graph(part, p)
    assert set(g) == {"ii", "jj", "kappa", "nb"}
    assert len(g["ii"]) == len(g["jj"]) == len(g["kappa"]) > 0
    assert g["ii"].max() < len(part) and len(g["nb"]) == len(part) and (g["kappa"] >= 0).all()


def test_run_seed5_routers_and_costs():
    r, p = data(60)
    res = run_seed5(r, p, 20261007)
    assert res["seed"] == 20261007 and len(res["targets"]) == 3
    for name in ("CA5H+", "CA-NB4", "O4-nb", "O4-cl", "Oracle"):
        c = np.asarray(res["costs"][name])
        assert c.shape == (3,) and np.all((c >= 0) & (c <= 1.0)), name
    assert np.mean(res["costs"]["Oracle"]) <= np.mean(res["costs"]["CA5H+"]) + 1e-9
