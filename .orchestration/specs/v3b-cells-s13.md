<objective>Edit src/airoq/evalx3/cells_hw.py: in cells_s13, rescale the depth-based test cost so that its total equals the total of the original test cost, and rename the cell.</objective>
<context>cells_s13(dev, test, v3, hw_fit) currently sets te["quantum_cost"] = shots_per_eval * depth and creates cell("S13", "depthcost", tr, va, te, v3["abs_targets"]). The depth-based cost is on a different scale, which makes thresholds tuned on the old cost meaningless; only the relative cost between regions should change.</context>
<files>src/airoq/evalx3/cells_hw.py (edit, function cells_s13 only). Nothing else.</files>
<interface>
In cells_s13:
    raw = test["shots_per_eval"].to_numpy(float) * attach_hw_columns(test, hw_fit, 3)["depth"].to_numpy(float)
    te = test.copy(); te["quantum_cost"] = raw * (test["quantum_cost"].to_numpy(float).sum() / raw.sum())
    return [cell("S13", "depthnorm", tr, va, te, v3["abs_targets"])]
The train and validation frames stay unchanged. No other function changes.
</interface>
<tests>tests/test_v3_cells_hw.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_cells_hw.py -q</tests>
<constraints>Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
