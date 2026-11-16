from airo_qs.simulation.mean_field import uhf_in_sector
from airoq.bits.hva_np import run_vqe

def variational_gain(model, sector, E_uhf, scfg, rng, L=1, maxiter=40, restarts=1):
    start = uhf_in_sector(model, sector, scfg, rng)
    res = run_vqe(model.h, model.U, sector, L, maxiter=maxiter, restarts=restarts, init=(start["Ca"], start["Cb"]))
    return {"v_gain": max(float(E_uhf) - res["E"], 0.0), "E_vqe": res["E"], "nfev": res["nfev"]}