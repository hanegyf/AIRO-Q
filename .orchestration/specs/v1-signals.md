<objective>Create src/airoq/bits/signals.py: compute all new per-region signals from one fragment model by calling existing functions.</objective>
<context>
Available, do not reimplement (all exist and are tested):
`from airo_qs.simulation.mean_field import uhf_ground`
`uhf_ground(model, scfg, rng) -> {"E": float, "sector": (Na, Nb), "Pa": array, "Pb": array, ...}`   # model has .h, .U, .N_el
`from airo_qs.simulation.mean_field import occupied_orbitals`   `occupied_orbitals(P, k) -> array (n, k)`
`from airoq.bits.anderson import skip_upper_bound`      `skip_upper_bound(E_uhf, h, U, N_el) -> float`
`from airoq.bits.mp2 import mp2_correlation`            `mp2_correlation(h, U, Pa, Pb, Na, Nb) -> float`
`from airoq.bits.uhfmult import multiplicity`           `multiplicity(h, U, Na, Nb, rng, n_guess=8) -> {"n_distinct": int, "spread": float, ...}`
`from airoq.bits.vqe1 import variational_gain`          `variational_gain(model, sector, E_uhf, scfg, rng, L=1, maxiter=40, restarts=1, start=None) -> {"v_gain": float, "E_vqe": float, "nfev": int}`
</context>
<files>src/airoq/bits/signals.py (create). Nothing else.</files>
<interface>
```python
def region_signals(model, scfg, rng_uhf, rng_extra, vqe_layers=(1,)) -> dict:
    # u = uhf_ground(model, scfg, rng_uhf); Na, Nb = u["sector"]
    # out = {"E_uhf_rerun": u["E"],
    #        "t_ub": skip_upper_bound(u["E"], model.h, model.U, model.N_el),
    #        "m_mp2": mp2_correlation(model.h, model.U, u["Pa"], u["Pb"], Na, Nb)}
    # g = multiplicity(model.h, model.U, Na, Nb, rng_extra, n_guess=8)
    # out["g_count"] = int(g["n_distinct"]); out["g_spread"] = float(g["spread"])
    # start = (occupied_orbitals(u["Pa"], Na), occupied_orbitals(u["Pb"], Nb))
    # for L in vqe_layers:      (in the given order, after the multiplicity call, all using rng_extra)
    #     v = variational_gain(model, u["sector"], u["E"], scfg, rng_extra, L=L, maxiter=40 if L == 1 else 200, restarts=1 if L == 1 else 3, start=start)
    #     out[f"v_gain{L}"] = float(v["v_gain"]); out[f"v_nfev{L}"] = int(v["nfev"])
    # return out
```
</interface>
<tests>tests/test_bits_signals.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_bits_signals.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, no blank line after `def`. Under 30 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed because the file was written outside the working directory, so the test could not import it. Write the file with the relative path src/airoq/bits/signals.py inside the current directory (check with `ls src/airoq/bits`). Create no other file.</retry_note>
