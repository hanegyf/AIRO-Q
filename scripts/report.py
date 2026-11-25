#!/usr/bin/env python3
"""Build .orchestration/report.html: what the orchestrator did, who did it, and what it cost.

usage: python3 scripts/report.py [workspace_dir]     then open .orchestration/report.html in a browser
Reads: .orchestration/events.jsonl, STATE.md, DECISIONS.md and git log.
Standard library only; the page loads nothing from the network.
"""
import html
import json
import os
import subprocess
import sys
import time

root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
orch = os.path.join(root, ".orchestration")
esc = html.escape


def read(path):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return ""


events = []
for line in read(os.path.join(orch, "events.jsonl")).splitlines():
    try:
        events.append(json.loads(line))
    except ValueError:
        pass
try:
    git_log = subprocess.run(["git", "-C", root, "log", "--pretty=%h|%ad|%s", "--date=format:%m-%d %H:%M", "-40"],
                             capture_output=True, text=True, timeout=20).stdout.splitlines()
except Exception:
    git_log = []


def fmt_ts(ts):
    return time.strftime("%m-%d %H:%M:%S", time.localtime(ts))


sub_start = [e for e in events if e.get("event") == "SubagentStart"]
by_type = {}
for e in sub_start:
    by_type[e.get("agent_type")] = by_type.get(e.get("agent_type"), 0) + 1
impl_allowed = sum(1 for e in events if e.get("event") == "agent_allowed" and e.get("type") == "opus-implementer")
impl_done = sum(1 for e in events if e.get("event") == "SubagentStop" and e.get("agent_type") == "opus-implementer")
denied = [e for e in events if e.get("event") in ("agent_denied", "bash_denied")]
colors = {"opus-implementer": "#ef6c00", "opus-reviewer": "#6a1b9a"}


def bars(counts):
    if not counts:
        return "<p>No data yet.</p>"
    top = max(counts.values())
    rows = []
    for i, (k, v) in enumerate(sorted(counts.items(), key=lambda kv: -kv[1])):
        w = 360 * v / top
        rows.append(f'<rect x="150" y="{i * 26 + 4}" width="{w:.0f}" height="18" fill="{colors.get(k, "#1565c0")}"/>'
                    f'<text x="144" y="{i * 26 + 18}" text-anchor="end" font-size="13">{esc(str(k))}</text>'
                    f'<text x="{154 + w:.0f}" y="{i * 26 + 18}" font-size="13">{v}</text>')
    return f'<svg width="560" height="{len(counts) * 26 + 8}" role="img">{"".join(rows)}</svg>'


def table(head, rows):
    h = "".join(f"<th>{esc(c)}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"


# one row per subagent run: SubagentStart and SubagentStop share the agent_id
runs = {}
for e in events:
    if e.get("event") == "SubagentStart":
        runs[e.get("agent_id")] = {"type": e.get("agent_type"), "start": e["ts"], "stop": None, "msg": ""}
    elif e.get("event") == "SubagentStop" and e.get("agent_id") in runs:
        runs[e.get("agent_id")].update(stop=e["ts"], msg=e.get("last_message") or "")
run_rows = []
for r in list(runs.values())[::-1][:40]:
    secs = "running" if r["stop"] is None else str(round(r["stop"] - r["start"])) + " s"
    run_rows.append([esc(str(r["type"])), fmt_ts(r["start"]), secs, esc(r["msg"][:200])])
timeline_rows = []
for e in events[-80:][::-1]:
    detail = e.get("task") or e.get("type") or e.get("agent_type") or ""
    extra = e.get("reason") or e.get("status") or (e.get("last_message") or "")[:100]
    timeline_rows.append([fmt_ts(e["ts"]), esc(str(e.get("event"))), esc(str(detail)), esc(str(extra)[:140])])
page = f"""<!doctype html><meta charset="utf-8"><title>AIRO-Q orchestration report</title>
<style>body{{font:14px/1.45 system-ui,sans-serif;max-width:1000px;margin:24px auto;padding:0 12px;color:#222}}
table{{border-collapse:collapse;width:100%;margin:8px 0}}td,th{{border-bottom:1px solid #ddd;padding:4px 8px;text-align:left;vertical-align:top}}
th{{background:#f4f4f4}}pre{{background:#f7f7f7;padding:8px;overflow:auto;white-space:pre-wrap}}.k{{display:inline-block;margin:0 24px 8px 0}}
.k b{{font-size:22px;display:block}}</style>
<h1>AIRO-Q orchestration report</h1><p>Generated {fmt_ts(time.time())} from {esc(root)}</p>
<div><span class="k"><b>{impl_allowed}</b>opus-implementer runs allowed</span><span class="k"><b>{impl_done}</b>finished</span>
<span class="k"><b>{by_type.get("opus-reviewer", 0)}</b>Opus reviews</span>
<span class="k"><b>{len(denied)}</b>blocked by guard hooks</span></div>
<h2>Subagent runs by type</h2>{bars(by_type)}
<h2>Subagent runs (newest first)</h2>{table(["agent", "started", "duration", "last message"], run_rows)}
<h2>Recent events (newest first)</h2>{table(["time", "event", "who / what", "detail"], timeline_rows)}
<h2>Git history (newest first)</h2><pre>{esc(chr(10).join(git_log))}</pre>
<h2>STATE.md</h2><pre>{esc(read(os.path.join(root, "STATE.md")))}</pre>
<h2>DECISIONS.md</h2><pre>{esc(read(os.path.join(root, "DECISIONS.md")))}</pre>"""
out = os.path.join(orch, "report.html")
os.makedirs(orch, exist_ok=True)
with open(out, "w") as f:
    f.write(page)
print(out)
