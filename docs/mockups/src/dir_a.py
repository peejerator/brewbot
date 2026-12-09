# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction A: polished neutral dashboard."""

from common import *  # noqa: F401,F403
from common import esc, themed_on, banner, doc, rate_chart, hist_chart, spark, ring
import data as D

LABEL = 'Direction A — "Neutral dashboard"'
FILES = [("/status", "r1-a-neutral-status.html"), ("batch view (live)", "r1-a-neutral-batch.html")]

CSS = (
    themed_on(
        ("a", "b", "other", "good", "bad", "warn", "accent"),
        "--bg:#f5f6f8; --card:#ffffff; --sunk:#f0f2f5; --line:#e3e6eb; --line2:#cfd4dc; --fg:#15181d; --muted:#5a6170; --faint:#8d94a1;"
        "--a:#2f6fe0; --b:#dd6420; --a-soft:#2f6fe01f; --b-soft:#dd64201f; --accent:#2a63cc;"
        "--good:#1f9d4c; --good-fg:#13703a; --bad:#d63a3a; --bad-fg:#b42323; --warn:#b07800; --warn-fg:#8a5b00; --other:#9aa1ad;"
        "--shadow:0 1px 2px #10182808, 0 1px 3px #1018280f;",
        "--bg:#0e1014; --card:#171a20; --sunk:#1d2128; --line:#272c35; --line2:#363c47; --fg:#e9ebef; --muted:#a3aab7; --faint:#6c7381;"
        "--a:#5b9bff; --b:#ff8a4c; --a-soft:#5b9bff26; --b-soft:#ff8a4c26; --accent:#6ea6ff;"
        "--good:#36c26a; --good-fg:#5ad98a; --bad:#f05d5d; --bad-fg:#ff8585; --warn:#f0b43c; --warn-fg:#f0b43c; --other:#6c7381;"
        "--shadow:none;",
    )
    + """
* { box-sizing:border-box; }
body { margin:0; font:14px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; background:var(--bg); color:var(--fg); -webkit-font-smoothing:antialiased; }
a { color:var(--accent); text-decoration:none; } a:hover { text-decoration:underline; }
code, .mono { font-family:ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-size:.92em; }
.num { font-variant-numeric:tabular-nums; }
.top { display:flex; align-items:center; gap:4px; height:52px; padding:0 20px; background:var(--card); border-bottom:1px solid var(--line); }
.brand { display:flex; align-items:center; gap:9px; font-weight:700; font-size:15px; color:var(--fg); margin-right:16px; letter-spacing:-.01em; }
.brand svg { width:22px; height:22px; }
.top nav a { color:var(--muted); padding:6px 10px; border-radius:7px; font-weight:550; }
.top nav a.on { color:var(--fg); background:var(--sunk); }
.clock { margin-left:auto; font-size:12px; color:var(--muted); display:flex; align-items:center; gap:7px; white-space:nowrap; }
.dot { width:8px; height:8px; border-radius:50%; background:var(--good); box-shadow:0 0 0 3px color-mix(in srgb, var(--good) 25%, transparent); }
main { max-width:1180px; margin:0 auto; padding:22px 20px 64px; }
.crumbs { font-size:12.5px; color:var(--muted); } .crumbs a { color:var(--muted); }
.title { display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin:4px 0 2px; }
h1 { font-size:24px; margin:0; letter-spacing:-.02em; font-weight:700; }
.sub { color:var(--muted); margin:0 0 20px; }
.vs b { color:var(--fg); }
h2 { font-size:13px; margin:0; font-weight:650; color:var(--fg); }
.card { background:var(--card); border:1px solid var(--line); border-radius:14px; box-shadow:var(--shadow); min-width:0; }
.card-h { display:flex; align-items:baseline; gap:10px; padding:14px 18px 0; }
.card-h .aside { margin-left:auto; font-size:12px; color:var(--muted); }
.card-b { padding:12px 18px 16px; }
.grid { display:grid; gap:16px; margin-bottom:16px; }
.g3 { grid-template-columns:repeat(auto-fit, minmax(300px, 1fr)); } .g2 { grid-template-columns:repeat(auto-fit, minmax(340px, 1fr)); }
.g4 { grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); }
.k { font-size:12px; font-weight:600; color:var(--muted); letter-spacing:.01em; }
.big { font-size:34px; font-weight:700; letter-spacing:-.03em; line-height:1.1; font-variant-numeric:tabular-nums; }
.big small { font-size:15px; font-weight:550; color:var(--muted); letter-spacing:0; }
.pill { display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:650; padding:2px 10px; border-radius:999px; white-space:nowrap;
  background:var(--sunk); color:var(--muted); }
.pill.live, .pill.good { color:var(--good-fg); background:color-mix(in srgb, var(--good) 14%, transparent); }
.pill.bad { color:var(--bad-fg); background:color-mix(in srgb, var(--bad) 14%, transparent); }
.pill.warn { color:var(--warn-fg); background:color-mix(in srgb, var(--warn) 18%, transparent); }
.pill.info { color:var(--accent); background:color-mix(in srgb, var(--accent) 13%, transparent); }
.pill.live::before { content:""; width:7px; height:7px; border-radius:50%; background:var(--good); }
.sw { display:inline-block; width:10px; height:10px; border-radius:3px; flex:none; }
.muted { color:var(--muted); } .small { font-size:12.5px; } .good { color:var(--good-fg); } .bad { color:var(--bad-fg); } .warn { color:var(--warn-fg); }
/* hero */
.hero { display:flex; gap:18px; align-items:center; }
.ring { width:118px; height:118px; flex:none; }
.ring .a { stroke:var(--a); } .ring .b { stroke:var(--b); } .ring .o { stroke:var(--other); } .ring .x { stroke:var(--bad); }
.ring .r { stroke:var(--good); } .ring .q { stroke:var(--muted); }
.ringwrap { position:relative; } .ringwrap .c { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }
.ringwrap .c b { font-size:24px; letter-spacing:-.02em; line-height:1; } .ringwrap .c span { font-size:11.5px; color:var(--muted); }
.kv { display:grid; grid-template-columns:auto 1fr; gap:3px 12px; font-size:13px; } .kv span { color:var(--muted); } .kv b { font-variant-numeric:tabular-nums; }
.split { display:flex; height:12px; border-radius:6px; overflow:hidden; margin:12px 0 8px; gap:2px; }
.split i { display:block; }
.duel { display:flex; justify-content:space-between; gap:12px; align-items:flex-end; }
.duel > div { min-width:0; } .duel .r { text-align:right; }
.duel .deck { font-size:12.5px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.duel .big { display:flex; align-items:center; gap:8px; } .duel .r .big { justify-content:flex-end; }
/* charts */
svg.chart { display:block; width:100%; height:auto; overflow:visible; }
.c-grid { stroke:var(--line); } .c-t { fill:var(--muted); font-size:11px; font-family:system-ui, sans-serif; }
.c-area { fill:color-mix(in srgb, var(--accent) 16%, transparent); } .c-line { stroke:var(--accent); stroke-width:2; stroke-linejoin:round; }
.c-ref { stroke:var(--muted); stroke-dasharray:4 4; } .c-reft { fill:var(--muted); }
.c-a { fill:var(--a); } .c-b { fill:var(--b); }
.spark { width:100%; height:36px; display:block; } .c-sa { stroke:var(--a); stroke-width:2; } .c-sb { stroke:var(--b); stroke-width:2; }
.legend { display:flex; gap:14px; flex-wrap:wrap; font-size:12px; color:var(--muted); } .legend span { display:inline-flex; align-items:center; gap:6px; }
/* alert */
.alert { display:flex; align-items:center; gap:12px; padding:12px 16px; border-radius:12px; margin-bottom:16px; flex-wrap:wrap;
  background:color-mix(in srgb, var(--bad) 9%, var(--card)); border:1px solid color-mix(in srgb, var(--bad) 35%, transparent); }
.alert .ic { width:24px; height:24px; border-radius:50%; background:var(--bad); color:var(--on-bad); display:grid; place-items:center; font-weight:800; font-size:13px; flex:none; }
.alert .msg { flex:1; min-width:200px; } .alert code { color:var(--bad-fg); }
/* running cards */
.live-g { padding:14px 16px; display:flex; flex-direction:column; gap:8px; color:var(--fg); }
.live-g:hover { text-decoration:none; border-color:var(--accent); }
.live-g .hd { display:flex; justify-content:space-between; font-size:12.5px; color:var(--muted); } .live-g .hd b { color:var(--fg); }
.lives { display:flex; justify-content:space-between; align-items:baseline; }
.lives .n { font-size:26px; font-weight:700; letter-spacing:-.02em; font-variant-numeric:tabular-nums; display:flex; align-items:center; gap:7px; }
.lives .n small { font-size:11.5px; font-weight:550; color:var(--muted); }
/* waffle */
.waffle { display:grid; grid-template-columns:auto 1fr; gap:8px 12px; align-items:center; }
.waffle .lab { font-size:12px; color:var(--muted); white-space:nowrap; }
.cells { display:grid; grid-template-columns:repeat(25, minmax(0, 1fr)); gap:3px; }
.cells a { aspect-ratio:1; border-radius:3px; display:grid; place-items:center; font-size:9px; font-weight:800; line-height:1; }
.cells a:hover { outline:2px solid var(--fg); outline-offset:1px; text-decoration:none; }
.cells .A { background:var(--a); color:var(--on-a); } .cells .B { background:var(--b); color:var(--on-b); } .cells .O { background:var(--other); color:var(--on-other); }
.cells .X { background:var(--bad); color:var(--on-bad); } .cells .R { background:transparent; box-shadow:inset 0 0 0 2px var(--good); }
.cells .R::after { content:""; width:40%; height:40%; border-radius:50%; background:var(--good); }
.cells .Q { background:var(--sunk); box-shadow:inset 0 0 0 1px var(--muted); }
details > summary { cursor:pointer; list-style:none; padding:14px 18px; display:flex; gap:10px; align-items:baseline; }
details > summary::-webkit-details-marker { display:none; }
details > summary::before { content:"›"; display:inline-block; width:10px; color:var(--muted); font-weight:700; transition:transform .12s; }
details[open] > summary::before { transform:rotate(90deg); }
details > summary .aside { margin-left:auto; font-size:12px; color:var(--muted); }
table { border-collapse:collapse; width:100%; font-size:13px; }
td, th { text-align:left; padding:8px 18px; border-top:1px solid var(--line); }
th { color:var(--muted); font-weight:600; font-size:12px; } td.r, th.r { text-align:right; }
.scroll { overflow-x:auto; }
/* status */
.health { display:grid; grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); gap:12px; margin-bottom:16px; }
.hi { padding:14px 16px; display:flex; flex-direction:column; gap:6px; }
.hi .v { display:flex; align-items:center; gap:8px; font-size:17px; font-weight:650; }
.hi .d { font-size:12px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.ic { width:22px; height:22px; border-radius:50%; display:inline-grid; place-items:center; font-size:12px; font-weight:800; flex:none; }
.ic.good { background:var(--good); color:var(--on-good); } .ic.bad { background:var(--bad); color:var(--on-bad); } .ic.warn { background:var(--warn); color:var(--on-warn); } .ic.info { background:var(--accent); color:var(--on-accent); }
.ic.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--muted); }
.acbar { display:flex; gap:4px; margin:14px 0 8px; } .acbar i { flex:1; height:10px; border-radius:3px; background:var(--sunk); box-shadow:inset 0 0 0 1px var(--muted); }
.acbar i.good { background:var(--good); box-shadow:none; } .acbar i.bad { background:var(--bad); box-shadow:none; } .acbar i.warn { background:var(--warn); box-shadow:none; }
.acs { list-style:none; margin:6px 0 0; padding:0; }
.acs li { display:grid; grid-template-columns:22px 44px 1fr auto; gap:10px; align-items:start; padding:8px 0; border-top:1px solid var(--line); font-size:13px; }
.acs li .id { font-weight:700; } .acs li .who { font-size:12px; color:var(--muted); white-space:nowrap; }
.acs .ic { width:18px; height:18px; font-size:10px; margin-top:1px; }
.goal { font-size:15px; line-height:1.45; max-width:70ch; }
.bars { display:grid; grid-template-columns:minmax(80px, 110px) 1fr; gap:10px 12px; align-items:center; font-size:12.5px; }
.bar { position:relative; height:22px; background:var(--sunk); border-radius:5px; }
.bar i { position:absolute; left:0; top:0; bottom:0; border-radius:5px; background:var(--accent); }
.bar i.b2 { background:color-mix(in srgb, var(--accent) 45%, transparent); }
.bar span { position:absolute; right:8px; top:2px; font-variant-numeric:tabular-nums; font-weight:600; font-size:12px; }
.range { position:relative; height:24px; } .range .tr { position:absolute; left:0; right:0; top:11px; height:2px; background:var(--line); }
.range .iq { position:absolute; top:6px; height:12px; border-radius:6px; background:color-mix(in srgb, var(--accent) 35%, transparent); }
.range .md { position:absolute; top:3px; width:4px; height:18px; margin-left:-2px; border-radius:2px; background:var(--accent); }
.axis { display:flex; justify-content:space-between; font-size:11px; color:var(--muted); margin-left:122px; }
.commits { list-style:none; margin:0; padding:0; } .commits li { display:grid; grid-template-columns:70px 1fr auto; gap:10px; padding:7px 18px; border-top:1px solid var(--line); font-size:13px; }
.commits li span:last-child { color:var(--muted); font-size:12px; white-space:nowrap; }
.declist { list-style:none; margin:0; padding:0; } .declist li { display:flex; gap:10px; padding:8px 18px; border-top:1px solid var(--line); font-size:13px; align-items:baseline; }
.declist li b { flex:none; } .declist li .pill { margin-left:auto; }
@media (max-width:520px) { main { padding:16px 12px 48px; } .top { padding:0 12px; } .brand span { display:none; } .big { font-size:28px; }
  .hero { flex-direction:column; align-items:flex-start; } .cells { grid-template-columns:repeat(10, minmax(0, 1fr)); }
  .waffle { grid-template-columns:1fr; } .acs li { grid-template-columns:22px 40px 1fr; } .acs li .who { grid-column:3; }
  .axis { margin-left:0; } .bars { grid-template-columns:1fr; gap:4px; } .commits li { grid-template-columns:62px 1fr; } .commits li span:last-child { display:none; } }
"""
)

LOGO = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4" width="12" height="17" rx="2.5" fill="var(--a)" transform="rotate(-10 8 12)"/>'
    '<rect x="10" y="3" width="12" height="17" rx="2.5" fill="var(--b)" transform="rotate(8 16 12)"/></svg>'
)


def top(active):
    nav = "".join(
        f'<a href="#"{" class=on" if k == active else ""}>{t}</a>'
        for k, t in (("runs", "Runs"), ("status", "Project status"))
    )
    clock = (
        '<span class="clock"><span class="dot"></span>updated 12:04:31</span>'
        if active == "runs"
        else '<span class="clock">generated 12:04:31</span>'
    )
    return (
        f'<header class="top"><a class="brand" href="#">{LOGO}<span>brewbot</span></a><nav>{nav}</nav>{clock}</header>'
    )


def batch():
    C = D.C
    r = ring(
        [
            ("a", C["A"], f"{C['A']} A wins"),
            ("b", C["B"], f"{C['B']} B wins"),
            ("o", C["timeout"] + C["draw"], "timeouts and draws"),
            ("x", C["crash"], "crashes"),
            ("r", C["running"], "running"),
            ("q", C["queued"], "queued"),
        ],
        size=118,
        stroke=13,
    )
    pct = round(C["done"] / D.TOTAL * 100)
    hero1 = (
        f'<div class="card card-b" style="padding-top:16px"><div class="hero"><div class="ringwrap">{r}<div class="c"><b class="num">{pct}%</b><span>done</span></div></div>'
        f'<div><div class="k">Progress</div><div class="big num">{C["done"]}<small> / {D.TOTAL}</small></div>'
        f'<div class="kv" style="margin-top:6px"><span>running</span><b>{C["running"]}</b><span>queued</span><b>{C["queued"]}</b>'
        f"<span>finishes in</span><b>≈ {D.fmt_s(D.ETA)}</b></div></div></div></div>"
    )
    oth = C["timeout"] + C["draw"]
    hero2 = (
        f'<div class="card card-b" style="padding-top:16px"><div class="k">Win share · decided games</div>'
        f'<div class="split"><i style="flex:{C["A"]};background:var(--a)"></i><i style="flex:{C["B"]};background:var(--b)"></i></div>'
        f'<div class="duel"><div><div class="big"><span class="sw" style="background:var(--a)"></span>{D.PCT_A:.0f}%</div>'
        f'<div class="deck"><b style="color:var(--fg)">A</b> · {esc(D.DECK_A)} · {C["A"]} wins</div></div>'
        f'<div class="r"><div class="big">{D.PCT_B:.0f}%<span class="sw" style="background:var(--b)"></span></div>'
        f'<div class="deck">{C["B"]} wins · {esc(D.DECK_B)} · <b style="color:var(--fg)">B</b></div></div></div>'
        f'<div class="small muted" style="margin-top:10px">{C["timeout"]} timeouts · {C["draw"]} draws · '
        f'<span class="bad">{C["crash"]} crash</span> · mean {D.MEAN_TURNS:.1f} turns</div></div>'
    )
    hero3 = (
        f'<div class="card card-b" style="padding-top:16px"><div class="k">Throughput</div>'
        f'<div class="big num">{D.RATE_ALL:.2f}<small> games/s</small></div>'
        f'<div class="small muted">{D.RATE:.2f} since the first game finished · 4 JVMs × 1 thread</div>'
        f'<div style="margin-top:8px">{rate_chart(360, 80, label_mean=False)}</div></div>'
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    alert = (
        f'<div class="alert" role="alert"><span class="ic" aria-hidden="true">✕</span><div class="msg"><b>1 game crashed</b> · game {crash["game"]} '
        f"in <code>{crash['file']}</code>, seed {crash['seed']}, turn {crash['turns']} · <code>{esc(crash['error'])}</code></div>"
        f'<a href="#">Open game →</a></div>'
    )
    running = [g for g in D.games if g["state"] == "running"]
    cards = "".join(
        f'<a class="card live-g" href="#"><div class="hd"><span><b>Game {g["game"]}</b> · seed {g["seed"]}</span>'
        f'<span class="pill live">turn {g["turn"]}</span></div>'
        f'<div class="lives"><span class="n"><span class="sw" style="background:var(--a)"></span>{g["life"][0]}<small>A</small></span>'
        f'<span class="n"><small>B</small>{g["life"][1]}<span class="sw" style="background:var(--b)"></span></span></div>'
        f"{spark(g['series'], 200, 36)}</a>"
        for g in running
    )
    rows = []
    for j in range(D.JVMS):
        cells = []
        for g in [g for g in D.games if g["jvm"] == j]:
            st = g["state"]
            k = {"queued": "Q", "running": "R", "crashed": "X"}.get(st) or {"A": "A", "B": "B"}.get(g["result"], "O")
            t = f"game {g['game']} · seed {g['seed']} · " + (
                {"Q": "queued", "R": f"running, turn {g.get('turn')}", "X": "crashed"}.get(k)
                or (
                    f"{g['result']} won in {g['turns']} turns"
                    if k in "AB"
                    else f"{g['result']} after {g['turns']} turns"
                )
            )
            glyph = "✕" if k == "X" else ("–" if k == "O" else "")
            cells.append(f'<a class="{k}" href="#" title="{esc(t)}" aria-label="{esc(t)}">{glyph}</a>')
        rows.append(
            f'<div class="lab"><code>w{j}.jsonl</code><br><span class="num">{D.DONE_PER_JVM[j]}/50</span></div><div class="cells">{"".join(cells)}</div>'
        )
    legend = (
        '<div class="legend" style="margin-bottom:12px">'
        + "".join(
            f'<span><span class="sw" style="{s}"></span>{t} <b class="num" style="color:var(--fg)">{n}</b></span>'
            for s, t, n in (
                ("background:var(--a)", "A won", C["A"]),
                ("background:var(--b)", "B won", C["B"]),
                ("background:var(--other)", "timeout / draw –", oth),
                ("background:var(--bad)", "crashed ✕", C["crash"]),
                ("box-shadow:inset 0 0 0 2px var(--good)", "running ●", C["running"]),
                ("background:var(--sunk);box-shadow:inset 0 0 0 1px var(--muted)", "queued", C["queued"]),
            )
        )
        + "</div>"
    )
    files = "".join(
        f'<tr><td><code>{r["file"]}</code></td><td class="num">{r["seeds"]}</td><td class="r num">{r["done"]} / {r["total"]}</td>'
        f'<td class="r num">{r["kb"]} KB</td></tr>'
        for r in D.JVM_ROWS
    )
    body = (
        top("runs") + '<main><div class="crumbs"><a href="#">Runs</a> / batch</div>'
        f'<div class="title"><h1>{D.RUN_ID}</h1><span class="pill live">live</span></div>'
        f'<p class="sub vs"><b>{esc(D.DECK_A)}</b> vs <b>{esc(D.DECK_B)}</b> · {D.TOTAL} games · seeds 3000–3199 · 4 JVMs · up to 100 turns · started {D.fmt_s(D.ELAPSED)} ago</p>'
        f'<div class="grid g3">{hero1}{hero2}{hero3}</div>{alert}'
        f'<div class="card" style="margin-bottom:16px"><div class="card-h"><h2>Running now</h2><span class="aside">life totals by turn</span></div>'
        f'<div class="card-b"><div class="grid g4" style="margin:0">{cards}</div></div></div>'
        f'<div class="grid g2"><div class="card"><div class="card-h"><h2>Game length</h2><span class="aside">finished games by turns</span></div>'
        f'<div class="card-b"><div class="legend" style="margin-bottom:6px"><span><span class="sw" style="background:var(--a)"></span>A won</span>'
        f'<span><span class="sw" style="background:var(--b)"></span>B won</span></div>{hist_chart(520, 170)}</div></div>'
        f'<div class="card"><div class="card-h"><h2>Games per second</h2><span class="aside">per 5 s</span></div><div class="card-b" style="padding-top:28px">{rate_chart(520, 170)}</div></div></div>'
        f'<div class="card" style="margin-bottom:16px"><div class="card-h"><h2>All games</h2><span class="aside">one square per game · hover for details, click to open</span></div>'
        f'<div class="card-b">{legend}<div class="waffle">{"".join(rows)}</div></div></div>'
        f'<div class="card"><details><summary><h2>Event files</h2><span class="aside">4 files · one per JVM</span></summary>'
        f'<div class="scroll"><table><tr><th>File</th><th>Seeds</th><th class="r">Games</th><th class="r">Size</th></tr>{files}</table></div></details></div>'
        "</main>"
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1", LABEL, FILES, FILES[1][1]) + body)


def status():
    ICON = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}

    def hi(label, ic, val, d):
        return f'<div class="card hi"><div class="k">{label}</div><div class="v"><span class="ic {ic[0]}" aria-hidden="true">{ic[1]}</span>{val}</div><div class="d">{d}</div></div>'

    health = (
        '<div class="health">'
        + hi("Task", ("info", "●"), "active", "standard tier · ui-polish")
        + hi("Handoff", ("info", "●"), "in progress", "updated 2026-12-03")
        + hi(
            "Acceptance",
            ("bad", "✕"),
            f'{n["PASS"]}<span class="muted" style="font-weight:550">/9 passing</span>',
            f"{n['FAIL']} failing · {n['NOT RUN']} not run · {n[None]} open",
        )
        + hi("Review", ("none", "–"), "none", "no review recorded")
        + hi("Determinism", ("good", "✓"), "PASS", "10 of 10 seeds identical")
        + hi("Build", ("good", "✓"), "ready", "jar + 4 Forge modules")
        + "</div>"
    )
    segs = "".join(f'<i class="{ICON[a[2]][0]}" title="{a[0]}: {a[2] or "no entry"}"></i>' for a in D.ACS)
    items = "".join(
        f'<li><span class="ic {ICON[s][0]}" aria-hidden="true">{ICON[s][1]}</span><span class="id">{i}</span><span>{esc(t)}</span>'
        f'<span class="who">{(s + " · " + w) if s else "no entry"}</span></li>'
        for i, t, s, w in D.ACS
    )
    task = (
        f'<div class="card" style="margin-bottom:16px"><div class="card-h"><h2>Current task</h2><span class="aside">TASK.md · HANDOFF.md</span></div>'
        f'<div class="card-b"><div class="goal">{esc(D.TASK["goal"])}</div><div class="acbar" aria-hidden="true">{segs}</div>'
        f'<div class="legend"><span><span class="ic good" style="width:12px;height:12px"></span>{n["PASS"]} pass</span><span><span class="ic bad" style="width:12px;height:12px"></span>{n["FAIL"]} fail</span>'
        f'<span><span class="ic warn" style="width:12px;height:12px"></span>{n["NOT RUN"]} not run</span><span><span class="ic none" style="width:12px;height:12px"></span>{n[None]} no entry</span></div>'
        f'</div><details><summary><h2>Acceptance criteria</h2><span class="aside">9 criteria · evidence per entry</span></summary>'
        f'<div style="padding:0 18px 10px"><ul class="acs">{items}</ul></div></details></div>'
    )
    tmax = 1.4
    tp = "".join(
        f'<div>{lab}</div><div style="display:flex;flex-direction:column;gap:3px">'
        f'<div class="bar" title="overall"><i style="width:{v / tmax * 100:.0f}%"></i><span>{v:.2f}</span></div>'
        + (
            f'<div class="bar" title="after the first 10 games"><i class="b2" style="width:{a / tmax * 100:.0f}%"></i><span>{a:.2f}</span></div>'
            if a
            else ""
        )
        + "</div>"
        for lab, v, a in D.THROUGHPUT
    )
    cmax = 60
    cl = "".join(
        f'<div class="small">{lab}</div><div class="range" title="median {m} ms · mean {mean} ms · p90 {p90} ms · max {mx} ms"><div class="tr"></div>'
        f'<div class="iq" style="left:{m / cmax * 100:.1f}%;width:{(p90 - m) / cmax * 100:.1f}%"></div>'
        f'<div class="md" style="left:{m / cmax * 100:.1f}%"></div></div>'
        for lab, m, mean, p90, mx in D.CLONE
    )
    meas = (
        f'<div class="grid g2"><div class="card"><div class="card-h"><h2>Throughput</h2><span class="aside">games/s · Pi 5</span></div>'
        f'<div class="card-b"><div class="legend" style="margin-bottom:10px"><span><span class="sw" style="background:var(--accent)"></span>whole run</span>'
        f'<span><span class="sw" style="background:color-mix(in srgb, var(--accent) 45%, transparent)"></span>after the first 10 games</span></div>'
        f'<div class="bars">{tp}</div><div class="small muted" style="margin-top:12px">Startup: {D.INIT_S} s per JVM (card database and decks).</div></div></div>'
        f'<div class="card"><div class="card-h"><h2>State clone time</h2><span class="aside">ms · bar median → p90</span></div>'
        f'<div class="card-b"><div class="bars">{cl}</div><div class="axis"><span>0</span><span>20</span><span>40</span><span>60 ms</span></div>'
        f'<div class="small muted" style="margin-top:12px">Max 284–286 ms in both runs (off scale). <a href="#">All 18 measurements →</a></div></div></div></div>'
    )
    dec = "".join(
        f'<li><b>{i}</b><span>{esc(t)}</span><span class="pill good">{s}</span></li>' for i, t, s in D.DECISIONS
    )
    com = "".join(f"<li><code>{h}</code><span>{esc(s)}</span><span>{d}</span></li>" for h, d, s in D.COMMITS[:5])
    repo = (
        f'<div class="grid g2"><div class="card"><div class="card-h"><h2>Decisions</h2><span class="aside">docs/DECISIONS.md</span></div>'
        f'<ul class="declist" style="margin-top:10px">{dec}</ul></div>'
        f'<div class="card"><div class="card-h"><h2>Repository</h2><span class="pill warn">3 changed</span><span class="aside">branch <code>ui-polish</code></span></div>'
        f'<ul class="commits" style="margin-top:10px">{com}</ul><details><summary><span class="small muted">3 more commits and 3 uncommitted changes</span></summary></details></div></div>'
    )
    body = (
        top("status") + '<main><div class="title"><h1>Project status</h1></div>'
        '<p class="sub">Branch <code>ui-polish</code> · rebuilt from the repository on each request</p>'
        + health
        + task
        + meas
        + repo
        + "</main>"
    )
    return doc("brewbot status", CSS, banner("round 1", LABEL, FILES, FILES[0][1]) + body)
