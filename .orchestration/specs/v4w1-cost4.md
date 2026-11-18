<objective>Create src/airoq/v4/cost4.py: the frozen v4 probe cost formulas (classical core-seconds, phase-estimation executions, dollar conversion, probe-cost ratio).</objective>
<context>All functions must accept Python scalars and numpy arrays (use numpy operations: np.ceil, np.asarray). src/airoq/v4/__init__.py exists.</context>
<files>src/airoq/v4/cost4.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

FLOPS_PER_S = 1e10
PRICE_PAIRS = {"P_lo": (0.02, 1e-3), "P_mid": (0.05, 1e-4), "P_hi": (0.20, 1e-5)}   # (CPU dollars per core-hour, dollars per circuit execution)

def uhf_core_s(uhf_flops):            # uhf_flops / FLOPS_PER_S
def mp2_core_s(n, Na, Nb):            # 2 * n * Na * Nb * (n - Na) * (n - Nb) / FLOPS_PER_S
def krylov_core_s(n, Na, Nb):         # (n ** 5 + 2 * (Na * Nb * (n - Na) * (n - Nb)) ** 2) / FLOPS_PER_S
def cpu_dollars(core_s, p_c):         # core_s * p_c / 3600
def qpe_executions(lambda1, n, reps=16, l_ref=3, tol=0.07):
    # reps * np.ceil(4 * np.pi * lambda1 / (tol * n * l_ref)); return an int for scalar input, a float array for array input
def probe_cost_ratio(probe_dollars, quantum_cost, p_q):   # probe_dollars / (quantum_cost * p_q)
```
For scalar input qpe_executions returns int(value); detect scalars with np.ndim(lambda1) == 0 and np.ndim(n) == 0.
</interface>
<tests>tests/test_v4_cost4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_cost4.py -q</tests>
<constraints>numpy and scipy only (plus the imports named above). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/v4/cost4.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
