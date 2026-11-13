#!/usr/bin/env bash
# Gate one Qwen edit task (existing tracked files): merge only when status is pass. usage: gate_edit.sh <task_id> <attempt> <file>...
cd "$(git rev-parse --show-toplevel)" || exit 1
tag="$1-a$2"; shift 2
res=".orchestration/results/$tag.result.json"
st=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['status'])" "$res")
echo "status=$st"
git checkout -- "$@"   # drop any stray edits a worker made in the main tree
if [[ "$st" == pass ]]; then
  git merge -q --no-ff "task/$tag" -m "Merge task/$tag (author: Qwen)" && git worktree remove --force "../.airo-worktrees/$tag"
else
  python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(d['scope_violations']);print('\n'.join(l for l in d['accept_log_tail'] if l.startswith(('E ','FAILED','ERROR')))[:1500])" "$res"
  git worktree remove --force "../.airo-worktrees/$tag" 2>/dev/null; git branch -D "task/$tag" -q 2>/dev/null
fi
