#!/usr/bin/env bash
# Gate one Qwen task: merge only when its result status is pass. usage: gate.sh <task_id> <attempt> <source_file> <test_file>
cd "$(git rev-parse --show-toplevel)" || exit 1
tag="$1-a$2"
res=".orchestration/results/$tag.result.json"
st=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['status'])" "$res")
echo "status=$st"
rm -f "$3"
if [[ "$st" == pass ]]; then
  git merge -q --no-ff "task/$tag" -m "Merge task/$tag (author: Qwen)" && git worktree remove --force "../.airo-worktrees/$tag" \
    && .venv/bin/python -m pytest "$4" -q 2>&1 | tail -1
else
  python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(d['scope_violations']);print('\n'.join(d['accept_log_tail'][-18:])[:1800])" "$res"
  git worktree remove --force "../.airo-worktrees/$tag" 2>/dev/null; git branch -D "task/$tag" -q 2>/dev/null
fi
