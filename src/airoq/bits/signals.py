from airo_qs.simulation.mean_field import uhf_ground, occupied_orbitals
from airoq.bits.anderson import skip_upper_bound
from airoq.bits.mp2 import mp2_correlation
from airoq.bits.uhfmult import multiplicity
from airoq.bits.vqe1 import variational_gain

def region_signals(model, scfg, rng_uhf, rng_extra, vqe_layers=(1,)) -> dict:
    u = uhf_ground(model, scfg, rng_uhf)
    Na, Nb = u["sector"]
    out = {"E_uhf_rerun": u["E"],
           "t_ub": skip_upper_bound(u["E"], model.h, model.U, model.N_el),
           "m_mp2": mp2_correlation(model.h, model.U, u["Pa"], u["Pb"], Na, Nb)}
    g = multiplicity(model.h, model.U, Na, Nb, rng_extra, n_guess=8)
    out["g_count"] = int(g["n_distinct"])
    out["g_spread"] = float(g["spread"])
    start = (occupied_orbitals(u["Pa"], Na), occupied_orbitals(u["Pb"], Nb))
    for L in vqe_layers:
        v = variational_gain(model, u["sector"], u["E"], scfg, rng_extra, L=L, maxiter=40 if L == 1 else 200, restarts=1 if L == 1 else 3, start=start)
        out[f"v_gain{L}"] = float(v["v_gain"])
        out[f"v_nfev{L}"] = int(v["nfev"])
    return out
