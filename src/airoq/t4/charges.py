import numpy as np

from airoq.v4.cost4 import PRICE_PAIRS, cpu_dollars, krylov_core_s, mp2_core_s, qpe_executions, uhf_core_s

TIERS = ["uhf", "mp2", "krylov", "sdp", "qpe"]
READS = {"CAS": [], "CU1": [], "CA5H+": ["uhf", "mp2"], "CA6+": ["uhf", "mp2"], "CA5H+4": ["uhf", "mp2", "krylov", "qpe"],
         "CA6+4": ["uhf", "mp2", "krylov", "qpe"], "CA-ALL4": ["uhf", "mp2", "krylov", "sdp", "qpe"],
         "T4a": ["uhf", "mp2", "krylov"], "T4b": ["uhf", "mp2", "sdp"], "T4c": ["uhf", "mp2", "krylov", "sdp"],
         "B0": ["uhf", "krylov"], "B1": ["uhf", "sdp"], "B2": ["uhf", "krylov", "sdp"], "B6": ["uhf", "mp2", "sdp"], "B7": ["uhf", "mp2", "sdp"]}

def sectors(df):
    # parse sector_uhf strings "(a, b)" into two int arrays Na, Nb: s.strip("()").split(",")
    sector_uhf = df["sector_uhf"].to_numpy()
    Na, Nb = [], []
    for s in sector_uhf:
        a, b = s.strip("()").split(",")
        Na.append(int(a))
        Nb.append(int(b))
    return np.array(Na), np.array(Nb)

def tier_charges(df, price) -> dict:
    # p_c, p_q = PRICE_PAIRS[price]; n = df["n_sites"].to_numpy(float); Na, Nb = sectors(df)
    # return {"uhf": cpu_dollars(uhf_core_s(df["uhf_flops"].to_numpy(float)), p_c) / p_q,
    #         "mp2": cpu_dollars(mp2_core_s(n, Na, Nb), p_c) / p_q, "krylov": cpu_dollars(krylov_core_s(n, Na, Nb), p_c) / p_q,
    #         "sdp": cpu_dollars(df["sdp_time"].to_numpy(float), p_c) / p_q, "qpe": np.asarray(qpe_executions(df["lambda1"].to_numpy(float), n), float)}
    p_c, p_q = PRICE_PAIRS[price]
    n = df["n_sites"].to_numpy(float)
    Na, Nb = sectors(df)
    return {"uhf": cpu_dollars(uhf_core_s(df["uhf_flops"].to_numpy(float)), p_c) / p_q,
            "mp2": cpu_dollars(mp2_core_s(n, Na, Nb), p_c) / p_q,
            "krylov": cpu_dollars(krylov_core_s(n, Na, Nb), p_c) / p_q,
            "sdp": cpu_dollars(df["sdp_time"].to_numpy(float), p_c) / p_q,
            "qpe": np.asarray(qpe_executions(df["lambda1"].to_numpy(float), n), float)}

def charge_matrix(tiers, charges, K) -> np.ndarray:
    # N = len(next(iter(charges.values()))); row = np.zeros(N); for t in tiers: row = row + charges[t]
    # return np.tile(row, (K, 1))
    N = len(next(iter(charges.values())))
    row = np.zeros(N)
    for t in tiers:
        row = row + charges[t]
    return np.tile(row, (K, 1))