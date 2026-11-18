<objective>Create src/airoq/bits4/feedback_ev.py: a seeded stream order inside each material and the feedback-evidence signal (mean residual of the k most recent earlier regions of the same material).</objective>
<context>mat_ids is a 1-d array of material labels (strings), resid a 1-d float array of the same length, rank an int array (position of each region in its material's stream, 0 first).</context>
<files>src/airoq/bits4/feedback_ev.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def stream_rank(mat_ids, seed) -> np.ndarray:
    # mat_ids = np.asarray(mat_ids); keys = np.random.default_rng(seed).random(len(mat_ids))
    # order = np.lexsort((keys, mat_ids))      (sort by material, then by key)
    # rank = np.empty(len(mat_ids), dtype=np.int64); walk through order, counting positions inside each material run (reset to 0 when the material changes)
    # return rank

def feedback_evidence(mat_ids, resid, rank, k=3) -> np.ndarray:
    # out = np.zeros(len(mat_ids))
    # for each material: take its row indices, sort them by rank; for the region at sorted position t, earlier = the sorted rows at positions max(0, t - k) .. t - 1
    # out[row] = mean(resid[earlier]) if earlier is non-empty else 0.0
    # return out
```
</interface>
<tests>tests/test_v4_feedback_ev.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_feedback_ev.py -q</tests>
<constraints>numpy and scipy only (plus the imports named above). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/bits4/feedback_ev.py (attempt 1 left test_my_impl.py and failed for that reason alone) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
