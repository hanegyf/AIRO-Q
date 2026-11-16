<objective>Edit src/airoq/bits/vqe1.py: let the caller pass the start orbitals, so the VQE starts from the caller's own UHF solution and the random generator is not used.</objective>
<context>The file currently holds one function, variational_gain(model, sector, E_uhf, scfg, rng, L=1, maxiter=40, restarts=1), which always calls uhf_in_sector(model, sector, scfg, rng) to get start["Ca"], start["Cb"].</context>
<files>src/airoq/bits/vqe1.py (edit). Nothing else.</files>
<interface>
```python
def variational_gain(model, sector, E_uhf, scfg, rng, L=1, maxiter=40, restarts=1, start=None):
    # start is None: behave exactly as now (call uhf_in_sector with rng, use its "Ca" and "Cb").
    # start is a tuple (Ca, Cb): do NOT call uhf_in_sector and do NOT touch rng; pass init=(Ca, Cb) to run_vqe.
    # return value unchanged: {"v_gain": ..., "E_vqe": ..., "nfev": ...}
```
</interface>
<tests>tests/test_bits_vqe1.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_bits_vqe1.py -q</tests>
<constraints>Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere; to check your work run only the acceptance command. Add no comments. Keep the existing style. End the file with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected ONLY because it created an extra file (a scratch test script). The edit itself is all that is wanted. Do not use the Write tool for any path other than the one file named in <files>. Do not create test_*.py, scratch or demo files. The only command you may run is the acceptance command.</retry_note>
