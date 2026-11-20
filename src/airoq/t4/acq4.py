import numpy as np

from airoq.t4.charges import READS, TIERS
from airoq.v4.ml4 import fit_predict_plus4
from airoq.v4.mlk import cost_at_error

T_SDP = {3: 1.504, 4: 0.675, 5: 7.108, 6: 42.021}  # frozen median SDP wall seconds by n (D42)
UHF_FREE = ("CU1", "CU2", "CU3", "CA1", "CA3", "CAS", "Oracle")  # routers that read no tier
FREE4 = ["kf_c", "rmax_c", "kf_j", "rmax_j"]  # Hamiltonian-only features, no tier needed
TIER_FEATS = {"krylov": ["k_gain", "k_sigma2", "k6", "lb", "lb_raw"], "sdp": ["ub7", "ub", "mid", "ub_raw", "mid_raw"], "qpe": ["p0", "gap_clip"]}
TIERS_ACQ = ["krylov", "sdp", "qpe"]

def t4_signals(df):
    n = df["n_sites"].to_numpy(float)
    c = df["quantum_cost"].to_numpy(float)
    lb = np.clip(df["E_uhf"].to_numpy(float) - df["e_k"].to_numpy(float), 0, None) / c  # Krylov lower bound on E_c per cost (O6)
    ub = np.clip(df["E_uhf"].to_numpy(float) - df["e_sdp"].to_numpy(float), 0, None) / c  # SDP upper bound on E_c per cost (O7)
    return df.assign(k6=(df["E_uhf"] - df["e_k"]) / (0.07 * n),
        ub7=(df["E_uhf"] - df["e_sdp"] + 1e-4 * n) / (0.07 * n), sdp_time=df["n_sites"].map(T_SDP).astype(float),
        lb=lb, ub=ub, mid=(lb + ub) / 2, lb_raw=lb * c, ub_raw=ub * c, mid_raw=(lb + ub) * c / 2)

def reads_of(name) -> list:
    base = name[:-2] if name.endswith("-F") else name
    if base in READS:
        return list(READS[base])
    elif base in UHF_FREE:
        return []
    else:
        return ["uhf", "mp2"]

def acq_select(train, val, test, seed, charges_val, n_jobs=1, cache=None) -> tuple:
    if cache is None:
        cache = {}

    def fit(tiers):
        if tuple(tiers) in cache:
            return cache[tuple(tiers)]
        feats4 = FREE4 + [f for t in tiers for f in TIER_FEATS[t]]
        result = fit_predict_plus4(train, val, test, seed, n_jobs, feats4=feats4)
        cache[tuple(tiers)] = result
        return result

    cv = val["quantum_cost"].to_numpy(float)

    def vc(tiers):
        return cost_at_error(fit(tiers)["val"] / cv, val["E_c"], val["n_sites"], val["quantum_cost"], 0.010)

    acquired = []
    for t in TIERS_ACQ:
        gain = vc(acquired) - vc(acquired + [t])
        charge = charges_val[t].sum() / cv.sum()
        if gain > charge:
            acquired = acquired + [t]

    p = fit(acquired)
    return acquired, p["val"] / cv, p["test"] / test["quantum_cost"].to_numpy(float)