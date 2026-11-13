#!/usr/bin/env bash
# Install the Argus dashboard (argus-code 0.7.1) after checking the wheel hash against the copy that was code-reviewed.
# usage: bash scripts/install_dashboard.sh      then:  argus start      and open http://localhost:4242
set -euo pipefail
ver=0.7.1
sha=995b68cf6dfee2e6e610f2d543f3a4a6b9b4077096c287569c8dbaa6faad86ba

command -v pipx > /dev/null || { echo "pipx is missing: sudo pacman -S python-pipx" >&2; exit 1; }
py=$(command -v python3.13 || command -v python3.12 || command -v python3.11 || command -v python3)
"$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' || { echo "Argus needs Python 3.11 or later" >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$py" -m pip download "argus-code==$ver" --no-deps -d "$tmp" -q || { echo "pip download failed; try: sudo pacman -S python-pip" >&2; exit 1; }
wheel="$tmp/argus_code-$ver-py3-none-any.whl"
got=$(sha256sum "$wheel" | cut -d' ' -f1)
if [[ "$got" != "$sha" ]]; then
  echo "hash mismatch: expected $sha, got $got. Not installing." >&2
  exit 1
fi
pipx install --python "$py" --force "$wheel"
echo
echo "Installed. Start it with:  argus start      (dashboard on http://localhost:4242, loopback only)"
echo "It reads every Claude Code transcript under ~/.claude and keeps its own database in ~/.argus; 'argus wipe' deletes that database."
