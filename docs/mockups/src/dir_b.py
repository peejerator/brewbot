# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction B: Magic-flavoured (mana-colour accents, card-like tiles, serif display face)."""

from common import *  # noqa: F401,F403
from common import esc, themed_on, banner, doc, rate_chart, hist_chart, spark, ring
import data as D

LABEL = 'Direction B — "Magic-flavoured"'
FILES = [("/status", "r1-b-magic-status.html"), ("batch view (live)", "r1-b-magic-batch.html")]

# Mana colours carry meaning: U blue = seat A, B violet = seat B, G green = good, R red = bad, W gold = warning.
CSS = (
    themed_on(
        ("a", "b", "other", "good", "bad", "warn"),
        "--bg:#efe7d8; --card:#fbf7ee; --sunk:#efe8da; --line:#dccfb7; --line2:#c4b393; --fg:#2a2118; --muted:#66584a; --faint:#9a8b76;"
        "--a:#1f5fa8; --b:#6d4a91; --good:#2d7a45; --good-fg:#236338; --bad:#b9322a; --bad-fg:#a1281f; --warn:#a87200; --warn-fg:#7f5b00;"
        "--other:#a89a84; --gold:#a5832f; --frame:#3b3027; --accent:#1f5fa8;"
        "--shadow:0 1px 0 #fff8 inset, 0 2px 6px #4a38201a;",
        "--bg:#12100d; --card:#1d1915; --sunk:#26211b; --line:#3a3128; --line2:#54483a; --fg:#efe5d3; --muted:#b5a68f; --faint:#7d705f;"
        "--a:#5c9be6; --b:#b48be0; --good:#4fb56e; --good-fg:#72cf8e; --bad:#ec5f52; --bad-fg:#ff8a7e; --warn:#e2b24a; --warn-fg:#e8bd5c;"
        "--other:#7d705f; --gold:#c9a75a; --frame:#0a0907; --accent:#7fb0ee;"
        "--shadow:0 2px 10px #0006;",
    )
    + """
* { box-sizing:border-box; }
body { margin:0; font:14px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; background:var(--bg); color:var(--fg);
  background-image:radial-gradient(ellipse at top, color-mix(in srgb, var(--gold) 10%, transparent), transparent 60%); background-attachment:fixed; }
a { color:var(--accent); text-decoration:none; } a:hover { text-decoration:underline; }
.serif, h1, h2, .big, .nameplate b { font-family:"Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif; }
code { font-family:ui-monospace, Menlo, Consolas, monospace; font-size:.9em; }
.num { font-variant-numeric:tabular-nums lining-nums; }
.top { display:flex; align-items:center; gap:6px; padding:0 22px; height:56px; border-bottom:1px solid var(--line2);
  background:color-mix(in srgb, var(--card) 85%, transparent); }
.brand { display:flex; align-items:center; gap:10px; color:var(--fg); font:700 19px/1 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; margin-right:18px; letter-spacing:.01em; }
.pips { display:inline-flex; gap:2px; } .pip { width:11px; height:11px; border-radius:50%; display:inline-block; box-shadow:inset 0 -1px 0 #0003; }
.pW { background:var(--warn); } .pU { background:var(--a); } .pB { background:var(--b); } .pR { background:var(--bad); } .pG { background:var(--good); }
.top nav a { color:var(--muted); padding:6px 10px; white-space:nowrap; font-variant:small-caps; letter-spacing:.06em; font-weight:600; font-size:15px; }
.top nav a.on { color:var(--fg); border-bottom:2px solid var(--gold); }
.clock { margin-left:auto; font-size:12px; color:var(--muted); white-space:nowrap; font-style:italic; }
main { max-width:1180px; margin:0 auto; padding:24px 22px 64px; }
.crumbs { font-size:12.5px; color:var(--muted); font-variant:small-caps; letter-spacing:.05em; } .crumbs a { color:var(--muted); }
h1 { font-size:30px; margin:2px 0 0; font-weight:600; letter-spacing:.005em; }
h2 { font-size:18px; margin:0; font-weight:600; }
.sub { color:var(--muted); margin:2px 0 22px; }
.label { font-variant:small-caps; letter-spacing:.08em; font-size:13px; color:var(--muted); font-weight:600; }
.panel { background:var(--card); border:1px solid var(--line); border-radius:12px; box-shadow:var(--shadow); min-width:0; }
.panel-h { display:flex; align-items:baseline; gap:10px; padding:14px 18px 6px; border-bottom:1px solid var(--line); margin:0 12px; padding-left:6px; padding-right:6px; }
.panel-h .aside { margin-left:auto; font-size:12px; color:var(--muted); font-style:italic; }
.panel-b { padding:14px 18px 18px; }
.grid { display:grid; gap:18px; margin-bottom:18px; } .g2 { grid-template-columns:repeat(auto-fit, minmax(340px, 1fr)); }
.badge { display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:700; padding:2px 10px; border-radius:999px; white-space:nowrap;
  font-variant:small-caps; letter-spacing:.06em; border:1px solid currentColor; }
.badge.live { color:var(--good-fg); } .badge.live::before { content:""; width:7px; height:7px; border-radius:50%; background:var(--good); }
.badge.good { color:var(--good-fg); } .badge.bad { color:var(--bad-fg); } .badge.warn { color:var(--warn-fg); } .badge.plain { color:var(--muted); }
.sw { display:inline-block; width:11px; height:11px; border-radius:50%; flex:none; }
.muted { color:var(--muted); } .small { font-size:12.5px; } .bad { color:var(--bad-fg); } .good { color:var(--good-fg); }
/* duel scoreboard */
.duel { display:grid; grid-template-columns:1fr auto 1fr; gap:18px; align-items:center; padding:22px 24px; margin-bottom:18px;
  border-radius:16px; background:linear-gradient(90deg, color-mix(in srgb, var(--a) 14%, var(--card)), var(--card) 38%, var(--card) 62%, color-mix(in srgb, var(--b) 14%, var(--card)));
  border:1px solid var(--line2); box-shadow:var(--shadow); }
.nameplate { display:flex; flex-direction:column; gap:2px; min-width:0; } .nameplate.r { text-align:right; align-items:flex-end; }
.nameplate .seat { display:flex; align-items:center; gap:7px; } .nameplate b { font-size:21px; font-weight:600; }
.big { font-size:54px; font-weight:600; line-height:1; letter-spacing:-.01em; }
.big small { font-size:18px; color:var(--muted); }
.nameplate .big.a { color:var(--a); } .nameplate .big.b { color:var(--b); }
.center { position:relative; width:150px; height:150px; } .center svg { width:150px; height:150px; }
.center .c { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; }
.center .c b { font:600 30px/1 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; } .center .c span { font-size:11.5px; color:var(--muted); }
.ring .a { stroke:var(--a); } .ring .b { stroke:var(--b); } .ring .o { stroke:var(--other); } .ring .x { stroke:var(--bad); }
.ring .r { stroke:var(--good); } .ring .q { stroke:var(--muted); }
.facts { display:flex; flex-wrap:wrap; gap:6px 18px; justify-content:center; margin:-6px 0 18px; font-size:13px; color:var(--muted); }
.facts b { color:var(--fg); font-variant-numeric:tabular-nums; }
/* the crash, as a ruling */
.ruling { display:flex; gap:14px; align-items:center; padding:12px 16px; border-left:4px solid var(--bad); background:color-mix(in srgb, var(--bad) 8%, var(--card));
  border-radius:0 10px 10px 0; margin-bottom:18px; flex-wrap:wrap; }
.ruling .ic { width:26px; height:26px; border-radius:50%; background:var(--bad); color:var(--on-bad); display:grid; place-items:center; font-weight:800; flex:none; }
.ruling .msg { flex:1; min-width:220px; }
/* card-like game tiles */
.hand { display:grid; grid-template-columns:repeat(auto-fill, minmax(200px, 1fr)); gap:16px; }
.mtg { display:flex; flex-direction:column; gap:6px; padding:7px; border-radius:12px; background:var(--frame); color:var(--fg); box-shadow:var(--shadow); }
.mtg:hover { text-decoration:none; transform:translateY(-2px); } .mtg { transition:transform .12s; }
.mtg .tb { display:flex; justify-content:space-between; align-items:center; padding:4px 9px; border-radius:7px; background:var(--card);
  font:600 15px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; box-shadow:inset 0 0 0 1px var(--line2); }
.mtg .cost { display:inline-flex; align-items:center; gap:4px; font:700 11.5px/1 system-ui, sans-serif; }
.mtg .cost i { min-width:20px; height:20px; padding:0 5px; border-radius:10px; background:var(--good); color:var(--on-good); display:inline-grid; place-items:center; font-style:normal; }
.mtg .art { background:var(--sunk); border-radius:4px; padding:6px 8px; box-shadow:inset 0 0 0 1px var(--line2); }
.mtg .tl { padding:2px 9px; border-radius:6px; background:var(--card); font-size:12px; font-variant:small-caps; letter-spacing:.05em; color:var(--muted);
  box-shadow:inset 0 0 0 1px var(--line2); }
.mtg .tx { padding:7px 9px 22px; border-radius:4px; background:var(--card); font-size:12.5px; position:relative; min-height:62px; }
.mtg .pt { position:absolute; right:-2px; bottom:-8px; padding:2px 10px; border-radius:8px; background:var(--card); box-shadow:0 0 0 2px var(--frame), inset 0 0 0 1px var(--line2);
  font:700 16px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; font-variant-numeric:lining-nums tabular-nums; }
.mtg .pt .sa { color:var(--a); } .mtg .pt .sb { color:var(--b); }
svg.spark { width:100%; height:44px; display:block; } .c-sa { stroke:var(--a); stroke-width:2.2; } .c-sb { stroke:var(--b); stroke-width:2.2; }
/* library of card backs */
.library { display:grid; grid-template-columns:repeat(auto-fill, minmax(22px, 1fr)); gap:4px; }
.library a { aspect-ratio:5/7; border-radius:3px; display:grid; place-items:center; font:700 10px/1 system-ui, sans-serif; }
.library a:hover { outline:2px solid var(--fg); outline-offset:1px; text-decoration:none; }
.library .A { background:var(--a); color:var(--on-a); } .library .B { background:var(--b); color:var(--on-b); } .library .O { background:var(--other); color:var(--on-other); }
.library .X { background:var(--bad); color:var(--on-bad); } .library .R { background:var(--card); box-shadow:inset 0 0 0 2px var(--good); color:var(--good-fg); }
.library .Q { background:repeating-linear-gradient(45deg, var(--sunk) 0 3px, var(--card) 3px 6px); box-shadow:inset 0 0 0 1px var(--muted); }
.jvm { display:flex; align-items:baseline; gap:10px; margin:12px 0 6px; font-size:12.5px; color:var(--muted); } .jvm:first-child { margin-top:0; }
.legend { display:flex; flex-wrap:wrap; gap:6px 16px; font-size:12.5px; color:var(--muted); margin-bottom:12px; } .legend span { display:inline-flex; align-items:center; gap:6px; }
.legend .k { width:11px; height:15px; border-radius:2px; display:inline-block; }
svg.chart { width:100%; height:auto; display:block; overflow:visible; }
.c-grid { stroke:var(--line); stroke-dasharray:2 3; } .c-t { fill:var(--muted); font:italic 11.5px "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
.c-area { fill:color-mix(in srgb, var(--gold) 22%, transparent); } .c-line { stroke:var(--gold); stroke-width:2.2; }
.c-ref { stroke:var(--muted); stroke-dasharray:5 4; } .c-a { fill:var(--a); } .c-b { fill:var(--b); }
details > summary { cursor:pointer; list-style:none; padding:12px 18px; display:flex; align-items:baseline; gap:10px; }
details > summary::-webkit-details-marker { display:none; }
details > summary::before { content:"❧"; color:var(--gold); }
details > summary .aside { margin-left:auto; font-size:12px; color:var(--muted); font-style:italic; }
table { width:100%; border-collapse:collapse; font-size:13px; } td, th { text-align:left; padding:7px 18px; border-top:1px solid var(--line); }
th { font-variant:small-caps; letter-spacing:.06em; color:var(--muted); font-weight:600; } .r { text-align:right; }
.scroll { overflow-x:auto; }
/* status */
.tokens { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:14px; margin-bottom:20px; }
.token { display:flex; align-items:center; gap:12px; padding:12px 14px; }
.orb { width:42px; height:42px; border-radius:50%; display:grid; place-items:center; font-weight:800; font-size:17px; flex:none;
  box-shadow:inset 0 -3px 0 #0003, inset 0 2px 0 #fff4, 0 0 0 2px var(--card), 0 0 0 3px var(--line2); }
.orb.good { background:var(--good); color:var(--on-good); } .orb.bad { background:var(--bad); color:var(--on-bad); } .orb.warn { background:var(--warn); color:var(--on-warn); } .orb.info { background:var(--a); color:var(--on-a); }
.orb.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--muted); }
.token .v { font:600 17px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; } .token .d { font-size:12px; color:var(--muted); }
.taskcard { display:grid; grid-template-columns:minmax(0, 1fr); gap:6px; padding:9px; border-radius:16px; background:var(--frame); margin-bottom:20px; box-shadow:var(--shadow); }
.taskcard > div { background:var(--card); border-radius:8px; box-shadow:inset 0 0 0 1px var(--line2); }
.taskcard .tb { display:flex; align-items:center; gap:12px; padding:9px 14px; font:600 19px/1.3 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; flex-wrap:wrap; }
.taskcard .tb .pips { margin-left:auto; }
.taskcard .tl { padding:5px 14px; font-variant:small-caps; letter-spacing:.06em; color:var(--muted); font-size:13.5px; display:flex; gap:10px; flex-wrap:wrap; }
.taskcard .tx { padding:12px 14px 30px; position:relative; }
.acl { list-style:none; margin:0; padding:0; columns:2 360px; column-gap:28px; }
.acl li { break-inside:avoid; display:grid; grid-template-columns:20px 42px 1fr; gap:8px; padding:5px 0; font-size:13px; }
.acl .o { width:18px; height:18px; border-radius:50%; display:grid; place-items:center; font-size:10px; font-weight:800; margin-top:1px; }
.o.good { background:var(--good); color:var(--on-good); } .o.bad { background:var(--bad); color:var(--on-bad); } .o.warn { background:var(--warn); color:var(--on-warn); } .o.none { background:var(--sunk); box-shadow:inset 0 0 0 1px var(--muted); }
.acl b { font-family:"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
.taskcard .pt { position:absolute; right:10px; bottom:-14px; padding:3px 14px; border-radius:10px; background:var(--card); box-shadow:0 0 0 3px var(--frame), inset 0 0 0 1px var(--line2);
  font:700 22px/1.2 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
.flavor { font:italic 15px/1.5 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; color:var(--muted); border-top:1px solid var(--line); margin-top:12px; padding-top:10px; }
.hb { display:grid; grid-template-columns:minmax(80px, 110px) 1fr; gap:8px 12px; align-items:center; font-size:13px; }
.hb .bar { height:20px; border-radius:10px; background:var(--sunk); position:relative; box-shadow:inset 0 0 0 1px var(--line); }
.hb .bar i { position:absolute; inset:0 auto 0 0; border-radius:10px; background:var(--gold); } .hb .bar i.l { background:color-mix(in srgb, var(--gold) 45%, transparent); }
.hb .bar span { position:absolute; right:9px; top:1px; font-size:12px; font-weight:700; }
.rng { position:relative; height:22px; } .rng .t { position:absolute; left:0; right:0; top:10px; height:2px; background:var(--line); }
.rng .q { position:absolute; top:5px; height:12px; border-radius:6px; background:color-mix(in srgb, var(--gold) 40%, transparent); }
.rng .m { position:absolute; top:1px; width:20px; height:20px; margin-left:-10px; border-radius:50%; background:var(--gold); box-shadow:inset 0 -2px 0 #0003; }
.chron { list-style:none; margin:0; padding:0 18px 6px; } .chron li { display:grid; grid-template-columns:14px 70px 1fr; gap:10px; padding:6px 0; font-size:13px; align-items:baseline; }
.chron li::before { content:"◆"; color:var(--gold); font-size:9px; }
.rul { list-style:none; margin:0; padding:4px 18px 10px; } .rul li { display:flex; gap:12px; padding:8px 0; border-bottom:1px solid var(--line); align-items:baseline; font-size:13.5px; }
.rul li:last-child { border-bottom:0; } .rul li b { font-family:"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; } .rul .badge { margin-left:auto; }
@media (max-width:560px) { main { padding:16px 12px 48px; } .top { padding:0 12px; } .brand span.t { display:none; } .brand { margin-right:6px; } .top nav a { padding:6px 6px; font-size:14px; }
  .clock { min-width:0; overflow:hidden; text-overflow:ellipsis; }
  .duel { grid-template-columns:1fr 1fr; padding:16px; } .duel .center { grid-column:1 / -1; grid-row:1; margin:0 auto; } .big { font-size:40px; }
  .nameplate b { font-size:17px; } .hb { grid-template-columns:1fr; gap:4px; } .chron li { grid-template-columns:14px 62px 1fr; } }
"""
)

PIPS = '<span class="pips" aria-hidden="true"><i class="pip pW"></i><i class="pip pU"></i><i class="pip pB"></i><i class="pip pR"></i><i class="pip pG"></i></span>'


def top(active):
    nav = "".join(
        f'<a href="#"{" class=on" if k == active else ""}>{t}</a>'
        for k, t in (("runs", "Runs"), ("status", "Project status"))
    )
    clock = "updated 12:04:31 · live" if active == "runs" else "generated 12:04:31"
    return f'<header class="top"><a class="brand" href="#">{PIPS}<span class="t">brewbot</span></a><nav>{nav}</nav><span class="clock">{clock}</span></header>'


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
        size=150,
        stroke=12,
    )
    duel = (
        f'<section class="duel"><div class="nameplate"><span class="seat label"><span class="sw" style="background:var(--a)"></span>Seat A</span>'
        f'<b>{esc(D.DECK_A)}</b><div class="big a num">{C["A"]}<small> wins · {D.PCT_A:.0f}%</small></div></div>'
        f'<div class="center">{r}<div class="c"><b class="num">{C["done"]}</b><span>of {D.TOTAL} games</span></div></div>'
        f'<div class="nameplate r"><span class="seat label">Seat B<span class="sw" style="background:var(--b)"></span></span>'
        f'<b>{esc(D.DECK_B)}</b><div class="big b num">{C["B"]}<small> wins · {D.PCT_B:.0f}%</small></div></div></section>'
    )
    facts = (
        f'<div class="facts"><span><b>{C["running"]}</b> in play</span><span><b>{C["queued"]}</b> in the library</span>'
        f'<span><b>{C["timeout"] + C["draw"]}</b> timeouts and draws</span><span class="bad"><b class="bad">{C["crash"]}</b> crashed</span>'
        f"<span><b>{D.RATE_ALL:.2f}</b> games/s</span><span>done in <b>≈ {D.fmt_s(D.ETA)}</b></span></div>"
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    ruling = (
        f'<div class="ruling" role="alert"><span class="ic" aria-hidden="true">✕</span><div class="msg"><b class="serif" style="font-size:16px">Game {crash["game"]} crashed</b>'
        f' <span class="muted">· {crash["file"]} · seed {crash["seed"]} · turn {crash["turns"]}</span><div class="small"><code>{esc(crash["error"])}</code></div></div>'
        f'<a href="#">Read the game →</a></div>'
    )
    running = [g for g in D.games if g["state"] == "running"]
    hand = "".join(
        f'<a class="mtg" href="#"><div class="tb"><span>Game {g["game"]}</span><span class="cost"><i>T{g["turn"]}</i></span></div>'
        f'<div class="art">{spark(g["series"], 200, 44)}</div><div class="tl">In play — seed {g["seed"]}</div>'
        f'<div class="tx"><div>Hands {g["hand"][0]} · {g["hand"][1]} &nbsp; Permanents {g["bf"][0]} · {g["bf"][1]}</div>'
        f'<div class="pt"><span class="sa">{g["life"][0]}</span>/<span class="sb">{g["life"][1]}</span></div></div></a>'
        for g in running
    )
    lib = []
    for j in range(D.JVMS):
        cells = []
        for g in [g for g in D.games if g["jvm"] == j]:
            st = g["state"]
            k = {"queued": "Q", "running": "R", "crashed": "X"}.get(st) or {"A": "A", "B": "B"}.get(g["result"], "O")
            t = f"game {g['game']} · seed {g['seed']} · " + (
                {"Q": "queued", "R": "running", "X": "crashed"}.get(k) or f"{g['result']} after {g['turns']} turns"
            )
            glyph = {"A": "A", "B": "B", "X": "✕", "R": "●", "O": "–"}.get(k, "")
            cells.append(f'<a class="{k}" href="#" title="{esc(t)}" aria-label="{esc(t)}">{glyph}</a>')
        lib.append(
            f'<div class="jvm"><span class="label">JVM {j + 1}</span><code>w{j}.jsonl</code><span class="num">{D.DONE_PER_JVM[j]} of 50</span></div>'
            f'<div class="library">{"".join(cells)}</div>'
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
        top("runs") + '<main><div class="crumbs"><a href="#">Runs</a> · batch</div>'
        f'<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap"><h1>{D.RUN_ID}</h1><span class="badge live">live</span></div>'
        f'<p class="sub">{D.TOTAL} games · seeds 3000–3199 · 4 JVMs · up to 100 turns · begun {D.fmt_s(D.ELAPSED)} ago</p>'
        + duel
        + facts
        + ruling
        + f'<div class="panel" style="margin-bottom:18px"><div class="panel-h"><h2>In play</h2><span class="aside">life totals by turn · A / B</span></div>'
        f'<div class="panel-b"><div class="hand">{hand}</div></div></div>'
        f'<div class="grid g2"><div class="panel"><div class="panel-h"><h2>How long games last</h2><span class="aside">finished games by turns</span></div>'
        f'<div class="panel-b"><div class="legend"><span><span class="sw" style="background:var(--a)"></span>A won</span><span><span class="sw" style="background:var(--b)"></span>B won</span></div>{hist_chart(520, 170)}</div></div>'
        f'<div class="panel"><div class="panel-h"><h2>Pace</h2><span class="aside">games per second, per 5 s</span></div><div class="panel-b" style="padding-top:26px">{rate_chart(520, 170)}</div></div></div>'
        f'<div class="panel" style="margin-bottom:18px"><div class="panel-h"><h2>The library</h2><span class="aside">every game of the run · click one to read it</span></div>'
        f'<div class="panel-b">{legend}{"".join(lib)}</div></div>'
        f'<div class="panel"><details><summary><h2>Event files</h2><span class="aside">one per JVM</span></summary><div class="scroll"><table><tr><th>File</th><th>Seeds</th><th class="r">Games</th><th class="r">Size</th></tr>{files}</table></div></details></div>'
        "</main>"
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1", LABEL, FILES, FILES[1][1]) + body)


def status():
    outcomes = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}

    def tok(ic, v, d, sym):
        return f'<div class="panel token"><span class="orb {ic}" aria-hidden="true">{sym}</span><div><div class="label">{d[0]}</div><div class="v">{v}</div><div class="d">{d[1]}</div></div></div>'

    tokens = (
        '<div class="tokens">'
        + tok("info", "active", ("Task", "standard tier"), "●")
        + tok("info", "in progress", ("Handoff", "updated 2026-12-03"), "●")
        + tok("none", "none", ("Review", "not yet reviewed"), "–")
        + tok("good", "PASS", ("Determinism", "10 of 10 seeds"), "✓")
        + tok("good", "ready", ("Build", "jar + Forge"), "✓")
        + tok("warn", "3 changed", ("Working tree", "ui-polish"), "!")
        + "</div>"
    )
    acl = "".join(
        f'<li><span class="o {outcomes[s][0]}" aria-hidden="true">{outcomes[s][1]}</span><b>{i}</b><span>{esc(t)} <span class="muted small">· {(s + ", " + w) if s else "no entry yet"}</span></span></li>'
        for i, t, s, w in D.ACS
    )
    card = (
        f'<section class="taskcard"><div class="tb"><span>UI polish</span><span class="badge plain" style="font-size:11px">standard</span>{PIPS}</div>'
        f'<div class="tl"><span>Active task — ui-polish</span><span>·</span><span>handoff in progress</span><span>·</span>'
        f'<span class="good">{n["PASS"]} pass</span><span class="bad">{n["FAIL"]} fail</span><span class="warn" style="color:var(--warn-fg)">{n["NOT RUN"]} not run</span><span>{n[None]} open</span></div>'
        f'<div class="tx"><ul class="acl">{acl}</ul><div class="flavor">“{esc(D.TASK["goal"])}”</div>'
        f'<div class="pt num">{n["PASS"]}/9</div></div></section>'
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
    cm = 60
    cl = "".join(
        f'<div class="small">{lab}</div><div class="rng" title="median {m} · mean {mean} · p90 {p} · max {x} ms"><div class="t"></div>'
        f'<div class="q" style="left:{m / cm * 100:.1f}%;width:{(p - m) / cm * 100:.1f}%"></div><div class="m" style="left:{m / cm * 100:.1f}%"></div></div>'
        for lab, m, mean, p, x in D.CLONE
    )
    meas = (
        f'<div class="grid g2"><div class="panel"><div class="panel-h"><h2>Pace of play</h2><span class="aside">games/s on the Pi 5</span></div>'
        f'<div class="panel-b"><div class="legend"><span><span class="sw" style="background:var(--gold)"></span>whole run</span><span><span class="sw" style="background:color-mix(in srgb, var(--gold) 45%, transparent)"></span>after the first 10</span></div>'
        f'<div class="hb">{tp}</div></div></div>'
        f'<div class="panel"><div class="panel-h"><h2>Cost of a clone</h2><span class="aside">ms · ● median, bar to p90</span></div>'
        f'<div class="panel-b"><div class="hb">{cl}</div><div class="small muted" style="margin-top:10px;font-style:italic">Maximum 284–286 ms, beyond the scale. Startup {D.INIT_S} s per JVM.</div></div></div></div>'
    )
    rul = "".join(
        f'<li><b>{i}</b><span>{esc(t)}</span><span class="badge good">{s.lower()}</span></li>'
        for i, t, s in D.DECISIONS
    )
    chron = "".join(
        f'<li><code>{h}</code><span>{esc(s)} <span class="muted small">· {d}</span></span></li>'
        for h, d, s in D.COMMITS[:5]
    )
    lower = (
        f'<div class="grid g2"><div class="panel"><div class="panel-h"><h2>Decisions</h2><span class="aside">docs/DECISIONS.md</span></div><ul class="rul">{rul}</ul></div>'
        f'<div class="panel"><div class="panel-h"><h2>Chronicle</h2><span class="aside">branch ui-polish · 3 uncommitted</span></div><ul class="chron" style="padding-top:8px">{chron}</ul>'
        f'<details><summary><span class="small muted">3 earlier commits</span></summary></details></div></div>'
    )
    body = (
        top("status")
        + '<main><h1>Project status</h1><p class="sub">Branch <code>ui-polish</code> · read from the repository on each request</p>'
        + tokens
        + card
        + meas
        + lower
        + "</main>"
    )
    return doc("brewbot status", CSS, banner("round 1", LABEL, FILES, FILES[0][1]) + body)
