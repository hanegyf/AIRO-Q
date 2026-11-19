<objective>Edit src/airoq/experiments/t4_dev.py: move the data loading of main() into a new function load_dev4 that also drops stale e_sdp and sdp_status columns before the merge.</objective>
<context>
Current lines in main() of src/airoq/experiments/t4_dev.py:
```python
    dev = pd.read_csv(args.data)
    sdp = pd.read_csv(args.sdp)
    dev = dev.merge(sdp[["mat_id", "frag_id", "e_sdp", "sdp_status"]], on=["mat_id", "frag_id"], how="left")
    if dev["e_sdp"].isna().any():
        raise RuntimeError("missing e_sdp values after merging the sdp file")
    bad = dev["sdp_status"] != "optimal"
    dev.loc[bad, "e_sdp"] = dev.loc[bad, "E_uhf"] - 70000 * dev.loc[bad, "n_sites"]  # D47: such rows never certify
```
</context>
<files>src/airoq/experiments/t4_dev.py (edit only what is named below). Nothing else.</files>
<interface>
1. Add a new module-level function, placed directly before `def main():`:
```python
def load_dev4(data_path, sdp_path):
    dev = pd.read_csv(data_path)
    dev = dev.drop(columns=[c for c in ("e_sdp", "sdp_status") if c in dev.columns])  # augment4 leaves empty placeholders
    sdp = pd.read_csv(sdp_path)
    dev = dev.merge(sdp[["mat_id", "frag_id", "e_sdp", "sdp_status"]], on=["mat_id", "frag_id"], how="left")
    if dev["e_sdp"].isna().any():
        raise RuntimeError("missing e_sdp values after merging the sdp file")
    bad = dev["sdp_status"] != "optimal"
    dev.loc[bad, "e_sdp"] = dev.loc[bad, "E_uhf"] - 70000 * dev.loc[bad, "n_sites"]  # D47: such rows never certify
    return dev
```
2. In main(), replace the seven current lines shown in context with the single line `    dev = load_dev4(args.data, args.sdp)`.
Change nothing else.
</interface>
<tests>tests/test_v4_t4_load.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t4_load.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/experiments/t4_dev.py inside your current directory. Never use a path that starts with /home: an edit to the main tree is invisible to the tests and fails the task. Create NO other file.</paths>
<attempt2>Attempt 1 was rejected because it created CHANGES.md. Create no file at all: no CHANGES.md, no notes, no scripts. Only the edit to src/airoq/experiments/t4_dev.py.</attempt2>
<stop_conditions>If the lines shown do not exist as shown, stop and explain.</stop_conditions>
