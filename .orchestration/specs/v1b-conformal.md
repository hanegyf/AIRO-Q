<objective>Edit src/airoq/bits/conformal.py: handle alpha >= 1 and accept Python lists.</objective>
<context>The file holds conformal_quantile(scores, alpha), fit_bounds(pred_val, y_val, alpha, scale_val=None) and apply_bounds(pred, bounds, scale=None).</context>
<files>src/airoq/bits/conformal.py (edit). Nothing else.</files>
<interface>
1. conformal_quantile: after computing k, the return rule is: n == 0 or k > n -> math.inf; k < 1 -> -math.inf; otherwise float(s[k - 1]).
2. fit_bounds: first lines `pred_val = np.asarray(pred_val, float); y_val = np.asarray(y_val, float)`.
3. apply_bounds: first line `pred = np.asarray(pred, float)`.
Signatures and return values stay the same.
</interface>
<tests>tests/test_bits_conformal.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_bits_conformal.py -q</tests>
<constraints>Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere; to check your work run only the acceptance command. Add no comments. Keep the existing style. End the file with a newline, one blank line between functions.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected ONLY because it created an extra file (a scratch test script). The edit itself is all that is wanted. Do not use the Write tool for any path other than the one file named in <files>. Do not create test_*.py, scratch or demo files. The only command you may run is the acceptance command.</retry_note>
