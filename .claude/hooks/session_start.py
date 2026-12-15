#!/usr/bin/env python3
"""SessionStart hook: print warnings only (stdout becomes context). Silent when everything is fine."""
import os
import re
import subprocess
import sys

warn = []
try:
    v = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=10).stdout
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", v)
    if m and tuple(map(int, m.groups())) < (2, 1, 304):
        warn.append(f"Claude Code {m.group(0)} is older than 2.1.304: the subagent cap (CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS, "
                    "needs 2.1.217) may work, but update before a long run.")
except Exception:
    pass
if not os.path.exists(os.path.join(os.environ.get("CLAUDE_PROJECT_DIR", "."), "versions", "v2", "spec", "ACCEPTANCE.md")):
    warn.append("versions/v2/spec/ACCEPTANCE.md does not exist yet: this is the planning wave. Read versions/v2/spec/GOAL.md and write ACCEPTANCE.md, then stop for approval.")
if warn:
    print("Workspace check:\n- " + "\n- ".join(warn))
sys.exit(0)
