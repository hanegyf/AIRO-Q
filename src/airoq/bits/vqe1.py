from airo_qs.simulation.mean_field import uhf_in_sector
from airoq.bits.hva_np import run_vqe

def variational_gain(model, sector, E_uhf, scfg, rng, L=1, maxiter=40, restarts=1, start=None):
    # start is None: behave exactly as now (call uhf_in_sector with rng, use its "Ca" and "Cb").
    # start is a tuple (Ca, Cb): do NOT call uhf_in_sector and do NOT touch rng; pass init=(Ca, Cb) to run_vqe.
    if start is None:
        start = uhf_in_sector(model, sector, scfg, rng)
        init = (start["Ca"], start["Cb"])
    else:
        init = start
    res = run_vqe(model.h, model.U, sector, L, maxiter=maxiter, restarts=restarts, init=init)
    return {"v_gain": max(float(E_uhf) - res["E"], 0.0), "E_vqe": res["E"], "nfev": res["nfev"]}
