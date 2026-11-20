<objective>Edit src/airoq/t4/charges.py: the READS table gains the bound programs B0, B1, B2, B6, B7 (D54), so that T4 charges them for the tiers they read.</objective>
<context>Current line 8 of src/airoq/t4/charges.py (the last line of the READS dict):
`         "T4a": ["uhf", "mp2", "krylov"], "T4b": ["uhf", "mp2", "sdp"], "T4c": ["uhf", "mp2", "krylov", "sdp"]}`</context>
<files>src/airoq/t4/charges.py (edit only line 8). Nothing else.</files>
<interface>Line 8 becomes exactly these two lines:
```python
         "T4a": ["uhf", "mp2", "krylov"], "T4b": ["uhf", "mp2", "sdp"], "T4c": ["uhf", "mp2", "krylov", "sdp"],
         "B0": ["uhf", "krylov"], "B1": ["uhf", "sdp"], "B2": ["uhf", "krylov", "sdp"], "B6": ["uhf", "mp2", "sdp"], "B7": ["uhf", "mp2", "sdp"]}
```
Change nothing else.</interface>
<tests>tests/test_v4_t4_charges.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t4_charges.py -q</tests>
<constraints>Do not edit tests or any other file.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/t4/charges.py inside your current directory. Never use a path that starts with /home. Create NO file at all: no test_import.py, no notes, no CHANGES.md, no scripts. Make the edit, run the acceptance command once, and finish.</paths>
<attempt2>Attempt 1 was rejected because it created test_import.py. Do not create test_import.py or any other file. To check your work, run only the acceptance command.</attempt2>
<stop_conditions>If line 8 is not as shown, stop and explain.</stop_conditions>
