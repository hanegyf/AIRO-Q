import numpy as np

from airoq.v4.cost4 import PRICE_PAIRS, cpu_dollars, krylov_core_s, mp2_core_s, probe_cost_ratio, qpe_executions, uhf_core_s


def krylov_cert(df):
    n = df["n_sites"]
    fires = (df["E_uhf"] - df["e_k"]) >= 0.07 * n
    crit = df["critical"] == 1
    return {"fires": int(fires.sum()), "coverage": float((fires & crit).sum() / crit.sum()), "violations": int((fires & ~crit).sum()), "n_critical": int(crit.sum())}


def sdp_cert(df, margin=1e-4):
    d = df[df["e_sdp"].notna()]
    n = d["n_sites"]
    fires = (d["E_uhf"] - (d["e_sdp"] - margin * n)) <= 0.07 * n
    non = d["critical"] == 0
    return {"n_rows": int(len(d)), "fires": int(fires.sum()), "coverage": float((fires & non).sum() / max(int(non.sum()), 1)), "violations": int((fires & ~non).sum())}


def sectors(df):
    parts = [s.strip("()").split(",") for s in df["sector_uhf"]]
    na = np.array([int(p[0]) for p in parts])
    nb = np.array([int(p[1]) for p in parts])
    return na, nb


def probe_ratios(df, price="P_mid"):
    p_c, p_q = PRICE_PAIRS[price]
    n = df["n_sites"].to_numpy(float)
    na, nb = sectors(df)
    full = df["quantum_cost"].to_numpy(float)
    uhf = cpu_dollars(uhf_core_s(df["uhf_flops"].to_numpy(float)), p_c)
    sdp_time = df["sdp_time"].to_numpy(float)
    lam = df["lambda1"].to_numpy(float)
    cost = {"uhf": uhf, "mp2": uhf + cpu_dollars(mp2_core_s(n, na, nb), p_c),
            "krylov": uhf + cpu_dollars(krylov_core_s(n, na, nb), p_c),
            "sdp": uhf + cpu_dollars(sdp_time, p_c), "qpe": uhf + qpe_executions(lam, n) * p_q}
    return {k: float(np.nanmedian(probe_cost_ratio(v, full, p_q))) for k, v in cost.items()}


def tier_gate(ratios):
    order = [k for k in ["uhf", "mp2", "krylov", "sdp", "qpe"] if k in ratios]
    ok = any(ratios[b] >= 3 * ratios[a] for a, b in zip(order, order[1:]))
    return {"order": order, "pass": bool(ok)}


def coupling_share(regions, pairs):
    ec = regions.set_index(["mat_id", "frag_id"])["E_c"]
    ei = ec.loc[list(zip(pairs["mat_id"], pairs["fi"]))].to_numpy()
    ej = ec.loc[list(zip(pairs["mat_id"], pairs["fj"]))].to_numpy()
    delta = pairs["E_c_pair"].to_numpy() - ei - ej
    kappa = np.clip(delta, 0, None)
    return {"share": float(kappa.sum() / (ec.sum() + kappa.sum())), "neg_mass": float(np.clip(delta, None, 0).sum()),
            "n_pairs": int(len(pairs)), "kappa_sum": float(kappa.sum()), "ec_sum": float(ec.sum())}
