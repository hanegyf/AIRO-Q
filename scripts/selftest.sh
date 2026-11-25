#!/usr/bin/env bash
# Check the guard hooks on this machine without starting Claude. Run from the workspace root: bash scripts/selftest.sh
set -uo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
hooks="$here/.claude/hooks"
export CLAUDE_PROJECT_DIR=$(mktemp -d)
mkdir -p "$CLAUDE_PROJECT_DIR/.orchestration/specs"
fail=0

# expect <name> <deny|allow> <hook> <json>
expect() {
  local out
  out=$(echo "$4" | python3 "$hooks/$3")
  if [[ "$out" == *'"permissionDecision": "deny"'* ]]; then got=deny; else got=allow; fi
  if [[ "$got" == "$2" ]]; then echo "PASS  $1"; else echo "FAIL  $1 (expected $2, got $got)"; fail=1; fi
}

expect "general-purpose agent is blocked" deny agent_guard.py '{"tool_input":{"subagent_type":"general-purpose","prompt":"x"}}'
expect "fork (no type) is blocked" deny agent_guard.py '{"tool_input":{"prompt":"x"}}'
expect "Plan agent is blocked" deny agent_guard.py '{"tool_input":{"subagent_type":"Plan","prompt":"x"}}'
expect "sonnet-implementer is blocked" deny agent_guard.py '{"tool_input":{"subagent_type":"sonnet-implementer","prompt":"TASK: t1\nfix"}}'
expect "opus-reviewer is allowed" allow agent_guard.py '{"tool_input":{"subagent_type":"opus-reviewer","prompt":"r"}}'
expect "model override to fable is blocked" deny agent_guard.py '{"tool_input":{"subagent_type":"opus-reviewer","model":"fable","prompt":"r"}}'
expect "opus-implementer without TASK is blocked" deny agent_guard.py '{"tool_input":{"subagent_type":"opus-implementer","prompt":"do it"}}'
expect "opus-implementer with TASK but no spec is blocked" deny agent_guard.py '{"tool_input":{"subagent_type":"opus-implementer","prompt":"TASK: t1\ndo it"}}'
echo "spec" > "$CLAUDE_PROJECT_DIR/.orchestration/specs/t1.md"
expect "opus-implementer with TASK and spec is allowed" allow agent_guard.py '{"tool_input":{"subagent_type":"opus-implementer","prompt":"TASK: t1\ndo it"}}'
expect "opus-implementer model override to haiku is blocked" deny agent_guard.py '{"tool_input":{"subagent_type":"opus-implementer","model":"haiku","prompt":"TASK: t1\ndo it"}}'
expect "broken input fails closed" deny agent_guard.py 'not json'
expect "claude -p from Bash is blocked" deny bash_guard.py '{"tool_input":{"command":"claude -p hi --model fable"}}'
expect "claude --print after a script call is blocked" deny bash_guard.py '{"tool_input":{"command":"scripts/gate.sh b \"pytest\" && claude --print hi"}}'
expect "editing .claude from Bash is blocked" deny bash_guard.py '{"tool_input":{"command":"echo x >> .claude/settings.json"}}'
expect "gate.sh call is allowed" allow bash_guard.py '{"tool_input":{"command":"scripts/gate.sh worktree-agent-x \"pytest -q tests/test_a.py\""}}'
expect "pytest is allowed" allow bash_guard.py '{"tool_input":{"command":"pytest -q tests/"}}'

python3 -c "import json,sys; s=json.load(open('$here/.claude/settings.json')); e=s['env']; assert e['CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS']=='3', 'cap'; print('PASS  settings.json cap = 3')" || fail=1
if grep -qx "model: claude-opus-5-5" "$here/.claude/agents/opus-implementer.md" && grep -qx "effort: high" "$here/.claude/agents/opus-implementer.md"; then
  echo "PASS  opus-implementer pins claude-opus-5-5, effort high"
else
  echo "FAIL  .claude/agents/opus-implementer.md must pin model claude-opus-5-5 and effort high"; fail=1
fi
ver=$(claude --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
echo "info  claude version: ${ver:-not found} (the native cap of 3 needs 2.1.217 or later; tested on 2.1.323)"
rm -rf "$CLAUDE_PROJECT_DIR"
[[ $fail -eq 0 ]] && echo "ALL PASS" || { echo "SOME FAILED"; exit 1; }
