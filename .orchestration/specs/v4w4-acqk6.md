<objective>Edit src/airoq/t4/acq4.py: t4_signals also adds the Krylov and SDP bound signals lb, ub, mid, and the CA-ACQ4 tier features include them (every SP signal is also an ML feature, D52, D54).</objective>
<context>Current lines of src/airoq/t4/acq4.py (only these change):
line 10: `TIER_FEATS = {"krylov": ["k_gain", "k_sigma2"], "sdp": ["ub7"], "qpe": ["p0", "gap_clip"]}`
lines 13 to 16:
```python
def t4_signals(df):
    n = df["n_sites"].to_numpy(float)
    return df.assign(k6=(df["E_uhf"] - df["e_k"]) / (0.07 * n),
        ub7=(df["E_uhf"] - df["e_sdp"] + 1e-4 * n) / (0.07 * n), sdp_time=df["n_sites"].map(T_SDP).astype(float))
```</context>
<files>src/airoq/t4/acq4.py (edit only lines 10 and 13 to 16). Nothing else.</files>
<interface>
1. Line 10 becomes exactly:
`TIER_FEATS = {"krylov": ["k_gain", "k_sigma2", "k6", "lb"], "sdp": ["ub7", "ub", "mid"], "qpe": ["p0", "gap_clip"]}`
2. t4_signals becomes exactly:
```python
def t4_signals(df):
    n = df["n_sites"].to_numpy(float)
    c = df["quantum_cost"].to_numpy(float)
    lb = np.clip(df["E_uhf"].to_numpy(float) - df["e_k"].to_numpy(float), 0, None) / c  # Krylov lower bound on E_c per cost (O6)
    ub = np.clip(df["E_uhf"].to_numpy(float) - df["e_sdp"].to_numpy(float), 0, None) / c  # SDP upper bound on E_c per cost (O7)
    return df.assign(k6=(df["E_uhf"] - df["e_k"]) / (0.07 * n),
        ub7=(df["E_uhf"] - df["e_sdp"] + 1e-4 * n) / (0.07 * n), sdp_time=df["n_sites"].map(T_SDP).astype(float),
        lb=lb, ub=ub, mid=(lb + ub) / 2)
```
Change nothing else.</interface>
<tests>tests/test_v4_acq4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_acq4.py -q</tests>
<constraints>Do not edit tests or any other file.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/t4/acq4.py inside your current directory. Never use a path that starts with /home.</paths>
<attempt2>Attempt 1 was rejected because it created test_import.py. Create NO file at all: no test_import.py, no notes, no CHANGES.md, no scripts. To check your work, run only the acceptance command.</attempt2>
<stop_conditions>If the lines shown do not exist as shown, stop and explain.</stop_conditions>
