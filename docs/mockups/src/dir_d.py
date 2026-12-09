# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction D: "Playmat" — B's mana colours and card motifs on a game-table layout, in a readable sans."""

from common import esc, themed_on, banner, doc, rate_chart, hist_chart, spark, ring
import data as D

LABEL = 'Direction D — "Playmat"'
FILES = [("/status", "r1b-d-playmat-status.html"), ("batch view (live)", "r1b-d-playmat-batch.html")]

# Mana colours carry meaning: U blue = seat A, B violet = seat B, G green = good, R red = bad, W gold = warning.
CSS = (
    themed_on(
        ("a", "b", "other", "good", "bad", "warn"),
        "--bg:#e8e2d4; --mat:#ded6c4; --card:#faf7f0; --sunk:#efe9dc; --line:#d8ccb4; --line2:#bfae8e; --fg:#1d1813; --muted:#4a4034;"
        "--a:#1f5fa8; --b:#6d4a91; --good:#2d7a45; --good-fg:#236338; --bad:#b9322a; --bad-fg:#a1281f; --warn:#966600; --warn-fg:#7a5600;"
        "--other:#7f7663; --gold:#7e621c; --frame:#2b241d; --accent:#1f5fa8; --shadow:0 1px 0 #fff9 inset, 0 3px 10px #4a382014;",
        "--bg:#0f1317; --mat:#141b21; --card:#1a2229; --sunk:#222b33; --line:#2c3740; --line2:#40505c; --fg:#e9edf0; --muted:#b4bec6;"
        "--a:#5c9be6; --b:#b48be0; --good:#4fb56e; --good-fg:#72cf8e; --bad:#ec5f52; --bad-fg:#ff8a7e; --warn:#e2b24a; --warn-fg:#e8bd5c;"
        "--other:#6f7c86; --gold:#d0ad5c; --frame:#07090b; --accent:#7fb0ee; --shadow:0 3px 14px #0007;",
    )
    + """
* { box-sizing:border-box; }
body { margin:0; font:15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif; background:var(--bg); color:var(--fg); -webkit-font-smoothing:antialiased; }
a { color:var(--accent); text-decoration:none; } a:hover { text-decoration:underline; }
code { font-family:ui-monospace, Menlo, Consolas, monospace; font-size:.88em; }
.num { font-variant-numeric:tabular-nums; }
.lbl { font-size:11.5px; font-weight:750; letter-spacing:.09em; text-transform:uppercase; color:var(--muted); }
h1 { font-size:28px; font-weight:800; letter-spacing:-.025em; margin:0; line-height:1.15; overflow-wrap:anywhere; }
h2 { font-size:16px; font-weight:750; letter-spacing:-.01em; margin:0; }
.muted { color:var(--muted); } .small { font-size:13px; } .bad { color:var(--bad-fg); } .good { color:var(--good-fg); } .warn { color:var(--warn-fg); }
/* top bar */
.top { display:flex; align-items:center; gap:6px; height:56px; padding:0 22px; background:var(--frame); color:#f2ede4; }
.brand { display:flex; align-items:center; gap:10px; color:#fff; font-weight:850; font-size:18px; letter-spacing:-.02em; margin-right:18px; }
.pips { display:inline-flex; gap:3px; } .pip { width:12px; height:12px; border-radius:50%; display:inline-block; box-shadow:inset 0 -2px 0 #0004, 0 0 0 1px #0006; }
.pW { background:#e9c25a; } .pU { background:#3f86d8; } .pB { background:#9a73c8; } .pR { background:#e0544a; } .pG { background:#4aa86a; }
.top nav a { color:#c9c1b4; padding:7px 12px; border-radius:8px; font-weight:650; font-size:14px; } .top nav a:hover { text-decoration:none; color:#fff; }
.top nav a.on { color:#1d1813; background:#f2ede4; }
.clock { margin-left:auto; font-size:12.5px; color:#c9c1b4; display:flex; gap:7px; align-items:center; white-space:nowrap; }
.clock i { width:8px; height:8px; border-radius:50%; background:#4aa86a; box-shadow:0 0 0 3px #4aa86a44; }
main { max-width:1200px; margin:0 auto; padding:22px 22px 64px; }
.crumbs { font-size:13px; color:var(--muted); } .crumbs a { color:var(--muted); }
.head { display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin:2px 0 4px; } .sub { color:var(--muted); margin:0 0 18px; }
.badge { display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:750; letter-spacing:.06em; text-transform:uppercase; padding:3px 10px; border-radius:999px; white-space:nowrap; }
.badge.live { color:var(--good-fg); background:color-mix(in srgb, var(--good) 15%, transparent); } .badge.live::before { content:""; width:7px; height:7px; border-radius:50%; background:var(--good); }
.badge.good { color:var(--good-fg); background:color-mix(in srgb, var(--good) 15%, transparent); } .badge.bad { color:var(--bad-fg); background:color-mix(in srgb, var(--bad) 14%, transparent); }
.badge.warn { color:var(--warn-fg); background:color-mix(in srgb, var(--warn) 18%, transparent); } .badge.plain { color:var(--muted); background:var(--sunk); }
.sw { display:inline-block; width:11px; height:11px; border-radius:50%; flex:none; }
/* the table: two seats facing each other across the mat */
.table { position:relative; display:grid; grid-template-columns:1fr minmax(170px, auto) 1fr; border-radius:20px; overflow:hidden; margin-bottom:14px;
  background:var(--mat); box-shadow:inset 0 0 0 1px var(--line2), var(--shadow);
  background-image:radial-gradient(circle at 50% 50%, transparent 0 96px, color-mix(in srgb, var(--gold) 30%, transparent) 97px 98px, transparent 99px),
    radial-gradient(ellipse at 50% 120%, color-mix(in srgb, var(--gold) 12%, transparent), transparent 70%); }
.seat { padding:22px 24px; display:flex; flex-direction:column; gap:4px; min-width:0; }
.seat.a { background:linear-gradient(90deg, color-mix(in srgb, var(--a) 18%, transparent), transparent); box-shadow:inset 5px 0 0 var(--a); }
.seat.b { background:linear-gradient(270deg, color-mix(in srgb, var(--b) 18%, transparent), transparent); box-shadow:inset -5px 0 0 var(--b); text-align:right; align-items:flex-end; }
.seat .deck { font-size:20px; font-weight:800; letter-spacing:-.02em; overflow-wrap:anywhere; }
.seat .wins { font-size:64px; font-weight:850; letter-spacing:-.04em; line-height:1; font-variant-numeric:tabular-nums; }
.seat.a .wins { color:var(--a); } .seat.b .wins { color:var(--b); }
.seat .pct { font-size:14px; color:var(--muted); } .seat .pct b { color:var(--fg); font-size:18px; }
.mid { display:flex; flex-direction:column; align-items:center; justify-content:center; padding:14px 6px; position:relative; }
.mid .rw { position:relative; width:156px; height:156px; } .mid svg { width:156px; height:156px; }
.mid .c { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }
.mid .c b { font-size:34px; font-weight:850; letter-spacing:-.03em; line-height:1; } .mid .c span { font-size:12px; color:var(--muted); }
.ring .a { stroke:var(--a); } .ring .b { stroke:var(--b); } .ring .o { stroke:var(--other); } .ring .x { stroke:var(--bad); } .ring .r { stroke:var(--good); } .ring .q { stroke:var(--muted); }
.chips { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:18px; }
.chip { display:inline-flex; align-items:baseline; gap:6px; padding:6px 12px; border-radius:10px; background:var(--card); box-shadow:inset 0 0 0 1px var(--line); font-size:13.5px; color:var(--muted); }
.chip b { color:var(--fg); font-size:16px; font-variant-numeric:tabular-nums; } .chip.bad { box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--bad) 50%, transparent); } .chip.bad b { color:var(--bad-fg); }
/* panels */
.panel { background:var(--card); border-radius:16px; box-shadow:inset 0 0 0 1px var(--line), var(--shadow); min-width:0; }
.ph { display:flex; align-items:baseline; gap:10px; padding:16px 20px 0; flex-wrap:wrap; } .ph .aside { margin-left:auto; font-size:12.5px; color:var(--muted); }
.pb { padding:12px 20px 18px; }
.grid { display:grid; gap:16px; margin-bottom:16px; } .g2 { grid-template-columns:repeat(auto-fit, minmax(340px, 1fr)); }
/* crash */
.ruling { display:flex; gap:14px; align-items:center; padding:12px 16px; border-radius:14px; margin-bottom:16px; flex-wrap:wrap;
  background:color-mix(in srgb, var(--bad) 10%, var(--card)); box-shadow:inset 4px 0 0 var(--bad), inset 0 0 0 1px color-mix(in srgb, var(--bad) 30%, transparent); }
.ruling .ic { width:28px; height:28px; border-radius:50%; background:var(--bad); color:var(--on-bad); display:grid; place-items:center; font-weight:800; flex:none; }
.ruling .msg { flex:1; min-width:200px; }
/* cards in play */
.hand { display:grid; grid-template-columns:repeat(auto-fill, minmax(210px, 1fr)); gap:16px; }
.mtg { display:flex; flex-direction:column; gap:6px; padding:7px; border-radius:14px; background:var(--frame); color:var(--fg); box-shadow:var(--shadow); transition:transform .12s; }
.mtg:hover { text-decoration:none; transform:translateY(-3px) rotate(-.4deg); }
.mtg > div { background:var(--card); border-radius:7px; }
.mtg .tb { display:flex; justify-content:space-between; align-items:center; padding:6px 10px; font-weight:800; font-size:15px; }
.mtg .tb .t { font-size:11.5px; font-weight:800; padding:2px 8px; border-radius:999px; background:var(--good); color:var(--on-good); }
.mtg .art { padding:8px 8px 6px; background:var(--sunk); } .mtg .tl { padding:3px 10px; font-size:12px; color:var(--muted); font-weight:600; }
.mtg .tx { padding:8px 10px 24px; font-size:13px; position:relative; color:var(--muted); }
.mtg .pt { position:absolute; right:-3px; bottom:-10px; padding:2px 12px; border-radius:9px; background:var(--card); box-shadow:0 0 0 3px var(--frame);
  font-weight:850; font-size:18px; font-variant-numeric:tabular-nums; color:var(--fg); }
.mtg .pt .sa { color:var(--a); } .mtg .pt .sb { color:var(--b); }
svg.spark { width:100%; height:46px; display:block; } .c-sa { stroke:var(--a); stroke-width:2.4; stroke-linejoin:round; } .c-sb { stroke:var(--b); stroke-width:2.4; stroke-linejoin:round; }
/* charts: A's clean bars, B's gold pace line */
svg.chart { width:100%; height:auto; display:block; overflow:visible; }
.c-grid { stroke:var(--line); } .c-t { fill:var(--muted); font:11.5px system-ui, sans-serif; }
.c-area { fill:color-mix(in srgb, var(--gold) 24%, transparent); } .c-line { stroke:var(--gold); stroke-width:2.4; stroke-linejoin:round; }
.c-ref { stroke:var(--muted); stroke-dasharray:5 4; } .c-reft { fill:var(--muted); } .c-a { fill:var(--a); } .c-b { fill:var(--b); }
.legend { display:flex; flex-wrap:wrap; gap:6px 16px; font-size:13px; color:var(--muted); margin-bottom:10px; } .legend span { display:inline-flex; align-items:center; gap:7px; }
.legend .k { width:12px; height:16px; border-radius:3px; display:inline-block; }
/* library of card backs */
.jvm { display:flex; align-items:baseline; gap:10px; margin:14px 0 6px; font-size:13px; color:var(--muted); } .jvm:first-of-type { margin-top:0; }
.library { display:grid; grid-template-columns:repeat(auto-fill, minmax(22px, 1fr)); gap:4px; }
.library a { aspect-ratio:5/7; border-radius:3px; display:grid; place-items:center; font:800 10px/1 system-ui, sans-serif; }
.library a:hover { outline:2px solid var(--fg); outline-offset:1px; text-decoration:none; }
.library .A { background:var(--a); color:var(--on-a); } .library .B { background:var(--b); color:var(--on-b); } .library .O { background:var(--other); color:var(--on-other); } .library .X { background:var(--bad); color:var(--on-bad); }
.library .R { background:var(--card); box-shadow:inset 0 0 0 2px var(--good); color:var(--good-fg); }
.library .Q { background:repeating-linear-gradient(45deg, var(--sunk) 0 3px, var(--card) 3px 6px); box-shadow:inset 0 0 0 1px var(--muted); }
details > summary { cursor:pointer; list-style:none; padding:16px 20px; display:flex; align-items:baseline; gap:10px; }
details > summary::-webkit-details-marker { display:none; } details > summary::before { content:"▸"; color:var(--gold); transition:transform .12s; } details[open] > summary::before { transform:rotate(90deg); }
details > summary .aside { margin-left:auto; font-size:12.5px; color:var(--muted); }
table { width:100%; border-collapse:collapse; font-size:13.5px; } td, th { text-align:left; padding:8px 20px; border-top:1px solid var(--line); } th { color:var(--muted); font-weight:650; font-size:12.5px; } .r { text-align:right; }
.scroll { overflow-x:auto; }
/* status */
.tokens { display:grid; grid-template-columns:repeat(auto-fit, minmax(160px, 1fr)); gap:12px; margin-bottom:18px; }
.token { display:flex; align-items:center; gap:12px; padding:12px 14px; }
.orb { width:40px; height:40px; border-radius:50%; display:grid; place-items:center; font-weight:850; font-size:16px; flex:none; box-shadow:inset 0 -3px 0 #0003, inset 0 2px 0 #fff3; }
.orb.good { background:var(--good); color:var(--on-good); } .orb.bad { background:var(--bad); color:var(--on-bad); } .orb.warn { background:var(--warn); color:var(--on-warn); } .orb.info { background:var(--a); color:var(--on-a); } .orb.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--muted); }
.token .v { font-weight:800; font-size:17px; letter-spacing:-.01em; } .token .d { font-size:12.5px; color:var(--muted); }
.taskcard { display:grid; gap:6px; padding:9px; border-radius:20px; background:var(--frame); margin-bottom:18px; box-shadow:var(--shadow); }
.taskcard > div { background:var(--card); border-radius:10px; }
.taskcard .tb { display:flex; align-items:center; gap:12px; padding:10px 16px; font-weight:850; font-size:20px; letter-spacing:-.02em; flex-wrap:wrap; } .taskcard .tb .pips { margin-left:auto; }
.taskcard .tl { padding:6px 16px; display:flex; gap:8px 14px; flex-wrap:wrap; font-size:13.5px; color:var(--muted); font-weight:600; }
.taskcard .tx { padding:14px 16px 32px; position:relative; }
.acbar { display:flex; gap:4px; margin-bottom:12px; } .acbar i { flex:1; height:10px; border-radius:5px; background:var(--sunk); box-shadow:inset 0 0 0 1px var(--muted); }
.acbar i.good { background:var(--good); box-shadow:none; } .acbar i.bad { background:var(--bad); box-shadow:none; } .acbar i.warn { background:var(--warn); box-shadow:none; }
.acl { list-style:none; margin:0; padding:0; columns:2 360px; column-gap:28px; }
.acl li { break-inside:avoid; display:grid; grid-template-columns:20px 44px 1fr; gap:8px; padding:5px 0; font-size:13.5px; }
.o { width:19px; height:19px; border-radius:50%; display:grid; place-items:center; font-size:10px; font-weight:850; margin-top:1px; }
.o.good { background:var(--good); color:var(--on-good); } .o.bad { background:var(--bad); color:var(--on-bad); } .o.warn { background:var(--warn); color:var(--on-warn); } .o.none { background:var(--sunk); box-shadow:inset 0 0 0 1px var(--muted); }
.goal { font-size:15px; color:var(--muted); border-top:1px solid var(--line); margin-top:12px; padding-top:10px; font-style:italic; }
.taskcard .pt { position:absolute; right:12px; bottom:-15px; padding:3px 16px; border-radius:11px; background:var(--card); box-shadow:0 0 0 3px var(--frame); font-weight:850; font-size:22px; }
.hb { display:grid; grid-template-columns:minmax(80px, 110px) 1fr; gap:9px 12px; align-items:center; font-size:13.5px; }
.hb .bar { height:22px; border-radius:11px; background:var(--sunk); position:relative; box-shadow:inset 0 0 0 1px var(--line); }
.hb .bar i { position:absolute; inset:0 auto 0 0; border-radius:11px; background:var(--gold); } .hb .bar i.l { background:color-mix(in srgb, var(--gold) 45%, transparent); }
.hb .bar span { position:absolute; right:10px; top:2px; font-size:12.5px; font-weight:800; font-variant-numeric:tabular-nums; }
.rng { position:relative; height:24px; } .rng .t { position:absolute; left:0; right:0; top:11px; height:2px; background:var(--line); }
.rng .q { position:absolute; top:6px; height:12px; border-radius:6px; background:color-mix(in srgb, var(--gold) 40%, transparent); }
.rng .m { position:absolute; top:2px; width:20px; height:20px; margin-left:-10px; border-radius:50%; background:var(--gold); box-shadow:inset 0 -2px 0 #0003; }
.list { list-style:none; margin:8px 0 0; padding:0; } .list li { display:flex; gap:12px; padding:9px 20px; border-top:1px solid var(--line); align-items:baseline; font-size:14px; }
.list li .badge { margin-left:auto; } .list li .d { margin-left:auto; color:var(--muted); font-size:12.5px; white-space:nowrap; }
@media (max-width:600px) { main { padding:16px 12px 48px; } .top { padding:0 12px; } .brand span { display:none; } .top nav a { padding:7px 8px; }
  .table { grid-template-columns:1fr 1fr; } .mid { grid-column:1 / -1; grid-row:1; } .seat { padding:16px; } .seat .wins { font-size:46px; } .seat .deck { font-size:16px; }
  .hb { grid-template-columns:1fr; gap:4px; } .list li .d { display:none; } }
"""
)

PIPS = '<span class="pips" aria-hidden="true"><i class="pip pW"></i><i class="pip pU"></i><i class="pip pB"></i><i class="pip pR"></i><i class="pip pG"></i></span>'


def top(active):
    nav = "".join(
        f'<a href="#"{" class=on" if k == active else ""}>{t}</a>' for k, t in (("runs", "Runs"), ("status", "Status"))
    )
    clock = "<i></i>live · 12:04:31" if active == "runs" else "generated 12:04:31"
    return f'<header class="top"><a class="brand" href="#">{PIPS}<span>brewbot</span></a><nav>{nav}</nav><span class="clock">{clock}</span></header>'


def cell(g):
    k = {"queued": "Q", "running": "R", "crashed": "X"}.get(g["state"]) or {"A": "A", "B": "B"}.get(g["result"], "O")
    t = f"game {g['game']} · seed {g['seed']} · " + (
        {"Q": "queued", "R": "running", "X": "crashed"}.get(k) or f"{g['result']} after {g['turns']} turns"
    )
    return k, t


def batch():
    C = D.C
    r = ring(
        [
            ("a", C["A"], "A wins"),
            ("b", C["B"], "B wins"),
            ("o", C["timeout"] + C["draw"], "timeouts and draws"),
            ("x", C["crash"], "crashes"),
            ("r", C["running"], "running"),
            ("q", C["queued"], "queued"),
        ],
        size=156,
        stroke=14,
    )
    table = (
        f'<section class="table"><div class="seat a"><span class="lbl">Seat A</span><span class="deck">{esc(D.DECK_A)}</span>'
        f'<span class="wins">{C["A"]}</span><span class="pct"><b>{D.PCT_A:.0f}%</b> of decided games</span></div>'
        f'<div class="mid"><div class="rw">{r}<div class="c"><b class="num">{C["done"]}</b><span>of {D.TOTAL} played</span></div></div></div>'
        f'<div class="seat b"><span class="lbl">Seat B</span><span class="deck">{esc(D.DECK_B)}</span>'
        f'<span class="wins">{C["B"]}</span><span class="pct"><b>{D.PCT_B:.0f}%</b> of decided games</span></div></section>'
    )
    chips = (
        f'<div class="chips"><span class="chip"><b>{C["running"]}</b>in play</span><span class="chip"><b>{C["queued"]}</b>queued</span>'
        f'<span class="chip"><b>{C["timeout"] + C["draw"]}</b>timeouts and draws</span><span class="chip bad"><b>✕ {C["crash"]}</b>crashed</span>'
        f'<span class="chip"><b>{D.RATE_ALL:.2f}</b>games/s</span><span class="chip"><b>≈ {D.fmt_s(D.ETA)}</b>to go</span></div>'
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    ruling = (
        f'<div class="ruling" role="alert"><span class="ic" aria-hidden="true">✕</span><div class="msg"><b>Game {crash["game"]} crashed</b>'
        f' <span class="muted">on turn {crash["turns"]} · seed {crash["seed"]} · {crash["file"]}</span><div class="small"><code>{esc(crash["error"])}</code></div></div>'
        f'<a href="#">Open the game →</a></div>'
    )
    hand = "".join(
        f'<a class="mtg" href="#"><div class="tb"><span>Game {g["game"]}</span><span class="t">turn {g["turn"]}</span></div>'
        f'<div class="art">{spark(g["series"], 210, 46)}</div><div class="tl">seed {g["seed"]} · {g["file"]}</div>'
        f'<div class="tx">hand {g["hand"][0]} · {g["hand"][1]} &nbsp;·&nbsp; board {g["bf"][0]} · {g["bf"][1]}'
        f'<div class="pt"><span class="sa">{g["life"][0]}</span> / <span class="sb">{g["life"][1]}</span></div></div></a>'
        for g in D.games
        if g["state"] == "running"
    )
    lib = []
    for j in range(D.JVMS):
        cells = []
        for g in [g for g in D.games if g["jvm"] == j]:
            k, t = cell(g)
            cells.append(
                f'<a class="{k}" href="#" title="{esc(t)}" aria-label="{esc(t)}">{ {"A": "A", "B": "B", "X": "✕", "R": "●", "O": "–"}.get(k, "") }</a>'
            )
        lib.append(
            f'<div class="jvm"><span class="lbl">JVM {j + 1}</span><code>w{j}.jsonl</code><span class="num">{D.DONE_PER_JVM[j]} / 50</span></div><div class="library">{"".join(cells)}</div>'
        )
    legend = (
        '<div class="legend">'
        + "".join(
            f'<span><i class="k" style="{s}"></i>{t}</span>'
            for s, t in (
                ("background:var(--a)", "A won"),
                ("background:var(--b)", "B won"),
                ("background:var(--other)", "timeout or draw"),
                ("background:var(--bad)", "crashed"),
                ("box-shadow:inset 0 0 0 2px var(--good)", "in play"),
                (
                    "background:repeating-linear-gradient(45deg, var(--sunk) 0 3px, var(--card) 3px 6px);box-shadow:inset 0 0 0 1px var(--muted)",
                    "queued",
                ),
            )
        )
        + "</div>"
    )
    files = "".join(
        f'<tr><td><code>{r["file"]}</code></td><td class="num">{r["seeds"]}</td><td class="r num">{r["done"]} / {r["total"]}</td><td class="r num">{r["kb"]} KB</td></tr>'
        for r in D.JVM_ROWS
    )
    body = (
        top("runs") + '<main><div class="crumbs"><a href="#">Runs</a> / batch</div>'
        f'<div class="head"><h1>{D.RUN_ID}</h1><span class="badge live">live</span></div>'
        f'<p class="sub">{D.TOTAL} games · seeds 3000–3199 · 4 JVMs · up to 100 turns · started {D.fmt_s(D.ELAPSED)} ago</p>'
        + table
        + chips
        + ruling
        + f'<div class="panel" style="margin-bottom:16px"><div class="ph"><h2>In play</h2><span class="aside">life by turn · <span style="color:var(--a)">A</span> / <span style="color:var(--b)">B</span></span></div><div class="pb"><div class="hand">{hand}</div></div></div>'
        f'<div class="grid g2"><div class="panel"><div class="ph"><h2>Game length</h2><span class="aside">finished games by turns</span></div><div class="pb">'
        f'<div class="legend"><span><span class="sw" style="background:var(--a)"></span>A won</span><span><span class="sw" style="background:var(--b)"></span>B won</span></div>{hist_chart(520, 170)}</div></div>'
        f'<div class="panel"><div class="ph"><h2>Pace</h2><span class="aside">games per second, per 5 s</span></div><div class="pb" style="padding-top:30px">{rate_chart(520, 170)}</div></div></div>'
        f'<div class="panel" style="margin-bottom:16px"><div class="ph"><h2>Every game</h2><span class="aside">one card per game · click to open</span></div><div class="pb">{legend}{"".join(lib)}</div></div>'
        f'<div class="panel"><details><summary><h2>Event files</h2><span class="aside">4 · one per JVM</span></summary><div class="scroll"><table><tr><th>File</th><th>Seeds</th><th class="r">Games</th><th class="r">Size</th></tr>{files}</table></div></details></div>'
        "</main>"
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1b", LABEL, FILES, FILES[1][1]) + body)


def status():
    outcomes = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}

    def tok(ic, sym, lab, v, d):
        return f'<div class="panel token"><span class="orb {ic}" aria-hidden="true">{sym}</span><div><div class="lbl">{lab}</div><div class="v">{v}</div><div class="d">{d}</div></div></div>'

    tokens = (
        '<div class="tokens">'
        + tok("info", "●", "Task", "active", "standard tier")
        + tok("info", "●", "Handoff", "in progress", "updated 2026-12-03")
        + tok("none", "–", "Review", "none", "not yet reviewed")
        + tok("good", "✓", "Determinism", "PASS", "10 of 10 seeds")
        + tok("good", "✓", "Build", "ready", "jar + 4 Forge modules")
        + tok("warn", "!", "Working tree", "3 changed", "branch ui-polish")
        + "</div>"
    )
    segs = "".join(f'<i class="{outcomes[a[2]][0]}" title="{a[0]}"></i>' for a in D.ACS)
    acl = "".join(
        f'<li><span class="o {outcomes[s][0]}" aria-hidden="true">{outcomes[s][1]}</span><b>{i}</b><span>{esc(t)} <span class="muted small">· {(s + ", " + w) if s else "no entry yet"}</span></span></li>'
        for i, t, s, w in D.ACS
    )
    card = (
        f'<section class="taskcard"><div class="tb"><span>UI polish</span><span class="badge plain">standard</span>{PIPS}</div>'
        f'<div class="tl"><span>Active task · ui-polish</span><span class="good">✓ {n["PASS"]} pass</span><span class="bad">✕ {n["FAIL"]} fail</span>'
        f'<span class="warn">! {n["NOT RUN"]} not run</span><span>{n[None]} open</span></div>'
        f'<div class="tx"><div class="acbar" aria-hidden="true">{segs}</div><ul class="acl">{acl}</ul><div class="goal">{esc(D.TASK["goal"])}</div><div class="pt num">{n["PASS"]}/9</div></div></section>'
    )
    tmax = 1.4
    tp = "".join(
        f'<div>{lab}</div><div style="display:flex;flex-direction:column;gap:4px"><div class="bar"><i style="width:{v / tmax * 100:.0f}%"></i><span>{v:.2f}</span></div>'
        + (
            f'<div class="bar"><i class="l" style="width:{a / tmax * 100:.0f}%"></i><span>{a:.2f}</span></div>'
            if a
            else ""
        )
        + "</div>"
        for lab, v, a in D.THROUGHPUT
    )
    cl = "".join(
        f'<div class="small">{lab}</div><div class="rng" title="median {m} · mean {mean} · p90 {p} · max {x} ms"><div class="t"></div>'
        f'<div class="q" style="left:{m / 60 * 100:.1f}%;width:{(p - m) / 60 * 100:.1f}%"></div><div class="m" style="left:{m / 60 * 100:.1f}%"></div></div>'
        for lab, m, mean, p, x in D.CLONE
    )
    meas = (
        f'<div class="grid g2"><div class="panel"><div class="ph"><h2>Throughput</h2><span class="aside">games/s on the Pi 5</span></div><div class="pb">'
        f'<div class="legend"><span><span class="sw" style="background:var(--gold)"></span>whole run</span><span><span class="sw" style="background:color-mix(in srgb, var(--gold) 45%, transparent)"></span>after the first 10</span></div>'
        f'<div class="hb">{tp}</div></div></div><div class="panel"><div class="ph"><h2>Clone time</h2><span class="aside">ms · ● median, bar to p90</span></div>'
        f'<div class="pb"><div class="hb">{cl}</div><div class="small muted" style="margin-top:12px">Max 284–286 ms, off the scale. Startup {D.INIT_S} s per JVM.</div></div></div></div>'
    )
    dec = "".join(
        f'<li><b>{i}</b><span>{esc(t)}</span><span class="badge good">{s.lower()}</span></li>'
        for i, t, s in D.DECISIONS
    )
    com = "".join(
        f'<li><code>{h}</code><span>{esc(s)}</span><span class="d">{d}</span></li>' for h, d, s in D.COMMITS[:5]
    )
    lower = (
        f'<div class="grid g2"><div class="panel"><div class="ph"><h2>Decisions</h2><span class="aside">docs/DECISIONS.md</span></div><ul class="list">{dec}</ul></div>'
        f'<div class="panel"><div class="ph"><h2>Recent commits</h2><span class="badge warn">3 uncommitted</span><span class="aside">ui-polish</span></div><ul class="list">{com}</ul>'
        f'<details><summary><span class="small muted">3 earlier commits</span></summary></details></div></div>'
    )
    body = (
        top("status")
        + '<main><div class="head"><h1>Project status</h1></div><p class="sub">Branch <code>ui-polish</code> · read from the repository on each request</p>'
        + tokens
        + card
        + meas
        + lower
        + "</main>"
    )
    return doc("brewbot status", CSS, banner("round 1b", LABEL, FILES, FILES[0][1]) + body)
