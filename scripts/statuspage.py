# SPDX-License-Identifier: AGPL-3.0-or-later
"""The project status page served at /status by scripts/serve.py.

Rebuilt from the repository on every request: TASK.md, HANDOFF.md, docs/DECISIONS.md,
git, docs/research/measurements.csv, the build outputs, and the newest determinism run
in runs/. Every part tolerates missing or neutral files. Standard library only.
"""

from __future__ import annotations

import csv
import math
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runevents  # noqa: E402
import ui  # noqa: E402
from ui import esc  # noqa: E402

FORGE_MODULES = ("forge-core", "forge-game", "forge-ai", "forge-gui")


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
    return {
        "status": header_field(text, "Status") or "missing",
        "tier": header_field(text, "Tier"),
        "goal": s.get("Goal", ""),
        "acs": acs,
    }


def parse_handoff(text: str) -> dict:
    s = sections(text)
    status = next((ln.strip() for ln in s.get("Status", "").splitlines() if ln.strip()), "missing")
    review = s.get("Review", "")
    outcome = header_field(review, "Outcome") or "none"
    return {
        "status": status,
        "validation": bullets(s.get("Validation", "")),
        "review_outcome": outcome,
        "review": review,
        "updated": header_field(text, "Last updated"),
    }


def parse_decisions(text: str) -> list[tuple[str, str, str]]:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out = []
    for m in re.finditer(r"^## (D-\d+):\s*(.*)$", text, re.M):
        rest = text[m.end() :]
        nxt = re.search(r"^## ", rest, re.M)
        status = header_field(rest[: nxt.start()] if nxt else rest, "Status")
        out.append((m.group(1), m.group(2).strip(), status))
    return out


def git(root: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def git_info(root: Path) -> dict:
    log = git(root, "log", "-20", "--format=%h%x09%ad%x09%s", "--date=short")
    commits = [ln.split("\t", 2) for ln in log.splitlines() if ln.count("\t") >= 2]
    return {
        "branch": git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() or "unknown",
        "commits": commits,
        "status": [ln for ln in git(root, "status", "--short").splitlines() if ln],
    }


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
    dirs = sorted((d for d in runs.iterdir() if d.is_dir() and d.name.startswith("determinism-")), key=lambda d: d.name)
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


# ------------------------------------------------------------------ measurements

SERIES_COLOURS = ("var(--gold)", "var(--neutral)", "var(--a)", "var(--b)")


def throughput_runs(rows: list[dict]) -> tuple[list, list]:
    """The throughput trend: one point per recorded run (consecutive rows sharing date and source), with
    games/s per thread count, after the first 10 games where recorded. Returns (runs, series)."""
    runs: list[tuple[tuple, dict]] = []
    for r in rows:
        m = re.fullmatch(r"throughput(_after10)?_threads(\d+)", r.get("metric") or "")
        try:
            v = float(r.get("value") or "")
        except ValueError:
            continue
        if not m:
            continue
        key = (r.get("date") or "", r.get("source") or "")
        if not runs or runs[-1][0] != key:
            runs.append((key, {}))
        cur = runs[-1][1].setdefault(m.group(2), {})
        cur["after" if m.group(1) else "all"] = v
    threads = sorted({t for _, d in runs for t in d}, key=int, reverse=True)
    series = [
        [t, f"{t} thread{'s' if t != '1' else ''}", SERIES_COLOURS[i % len(SERIES_COLOURS)]]
        for i, t in enumerate(threads)
    ]
    points = [[key[0][5:] or key[0], {t: v.get("after", v.get("all")) for t, v in d.items()}] for key, d in runs]
    return points, series


def chip(verdict: str, title: str = "") -> str:
    kind = verdict_kind(verdict) or "none"
    return f'<span class="chip {kind}"{f" title={chr(34)}{esc(title)}{chr(34)}" if title else ""}>{esc(verdict or "–")}</span>'


def verdict_kind(v: str) -> str:
    return {"PASS": "good", "VERIFIED": "good", "FAIL": "bad", "UNSATISFIED": "bad", "NOT RUN": "warn"}.get(
        v.strip().upper(), ""
    )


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


def plain(md: str) -> str:
    """Markdown text without code ticks and emphasis marks, on one line."""
    return " ".join(re.sub(r"[`*]", "", md).split())


def details(title: str, aside: str, inner: str) -> str:
    return (
        f'<details class="files"><summary>{title} <span class="aside" style="margin-left:8px;font-weight:500;color:var(--muted)">'
        f"{aside}</span></summary>{inner}</details>"
    )


# ------------------------------------------------------------------ page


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

    # Per criterion: its validation entries and review verdict; failing if any of them fails.
    ac_state = {}
    for ac, _ in task["acs"]:
        ents = [v for v in ho["validation"] if ac and re.search(rf"\b{re.escape(ac)}\b", v)]
        verdicts = [entry_parts(v)[0] for v in ents] + ([review_ac[ac][0]] if ac in review_ac else [])
        kinds = [verdict_kind(v) for v in verdicts]
        ac_state[ac] = (
            ents,
            "bad" if "bad" in kinds else "good" if "good" in kinds else "warn" if "warn" in kinds else "none",
        )
    n_acs = len(task["acs"])
    count = {k: sum(1 for _, s in ac_state.values() if s == k) for k in ("good", "bad", "warn", "none")}
    forge_ok = all(build["forge"].values())
    review_kind = {"PASS": "good", "FAIL": "bad", "INCONCLUSIVE": "warn"}.get(ho["review_outcome"], "none")
    sym = {"good": "✓", "bad": "✕", "warn": "!", "none": "–"}

    # The card: the task, its criteria in the art box; face down when there is no task.
    if active:
        gems = "".join(
            f'<span class="gem {ac_state[ac][1]}" title="{esc(ac)}: {esc(text)}"><b>{esc(ac[3:] or "?")}<span aria-hidden="true">'
            f'{sym[ac_state[ac][1]]}</span></b><span class="gl">{esc(plain(text))}</span></span>'
            for ac, text in task["acs"]
        )
        rows = []
        for ac, text in task["acs"]:
            ents, _ = ac_state[ac]
            chips = "".join(chip(entry_parts(v)[0], v) for v in ents) + (
                chip(review_ac[ac][0], "review: " + review_ac[ac][1]) if ac in review_ac else ""
            )
            ev = "".join(f"<li>{esc(v)}</li>" for v in ents) + (
                f"<li><b>Review:</b> {esc(review_ac[ac][0])} | {esc(review_ac[ac][1])}</li>" if ac in review_ac else ""
            )
            rows.append(
                f"<tr><td><b>{esc(ac)}</b></td><td>{esc(text)}</td><td>{chips or '<span class=muted>no validation entry</span>'}"
                f"{f'<ul class=ev>{ev}</ul>' if ev else ''}</td></tr>"
            )
        big = (
            '<div class="scroll"><table class="actable"><tr><th>ID</th><th>Criterion</th><th>Validation and review</th></tr>'
            + "".join(rows)
            + "</table></div>"
        )
        nrows = max(1, math.ceil(n_acs / 3))
        art = (
            f'<div class="gems" style="grid-template-rows:repeat({nrows}, minmax(0,1fr))">{gems}</div>'
            if task["acs"]
            else '<div class="nochart">No acceptance criteria.</div>'
        )
        setsym = ui.ring(
            [
                ("var(--good)", count["good"]),
                ("var(--bad)", count["bad"]),
                ("var(--warn)", count["warn"]),
                ("transparent", count["none"]),
            ]
        )
        updated = ho["updated"].split(" by ")[0] if ho["updated"] else ""
        text = (
            f'<div class="goal" title="{esc(plain(task["goal"]))}">{esc(plain(task["goal"])) or "<span class=muted>No goal in TASK.md.</span>"}</div>'
            f'<div class="fl">Handoff {esc(ho["status"])}{(" · updated " + esc(updated)) if updated else ""}</div>'
        )
        hero = ui.card(
            f'<code style="font-size:inherit">{esc(gi["branch"])}</code>',
            '<span class="cost"><i class="pip pW"></i></span>',
            art,
            "Acceptance criteria",
            "",
            f"Task — {esc((task['tier'] or 'task').capitalize())}",
            f'<span title="{count["good"]} of {n_acs} pass">{setsym}</span>',
            text,
            f'<span style="color:var(--good)">{count["good"]}</span><span class="s">/</span>{n_acs}',
            f"TASK.md · {esc(task['status'])}",
            art_big=big,
        )
        h1 = f"{count['good']} of {n_acs} criteria pass" if n_acs else "Task without criteria"
        sub = (
            f"<span>{esc((task['tier'] or '').capitalize() + ' task').strip()}</span><span>Handoff <b>{esc(ho['status'])}</b></span>"
            + (f'<span class="bad">{count["bad"]} failing</span>' if count["bad"] else "")
            + (f"<span>{count['none']} not started</span>" if count["none"] else "")
        )
    else:
        hero = ui.back("No active task", bid="task-back")
        h1, sub = "No active task", "<span>TASK.md and HANDOFF.md are neutral.</span>"

    det_kind = {"PASS": "good", "FAIL": "bad"}.get(det["result"], "warn") if det else "none"
    det_v = (
        f'<a href="/run/{esc(det["name"])}" style="color:inherit">{esc(det["result"].capitalize() if det["result"] in ("PASS", "FAIL") else det["result"])}</a>'
        if det
        else "None"
    )
    facts = (
        '<div class="facts">'
        + ui.fact(
            det_kind,
            {"good": "✓", "bad": "✕", "warn": "●", "none": "–"}[det_kind],
            "Determinism",
            det_v,
            f"{det['name']}: {det['summary'] or det['result']}" if det else "none in runs/",
        )
        + ui.fact(
            "good" if build["jar"] and forge_ok else "bad",
            "✓" if build["jar"] and forge_ok else "✕",
            "Build",
            "Ready" if build["jar"] and forge_ok else "Incomplete",
            "jar and Forge in ~/.m2" if build["jar"] and forge_ok else "see Build and checks",
        )
        + ui.fact(
            review_kind,
            sym[review_kind],
            "Review",
            esc(ho["review_outcome"].capitalize() if ho["review_outcome"] != "none" else "None"),
            header_field(ho["review"], "Reviewer") or "no review recorded",
        )
        + (
            ui.fact("warn", "!", "Uncommitted", f"{len(gi['status'])} file{'s' if len(gi['status']) != 1 else ''}")
            if gi["status"]
            else ui.fact("good", "✓", "Working tree", "Clean")
        )
        + "</div>"
    )

    points, series = throughput_runs(meas)
    tkey = (
        "".join(f'<span><i style="background:{c}"></i>{esc(lab)}</span>' for _, lab, c in series)
        + "<span>games/s</span>"
    )
    if points:
        last = points[-1]
        latest = " · ".join(f"{esc(lab)} <b>{last[1][k]:g}</b>" for k, lab, _ in series if last[1].get(k) is not None)
        trend = (
            ui.plate("Throughput by run", "", tkey, full=True, attrs='data-chart="trend" data-src="trend"')
            + f'<p class="note" style="margin-top:6px">Latest run ({esc(last[0])}): {latest} games/s</p>'
        )
    else:
        trend = '<p class="empty">No measurements (docs/research/measurements.csv missing or empty).</p>'

    crumb = f'<div class="crumb">Project status · branch <code>{esc(gi["branch"])}</code></div>'
    head = f'<div class="head">{crumb}<h1>{esc(h1)}</h1><div class="sub">{sub}</div>{facts}</div>'
    out = [f'<section class="hero">{hero}{head}<div class="rest"><div class="plates">{trend}</div></div></section>']

    # Validation (every entry) beside build and checks
    if not active:
        val = '<p class="note">No active task.</p>'
    elif ho["validation"]:
        val = (
            '<ul class="entries">'
            + "".join(
                f'<li><span>{chip(entry_parts(v)[0])}</span><span>{esc(entry_parts(v)[2])} <span class="who">· {esc(entry_parts(v)[1])}</span></span></li>'
                for v in ho["validation"]
            )
            + "</ul>"
        )
    else:
        val = '<p class="note">No validation entries yet.</p>'
    forge = "".join(
        f'<div><code>{esc(k)}</code> <span class="{"muted" if v else "bad"}">{esc(v or "missing")}</span></div>'
        for k, v in build["forge"].items()
    )
    if det is None:
        detrow = '<span class="muted">none in runs/</span>'
    else:
        detrow = (
            f'{chip(det["result"] if det["result"] in ("PASS", "FAIL") else det["result"])} <a href="/run/{esc(det["name"])}">{esc(det["name"])}</a>'
            + (f'<div class="small">{esc(det["summary"])}</div>' if det["summary"] else "")
        )
    buildkv = (
        f'<div class="kv"><span>Java build</span><span>{"<span class=ok>✓ present</span>" if build["jar"] else "<span class=bad>✕ missing</span>"} '
        f"<code>{esc(build['jar_path'])}</code></span><span>Forge in ~/.m2</span><span>{forge}</span>"
        f"<span>Last determinism run</span><span>{detrow}</span></div>"
    )
    out.append(
        f'<div class="cols"><div><div class="sh"><h2>Validation</h2><span class="aside">HANDOFF.md · {len(ho["validation"])} entries</span></div>{val}</div>'
        f'<div><div class="sh"><h2>Build and checks</h2></div>{buildkv}</div></div>'
    )

    # Review, when there is one
    if ho["review_outcome"] != "none" or findings:
        meta = " · ".join(
            f"{k} {esc(header_field(ho['review'], k))}"
            for k in ("Reviewer", "Reviewed at")
            if header_field(ho["review"], k)
        )
        items = "".join(f"<li><span></span><span>{esc(f)}</span></li>" for f in findings)
        out.append(
            f'<section><div class="sh"><h2>Review</h2>{chip(ho["review_outcome"])}<span class="aside">{meta}</span></div>'
            + (f'<ul class="entries">{items}</ul>' if items else "")
            + "</section>"
        )

    # Commits beside decisions
    com = (
        "".join(
            f'<li><code>{esc(h)}</code><span>{esc(s)}</span><span class="d">{esc(d[5:])}</span></li>'
            for h, d, s in gi["commits"][:8]
        )
        if gi["commits"]
        else ""
    )
    dec = "".join(
        f'<li><code>{esc(i)}</code><span>{esc(t)}</span><span class="d">{chip(s) if s.lower() != "accepted" else "<span class=ok title=Accepted>✓</span>"}</span></li>'
        for i, t, s in decisions
    )
    out.append(
        f'<div class="cols"><div><div class="sh"><h2>Commits</h2><span class="aside">branch {esc(gi["branch"])}</span></div>'
        + (f'<ul class="list">{com}</ul>' if com else '<p class="empty">No git history.</p>')
        + '</div><div><div class="sh"><h2>Decisions</h2><span class="aside">docs/DECISIONS.md</span></div>'
        + (f'<ul class="list">{dec}</ul>' if dec else '<p class="empty">No decisions recorded.</p>')
        + "</div></div>"
    )

    # Everything else on demand
    if meas:
        table = "".join(
            f"<tr><td>{esc(r.get('date'))}</td><td><code>{esc(r.get('metric'))}</code></td><td class='r num'>{esc(r.get('value'))} {esc(r.get('unit'))}</td>"
            f"<td class='small'>{esc(r.get('machine'))}</td><td class='small'>{esc(r.get('source'))}</td></tr>"
            for r in meas
        )
        out.append(
            details(
                "Measurements",
                f"{len(meas)} rows · docs/research/measurements.csv",
                f'<div class="scroll"><table><tr><th>Date</th><th>Metric</th><th class="r">Value</th><th>Machine</th><th>Source</th></tr>{table}</table></div>',
            )
        )
    if gi["status"]:
        out.append(
            details(
                "Uncommitted changes",
                f"{len(gi['status'])} file{'s' if len(gi['status']) != 1 else ''}",
                f"<pre>{esc(chr(10).join(gi['status']))}</pre>",
            )
        )
    out.append(f'<p class="note small">Generated from the repository at {esc(root)} on each request.</p>')
    return ui.page(
        "Project status · brewbot",
        "".join(out),
        STATUS_JS,
        active="status",
        data={"trend": {"runs": points, "series": series}},
    )


# The page is static: the clock says when it was generated.
STATUS_JS = "const c=document.getElementById('clock');c.textContent='generated '+new Date().toLocaleTimeString();"
