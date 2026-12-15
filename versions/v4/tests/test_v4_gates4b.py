import numpy as np
import pandas as pd

from airoq.experiments.gates4b import coupling_share, krylov_cert, probe_ratios, sdp_cert, tier_gate
from airoq.v4.cost4 import qpe_executions


def frame():
    return pd.DataFrame({"n_sites": [4, 4, 5, 5], "critical": [1, 1, 0, 0], "E_uhf": [-10.0, -10.0, -12.0, -12.0],
                         "e_k": [-10.5, -10.1, -12.1, -12.0], "e_sdp": [-11.0, np.nan, -12.2, -13.0],
                         "uhf_flops": [1e6, 1e6, 2e6, 2e6], "sector_uhf": ["(2, 2)", "(2, 2)", "(3, 2)", "(3, 2)"],
                         "lambda1": [20.0, 20.0, 25.0, 25.0], "quantum_cost": [1e6, 2e6, 3e6, 4e6], "sdp_time": [2.0, np.nan, 3.0, 4.0]})


def test_krylov_cert():
    r = krylov_cert(frame())
    # fires where E_uhf - e_k >= 0.07 n: rows 0 (0.5 >= 0.28) only; row 1 0.1 < 0.28; rows 2, 3 below 0.35
    assert r == {"fires": 1, "coverage": 0.5, "violations": 0, "n_critical": 2}


def test_sdp_cert():
    r = sdp_cert(frame(), margin=1e-4)
    # rows with e_sdp: 0, 2, 3. gap E_uhf - (e_sdp - 1e-4 n): 1.0004, 0.2005, 1.0005; fires if <= 0.07 n: row 2 only (0.35)
    assert r["n_rows"] == 3 and r["fires"] == 1 and r["violations"] == 0
    assert np.isclose(r["coverage"], 0.5)


def test_probe_ratios_and_tiers():
    df = frame()
    r = probe_ratios(df, "P_mid")
    q = np.array([qpe_executions(20.0, 4), qpe_executions(20.0, 4), qpe_executions(25.0, 5), qpe_executions(25.0, 5)])
    assert np.isclose(r["qpe"], np.median(q / df["quantum_cost"].to_numpy()))
    assert set(r) == {"uhf", "mp2", "krylov", "sdp", "qpe"}
    assert r["uhf"] < r["mp2"] and r["uhf"] < r["krylov"] < r["sdp"]
    g = tier_gate(r)
    assert g["order"] == ["uhf", "mp2", "krylov", "sdp", "qpe"] and g["pass"] is True
    assert tier_gate({"uhf": 1.0, "mp2": 2.0, "krylov": 2.5})["pass"] is False


def test_coupling_share():
    regions = pd.DataFrame({"mat_id": ["m"] * 3, "frag_id": [0, 1, 2], "E_c": [1.0, 2.0, 3.0]})
    pairs = pd.DataFrame({"mat_id": ["m", "m"], "fi": [0, 1], "fj": [1, 2], "E_c_pair": [3.5, 4.0]})
    r = coupling_share(regions, pairs)
    # deltas: 3.5 - 3 = 0.5, 4 - 5 = -1 -> kappa 0.5, neg mass -1
    assert np.isclose(r["share"], 0.5 / 6.5) and np.isclose(r["neg_mass"], -1.0)
    assert r["n_pairs"] == 2 and np.isclose(r["kappa_sum"], 0.5) and np.isclose(r["ec_sum"], 6.0)
