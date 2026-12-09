# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction C: dense terminal / ops console."""

from common import *  # noqa: F401,F403
from common import esc, themed_on, banner, doc, rate_chart, spark
import data as D

LABEL = 'Direction C — "Ops console"'
FILES = [("/status", "r1-c-console-status.html"), ("batch view (live)", "r1-c-console-batch.html")]

CSS = (
    themed_on(
        ("bad",),
        "--bg:#f4f2ea; --panel:#fbfaf5; --sunk:#ebe8dd; --line:#d6d2c4; --fg:#1c1c19; --muted:#5b5a52; --faint:#8b897e;"
        "--a:#0a6b94; --b:#a3367f; --good:#1d7a31; --bad:#b3261e; --warn:#8a5a00; --other:#6f6d64; --hl:#0a6b94; --sel:#0a6b9422;",
        "--bg:#0a0c0b; --panel:#0f1311; --sunk:#151a17; --line:#24302a; --fg:#d5e0d8; --muted:#8c9a91; --faint:#5d6a62;"
        "--a:#5cc8f2; --b:#f07ccd; --good:#5ee08a; --bad:#ff6e66; --warn:#f2bd4b; --other:#8c9a91; --hl:#5ee08a; --sel:#5ee08a1f;",
    )
    + """
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--fg); font:13px/1.5 ui-monospace, "SF Mono", "Cascadia Mono", "JetBrains Mono", Menlo, Consolas, monospace; }
a { color:var(--hl); text-decoration:none; } a:hover { text-decoration:underline; }
.top { display:flex; align-items:center; gap:18px; padding:8px 16px; border-bottom:1px solid var(--line); background:var(--panel); flex-wrap:wrap; }
.top .p { color:var(--good); font-weight:700; } .top nav { display:flex; gap:4px; }
.top nav a { color:var(--muted); padding:1px 8px; } .top nav a.on { color:var(--bg); background:var(--fg); }
.top .clk { margin-left:auto; color:var(--muted); white-space:nowrap; } .top .clk b { color:var(--good); }
main { max-width:1280px; margin:0 auto; padding:14px 16px 48px; }
.hdr { display:flex; flex-wrap:wrap; align-items:baseline; gap:6px 16px; margin-bottom:12px; }
.hdr h1 { font-size:15px; margin:0; font-weight:700; } .hdr .m { color:var(--muted); }
.tag { padding:0 6px; font-weight:700; white-space:nowrap; } .tag::before { content:"["; color:var(--muted); font-weight:400; } .tag::after { content:"]"; color:var(--muted); font-weight:400; }
.tag.ok { color:var(--good); } .tag.err { color:var(--bad); } .tag.wrn { color:var(--warn); } .tag.dim { color:var(--muted); }
.tag.live { color:var(--good); animation:blink 1.4s steps(1) infinite; } @keyframes blink { 50% { text-shadow:0 0 6px var(--good); } }
.box { border:1px solid var(--line); background:var(--panel); position:relative; margin-bottom:14px; min-width:0; }
.box > .t { position:absolute; top:-9px; left:10px; padding:0 6px; background:var(--panel); color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.08em; }
.box > .t b { color:var(--fg); font-weight:700; }
.box > .t .r { position:static; }
.box .in { padding:14px 14px 12px; }
.row { display:grid; gap:14px; } .r2 { grid-template-columns:repeat(auto-fit, minmax(420px, 1fr)); } .r3 { grid-template-columns:repeat(auto-fit, minmax(300px, 1fr)); }
.a { color:var(--a); } .b { color:var(--b); } .ok { color:var(--good); } .err { color:var(--bad); } .wrn { color:var(--warn); } .dim { color:var(--muted); } .fnt { color:var(--faint); }
.hb { white-space:pre; overflow-x:auto; line-height:1.45; margin:0; font:inherit; }
.kv { display:grid; grid-template-columns:max-content 1fr; gap:2px 14px; } .kv > span:nth-child(odd) { color:var(--muted); }
.bignum { font-size:30px; font-weight:700; line-height:1.1; letter-spacing:-.02em; font-variant-numeric:tabular-nums; }
.bignum small { font-size:13px; font-weight:400; color:var(--muted); letter-spacing:0; }
.meter { display:flex; height:16px; margin:8px 0 6px; border:1px solid var(--line); padding:2px; gap:1px; }
.meter i { display:block; }
svg.chart { display:block; width:100%; height:auto; overflow:visible; }
.c-grid { stroke:var(--line); stroke-dasharray:1 3; } .c-t { fill:var(--muted); font:11px ui-monospace, Menlo, Consolas, monospace; }
.c-area { fill:var(--sel); } .c-line { stroke:var(--hl); stroke-width:1.5; } .c-ref { stroke:var(--warn); stroke-dasharray:2 3; } .c-reft { fill:var(--warn); }
svg.spark { width:100%; height:30px; display:block; } .c-sa { stroke:var(--a); stroke-width:1.5; } .c-sb { stroke:var(--b); stroke-width:1.5; }
.grid-games { font-size:14px; line-height:1.35; letter-spacing:.12em; overflow-x:auto; white-space:nowrap; }
.grid-games a { color:inherit; } .grid-games a:hover { background:var(--sel); text-decoration:none; }
.gA { color:var(--a); } .gB { color:var(--b); } .gO { color:var(--other); } .gX, .grid-games a.gX { color:var(--on-bad); background:var(--bad); } .gR { color:var(--good); animation:blink 1s steps(1) infinite; } .gQ { color:var(--muted); }
.lg { display:flex; flex-wrap:wrap; gap:4px 16px; color:var(--muted); margin-bottom:8px; }
table { border-collapse:collapse; width:100%; } td, th { text-align:left; padding:3px 10px 3px 0; white-space:nowrap; vertical-align:top; } th { color:var(--muted); font-weight:400; border-bottom:1px solid var(--line); }
td.r, th.r { text-align:right; } td.wrap { white-space:normal; }
tr.sel td { background:var(--sel); }
.alert { border:1px solid var(--bad); color:var(--fg); padding:8px 12px; margin-bottom:14px; display:flex; gap:12px; flex-wrap:wrap; align-items:baseline;
  background:color-mix(in srgb, var(--bad) 8%, var(--panel)); }
.scroll { overflow-x:auto; }
details > summary { cursor:pointer; list-style:none; color:var(--muted); } details > summary::-webkit-details-marker { display:none; }
details > summary::before { content:"[+] "; color:var(--hl); } details[open] > summary::before { content:"[-] "; }
.keys { position:fixed; bottom:0; left:0; right:0; display:flex; gap:18px; padding:4px 16px; border-top:1px solid var(--line); background:var(--panel); color:var(--muted); font-size:12px; overflow-x:auto; white-space:nowrap; }
.keys b { color:var(--bg); background:var(--muted); padding:0 4px; margin-right:4px; font-weight:400; }
@media (max-width:560px) { main { padding:12px 8px 48px; } .r2, .r3 { grid-template-columns:1fr; } .bignum { font-size:24px; } .grid-games { font-size:12.5px; letter-spacing:.06em; } }
"""
)


def top(active):
    nav = "".join(
        f'<a href="#"{" class=on" if k == active else ""}>{t}</a>' for k, t in (("runs", "runs"), ("status", "status"))
    )
    clk = "<b>●</b> tail 1 s · 12:04:31" if active == "runs" else "generated 12:04:31"
    return f'<header class="top"><span><span class="p">brewbot@pi5</span><span class="dim">:~/brewbot$</span></span><nav>{nav}</nav><span class="clk">{clk}</span></header>'


def bar(n, total, width=40, ch="█", rest="░"):
    k = round(n / total * width) if total else 0
    return ch * k + rest * (width - k)


def batch():
    C = D.C
    oth = C["timeout"] + C["draw"]
    segs = [
        ("var(--a)", C["A"]),
        ("var(--b)", C["B"]),
        ("var(--other)", oth),
        ("var(--bad)", C["crash"]),
        ("var(--good)", C["running"]),
        ("var(--sunk)", C["queued"]),
    ]
    meter = (
        '<div class="meter" aria-hidden="true">'
        + "".join(f'<i style="flex:{v};background:{c}"></i>' for c, v in segs if v)
        + "</div>"
    )
    summary = (
        f'<div class="row r3"><div class="box"><span class="t"><b>progress</b></span><div class="in">'
        f'<div class="bignum">{C["done"]}<small>/{D.TOTAL} · {C["done"] / D.TOTAL * 100:.1f}%</small></div>{meter}'
        f'<div class="kv"><span>running</span><span class="ok">{C["running"]}</span><span>queued</span><span>{C["queued"]}</span>'
        f"<span>eta</span><span>~{D.fmt_s(D.ETA)}</span><span>elapsed</span><span>{D.fmt_s(D.ELAPSED)}</span></div></div></div>"
        f'<div class="box"><span class="t"><b>outcomes</b></span><div class="in"><pre class="hb">'
        f'<span class="a">A  {esc(D.DECK_A):<18}</span> {C["A"]:>3}  {D.PCT_A:4.1f}%  <span class="a">{bar(C["A"], C["done"], 18)}</span>\n'
        f'<span class="b">B  {esc(D.DECK_B):<18}</span> {C["B"]:>3}  {D.PCT_B:4.1f}%  <span class="b">{bar(C["B"], C["done"], 18)}</span>\n'
        f'<span class="dim">-  timeout / draw    </span> {oth:>3}         <span class="dim">{bar(oth, C["done"], 18)}</span>\n'
        f'<span class="err">✕  crash             </span> {C["crash"]:>3}         <span class="err">{bar(C["crash"], C["done"], 18)}</span>\n'
        f'<span class="dim">   mean length {D.MEAN_TURNS:.1f} turns</span></pre></div></div>'
        f'<div class="box"><span class="t"><b>throughput</b> games/s</span><div class="in">'
        f'<div class="bignum">{D.RATE_ALL:.3f}<small> overall · {D.RATE:.3f} since first end</small></div>'
        f"{rate_chart(360, 90, area=True, step=True)}</div></div></div>"
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    alert = (
        f'<div class="alert" role="alert"><span class="tag err">CRASH</span><span>w1.jsonl game {crash["game"]} seed {crash["seed"]} turn {crash["turns"]}</span>'
        f'<span class="err">{esc(crash["error"])}</span><a href="#" style="margin-left:auto">open →</a></div>'
    )
    rows = []
    for g in [g for g in D.games if g["state"] == "running"]:
        rows.append(
            f'<tr><td><a href="#">w{g["jvm"]}/{g["game"]}</a></td><td class="dim">{g["seed"]}</td><td class="r">T{g["turn"]}</td>'
            f'<td class="r a">{g["life"][0]:>2}</td><td class="r b">{g["life"][1]:>2}</td><td style="width:40%;min-width:120px">{spark(g["series"], 200, 30)}</td>'
            f'<td class="dim">hand {g["hand"][0]}/{g["hand"][1]} · bf {g["bf"][0]}/{g["bf"][1]}</td></tr>'
        )
    running = (
        f'<div class="box"><span class="t"><b>running</b> {C["running"]}</span><div class="in scroll"><table><tr><th>game</th><th>seed</th><th class="r">turn</th>'
        f'<th class="r">A</th><th class="r">B</th><th>life by turn</th><th></th></tr>{"".join(rows)}</table></div></div>'
    )
    hist = []
    mx = max(a + b for _, a, b in D.HIST)
    for lo, a, b in D.HIST:
        if not (a or b):
            continue
        wa, wb = round(a / mx * 30), round(b / mx * 30)
        hist.append(
            f'{lo:>2}–{lo + 1:<2} <span class="a">{"█" * wa}</span><span class="b">{"█" * wb}</span>{" " * (31 - wa - wb)}<span class="dim">{a:>2} {b:>2}</span>'
        )
    histbox = (
        f'<div class="box"><span class="t"><b>turns</b> per finished game · <span class="a">A</span>/<span class="b">B</span> wins</span>'
        f'<div class="in"><pre class="hb">{chr(10).join(hist)}</pre></div></div>'
    )
    grid = []
    for j in range(D.JVMS):
        cs = []
        for g in [g for g in D.games if g["jvm"] == j]:
            st = g["state"]
            k = {"queued": "Q", "running": "R", "crashed": "X"}.get(st) or {"A": "A", "B": "B"}.get(g["result"], "O")
            ch = {"A": "A", "B": "B", "O": "-", "X": "✕", "R": "▶", "Q": "·"}[k]
            t = f"game {g['game']} seed {g['seed']}"
            cs.append(f'<a class="g{k}" href="#" title="{t}">{ch}</a>')
        grid.append(f'<span class="dim">w{j} {D.DONE_PER_JVM[j]:>2}/50 │</span>{"".join(cs)}')
    games = (
        f'<div class="box"><span class="t"><b>games</b> by JVM file · one char per game</span><div class="in">'
        f'<div class="lg"><span class="gA">A</span>A won <span class="gB">B</span>B won <span class="gO">-</span>timeout/draw <span class="gX">✕</span>crash <span class="gR">▶</span>running <span class="gQ">·</span>queued</div>'
        f'<div class="grid-games">{"<br>".join(grid)}</div></div></div>'
    )
    files = "".join(
        f'<tr><td>{r["file"]}</td><td>{r["seeds"]}</td><td class="r">{r["done"]}/{r["total"]}</td><td class="r">{r["kb"]} KB</td></tr>'
        for r in D.JVM_ROWS
    )
    body = (
        top("runs") + "<main>"
        f'<div class="hdr"><span class="dim">runs/</span><h1>{D.RUN_ID}</h1><span class="tag live">LIVE</span>'
        f'<span class="m"><span class="a">A {esc(D.DECK_A)}</span> vs <span class="b">B {esc(D.DECK_B)}</span> · n={D.TOTAL} · seeds 3000..3199 · 4 jvm × 1 thr · max 100 turns</span></div>'
        + summary
        + alert
        + running
        + f'<div class="row r2">{histbox}{games}</div>'
        f'<div class="box"><span class="t"><b>event files</b></span><div class="in"><details><summary>4 files · 6.3 MB</summary><div class="scroll"><table><tr><th>file</th><th>seeds</th><th class="r">games</th><th class="r">size</th></tr>{files}</table></div></details></div></div>'
        '</main><div class="keys"><span><b>g</b>game by number</span><span><b>c</b>jump to crash</span><span><b>?</b>legend</span><span>keyboard hints are decorative in this mockup</span></div>'
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1", LABEL, FILES, FILES[1][1]) + body)


def status():
    T = {"PASS": "ok", "FAIL": "err", "NOT RUN": "wrn", None: "dim"}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}
    checks = [
        ("task", "ok", "ACTIVE", "standard · ui-polish"),
        ("handoff", "ok", "IN PROGRESS", "2026-12-03"),
        ("review", "dim", "NONE", "no review recorded"),
        ("acceptance", "err", f"{n['PASS']}/9", f"{n['FAIL']} fail · {n['NOT RUN']} not run · {n[None]} open"),
        ("determinism", "ok", "PASS", "10/10 seeds · determinism-20261202-230648"),
        ("build", "ok", "READY", "engine-spike.jar · forge 2.0.17-SNAPSHOT ×4"),
        ("tree", "wrn", "DIRTY", "3 changed"),
    ]
    chk = "".join(
        f'<tr><td class="dim">{k}</td><td><span class="tag {c}">{v}</span></td><td class="wrap">{esc(d)}</td></tr>'
        for k, c, v, d in checks
    )
    strip = "".join(f'<span class="{T[a[2]]}" title="{a[0]}">{"█" if a[2] else "░"}</span>' for a in D.ACS)
    acs = "".join(
        f'<tr><td>{i}</td><td><span class="tag {T[s]}">{(s or "----"):^7}</span></td><td class="wrap">{esc(t)}</td><td class="dim">{w or ""}</td></tr>'
        for i, t, s, w in D.ACS
    )
    tp = "\n".join(
        f"{lab:<10} {bar(v, 1.4, 28)} {v:.3f}"
        + (f'\n{"":<10} <span class="dim">{bar(a, 1.4, 28, "▓")} {a:.3f} after 10</span>' if a else "")
        for lab, v, a in D.THROUGHPUT
    )
    cl = "\n".join(
        f'<span class="dim">{lab}</span>\n  p50 {m:>5.1f}  mean {mean:>5.1f}  p90 {p:>5.1f}  max <span class="wrn">{x}</span>\n  '
        f'{"─" * round(m / 2)}<span class="ok">●</span>{"━" * round((p - m) / 2)}<span class="dim">┤</span>'
        for lab, m, mean, p, x in D.CLONE
    )
    com = "".join(
        f'<tr><td class="wrn">{h}</td><td class="wrap">{esc(s)}</td><td class="dim r">{d}</td></tr>'
        for h, d, s in D.COMMITS[:6]
    )
    dec = "".join(
        f'<tr><td>{i}</td><td><span class="tag ok">{s.upper()}</span></td><td class="wrap">{esc(t)}</td></tr>'
        for i, t, s in D.DECISIONS
    )
    body = (
        top("status") + "<main>"
        '<div class="hdr"><h1>project status</h1><span class="m">branch ui-polish · rebuilt from the repo on each request</span></div>'
        f'<div class="row r2"><div class="box"><span class="t"><b>checks</b></span><div class="in scroll"><table>{chk}</table></div></div>'
        f'<div class="box"><span class="t"><b>task</b> TASK.md</span><div class="in"><div style="margin-bottom:8px">{esc(D.TASK["goal"])}</div>'
        f'<div class="bignum" style="font-size:22px">{strip} <small>{n["PASS"]}/9 criteria passing</small></div>'
        f'<details style="margin-top:8px"><summary>acceptance criteria</summary><div class="scroll"><table>{acs}</table></div></details></div></div></div>'
        f'<div class="row r2"><div class="box"><span class="t"><b>throughput</b> games/s · pi5</span><div class="in"><pre class="hb">{tp}</pre></div></div>'
        f'<div class="box"><span class="t"><b>clone</b> ms</span><div class="in"><pre class="hb">{cl}</pre></div></div></div>'
        f'<div class="row r2"><div class="box"><span class="t"><b>git log</b> --oneline</span><div class="in scroll"><table>{com}</table>'
        '<details style="margin-top:6px"><summary>git status --short (3)</summary><pre class="hb"> <span class="wrn">M</span> scripts/serve.py\n <span class="wrn">M</span> tests/test_serve.py\n<span class="err">??</span> docs/mockups/</pre></details></div></div>'
        f'<div class="box"><span class="t"><b>decisions</b></span><div class="in scroll"><table>{dec}</table></div></div></div>'
        "</main>"
    )
    return doc("brewbot status", CSS, banner("round 1", LABEL, FILES, FILES[0][1]) + body)
