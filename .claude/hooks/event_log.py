#!/usr/bin/env python3
"""Append one line per SubagentStart / SubagentStop to .orchestration/events.jsonl (read by scripts/report.py)."""
import json
import os
import sys
import time

root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
if os.environ.get("AIRO_ROLE") == "worker":
    sys.exit(0)
try:
    d = json.load(sys.stdin)
    ev = {"ts": time.time(), "event": d.get("hook_event_name", "?"), "agent_id": d.get("agent_id"),
          "agent_type": d.get("agent_type"), "session_id": d.get("session_id")}
    if d.get("last_assistant_message"):
        ev["last_message"] = d["last_assistant_message"][:300]
    os.makedirs(os.path.join(root, ".orchestration"), exist_ok=True)
    with open(os.path.join(root, ".orchestration", "events.jsonl"), "a") as f:
        f.write(json.dumps(ev) + "\n")
except Exception:
    pass
sys.exit(0)
