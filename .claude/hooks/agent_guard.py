#!/usr/bin/env python3
"""PreToolUse hook for the Agent tool: the only way subagents may be started in this workspace.

Rules (all enforced here, not by instructions):
  1. Only two subagent types exist: opus-implementer (Opus 5.5, high effort, the default implementer) and opus-reviewer.
     Anything else is denied, which also blocks general-purpose, Plan, Explore and forks on the orchestrator's own model.
  2. A per-call model override must be empty or equal to the model the agent definition already pins.
  3. opus-implementer needs a line "TASK: <task_id>" in the prompt, and .orchestration/specs/<task_id>.md must exist.
The concurrency cap (3 subagents at once) is enforced natively by CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS in settings.json.
"""
import json
import os
import re
import sys
import time

ALLOWED = {
    "opus-implementer": {"", "opus", "claude-opus-5-5"},
    "opus-reviewer": {"", "opus", "claude-opus-5-5"},
}
root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
orch = os.path.join(root, ".orchestration")


def log(event, **kw):
    try:
        os.makedirs(orch, exist_ok=True)
        with open(os.path.join(orch, "events.jsonl"), "a") as f:
            f.write(json.dumps({"ts": time.time(), "event": event, **kw}) + "\n")
    except OSError:
        pass


def deny(reason, **kw):
    log("agent_denied", reason=reason, **kw)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def main():
    data = json.load(sys.stdin)
    ti = data.get("tool_input") or {}
    stype = (ti.get("subagent_type") or "").strip()
    model = (ti.get("model") or "").strip()
    if stype not in ALLOWED:
        deny(f"Subagent type '{stype or '(none)'}' is not allowed here. Allowed: opus-implementer (one task from a spec) and "
             "opus-reviewer (one review per wave).", type=stype)
    if model not in ALLOWED[stype]:
        deny(f"Model override '{model}' is not allowed for {stype}. Omit the model parameter; the agent file pins it.", type=stype)
    if stype == "opus-implementer":
        m = re.search(r"^TASK:\s*([A-Za-z0-9_.-]+)\s*$", ti.get("prompt") or "", re.M)
        if not m:
            deny("opus-implementer needs a line 'TASK: <task_id>' in the prompt.", type=stype)
        if not os.path.exists(os.path.join(orch, "specs", m.group(1) + ".md")):
            deny(f"No spec .orchestration/specs/{m.group(1)}.md: write and commit the spec first.", type=stype, task=m.group(1))
    log("agent_allowed", type=stype, model=model or "pinned", description=(ti.get("description") or "")[:120])
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        # fail closed: a broken guard must not silently allow agents
        deny(f"agent_guard.py failed ({type(e).__name__}: {e}); agents are blocked until it is fixed.")
