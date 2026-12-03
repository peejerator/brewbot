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

# Shared look for every page. Light and dark are each selected, not flipped; series and status
# colours come from the validated reference palette (series 1 blue = player A, series 2 orange = B).
CSS = """
:root { color-scheme: light;
  --bg:#f4f4f1; --card:#ffffff; --sunk:#f7f7f5; --line:#e3e3de; --line2:#d2d2cc;
  --fg:#191919; --muted:#6b6b6b; --faint:#9a9a96;
  --s1:#257de0; --s2:#f47230; --s1-soft:#257de022; --s2-soft:#f4723022;
  --good:#0aac23; --good-fg:#006c10; --bad:#dc3c3d; --bad-fg:#b42324; --warn:#fbb315; --warn-fg:#8a5a00;
  --accent:#257de0; --shadow:0 1px 2px #0000000d; }
@media (prefers-color-scheme: dark) { :root { color-scheme: dark;
  --bg:#121212; --card:#1b1b1b; --sunk:#161616; --line:#2b2b2b; --line2:#3a3a3a;
  --fg:#ececec; --muted:#a0a0a0; --faint:#6f6f6f;
  --s1:#338ced; --s2:#e76624; --s1-soft:#338ced33; --s2-soft:#e7662433;
  --good:#0aac23; --good-fg:#3fd158; --bad:#dc3c3d; --bad-fg:#f07475; --warn:#fbb315; --warn-fg:#fbb315;
  --accent:#338ced; --shadow:none; } }
* { box-sizing:border-box; }
body { margin:0; font:14px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; background:var(--bg); color:var(--fg);
  -webkit-font-smoothing:antialiased; }
a { color:var(--accent); text-decoration:none; } a:hover { text-decoration:underline; }
code, pre, .mono { font-family:ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, monospace; font-size:12.5px; }
.num { font-variant-numeric:tabular-nums; }

/* top bar */
header.top { position:sticky; top:0; z-index:5; display:flex; align-items:center; gap:4px; height:48px; padding:0 20px;
  background:var(--card); border-bottom:1px solid var(--line); }
.brand { display:flex; align-items:center; gap:8px; font-weight:700; font-size:15px; letter-spacing:-.01em; margin-right:18px; color:var(--fg); }
.brand:hover { text-decoration:none; }
.brand i { width:18px; height:18px; border-radius:5px; background:linear-gradient(135deg, var(--s1) 0 50%, var(--s2) 50% 100%); }
header.top nav a { color:var(--muted); padding:6px 10px; border-radius:6px; font-weight:500; }
header.top nav a:hover { background:var(--sunk); color:var(--fg); text-decoration:none; }
header.top nav a.on { color:var(--fg); background:var(--sunk); box-shadow:inset 0 0 0 1px var(--line); }
#clock { margin-left:auto; color:var(--muted); font-size:12px; display:flex; align-items:center; gap:6px; }
#clock.ok::before { content:""; width:7px; height:7px; border-radius:50%; background:var(--good); animation:pulse 2s infinite; }
#clock.err { color:var(--bad-fg); }
@keyframes pulse { 0%,100% { opacity:1 } 50% { opacity:.35 } }

main { max-width:1240px; margin:0 auto; padding:22px 20px 60px; }
.crumbs { font-size:12.5px; color:var(--muted); margin-bottom:6px; } .crumbs a { color:var(--muted); } .crumbs span { margin:0 6px; color:var(--faint); }
.phead { display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:4px; }
h1 { font-size:22px; letter-spacing:-.015em; margin:0; font-weight:650; }
h1 code { font-size:17px; font-weight:600; }
.sub { color:var(--muted); margin:0 0 20px; }
h2 { font-size:13px; font-weight:650; margin:0; }

/* cards */
.card { background:var(--card); border:1px solid var(--line); border-radius:10px; box-shadow:var(--shadow); margin-bottom:16px; min-width:0; }
.card-h { display:flex; align-items:center; gap:10px; padding:11px 16px; border-bottom:1px solid var(--line); }
.card-h .aside { margin-left:auto; color:var(--muted); font-size:12px; font-weight:400; }
.card-b { padding:14px 16px; } .card-b.flush { padding:0; }
.cols { display:grid; grid-template-columns:repeat(auto-fit, minmax(340px, 1fr)); gap:16px; } .cols > .card { margin-bottom:0; }
.cols + .card, .cols + .cols { margin-top:16px; }

/* stat tiles */
.stats { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:12px; margin-bottom:16px; }
.stat { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px 14px; box-shadow:var(--shadow); min-width:0; }
.stat .k { font-size:11.5px; color:var(--muted); font-weight:550; display:flex; align-items:center; gap:6px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.stat .v { font-size:24px; font-weight:650; letter-spacing:-.02em; font-variant-numeric:tabular-nums; margin-top:2px; line-height:1.25; }
.stat .v small { font-size:13px; font-weight:500; color:var(--muted); letter-spacing:0; }
.stat .d { font-size:12px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sw { display:inline-block; width:10px; height:10px; border-radius:3px; flex:none; }

/* tables */
table { border-collapse:collapse; width:100%; }
td, th { text-align:left; padding:8px 16px; vertical-align:top; border-top:1px solid var(--line); }
tr:first-child > td, tr:first-child > th { border-top:0; }
th { color:var(--muted); font-weight:550; font-size:12px; background:var(--sunk); }
tbody tr:hover td { background:var(--sunk); }
td.nw, th.nw { white-space:nowrap; } td.r, th.r { text-align:right; }

/* badges: status is always icon + label, never colour alone */
.pill { display:inline-flex; align-items:center; gap:5px; padding:1px 9px 1px 7px; border-radius:999px; font-size:12px; font-weight:600;
  white-space:nowrap; background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--line2); vertical-align:middle; line-height:20px; }
.pill::before { content:"○"; font-size:10px; }
.pill.good { color:var(--good-fg); background:color-mix(in srgb, var(--good) 12%, transparent); box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--good) 35%, transparent); }
.pill.good::before { content:"✓"; font-size:11px; }
.pill.bad { color:var(--bad-fg); background:color-mix(in srgb, var(--bad) 12%, transparent); box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--bad) 40%, transparent); }
.pill.bad::before { content:"✕"; font-size:10px; }
.pill.warn { color:var(--warn-fg); background:color-mix(in srgb, var(--warn) 14%, transparent); box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--warn) 45%, transparent); }
.pill.warn::before { content:"!"; font-weight:800; }
.pill.live { color:var(--good-fg); background:color-mix(in srgb, var(--good) 12%, transparent); box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--good) 35%, transparent); }
.pill.live::before { content:""; width:7px; height:7px; border-radius:50%; background:var(--good); animation:pulse 1.6s infinite; }
.pill.info { color:var(--accent); background:color-mix(in srgb, var(--accent) 10%, transparent); box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--accent) 35%, transparent); }
.pill.info::before { content:"●"; font-size:8px; }
.pill.plain::before { content:none; } .pill.plain { padding:1px 9px; }
.tag { display:inline-block; padding:0 6px; border-radius:4px; font-size:11.5px; background:var(--sunk); color:var(--muted);
  box-shadow:inset 0 0 0 1px var(--line); font-weight:550; }

.muted { color:var(--muted); } .faint { color:var(--faint); } .small { font-size:12px; }
.good { color:var(--good-fg); } .bad { color:var(--bad-fg); } .warn { color:var(--warn-fg); }
.empty { padding:28px 16px; text-align:center; color:var(--muted); }
pre { background:var(--sunk); border:1px solid var(--line); padding:10px 12px; overflow-x:auto; border-radius:8px; margin:0; white-space:pre-wrap; word-break:break-word; }
details > summary { cursor:pointer; list-style:none; } details > summary::-webkit-details-marker { display:none; }
details > summary::before { content:"▸"; display:inline-block; width:14px; color:var(--faint); transition:transform .12s; }
details[open] > summary::before { transform:rotate(90deg); }
.more { color:var(--muted); font-size:12px; }

/* charts */
.chart { position:relative; }
.chart svg { display:block; width:100%; height:auto; overflow:visible; }
svg text { fill:var(--muted); font-size:11px; font-family:system-ui, sans-serif; font-variant-numeric:tabular-nums; }
svg .grid-line { stroke:var(--line); stroke-width:1; } svg .axis { stroke:var(--line2); stroke-width:1; }
svg .xh { stroke:var(--faint); stroke-width:1; stroke-dasharray:3 3; }
.legend { display:flex; gap:16px; flex-wrap:wrap; font-size:12px; color:var(--muted); margin-bottom:8px; }
.legend span { display:inline-flex; align-items:center; gap:6px; }
.tip { position:absolute; pointer-events:none; background:var(--card); border:1px solid var(--line2); border-radius:8px; padding:6px 9px;
  font-size:12px; box-shadow:0 4px 14px #0000001f; white-space:nowrap; z-index:3; display:none; }
.tip b { font-weight:650; } .tip .row { display:flex; align-items:center; gap:6px; }
.hbar { display:grid; grid-template-columns:minmax(140px, 300px) minmax(0, 1fr); gap:6px 14px; align-items:center; font-size:12.5px; }
.hbar > div { min-width:0; } .hbar .lab { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.hbar svg { height:18px; width:100%; min-width:0; display:block; }
.chips { display:flex; flex-wrap:wrap; gap:4px; } .chips .pill { font-size:11.5px; }
.chips .pill small { font-weight:500; opacity:.8; }
"""

NAV_ITEMS = (("runs", "/", "Runs"), ("status", "/status", "Project status"))


def nav(active: str) -> str:
    links = "".join(f'<a href="{href}"{" class=on" if key == active else ""}>{label}</a>' for key, href, label in NAV_ITEMS)
    return (f'<header class="top"><a class="brand" href="/"><i></i>brewbot</a><nav>{links}</nav>'
            f'<span id="clock"></span></header>')


def page(title: str, body: str, script: str = "", active: str = "") -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>{CSS}</style></head><body>{nav(active)}<main>{body}</main>'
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

def measurement_charts(rows: list[dict]) -> str:
    """One card per unit; one horizontal bar per CSV row on a shared scale. A <title> on each bar is its tooltip."""
    if not rows:
        return '<div class="card"><div class="empty">No measurements (docs/research/measurements.csv missing or empty).</div></div>'
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r.get("unit", "") or "-", []).append(r)
    cards = []
    for unit, rs in groups.items():
        vals = []
        for r in rs:
            try:
                vals.append(float(r["value"]))
            except (KeyError, ValueError, TypeError):
                vals.append(0.0)
        vmax = max(vals + [1e-9])
        cells = []
        for r, v in zip(rs, vals):
            tip = (f"{r.get('metric')} = {r.get('value')} {unit} · {r.get('date')} · {r.get('machine')} · "
                   f"forge {str(r.get('forge_commit', ''))[:9]} · {r.get('source')}")
            pct = max(0.6, v / vmax * 100)
            cells.append(f'<div class="lab" title="{esc(tip)}">{esc(r.get("metric"))}'
                         f'<div class="faint small lab">{esc(r.get("source"))}</div></div>'
                         f'<div style="display:flex;align-items:center;gap:8px"><svg role="img" aria-label="{esc(tip)}" style="flex:1">'
                         f'<title>{esc(tip)}</title><rect x="0" y="3" width="{pct:.2f}%" height="12" rx="3" fill="var(--s1)"/></svg>'
                         f'<span class="num" style="min-width:3.5em;text-align:right">{esc(r.get("value"))}</span></div>')
        cards.append(f'<div class="card"><div class="card-h"><h2>{esc(unit)}</h2><span class="aside">{len(rs)} '
                     f'row{"s" if len(rs) != 1 else ""}</span></div><div class="card-b"><div class="hbar">{"".join(cells)}</div></div></div>')
    table = "".join(f"<tr><td class='nw'>{esc(r.get('date'))}</td><td>{esc(r.get('metric'))}</td><td class='r num nw'>{esc(r.get('value'))} "
                    f"{esc(r.get('unit'))}</td><td class='small muted'>{esc(r.get('machine'))}</td>"
                    f"<td class='small'>{esc(r.get('source'))}</td></tr>" for r in rows)
    return (f'{"".join(cards)}'
            f'<div class="card"><details><summary class="card-h"><h2>Table view</h2>'
            f'<span class="aside">{len(rows)} rows · docs/research/measurements.csv</span></summary>'
            f'<table><tr><th>Date</th><th>Metric</th><th class="r">Value</th><th>Machine</th><th>Source</th></tr>{table}</table></details></div>')


# ------------------------------------------------------------------ page

def pill(text: str, kind: str = "") -> str:
    return f'<span class="pill {kind}">{esc(text)}</span>'


def verdict_kind(v: str) -> str:
    return {"PASS": "good", "VERIFIED": "good", "FAIL": "bad", "UNSATISFIED": "bad", "NOT RUN": "warn"}.get(v.strip().upper(), "")


def verdict_pill(entry: str) -> str:
    v = entry.split("|", 1)[0].strip()
    kind = {"PASS": "good", "FAIL": "bad", "NOT RUN": "warn"}.get(v)
    return pill(v, kind) if kind else ""


def entry_parts(entry: str) -> tuple[str, str, str]:
    """(verdict, provenance, the entry without them) for a `VERDICT | ... | provenance` validation line."""
    parts = [p.strip() for p in entry.split("|")]
    if len(parts) >= 3:
        return parts[0], parts[-1], " | ".join(parts[1:-1])
    return (parts[0] if parts else ""), "", entry


def review_parts(review: str) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """Per-criterion verdicts (`- AC-n: VERDICT | note`) and the other bullets (findings) of a review."""
    per_ac: dict[str, tuple[str, str]] = {}
    other = []
    for item in bullets(review):
        m = re.match(r"(AC-\d+):\s*([A-Z ]+?)\s*(?:\|\s*(.*))?$", item)
        if m:
            per_ac[m.group(1)] = (m.group(2), m.group(3) or "")
        else:
            other.append(item)
    return per_ac, other


def chip(verdict: str, who: str, title: str) -> str:
    """A verdict pill naming who produced it; the full entry is its tooltip."""
    return (f'<span class="pill {verdict_kind(verdict)}" title="{esc(title)}">{esc(verdict)}'
            f'{(" <small>" + esc(who) + "</small>") if who else ""}</span>')


def stat(label: str, value: str, detail: str = "") -> str:
    return f'<div class="stat"><div class="k">{label}</div><div class="v">{value}</div><div class="d">{detail}</div></div>'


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
    review_ac, findings = review_parts(ho["review"])
    active = task["status"] not in ("none", "missing", "")

    # Per-criterion state: failing if any validation entry or the review fails it.
    ac_state = {}
    for ac, _ in task["acs"]:
        ents = [v for v in ho["validation"] if ac and re.search(rf"\b{re.escape(ac)}\b", v)]
        verdicts = [entry_parts(v)[0] for v in ents] + ([review_ac[ac][0]] if ac in review_ac else [])
        kinds = [verdict_kind(v) for v in verdicts]
        ac_state[ac] = (ents, "bad" if "bad" in kinds else "good" if "good" in kinds else "")
    n_ok = sum(1 for _, k in ac_state.values() if k == "good")
    n_bad = sum(1 for _, k in ac_state.values() if k == "bad")
    forge_ok = all(build["forge"].values())

    out = ['<div class="phead"><h1>Project status</h1></div>'
           f'<p class="sub">Branch <code>{esc(gi["branch"])}</code> · generated {esc(time.strftime("%H:%M:%S"))} '
           f'from the repository on each request</p>']

    # Headline tiles
    tiles = [
        stat("Task", pill(task["status"], "info" if task["status"] == "active" else ""),
             f"tier {esc(task['tier'])}" if task["tier"] else "TASK.md"),
        stat("Handoff", pill(ho["status"], {"complete": "good", "blocked": "bad", "in progress": "info"}.get(ho["status"], "")),
             esc(ho["updated"].split(" by ")[0]) if ho["updated"] else "HANDOFF.md"),
        stat("Review", pill(ho["review_outcome"], {"PASS": "good", "FAIL": "bad", "INCONCLUSIVE": "warn"}.get(ho["review_outcome"], "")),
             esc(header_field(ho["review"], "Reviewer")) or "no review recorded"),
    ]
    if task["acs"]:
        tiles.append(stat("Acceptance criteria", f'{n_ok}<small> / {len(task["acs"])}</small>',
                          (f'<span class="bad">{n_bad} failing</span>' if n_bad else "passing, none failing")))
    tiles.append(stat("Determinism", pill(det["result"], {"PASS": "good", "FAIL": "bad"}.get(det["result"], "warn")) if det
                      else pill("none"), esc(det["name"]) if det else "none in runs/"))
    tiles.append(stat("Build", pill("ready", "good") if build["jar"] and forge_ok else pill("incomplete", "bad"),
                      "jar and Forge in ~/.m2" if build["jar"] and forge_ok else "see Build and checks"))
    out.append('<div class="stats">' + "".join(tiles) + "</div>")

    # Task and criteria
    head = '<div class="card-h"><h2>Task</h2><span class="aside">TASK.md · HANDOFF.md</span></div>'
    if not active:
        out.append(f'<div class="card">{head}<div class="empty">No active task.</div></div>')
    else:
        body = f'<div class="card-b"><b>Goal.</b> {esc(task["goal"])}</div>' if task["goal"] else ""
        if task["acs"]:
            rows = []
            for ac, text in task["acs"]:
                ents, _ = ac_state[ac]
                chips = "".join(chip(entry_parts(v)[0], entry_parts(v)[1], v) for v in ents)
                if ac in review_ac:
                    rv, note = review_ac[ac]
                    chips += chip(rv, "review", note)
                ev = f'<div class="chips">{chips}</div>' if chips else '<span class="muted small">no validation entry</span>'
                detail = ""
                if ents or ac in review_ac:
                    lines = "".join(f'<li>{esc(v)}</li>' for v in ents)
                    if ac in review_ac:
                        lines += f'<li><b>Review:</b> {esc(review_ac[ac][0])} | {esc(review_ac[ac][1])}</li>'
                    detail = (f'<details class="more"><summary>evidence</summary><ul style="margin:4px 0 0;padding-left:18px">'
                              f'{lines}</ul></details>')
                rows.append(f"<tr><td class='nw'><b>{esc(ac)}</b></td><td>{esc(text)}{detail}</td><td>{ev}</td></tr>")
            body += ('<table><tr><th>ID</th><th>Criterion</th><th style="width:30%">Validation and review</th></tr>'
                     + "".join(rows) + "</table>")
        out.append(f'<div class="card">{head}{body}</div>')
    if ho["validation"]:
        out.append('<div class="card"><details><summary class="card-h"><h2>All validation entries</h2>'
                   f'<span class="aside">{len(ho["validation"])} entries</span></summary><table>'
                   + "".join(f"<tr><td class='nw'>{pill(entry_parts(v)[0], verdict_kind(entry_parts(v)[0]))}</td>"
                             f"<td class='small'>{esc(entry_parts(v)[2])}</td><td class='small muted nw'>{esc(entry_parts(v)[1])}</td></tr>"
                             for v in ho["validation"])
                   + "</table></details></div>")

    # Review
    if ho["review_outcome"] != "none" or findings:
        meta = " · ".join(f"{k} {esc(header_field(ho['review'], k))}" for k in ("Reviewer", "Reviewed at")
                          if header_field(ho["review"], k))
        items = "".join(f"<li style='margin-bottom:6px'>{esc(f)}</li>" for f in findings)
        out.append(f'<div class="card"><div class="card-h"><h2>Review</h2>'
                   f'{pill(ho["review_outcome"], {"PASS": "good", "FAIL": "bad", "INCONCLUSIVE": "warn"}.get(ho["review_outcome"], ""))}'
                   f'<span class="aside">{meta}</span></div>'
                   + (f'<div class="card-b"><ul style="margin:0;padding-left:18px">{items}</ul></div>' if items else "")
                   + "</div>")

    # Build and checks; decisions
    rows = [f"<tr><td class='nw'>Java build</td><td>{pill('present', 'good') if build['jar'] else pill('missing', 'bad')} "
            f"<code>{esc(build['jar_path'])}</code></td></tr>",
            f"<tr><td class='nw'>Forge in ~/.m2</td><td>{pill('present', 'good') if forge_ok else pill('incomplete', 'bad')}"
            + "".join(f"<div class='small'><code>{esc(k)}</code> <span class='muted'>{esc(v or 'missing')}</span></div>"
                      for k, v in build["forge"].items()) + "</td></tr>"]
    if det is None:
        rows.append('<tr><td class="nw">Last determinism run</td><td class="muted">none in runs/</td></tr>')
    else:
        kind = {"PASS": "good", "FAIL": "bad"}.get(det["result"], "warn")
        rows.append(f'<tr><td class="nw">Last determinism run</td><td>{pill(det["result"], kind)} '
                    f'<a href="/run/{esc(det["name"])}">{esc(det["name"])}</a>'
                    f'{("<div class=small>" + esc(det["summary"]) + "</div>") if det["summary"] else ""}</td></tr>')
    build_card = (f'<div class="card"><div class="card-h"><h2>Build and checks</h2></div><table>{"".join(rows)}</table></div>')
    if decisions:
        dec = "<table>" + "".join(f"<tr><td class='nw'><b>{esc(i)}</b></td><td>{esc(t)}</td>"
                                  f"<td class='nw'>{pill(s, 'good' if s.lower() == 'accepted' else '')}</td></tr>"
                                  for i, t, s in decisions) + "</table>"
    else:
        dec = '<div class="empty">No decisions recorded.</div>'
    dec_card = (f'<div class="card"><div class="card-h"><h2>Decisions</h2><span class="aside">docs/DECISIONS.md</span></div>{dec}</div>')
    out.append(f'<div class="cols">{build_card}{dec_card}</div>')

    # Measurements
    out.append('<h2 style="margin:24px 0 10px;font-size:15px">Measurements</h2>' + measurement_charts(meas))

    # Repository
    tree = pill("clean", "good") if not gi["status"] else pill(f"{len(gi['status'])} changed", "warn")
    repo = f'<div class="card" style="margin-top:16px"><div class="card-h"><h2>Repository</h2>{tree}' \
           f'<span class="aside">branch <code>{esc(gi["branch"])}</code> · last {len(gi["commits"])} commits</span></div>'
    if gi["status"]:
        repo += f'<div class="card-b"><pre>{esc(chr(10).join(gi["status"]))}</pre></div>'
    repo += ("<table>" + "".join(f"<tr><td class='nw'><code>{esc(h)}</code></td><td>{esc(sub)}</td>"
                                 f"<td class='muted small nw r'>{esc(d)}</td></tr>" for h, d, sub in gi["commits"])
             + "</table></div>") if gi["commits"] else '<div class="empty">No git history.</div></div>'
    out.append(repo)
    out.append(f'<p class="faint small">Generated from the repository at {esc(root)}.</p>')
    return page("brewbot status", "".join(out), STATUS_JS, active="status")


# Marks the page as freshly generated in the top bar; the page itself is static.
STATUS_JS = "const c=document.getElementById('clock');c.className='ok';c.textContent='generated '+new Date().toLocaleTimeString();"
