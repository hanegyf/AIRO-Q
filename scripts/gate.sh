#!/usr/bin/env bash
# Gate one implementer branch: run its acceptance command in the branch's worktree (or a temporary checkout of the branch),
# merge with --no-ff only if the command passes, then remove the worktree. The branch itself is kept.
# usage: scripts/gate.sh <branch> "<acceptance command>"
# exit code: 0 = passed and merged, 1 = not merged (the reason and the last 30 lines of output are printed), 64 = bad usage
set -uo pipefail

if [[ $# -ne 2 ]]; then
  echo "usage: $0 <branch> \"<acceptance command>\"" >&2
  exit 64
fi
branch=$1
accept=$2
repo=$(git rev-parse --show-toplevel) || exit 1
cd "$repo" || exit 1
git rev-parse -q --verify "refs/heads/$branch" > /dev/null || { echo "status=no_branch ($branch)"; exit 1; }

# the worktree that has the branch checked out (the implementer's); without one, a temporary detached checkout
wt=$(git worktree list --porcelain | awk -v b="branch refs/heads/$branch" '/^worktree /{w = substr($0, 10)} $0 == b {print w}')
if [[ "$wt" == "$repo" ]]; then
  echo "status=bad_branch ($branch is checked out here; gate a branch from another worktree)"
  exit 1
fi
tmp=""
if [[ -z "$wt" ]]; then
  tmp=$(mktemp -d)
  wt="$tmp/checkout"
  git worktree add -q --detach "$wt" "$branch" || { echo "status=setup_error"; rmdir "$tmp"; exit 1; }
fi
log=$(mktemp)
status=fail_tests

# the acceptance command must see exactly what will be merged, so uncommitted edits to tracked files fail the gate
if [[ -n "$(git -C "$wt" status --porcelain --untracked-files=no)" ]]; then
  status=uncommitted
  git -C "$wt" status --short --untracked-files=no > "$log"
elif ( cd "$wt" && timeout 900 bash -c "$accept" ) > "$log" 2>&1; then
  if git merge -q --no-ff "$branch" -m "Merge $branch (author: opus-implementer)"; then
    status=pass
  else
    git merge --abort 2> /dev/null
    status=merge_conflict
  fi
fi
echo "status=$status"
if [[ "$status" == pass ]]; then tail -3 "$log"; else tail -30 "$log"; fi
git worktree remove --force "$wt"
rm -f "$log"
[[ -n "$tmp" ]] && rmdir "$tmp" 2> /dev/null
[[ "$status" == pass ]]
