# SPDX-License-Identifier: AGPL-3.0-or-later
"""The project status page served at /status by scripts/serve.py.

Rebuilt from the repository on every request: TASK.md, HANDOFF.md, docs/DECISIONS.md,
git, docs/research/measurements.csv, the build outputs, and the newest determinism run
in runs/. Every part tolerates missing or neutral files. Standard library only.
"""

from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runevents  # noqa: E402

FORGE_MODULES = ("forge-core", "forge-game", "forge-ai", "forge-gui")

# Shared look for every page (light and dark; colours from the validated reference palette).
CSS = """
:root { --bg:#ffffff; --fg:#191919; --muted:#666666; --line:#e2e2e2; --card:#f6f6f6;
  --s1:#257de0; --s2:#f47230; --good:#0aac23; --bad:#dc3c3d; --warn:#b07800; color-scheme: light dark; }
@media (prefers-color-scheme: dark) { :root { --bg:#191919; --fg:#efefef; --muted:#9c9c9c; --line:#383838;
  --card:#222222; --s1:#338ced; --s2:#e76624; --warn:#fbb315; } }
* { box-sizing: border-box; }
body { margin:0; font:14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; background:var(--bg); color:var(--fg); }
header.top { display:flex; gap:1.2em; align-items:baseline; padding:.7em 1.2em; border-bottom:1px solid var(--line); }
header.top b { font-size:1.05em; } header.top a { color:var(--fg); }
main { max-width:1200px; margin:0 auto; padding:1em 1.2em 3em; }
h1 { font-size:1.35em; margin:.2em 0 .6em; } h2 { font-size:1.1em; margin:1.6em 0 .5em; border-bottom:1px solid var(--line); padding-bottom:.2em; }
a { color:var(--s1); }
table { border-collapse:collapse; width:100%; } td, th { text-align:left; padding:.25em .6em .25em 0; vertical-align:top; border-bottom:1px solid var(--line); }
th { color:var(--muted); font-weight:600; }
code, pre, .mono { font-family:ui-monospace, "SFMono-Regular", Menlo, monospace; font-size:12.5px; }
pre { background:var(--card); padding:.6em .8em; overflow-x:auto; border-radius:6px; margin:.3em 0; }
.muted { color:var(--muted); } .small { font-size:12px; }
.pill { display:inline-block; padding:0 .55em; border-radius:999px; font-size:12px; font-weight:600; border:1px solid currentColor; }
.good { color:var(--good); } .bad { color:var(--bad); } .warn { color:var(--warn); }
.grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(330px, 1fr)); gap:1em; }
.card { background:var(--card); border-radius:8px; padding:.7em .9em; }
svg text { fill:var(--muted); font-size:11px; font-family:system-ui, sans-serif; }
svg .grid-line { stroke:var(--line); stroke-width:1; }
"""

NAV = ('<header class="top"><b>brewbot</b><a href="/">Runs</a><a href="/status">Project status</a>'
       '<span class="muted small" id="clock"></span></header>')


def page(title: str, body: str, script: str = "") -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>{CSS}</style></head><body>{NAV}<main>{body}</main>'
            + (f"<script>{script}</script>" if script else "") + "</body></html>")


def esc(s: object) -> str:
    return html.escape(str(s))


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return ""


def sections(text: str) -> dict[str, str]:
    """Maps each `## heading` to its body; the text before the first heading is under ''."""
    out: dict[str, str] = {}
    cur = ""
    buf: list[str] = []
    for line in text.splitlines():
        m = re.match(r"^##\s+(.*?)\s*$", line)
        if m and not line.startswith("###"):
            out[cur] = "\n".join(buf).strip()
            cur, buf = m.group(1), []
        else:
            buf.append(line)
    out[cur] = "\n".join(buf).strip()
    return out


def header_field(text: str, name: str) -> str:
    m = re.search(rf"^{re.escape(name)}:[ \t]*(.*)$", text, re.M)
    return m.group(1).strip() if m else ""


def bullets(body: str) -> list[str]:
    """Top-level `- ` items, with continuation lines joined."""
    items: list[str] = []
    for line in body.splitlines():
        if line.startswith("- "):
            items.append(line[2:].strip())
        elif items and line.startswith("  ") and line.strip():
            items[-1] += " " + line.strip()
    return items


def parse_task(text: str) -> dict:
    s = sections(text)
    acs = []
    for item in bullets(s.get("Acceptance criteria", "")):
        m = re.match(r"(AC-\d+):\s*(.*)", item)
        acs.append((m.group(1), m.group(2)) if m else ("", item))
    return {"status": header_field(text, "Status") or "missing", "tier": header_field(text, "Tier"),
            "goal": s.get("Goal", ""), "acs": acs}


def parse_handoff(text: str) -> dict:
    s = sections(text)
    status = next((ln.strip() for ln in s.get("Status", "").splitlines() if ln.strip()), "missing")
    review = s.get("Review", "")
    outcome = header_field(review, "Outcome") or "none"
    return {"status": status, "validation": bullets(s.get("Validation", "")), "review_outcome": outcome,
            "review": review, "updated": header_field(text, "Last updated")}


def parse_decisions(text: str) -> list[tuple[str, str, str]]:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out = []
    for m in re.finditer(r"^## (D-\d+):\s*(.*)$", text, re.M):
        rest = text[m.end():]
        nxt = re.search(r"^## ", rest, re.M)
        status = header_field(rest[: nxt.start()] if nxt else rest, "Status")
        out.append((m.group(1), m.group(2).strip(), status))
    return out


def git(root: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def git_info(root: Path) -> dict:
    log = git(root, "log", "-20", "--format=%h%x09%ad%x09%s", "--date=short")
    commits = [ln.split("\t", 2) for ln in log.splitlines() if ln.count("\t") >= 2]
    return {"branch": git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() or "unknown",
            "commits": commits, "status": [ln for ln in git(root, "status", "--short").splitlines() if ln]}


def read_measurements(path: Path) -> list[dict]:
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def build_state(root: Path, m2: Path) -> dict:
    jar = root / "engine-spike" / "target" / "engine-spike.jar"
    forge = {}
    for mod in FORGE_MODULES:
        d = m2 / "repository" / "forge" / mod
        jars = sorted(d.glob("*/*.jar")) if d.is_dir() else []
        forge[mod] = jars[-1].parent.name if jars else None
    return {"jar": jar.is_file(), "jar_path": jar.relative_to(root), "forge": forge}


def last_determinism(runs: Path) -> dict | None:
    if not runs.is_dir():
        return None
    dirs = sorted((d for d in runs.iterdir() if d.is_dir() and d.name.startswith("determinism-")),
                  key=lambda d: d.name)
    if not dirs:
        return None
    d = dirs[-1]
    lines = read_text(d / "determinism.log").splitlines()
    summary = next((ln for ln in reversed(lines) if ln.startswith("determinism: ")), None)
    if summary is None:
        age = time.time() - runevents.last_modified(d)
        result = "running" if age < 120 else "unfinished"
    else:
        result = "PASS" if "PASS" in summary else "FAIL"
    return {"name": d.name, "result": result, "summary": summary, "lines": lines}


# ------------------------------------------------------------------ charts

def bar_chart(rows: list[dict], unit: str) -> str:
    """Horizontal bars, one per measurement row, single series; a <title> on each bar is its tooltip."""
    vals = []
    for r in rows:
        try:
            vals.append(float(r["value"]))
        except (KeyError, ValueError):
            vals.append(0.0)
    vmax = max(vals + [1e-9])
    label_w, bar_w, row_h = 150, 150, 22
    h = row_h * len(rows) + 6
    parts = [f'<svg role="img" width="100%" viewBox="0 0 {label_w + bar_w + 70} {h}" preserveAspectRatio="xMinYMin meet">']
    for i, (r, v) in enumerate(zip(rows, vals)):
        y = 3 + i * row_h
        w = max(2.0, v / vmax * bar_w)
        lab = f"{r.get('date', '')} {r.get('source', '')}"
        short = lab if len(lab) <= 26 else lab[:25] + "…"
        tip = f"{r.get('value')} {unit} · {r.get('date')} · {r.get('machine')} · forge {r.get('forge_commit', '')[:9]} · {r.get('source')}"
        parts.append(f'<g><title>{esc(tip)}</title>'
                     f'<text x="0" y="{y + 14}">{esc(short)}</text>'
                     f'<rect x="{label_w}" y="{y + 3}" width="{w:.1f}" height="{row_h - 8}" rx="3" fill="var(--s1)"/>'
                     f'<text x="{label_w + w + 5:.1f}" y="{y + 14}" style="fill:var(--fg)">{esc(r.get("value"))}</text></g>')
    parts.append("</svg>")
    return "".join(parts)


def measurement_charts(rows: list[dict]) -> str:
    if not rows:
        return '<p class="muted">No measurements (docs/research/measurements.csv missing or empty).</p>'
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        groups.setdefault((r.get("metric", "?"), r.get("unit", "")), []).append(r)
    cards = []
    for (metric, unit), rs in groups.items():
        cards.append(f'<div class="card"><b>{esc(metric)}</b> <span class="muted small">{esc(unit)}, '
                     f'{len(rs)} row{"s" if len(rs) != 1 else ""}</span>{bar_chart(rs, unit)}</div>')
    table = "".join(f"<tr><td>{esc(r.get('date'))}</td><td>{esc(r.get('metric'))}</td><td>{esc(r.get('value'))} "
                    f"{esc(r.get('unit'))}</td><td class='small'>{esc(r.get('machine'))}</td>"
                    f"<td class='small'>{esc(r.get('source'))}</td></tr>" for r in rows)
    return (f'<div class="grid">{"".join(cards)}</div><details><summary class="small">Table view</summary>'
            f'<table><tr><th>Date</th><th>Metric</th><th>Value</th><th>Machine</th><th>Source</th></tr>{table}</table></details>')


# ------------------------------------------------------------------ page

def pill(text: str, kind: str = "") -> str:
    return f'<span class="pill {kind}">{esc(text)}</span>'


def render(root: Path, m2: Path | None = None, runs: Path | None = None) -> str:
    m2 = m2 or Path.home() / ".m2"
    runs = runs or root / "runs"
    task = parse_task(read_text(root / "TASK.md"))
    ho = parse_handoff(read_text(root / "HANDOFF.md"))
    decisions = parse_decisions(read_text(root / "docs" / "DECISIONS.md"))
    gi = git_info(root)
    build = build_state(root, m2)
    det = last_determinism(runs)
    meas = read_measurements(root / "docs" / "research" / "measurements.csv")

    out = ["<h1>Project status</h1>"]
    # Task
    active = task["status"] not in ("none", "missing", "")
    out.append(f"<h2>Task</h2><p>TASK.md {pill(task['status'], 'good' if task['status'] == 'active' else '')} "
               f"{('tier ' + esc(task['tier'])) if task['tier'] else ''} · HANDOFF.md {pill(ho['status'])} "
               f"· review {pill(ho['review_outcome'], {'PASS': 'good', 'FAIL': 'bad'}.get(ho['review_outcome'], ''))}"
               f"{(' · <span class=muted>handoff updated ' + esc(ho['updated']) + '</span>') if ho['updated'] else ''}</p>")
    if not active:
        out.append('<p class="muted">No active task.</p>')
    if task["goal"]:
        out.append(f"<p><b>Goal.</b> {esc(task['goal'])}</p>")
    if task["acs"]:
        rows = []
        for ac, text in task["acs"]:
            ents = [v for v in ho["validation"] if ac and re.search(rf"\b{re.escape(ac)}\b", v)]
            ev = "".join(f'<div class="small">{verdict_pill(v)} {esc(v)}</div>' for v in ents) or \
                '<span class="muted small">no validation entry</span>'
            rows.append(f"<tr><td><b>{esc(ac)}</b></td><td class='small'>{esc(text)}</td><td>{ev}</td></tr>")
        out.append("<table><tr><th>ID</th><th>Criterion</th><th>Validation (HANDOFF.md)</th></tr>"
                   + "".join(rows) + "</table>")
    if ho["validation"]:
        out.append("<details><summary class='small'>All validation entries</summary>"
                   + "".join(f"<div class='small'>{verdict_pill(v)} {esc(v)}</div>" for v in ho["validation"])
                   + "</details>")

    # Health: build, determinism
    forge_ok = all(build["forge"].values())
    out.append("<h2>Build and checks</h2><table>")
    out.append(f"<tr><td>Java build</td><td>{pill('present', 'good') if build['jar'] else pill('missing', 'bad')} "
               f"<code>{esc(build['jar_path'])}</code></td></tr>")
    out.append(f"<tr><td>Forge in ~/.m2</td><td>{pill('present', 'good') if forge_ok else pill('incomplete', 'bad')} "
               + ", ".join(f"<code>{esc(k)}</code> {esc(v or 'missing')}" for k, v in build["forge"].items())
               + "</td></tr>")
    if det is None:
        out.append('<tr><td>Last determinism run</td><td class="muted">none in runs/</td></tr>')
    else:
        kind = {"PASS": "good", "FAIL": "bad"}.get(det["result"], "warn")
        out.append(f'<tr><td>Last determinism run</td><td>{pill(det["result"], kind)} '
                   f'<a href="/run/{esc(det["name"])}">{esc(det["name"])}</a>'
                   f'{(" · " + esc(det["summary"])) if det["summary"] else ""}</td></tr>')
    out.append("</table>")

    # Measurements
    out.append("<h2>Measurements</h2>" + measurement_charts(meas))

    # Decisions
    out.append("<h2>Decisions</h2>")
    if decisions:
        out.append("<table>" + "".join(f"<tr><td><b>{esc(i)}</b></td><td>{esc(t)}</td><td class='muted small'>{esc(s)}</td></tr>"
                                       for i, t, s in decisions) + "</table>")
    else:
        out.append('<p class="muted">No decisions recorded.</p>')

    # Git
    out.append(f"<h2>Repository</h2><p>Branch <code>{esc(gi['branch'])}</code> · working tree "
               + (pill("clean", "good") if not gi["status"] else pill(f"{len(gi['status'])} changed", "warn")) + "</p>")
    if gi["status"]:
        out.append("<pre>" + esc("\n".join(gi["status"])) + "</pre>")
    out.append("<table>" + "".join(f"<tr><td><code>{esc(h)}</code></td><td class='muted small'>{esc(d)}</td><td>{esc(s)}</td></tr>"
                                   for h, d, s in gi["commits"]) + "</table>")
    out.append(f'<p class="muted small">Generated from the repository at {esc(root)} on each request.</p>')
    return page("brewbot status", "".join(out))


def verdict_pill(entry: str) -> str:
    v = entry.split("|", 1)[0].strip()
    kind = {"PASS": "good", "FAIL": "bad", "NOT RUN": "warn"}.get(v)
    return pill(v, kind) if kind else ""
