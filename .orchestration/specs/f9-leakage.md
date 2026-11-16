<objective>Edit src/airoq/evalx3/leakage.py: replace the row signature by a real per-material structure hash.</objective>
<files>src/airoq/evalx3/leakage.py (edit). Nothing else.</files>
<interface>
1. Remove the function signature. Add (import hashlib):
   def material_hashes(df, feats) -> set:
       # one hash per material: for each mat_id, X = np.round(group[feats].to_numpy(float), 8); sort the rows of X lexicographically (X[np.lexsort(X.T[::-1])]);
       # hashlib.sha256(X.tobytes()).hexdigest(); return the set of the hashes
2. audit(dev, test, feats, tol=1e-6): "shared_structures" = len(material_hashes(test, feats) & material_hashes(dev, feats)). Everything else stays the same ("passed" = no duplicates and no shared structure).
Both frames have a column mat_id.
</interface>
<tests>tests/test_v3_leakage.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_leakage.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
