#!/usr/bin/env python3
"""SessionStart hook: print warnings only (stdout becomes context). Silent when everything is fine."""
import json
import os
import re
import subprocess
import sys
import urllib.request

if os.environ.get("AIRO_ROLE") == "worker":
    sys.exit(0)
warn = []
try:
    v = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=10).stdout
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", v)
    if m and tuple(map(int, m.groups())) < (2, 1, 304):
        warn.append(f"Claude Code {m.group(0)} is older than 2.1.304: the subagent cap (CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS, "
                    "needs 2.1.217) may work, but update before a long run.")
except Exception:
    pass
base = os.environ.get("QWEN_BASE_URL", "http://localhost:11434")
try:
    with urllib.request.urlopen(base + "/api/tags", timeout=3) as r:
        names = [x.get("name", "") for x in json.load(r).get("models", [])]
    if not any(n.startswith("qwen3-coder-agent") for n in names):
        warn.append("Ollama is up but model qwen3-coder-agent is missing: run 'ollama create qwen3-coder-agent -f ollama/qwen3-coder-agent.Modelfile'.")
except Exception:
    warn.append(f"Local Qwen server not reachable at {base}. Start Ollama before dispatching workers (a worker would hang or fail).")
if not os.path.exists(os.path.join(os.environ.get("CLAUDE_PROJECT_DIR", "."), "spec", "ACCEPTANCE.md")):
    warn.append("spec/ACCEPTANCE.md does not exist yet: this is the planning wave. Read spec/GOAL.md and write ACCEPTANCE.md, then stop for approval.")
if warn:
    print("Workspace check:\n- " + "\n- ".join(warn))
sys.exit(0)
