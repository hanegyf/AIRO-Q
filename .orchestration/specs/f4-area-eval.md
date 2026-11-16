<objective>Edit src/airoq/evalx3/area_eval.py: in "mean" mode, average the bootstrap replicates over the same cells that the point estimate uses (cells where the point is not void).</objective>
<files>src/airoq/evalx3/area_eval.py (edit). Nothing else.</files>
<interface>
In evaluate, replace the line
    boot = np.hstack(boots) if mode == "concat" else np.mean(boots, axis=0)
by
    if mode == "concat":
        boot = np.hstack(boots)
    else:
        keep = np.array([~cell_table(cells[c])["void"] for c in sorted(cells)], dtype=float)
        keep = np.where(keep.sum(axis=0) == 0, 1.0, keep)
        boot = np.einsum("cbp,cp->bp", np.array(boots), keep) / keep.sum(axis=0)
(cell_table is already imported; keep has shape (cells, points).) Nothing else changes.
</interface>
<tests>tests/test_v3_area_eval.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_area_eval.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
