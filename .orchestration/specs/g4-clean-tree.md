<objective>Edit src/airoq/experiments/run_v3.py: the clean-tree check also refuses untracked files under src, configs and scripts.</objective>
<files>src/airoq/experiments/run_v3.py (edit). Nothing else.</files>
<interface>
Replace the body of tree_is_clean by:
    def out(*args):
        return subprocess.run(["git", "status", "--porcelain", *args], capture_output=True, text=True).stdout.strip()
    return out("--untracked-files=no") == "" and out("--", "src", "configs", "scripts") == ""
(no modified tracked file anywhere, and nothing modified or untracked under src, configs or scripts). Nothing else changes.
</interface>
<tests>tests/test_v3_run_v3.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_run_v3.py -q</tests>
<constraints>Edit only the file named in <files>. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, file ends with a newline. Use a relative path inside the current directory.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 was rejected: either the edit was not made in the file inside the current directory, or an extra file was created. Make the edit with the Edit tool on the one file named in <files>, using its relative path. Do not create ANY other file (no test_*.py, no *.md summaries). Then run only the acceptance command.</retry_note>
<retry_note>The previous attempts changed nothing in the working directory: the edit was made to a file with an ABSOLUTE path in another directory. Run `pwd` first. Edit the file ./src/airoq/experiments/run_v3.py given RELATIVE to that directory (never a path starting with /home/). After the edit, `git diff --stat` must list src/airoq/experiments/run_v3.py.</retry_note>
