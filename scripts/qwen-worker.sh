#!/usr/bin/env bash
# Run one local-Qwen coding task in its own git worktree, gate it with an acceptance command, write a result file.
# usage: qwen-worker.sh <task_id> <spec_file> <accept_cmd> <allowed_path>...
# exit code: 0 = accepted and committed, 1 = not accepted (see the result file), 64/65 = bad usage or not a git repo
set -uo pipefail

if [[ $# -lt 4 ]]; then
  echo "usage: $0 <task_id> <spec_file> <accept_cmd> <allowed_path>..." >&2
  exit 64
fi
id=$1
spec=$(readlink -f "$2")
accept=$3
shift 3
allowed=("$@")

repo=$(git rev-parse --show-toplevel) || exit 65
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
tag="$id-a${QWEN_ATTEMPT:-1}"
branch="task/$tag"
wt_root=${AIRO_WT_ROOT:-"$repo/../.airo-worktrees"}
out_root=${AIRO_RESULTS:-"$repo/.orchestration/results"}
events=${AIRO_EVENTS:-"$repo/.orchestration/events.jsonl"}
model=${QWEN_MODEL:-qwen3-coder-agent}
slots=${QWEN_SLOTS:-2}
max_turns=${QWEN_MAX_TURNS:-30}
limit=${QWEN_TIMEOUT:-3000}
base_url=${QWEN_BASE_URL:-http://localhost:11434}
mkdir -p "$wt_root" "$out_root"
wt="$wt_root/$tag"
log="$out_root/$tag.accept.log"
status=unknown
agent_rc=-1
accept_rc=-1
violations=""
t_start=$(date +%s)

log_event() {
  # one JSON line per event, read by scripts/report.py and the status line
  python3 - "$events" "$1" "$tag" "${2:-}" "$(( $(date +%s) - t_start ))" <<'PY'
import json, sys, time
path, event, task, status, secs = sys.argv[1:6]
try:
    with open(path, "a") as f:
        f.write(json.dumps({"ts": time.time(), "event": event, "task": task, "status": status, "seconds": int(secs)}) + "\n")
except OSError:
    pass
PY
}

write_result() {
  RESULT_VIOLATIONS="$violations" python3 - "$out_root/$tag.result.json" "$tag" "$status" "$branch" "$wt" \
    "$agent_rc" "$accept_rc" "$log" "$out_root/$tag.claude.json" <<'PY'
import json, os, sys
out, tag, status, branch, wt, agent_rc, accept_rc, log, claude_json = sys.argv[1:10]
res = {"task": tag, "status": status, "branch": branch, "worktree": wt,
       "agent_exit": int(agent_rc), "accept_exit": int(accept_rc),
       "scope_violations": [v for v in os.environ.get("RESULT_VIOLATIONS", "").split("\n") if v]}
try:
    with open(log) as f:
        res["accept_log_tail"] = f.read().splitlines()[-40:]
except OSError:
    res["accept_log_tail"] = []
try:
    with open(claude_json) as f:
        d = json.load(f)
    res["agent"] = {k: d.get(k) for k in ("is_error", "num_turns", "duration_ms", "result", "usage")}
    if isinstance(res["agent"].get("result"), str):
        res["agent"]["result"] = res["agent"]["result"][-1500:]
except (OSError, ValueError):
    res["agent"] = None
with open(out, "w") as f:
    json.dump(res, f, indent=2)
PY
  log_event qwen_result "$status"
  echo "$out_root/$tag.result.json"
}

acquire_slot() {
  while true; do
    for ((i = 1; i <= slots; i++)); do
      exec {slot_fd}>"/tmp/airo-qwen-slot.$i"
      if flock -n "$slot_fd"; then
        return 0
      fi
      exec {slot_fd}>&-
    done
    sleep 3
  done
}

echo "[$tag] waiting for a local model slot (of $slots)" >&2
acquire_slot
echo "[$tag] slot acquired" >&2
t_start=$(date +%s)
log_event qwen_start

if ! git -C "$repo" worktree add -q -b "$branch" "$wt" HEAD 2> "$out_root/$tag.setup.err"; then
  status=setup_error
  write_result
  exit 1
fi

# workers see a short worker-only CLAUDE.md, not the orchestrator rules
[[ -f "$here/worker/CLAUDE.md" ]] && cp "$here/worker/CLAUDE.md" "$wt/CLAUDE.md"
sys_prompt=$(cat "$here/worker/SYSTEM.md" 2> /dev/null || echo "You are a coding worker.")

first=${accept%% *}
prompt="$(cat "$spec")

Acceptance command (run it from the repository root and keep fixing until it exits 0):
$accept

Files you may create or modify: ${allowed[*]}"

# --tools and --system-prompt keep the request near 4-5k tokens instead of 17-23k, so it fits the local context window;
# --setting-sources local skips the project settings and hooks (the worker needs neither); AIRO_ROLE makes our hooks exit early
(
  cd "$wt" || exit 1
  AIRO_ROLE=worker ANTHROPIC_BASE_URL="$base_url" ANTHROPIC_AUTH_TOKEN=ollama ANTHROPIC_API_KEY="" \
  API_TIMEOUT_MS=3600000 API_FORCE_IDLE_TIMEOUT=0 DISABLE_TELEMETRY=1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
  timeout "$limit" claude -p "$prompt" --model "$model" --max-turns "$max_turns" \
    --tools "Read,Write,Edit,Glob,Grep,Bash" --system-prompt "$sys_prompt" --setting-sources local \
    --permission-mode acceptEdits --output-format json \
    --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash($first *)" "Bash(ls *)" "Bash(cat *)" \
    > "$out_root/$tag.claude.json" 2> "$out_root/$tag.claude.err"
)
agent_rc=$?

# put the orchestrator's tracked files back (or remove the worker copy if CLAUDE.md was never tracked)
git -C "$wt" ls-files --error-unmatch CLAUDE.md > /dev/null 2>&1 && git -C "$wt" checkout -- CLAUDE.md || rm -f "$wt/CLAUDE.md"
git -C "$wt" checkout -- .claude 2> /dev/null

while IFS= read -r path; do
  [[ -z "$path" ]] && continue
  ok=0
  for a in "${allowed[@]}"; do
    a=${a%/}
    if [[ "$path" == "$a" || "$path" == "$a"/* ]]; then ok=1; break; fi
  done
  [[ $ok -eq 0 ]] && violations+="$path"$'\n'
done < <(git -C "$wt" status --porcelain --untracked-files=all | sed -E 's/^.{3}//')

if [[ -n "$violations" ]]; then
  status=scope_violation
  write_result
  exit 1
fi

( cd "$wt" && timeout 900 bash -c "$accept" ) > "$log" 2>&1
accept_rc=$?

if [[ $accept_rc -eq 0 ]]; then
  git -C "$wt" add -- "${allowed[@]}"
  if git -C "$wt" diff --cached --quiet; then
    status=no_changes
  else
    git -C "$wt" -c user.name=qwen-worker -c user.email=qwen-worker@localhost commit -q -m "task $tag"
    status=pass
  fi
elif [[ $agent_rc -eq 124 ]]; then
  status=timeout
else
  status=fail_tests
fi

write_result
[[ "$status" == pass ]]
