<objective>Create src/airoq/spv3/lazy.py: cost of reading bit groups lazily, in a fixed order, until a Boolean function is decided.</objective>
<context>
tt is a bool array of length 2**n: tt[k] is the function value for the bit pattern k (bit j of k is the value of bit names[j]). cand is a dict with cand["names"] (list of n bit names) and cand["order"] (list of groups; each group is a dict {"bits": [bit names], "price": key}). Bits that are in no group are free and known from the start. Groups are read in order. A group is read for a row only if the function is still undecided, that is, if setting all unknown bits to 0 gives a different value than setting all unknown bits to 1.
</context>
<files>src/airoq/spv3/lazy.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def group_masks(cand) -> list:
    # [(mask, key), ...] in the order of cand["order"]; mask = sum of (1 << cand["names"].index(b)) for b in group["bits"]; key = group["price"]

def read_cost(cand, tt, k, price) -> np.ndarray:
    # k: int array of bit patterns, any shape (..., N); price: dict key -> float array (N,) or a float
    # n = len(cand["names"]); full = (1 << n) - 1; groups = group_masks(cand)
    # known = full; for mask, _ in groups: known &= ~mask            (python int: the free bits)
    # out = np.zeros(k.shape)
    # for mask, key in groups:
    #     lo = tt[k & known]; hi = tt[k | (full & ~known)]
    #     out += (lo != hi) * price[key]
    #     known |= mask
    # return out

def read_counts(cand, tt, k) -> np.ndarray:
    # read_cost with every price equal to 1.0: number of groups read per row
```
</interface>
<tests>tests/test_v3_lazy.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_lazy.py -q</tests>
<constraints>numpy only. Convert k with np.asarray(k, dtype=np.int64) and tt with np.asarray(tt, dtype=bool). Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 35 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
