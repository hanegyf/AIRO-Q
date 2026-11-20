import numpy as np
import pandas as pd

from airoq.t4.charges import READS, TIERS, charge_matrix, tier_charges
from airoq.v4.cost4 import PRICE_PAIRS, cpu_dollars, krylov_core_s, mp2_core_s, qpe_executions, uhf_core_s


def frame():
    return pd.DataFrame({"n_sites": [4, 5], "sector_uhf": ["(2, 2)", "(3, 2)"], "uhf_flops": [1e6, 2e6], "lambda1": [20.0, 25.0],
                         "quantum_cost": [1e6, 2e6], "sdp_time": [2.0, 3.0]})


def test_tier_charges_in_execution_units():
    df = frame()
    ch = tier_charges(df, "P_mid")
    p_c, p_q = PRICE_PAIRS["P_mid"]
    assert TIERS == ["uhf", "mp2", "krylov", "sdp", "qpe"] and set(ch) == set(TIERS)
    assert np.allclose(ch["uhf"], cpu_dollars(uhf_core_s(np.array([1e6, 2e6])), p_c) / p_q)
    assert np.allclose(ch["mp2"], cpu_dollars(mp2_core_s(np.array([4, 5]), np.array([2, 3]), np.array([2, 2])), p_c) / p_q)
    assert np.allclose(ch["krylov"], cpu_dollars(krylov_core_s(np.array([4, 5]), np.array([2, 3]), np.array([2, 2])), p_c) / p_q)
    assert np.allclose(ch["sdp"], cpu_dollars(np.array([2.0, 3.0]), p_c) / p_q)
    assert np.allclose(ch["qpe"], qpe_executions(np.array([20.0, 25.0]), np.array([4, 5])))


def test_reads_and_charge_matrix():
    assert READS["CAS"] == [] and READS["CA5H+"] == ["uhf", "mp2"]
    assert READS["CA5H+4"] == ["uhf", "mp2", "krylov", "qpe"] and READS["CA-ALL4"] == TIERS
    ch = tier_charges(frame(), "P_hi")
    M = charge_matrix(["uhf", "qpe"], ch, 3)
    assert M.shape == (3, 2) and np.allclose(M[0], ch["uhf"] + ch["qpe"]) and np.allclose(M[2], M[0])
    assert np.allclose(charge_matrix([], ch, 2), 0.0)


def test_reads_of_bound_programs():
    from airoq.t4.charges import READS
    assert READS["B0"] == ["uhf", "krylov"] and READS["B1"] == ["uhf", "sdp"] and READS["B2"] == ["uhf", "krylov", "sdp"]
    assert READS["B6"] == ["uhf", "mp2", "sdp"] and READS["B7"] == ["uhf", "mp2", "sdp"]
