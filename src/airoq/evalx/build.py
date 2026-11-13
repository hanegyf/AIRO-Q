from airo_qs.evaluation.protocol import fit_ml, make_split
from airoq.suite.scores import SCORE_NAMES, score
from airoq.suite.direct import fit_direct, predict_energy, direct_score
import numpy as np

ROUTER_SCORES = ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A", "CA5H", "CA5R", "Oracle")

def prepare(train, val, test, cfg, seed, n_jobs=1):
    m_s, m_a = fit_ml(train, cfg, seed, n_jobs=n_jobs)
    hgb = fit_direct(train, "hgb", seed, n_jobs); rf = fit_direct(train, "rf", seed, n_jobs)

    out = {}
    for key, part in (("val", val), ("test", test)):
        S = make_split(part, m_s, m_a)
        n = part["n_sites"].values.astype(np.float64)
        c = part["quantum_cost"].values
        e_c = part["E_c"].values.astype(np.float64)

        gs = S.ml_s["e_hat"].values * n
        ga = S.ml_a["e_hat"].values * n

        scores = {name: score(name, S) for name in SCORE_NAMES}
        scores["CA5H"] = direct_score(hgb, part)
        scores["CA5R"] = direct_score(rf, part)
        scores["Oracle"] = e_c / c

        g = {"CU1": gs, "CA1": gs, "CA3": gs, "CU2": ga, "CU3": ga, "CA2": ga, "CA3A": ga,
             "CA5H": predict_energy(hgb, part), "CA5R": predict_energy(rf, part)}

        out[key] = {"scores": scores, "g": g, "i": (part["spin_contamination"].values * n / c),
                    "e_c": e_c, "n_sites": n, "cost": c,
                    "err_w": e_c / n.sum(), "mat_id": part["mat_id"].values,
                    "base_id": part["base_id"].values, "system": part["system"].values}

    return out