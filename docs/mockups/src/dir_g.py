# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction E3: E2 with most of the words removed. Labels instead of sentences, no paragraphs,
details in tooltips and behind disclosure. Reuses E2's styles and chart code."""

import json
import statistics

from common import esc, banner, doc
import data as D
import dir_f as F

LABEL = 'Direction E3 — "Match report", less text'
FILES = [("/status", "r1d-e3-report-status.html"), ("batch view (live)", "r1d-e3-report-batch.html")]

CSS = (
    F.CSS
    + """
.head { padding-top:26px; }
.figs { margin-top:20px; }
.fig b { font-size:30px; }
.sh { margin-bottom:10px; }
section { padding-top:28px; }
.crash { gap:4px 12px; }
.crash .x { width:20px; height:20px; border-radius:50%; background:var(--bad); color:var(--bg); display:inline-grid; place-items:center; font-size:12px; font-weight:800; align-self:center; }
.st .id { margin-top:10px; }
.st .nm { font-size:14px; font-weight:600; }
"""
)

# Shorter chart labels than E2.
JS = (
    F.BATCH_JS.replace("${S.deckA} ahead</text>", "A ahead</text>")
    .replace("${S.deckB} ahead</text>", "B ahead</text>")
    .replace("${n - fin} still to play</text>", "${n - fin} to play</text>")
    .replace(
        'g += `<text x="${L}" y="${y0 - 8}">Turns per game</text>`;',
        'g += `<text x="${L}" y="${y0 - 8}">turns</text>`;',
    )
    .replace(
        """<text x="${x + bw / 2 + 6}" y="${y0 - 8}" style="fill:var(--bad)" font-weight="650">Crash, game ${r[2]}</text>""",
        """<text x="${x + bw / 2}" y="${T - 2}" text-anchor="middle" style="fill:var(--bad)" font-weight="800">✕</text>""",
    )
    .replace("${v === 0 ? 'Game 1 to finish' : v}", "${v === 0 ? 'games' : v}")
    .replace("${S.deckA} wins, median ${S.medA} turns", "A wins · median ${S.medA}")
    .replace("${S.deckB} wins, median ${S.medB} turns", "B wins · median ${S.medB}")
    .replace("Mean ${S.mean.toFixed(2)} games/s", "mean ${S.mean.toFixed(2)}")
)


def batch():
    C = D.C
    order = sorted((g for g in D.games if g["state"] in ("done", "crashed")), key=lambda g: g["t_end"])
    med = {k: statistics.median(g["turns"] for g in D.games if g.get("result") == k) for k in "AB"}
    bw = 30
    bk = [0] * (int(D.ELAPSED // bw) + 1)
    for g in order:
        bk[min(len(bk) - 1, int(g["t_end"] // bw))] += 1
    payload = {
        "total": D.TOTAL,
        "running": C["running"],
        "deckA": D.DECK_A,
        "deckB": D.DECK_B,
        "medA": med["A"],
        "medB": med["B"],
        "order": [[g["result"], g["turns"], g["game"], g["seed"], g["file"]] for g in order],
        "hist": [[lo, a, b] for lo, a, b in D.HIST],
        "rate": [[(i + 1) * bw, round(b / bw, 3)] for i, b in enumerate(bk)],
        "mean": round(D.RATE_ALL, 4),
    }
    leader = D.DECK_B if C["B"] > C["A"] else D.DECK_A
    hi, lo = max(C["A"], C["B"]), min(C["A"], C["B"])
    segs = [
        ("var(--a)", C["A"]),
        ("var(--b)", C["B"]),
        ("var(--neutral)", C["timeout"] + C["draw"]),
        ("var(--bad)", C["crash"]),
        ("var(--good)", C["running"]),
    ]
    meter = (
        '<div class="meter" aria-hidden="true">'
        + "".join(f'<i style="flex:{v};background:{c}"></i>' for c, v in segs if v)
        + f'<i style="flex:{C["queued"]}"></i></div>'
    )
    figs = (
        f'<div class="figs"><div class="fig"><span>Played</span><b>{C["done"]}<small> / {D.TOTAL}</small></b>{meter}</div>'
        f'<div class="fig" title="{C["A"]} wins"><span><span style="color:var(--a);font-weight:700">A</span> {esc(D.DECK_A)}</span><b style="color:var(--a)">{D.PCT_A:.0f}%</b></div>'
        f'<div class="fig" title="{C["B"]} wins"><span><span style="color:var(--b);font-weight:700">B</span> {esc(D.DECK_B)}</span><b style="color:var(--b)">{D.PCT_B:.0f}%</b></div>'
        f'<div class="fig" title="{D.RATE_ALL:.2f} games a second"><span>Left</span><b>{round(D.ETA / 60)}<small> min</small></b></div>'
        f'<div class="fig bad" title="{C["timeout"]} timeout, {C["draw"]} draws"><span>Crashed</span><b>{C["crash"]}</b></div></div>'
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    crashline = (
        f'<div class="crash" role="alert" title="{esc(crash["error"])} · {crash["file"]}, seed {crash["seed"]}"><span class="x" aria-hidden="true">✕</span>'
        f'<b>Game {crash["game"]} crashed, turn {crash["turns"]}</b><code>{esc(crash["error"].split()[0])}</code><a href="#">Open</a></div>'
    )
    runs = "".join(
        f'<a class="run" href="#" title="seed {g["seed"]}, {g["file"]}"><div class="g"><b>Game {g["game"]}</b></div>'
        f'<div class="l a">{g["life"][0]}</div><div class="sp" data-s="{esc(json.dumps([[20, 20]] + [list(p) for p in g["series"]]))}"></div>'
        f'<div class="l b">{g["life"][1]}</div><div class="t"><b>Turn {g["turn"]}</b></div></a>'
        for g in D.games
        if g["state"] == "running"
    )
    files = "".join(
        f'<tr><td><code>{r["file"]}</code></td><td class="num">{r["seeds"]}</td><td class="r num">{r["done"]} / {r["total"]}</td><td class="r num">{r["kb"]} KB</td></tr>'
        for r in D.JVM_ROWS
    )
    key = "".join(
        f'<span><i style="background:{c}"></i>{t}</span>'
        for c, t in (
            ("var(--a)", "A won"),
            ("var(--b)", "B won"),
            ("var(--neutral)", "Other"),
            ("var(--bad)", "Crash"),
            ("var(--good)", "Running"),
        )
    )
    body = (
        F.top("runs", True) + '<main class="wrap">'
        f'<div class="head"><div class="crumb"><a href="#">Runs</a> / <code>{D.RUN_ID}</code></div><h1>{esc(leader)} leads {hi}–{lo}</h1></div>'
        + figs
        + crashline
        + f'<section><div class="sh"><h2>Lead</h2><div class="key right">{key}</div></div><div class="pic" id="worm"></div></section>'
        f'<section><div class="sh"><h2>Running</h2><div class="key right"><span style="color:var(--a);font-weight:650">A life</span><span style="color:var(--b);font-weight:650">B life</span></div></div><div class="rows">{runs}</div></section>'
        '<section class="cols"><div><div class="sh"><h2>Game length</h2></div><div class="chart" id="len"></div></div>'
        '<div><div class="sh"><h2>Pace</h2><p class="right">games/s</p></div><div class="chart" id="pace"></div></div></section>'
        f'<details><summary>Event files</summary><div class="scroll"><table><tr><th>File</th><th>Seeds</th><th class="r">Games</th><th class="r">Size</th></tr>{files}</table></div></details>'
        '<div style="height:48px"></div></main>'
        f'<script type="application/json" id="data">{json.dumps(payload)}</script><script>{JS}</script>'
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1d", LABEL, FILES, FILES[1][1]) + body)


def status():
    K = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}
    st = "".join(
        f'<a class="st {K[s][0]}" href="#" title="{i}: {esc(t)} ({(s + ", " + w) if s else "no entry yet"})"><span class="dot" aria-hidden="true">{K[s][1]}</span>'
        f'<span class="id">{i}</span><span class="nm">{F.SHORT[i]}</span></a>'
        for i, t, s, w in D.ACS
    )
    figs = (
        f'<div class="figs"><div class="fig"><span>Criteria</span><b>{n["PASS"]}<small> / 9</small></b></div>'
        '<div class="fig"><span>Review</span><b style="color:var(--muted)">None</b></div>'
        '<div class="fig" title="10 of 10 seeds identical"><span>Determinism</span><b class="ok">Pass</b></div>'
        '<div class="fig" title="jar and 4 Forge modules"><span>Build</span><b class="ok">Ready</b></div>'
        '<div class="fig"><span>Uncommitted</span><b class="wn">3</b></div></div>'
    )
    xmax = 1.4

    def pos(v):
        return f"{v / xmax * 100:.1f}%"

    dumb = "".join(
        f'<div>{lab}</div><div class="tr" title="first 10 games {a}, after them {b}, whole run {o} games/s">'
        f'<span class="seg" style="left:{pos(a)};width:calc({pos(b)} - {pos(a)})"></span><span class="p lo" style="left:{pos(a)}"></span>'
        f'<span class="p ov" style="left:{pos(o)}"></span><span class="p hi" style="left:{pos(b)}"></span></div><div class="v"><b>{b:.2f}</b></div>'
        for lab, a, b, o in (("1 thread", 0.385, 1.006, 0.866), ("4 threads", 0.416, 1.263, 1.050))
    )
    dumb += f'<div>4 JVMs</div><div class="tr" title="whole run, combined"><span class="p ov" style="left:{pos(0.59)}"></span></div><div class="v"><b>0.59</b></div>'

    def cpos(v):
        return f"{v / 60 * 100:.1f}%"

    clone = "".join(
        f'<div>{lab.split(" · ")[1]}</div><div class="tr" title="median {m}, mean {mean}, p90 {p}, max {x} ms">'
        f'<span class="seg" style="left:{cpos(m)};width:calc({cpos(p)} - {cpos(m)})"></span><span class="p hi" style="left:{cpos(m)}"></span>'
        f'<span class="p lo" style="left:{cpos(p)}"></span></div><div class="v"><b>{m:g}</b></div>'
        for lab, m, mean, p, x in D.CLONE
    )
    ring = "background:var(--bg);box-shadow:inset 0 0 0 2px var(--a);border-radius:50%"
    com = "".join(
        f'<li><code>{h}</code><span>{esc(s)}</span><span class="d">{d[5:]}</span></li>' for h, d, s in D.COMMITS[:5]
    )
    dec = "".join(
        f'<li><code>{i}</code><span>{esc(t)}</span><span class="d ok">✓</span></li>' for i, t, s in D.DECISIONS
    )
    body = (
        F.top("status", False) + '<main class="wrap">'
        f'<div class="head"><div class="crumb"><code>ui-polish</code></div><h1 title="{esc(D.TASK["goal"])}">UI polish</h1></div>'
        + figs
        + f'<section><div class="sh"><h2>Criteria</h2></div><div class="stations">{st}</div></section>'
        '<section class="cols"><div><div class="sh"><h2>Throughput</h2><div class="key right">'
        f'<span><i style="{ring}"></i>First 10</span><span><i style="background:var(--a);border-radius:50%"></i>After</span><span><i style="background:var(--ink);width:3px"></i>Run</span></div></div>'
        f'<div class="dumb">{dumb}</div><div class="axis"><span></span><div><span>0</span><span>0.5</span><span>1.0</span></div><span>games/s</span></div></div>'
        f'<div><div class="sh"><h2>Clone time</h2><div class="key right"><span><i style="background:var(--a);border-radius:50%"></i>Median</span><span><i style="{ring}"></i>p90</span></div></div>'
        f'<div class="dumb">{clone}</div><div class="axis"><span></span><div><span>0</span><span>20</span><span>40</span><span>60</span></div><span>ms</span></div></div></section>'
        f'<section class="cols"><div><div class="sh"><h2>Commits</h2></div><ul class="list">{com}</ul></div>'
        f'<div><div class="sh"><h2>Decisions</h2></div><ul class="list">{dec}</ul></div></section>'
        '<div style="height:48px"></div></main>'
    )
    return doc("brewbot status", CSS, banner("round 1d", LABEL, FILES, FILES[0][1]) + body)
