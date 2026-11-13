#!/usr/bin/env python3
"""PreToolUse hook for the Agent tool: the only way subagents may be started in this workspace.

Rules (all enforced here, not by instructions):
  1. Only two subagent types exist: sonnet-implementer and opus-reviewer. Anything else is denied, which also blocks
     general-purpose, Plan, Explore and forks that would run on the orchestrator's own model (Fable).
  2. A per-call model override must be empty or equal to the model the agent definition already pins.
  3. sonnet-implementer is a fallback: the prompt must contain a line "ESCALATION: <task_id>", and the results folder must
     hold two failed local-Qwen attempts for that task (<task_id>-a1 and <task_id>-a2), or the user must have listed the
     task id in .orchestration/sonnet_allowlist.txt.
The concurrency cap (3 non-Qwen subagents at once) is enforced natively by CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS in settings.json.
"""
import json
import os
import re
import sys
import time

ALLOWED = {
    "sonnet-implementer": {"", "sonnet", "claude-sonnet-5-5"},
    "opus-reviewer": {"", "opus", "claude-opus-5-5"},
}
FAILED = {"fail_tests", "timeout", "scope_violation"}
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


def failed_attempts(task):
    n = 0
    for a in ("a1", "a2"):
        p = os.path.join(orch, "results", f"{task}-{a}.result.json")
        try:
            with open(p) as f:
                if json.load(f).get("status") in FAILED:
                    n += 1
        except (OSError, ValueError):
            pass
    return n


def user_allowlisted(task):
    try:
        with open(os.path.join(orch, "sonnet_allowlist.txt")) as f:
            return task in {line.strip() for line in f if line.strip() and not line.startswith("#")}
    except OSError:
        return False


def main():
    data = json.load(sys.stdin)
    ti = data.get("tool_input") or {}
    stype = (ti.get("subagent_type") or "").strip()
    model = (ti.get("model") or "").strip()
    if stype not in ALLOWED:
        deny(f"Subagent type '{stype or '(none)'}' is not allowed here. Allowed: sonnet-implementer (fallback after two failed "
             "Qwen attempts) and opus-reviewer. Code is written by scripts/qwen-worker.sh; do not start other agents.", type=stype)
    if model not in ALLOWED[stype]:
        deny(f"Model override '{model}' is not allowed for {stype}. Omit the model parameter; the agent file pins it.", type=stype)
    if stype == "sonnet-implementer":
        m = re.search(r"^ESCALATION:\s*([A-Za-z0-9_.-]+)\s*$", ti.get("prompt") or "", re.M)
        if not m:
            deny("sonnet-implementer is a fallback. Put a line 'ESCALATION: <task_id>' in the prompt, after two failed Qwen "
                 "attempts (<task_id>-a1 and -a2 result files).", type=stype)
        task = m.group(1)
        if failed_attempts(task) < 2 and not user_allowlisted(task):
            deny(f"Task '{task}' has {failed_attempts(task)} failed Qwen attempts on record; two are required before Sonnet. "
                 "Run scripts/qwen-worker.sh (QWEN_ATTEMPT=1 then 2), or ask the user to list the task id in "
                 ".orchestration/sonnet_allowlist.txt.", type=stype, task=task)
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
