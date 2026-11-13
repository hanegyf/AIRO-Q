#!/usr/bin/env python3
"""Status line: model, context use, session cost, subagents running, Qwen tasks done/failed, last 3 orchestration events."""
import json
import os
import sys

root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
try:
    d = json.load(sys.stdin)
except Exception:
    d = {}
model = (d.get("model") or {}).get("display_name", "?")
ctx = d.get("context_window") or {}
pct = ctx.get("used_percentage")
cost = (d.get("cost") or {}).get("total_cost_usd")
parts = [model]
if pct is not None:
    parts.append(f"ctx {pct:.0f}%")
if cost is not None:
    parts.append(f"${cost:.2f}")
running = 0
qwen_ok = qwen_bad = 0
last = []
try:
    started = {}
    with open(os.path.join(root, ".orchestration", "events.jsonl")) as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ev = e.get("event")
            if ev == "SubagentStart":
                started[e.get("agent_id")] = e.get("agent_type")
            elif ev == "SubagentStop":
                started.pop(e.get("agent_id"), None)
            elif ev == "qwen_result":
                if e.get("status") == "pass":
                    qwen_ok += 1
                else:
                    qwen_bad += 1
            if ev in ("agent_denied", "bash_denied", "qwen_result", "agent_allowed"):
                last.append(f"{ev}:{e.get('task') or e.get('type') or ''}")
    running = len(started)
except OSError:
    pass
parts.append(f"agents {running}/3")
parts.append(f"qwen ok {qwen_ok} fail {qwen_bad}")
if last:
    parts.append("last " + ", ".join(last[-3:]))
print(" | ".join(parts))
