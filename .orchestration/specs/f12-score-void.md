<objective>Edit src/airoq/evalx3/stats_area.py: make score usable when every point is void.</objective>
<files>src/airoq/evalx3/stats_area.py (edit, function score only). Nothing else.</files>
<interface>
def score(metric, void) -> np.ndarray:
    nv = ~np.asarray(void, dtype=bool)
    if not nv.any():
        nv = np.ones(len(nv), dtype=bool)
    return np.asarray(metric, dtype=float)[:, nv].mean(axis=1)
(When every point is void the ranking uses all points; this is only used to pick a champion and a comparator on development data, the verdict of such an area stays VOID.) Nothing else changes.
</interface>
<tests>tests/test_v3_stats_area.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_stats_area.py -q</tests>
<constraints>Edit only that function. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 did not implement the fallback: with void = [True, True, True] the result must equal metric.mean(axis=1) over ALL points. Replace the body of score by exactly the four lines of the interface. Create no other file.</retry_note>
