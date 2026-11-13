#!/usr/bin/env python3
"""PreToolUse hook for Bash: stops the orchestrator from starting its own headless Claude sessions or editing its guard files.

A direct `claude -p ...` could start a Fable session that bypasses the subagent rules, so only scripts/qwen-worker.sh may start one
(the script is a separate process; this hook sees only the command the orchestrator typed).
"""
import json
import os
import re
import sys
import time

root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()


def deny(reason):
    try:
        os.makedirs(os.path.join(root, ".orchestration"), exist_ok=True)
        with open(os.path.join(root, ".orchestration", "events.jsonl"), "a") as f:
            f.write(json.dumps({"ts": time.time(), "event": "bash_denied", "reason": reason}) + "\n")
    except OSError:
        pass
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def main():
    cmd = (json.load(sys.stdin).get("tool_input") or {}).get("command") or ""
    # the claude executable used as a command word, with print mode or a model flag
    if re.search(r"(^|[;&|(`]\s*|\s)claude(\s+(-\S+\s+)*)(-p|--print|--model|--bare|--agent)\b", cmd) \
            and "scripts/qwen-worker.sh" not in cmd.split("claude")[0]:
        deny("Do not start Claude sessions from Bash. Local coding runs through scripts/qwen-worker.sh; subagents go through the "
             "Agent tool (sonnet-implementer after two Qwen failures, opus-reviewer for review).")
    # best-effort protection of guard files against shell edits
    if re.search(r"(>>?|\btee\b|\bsed\s+-i\b|\bmv\b|\bcp\b|\brm\b|\bchmod\b)[^|;&]*\.claude/", cmd):
        deny("The .claude/ folder (settings, hooks, agents) is fixed for this build. Ask the user if a change is needed.")
    if re.search(r"(>>?|\btee\b|\bsed\s+-i\b|\bmv\b|\brm\b)[^|;&]*\.orchestration/sonnet_allowlist", cmd):
        deny("Only the user may edit .orchestration/sonnet_allowlist.txt.")
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
