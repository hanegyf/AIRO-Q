<objective>Create src/airoq/bits/vqe1.py: the variational certificate signal, the energy a shallow VQE gains over the UHF energy (a rigorous lower bound on the correlation energy).</objective>
<context>
Available, do not reimplement:
`from airo_qs.simulation.mean_field import uhf_in_sector`
`uhf_in_sector(model, sector, scfg, rng) -> {"E": float, "Ca": array, "Cb": array}`   # model has attributes .h and .U; sector = (Na, Nb)
`from airoq.bits.hva_np import run_vqe`
`run_vqe(h, U, sector, L, seed=0, maxiter=800, restarts=3, init=None, per_bond=False) -> {"E": float, "nfev": int, ...}`   # init = (Ca, Cb)
</context>
<files>src/airoq/bits/vqe1.py (create). Nothing else.</files>
<interface>
```python
from airo_qs.simulation.mean_field import uhf_in_sector
from airoq.bits.hva_np import run_vqe

def variational_gain(model, sector, E_uhf, scfg, rng, L=1, maxiter=40, restarts=1) -> dict:
    # start = uhf_in_sector(model, sector, scfg, rng)
    # res = run_vqe(model.h, model.U, sector, L, maxiter=maxiter, restarts=restarts, init=(start["Ca"], start["Cb"]))
    # return {"v_gain": max(float(E_uhf) - res["E"], 0.0), "E_vqe": res["E"], "nfev": res["nfev"]}
```
</interface>
<tests>tests/test_bits_vqe1.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_bits_vqe1.py -q</tests>
<constraints>No other imports. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 70 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
