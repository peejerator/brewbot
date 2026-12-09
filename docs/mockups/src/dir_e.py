# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction E: "Match report" — a broadcast scoreboard and editorial sections instead of a grid of boxes."""

from common import esc, themed_on, banner, doc, rate_chart, hist_chart, spark
import data as D

LABEL = 'Direction E — "Match report"'
FILES = [("/status", "r1b-e-report-status.html"), ("batch view (live)", "r1b-e-report-batch.html")]

CSS = (
    themed_on(
        ("good", "bad", "warn"),
        "--bg:#f6f4ef; --card:#ffffff; --sunk:#ece9e1; --line:#dcd7cc; --line2:#c2bba9; --fg:#191714; --muted:#5c574d;"
        "--a:#1f5fa8; --b:#6d4a91; --a-deep:#18487f; --b-deep:#54366f; --ink:#1d1a16;"
        "--good:#2d7a45; --good-fg:#236338; --bad:#b9322a; --bad-fg:#a1281f; --warn:#a87200; --warn-fg:#7a5600; --other:#857b68; --gold:#7e621c; --accent:#1f5fa8;",
        "--bg:#101215; --card:#171a1e; --sunk:#20242a; --line:#2a2f36; --line2:#3e454e; --fg:#eceef0; --muted:#a7adb5;"
        "--a:#5c9be6; --b:#b48be0; --a-deep:#18487f; --b-deep:#54366f; --ink:#06070a;"
        "--good:#4fb56e; --good-fg:#72cf8e; --bad:#ec5f52; --bad-fg:#ff8a7e; --warn:#e2b24a; --warn-fg:#e8bd5c; --other:#6f7680; --gold:#d0ad5c; --accent:#7fb0ee;",
    )
    + """
* { box-sizing:border-box; }
body { margin:0; font:15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif; background:var(--bg); color:var(--fg); -webkit-font-smoothing:antialiased; }
a { color:var(--accent); text-decoration:none; } a:hover { text-decoration:underline; }
code { font-family:ui-monospace, Menlo, Consolas, monospace; font-size:.88em; }
.num { font-variant-numeric:tabular-nums; }
.muted { color:var(--muted); } .small { font-size:13px; } .bad { color:var(--bad-fg); } .good { color:var(--good-fg); } .warn { color:var(--warn-fg); }
.top { display:flex; align-items:center; gap:4px; height:50px; padding:0 22px; background:var(--ink); color:#e9e6df; }
.brand { display:flex; align-items:center; gap:9px; color:#fff; font-weight:850; font-size:17px; letter-spacing:-.02em; margin-right:16px; }
.brand i { width:20px; height:20px; border-radius:4px; background:linear-gradient(90deg, #3f86d8 0 50%, #9a73c8 50%); transform:skewX(-12deg); }
.top nav a { color:#bdb7ab; padding:14px 12px; font-weight:650; font-size:14px; border-bottom:3px solid transparent; } .top nav a:hover { color:#fff; text-decoration:none; }
.top nav a.on { color:#fff; border-bottom-color:#e9c25a; }
.clock { margin-left:auto; font-size:12.5px; color:#bdb7ab; white-space:nowrap; }
/* scoreboard */
.board { color:#fff; background:var(--ink); }
.score { max-width:1200px; margin:0 auto; display:grid; grid-template-columns:1fr auto 1fr; align-items:stretch; }
.side { padding:22px 26px 20px; display:flex; flex-direction:column; gap:2px; min-width:0; }
.side.a { background:linear-gradient(100deg, var(--a-deep), #1f5fa8); clip-path:polygon(0 0, 100% 0, calc(100% - 22px) 100%, 0 100%); padding-right:44px; }
.side.b { background:linear-gradient(260deg, var(--b-deep), #6d4a91); clip-path:polygon(22px 0, 100% 0, 100% 100%, 0 100%); padding-left:44px; text-align:right; align-items:flex-end; }
.side .who { font-size:12px; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:#ffffffc9; }
.side .deck { font-size:21px; font-weight:800; letter-spacing:-.02em; overflow-wrap:anywhere; }
.side .pct { font-size:14px; color:#ffffffd9; }
.mid { display:flex; flex-direction:column; align-items:center; justify-content:center; padding:10px 18px; gap:2px; }
.mid .nums { display:flex; align-items:center; gap:14px; font-size:68px; font-weight:850; letter-spacing:-.04em; line-height:1; font-variant-numeric:tabular-nums; }
.mid .nums span.dash { font-size:36px; color:#ffffff66; }
.mid .st { display:flex; align-items:center; gap:8px; font-size:12px; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:#ffffffd9; }
.mid .st i { width:8px; height:8px; border-radius:50%; background:#4aa86a; box-shadow:0 0 0 3px #4aa86a55; }
.prog { max-width:1200px; margin:0 auto; padding:10px 26px 14px; display:flex; align-items:center; gap:14px; font-size:13px; color:#d9d4ca; }
.prog .track { flex:1; display:flex; height:8px; border-radius:4px; overflow:hidden; background:#ffffff1f; gap:1px; } .prog .track i { display:block; }
.prog b { color:#fff; font-variant-numeric:tabular-nums; }
main { max-width:1200px; margin:0 auto; padding:8px 22px 64px; }
.crumbs { max-width:1200px; margin:0 auto; padding:14px 22px 0; font-size:13px; color:var(--muted); display:flex; gap:10px; align-items:baseline; flex-wrap:wrap; }
.crumbs a { color:var(--muted); } .crumbs h1 { font-size:15px; margin:0; color:var(--fg); font-weight:750; }
/* editorial sections */
section.s { padding:26px 0 6px; border-top:2px solid var(--fg); margin-top:22px; }
.sh { display:flex; align-items:baseline; gap:12px; margin-bottom:14px; flex-wrap:wrap; }
.sh .n { font-size:13px; font-weight:850; color:var(--gold); font-variant-numeric:tabular-nums; letter-spacing:.04em; }
.sh h2 { font-size:22px; font-weight:850; letter-spacing:-.025em; margin:0; } .sh .aside { margin-left:auto; color:var(--muted); font-size:13px; }
.cols { display:grid; grid-template-columns:repeat(auto-fit, minmax(340px, 1fr)); gap:28px; }
h3 { font-size:14px; font-weight:800; margin:0 0 8px; }
.lede { font-size:17px; line-height:1.45; max-width:62ch; margin:0 0 14px; }
.lede b { font-weight:800; }
/* alert */
.flash { display:flex; align-items:center; gap:12px; padding:10px 16px; margin:18px 0 0; background:#b9322a; color:#fff; border-radius:4px; flex-wrap:wrap; font-size:14px; }
.flash b { font-weight:850; letter-spacing:.06em; text-transform:uppercase; font-size:12px; padding:2px 8px; background:#0003; border-radius:3px; }
.flash a { color:#fff; text-decoration:underline; margin-left:auto; } .flash code { color:#fff; }
/* now playing rows */
.now { display:grid; gap:0; }
.np { display:grid; grid-template-columns:90px 54px 1fr 54px minmax(90px, auto); align-items:center; gap:14px; padding:10px 4px; border-bottom:1px solid var(--line); color:var(--fg); }
.np:hover { background:var(--sunk); text-decoration:none; }
.np .g b { font-weight:800; } .np .g div { font-size:12.5px; color:var(--muted); }
.np .l { font-size:30px; font-weight:850; letter-spacing:-.03em; font-variant-numeric:tabular-nums; text-align:center; line-height:1; }
.np .l.a { color:var(--a); } .np .l.b { color:var(--b); }
.np .t { text-align:right; font-size:13px; color:var(--muted); } .np .t b { color:var(--fg); font-size:16px; }
svg.spark { width:100%; height:40px; display:block; } .c-sa { stroke:var(--a); stroke-width:2.4; stroke-linejoin:round; } .c-sb { stroke:var(--b); stroke-width:2.4; stroke-linejoin:round; }
/* charts */
svg.chart { width:100%; height:auto; display:block; overflow:visible; }
.c-grid { stroke:var(--line); } .c-t { fill:var(--muted); font:11.5px system-ui, sans-serif; } .c-zero { stroke:var(--muted); stroke-width:1; }
.c-area { fill:color-mix(in srgb, var(--gold) 24%, transparent); } .c-line { stroke:var(--gold); stroke-width:2.4; stroke-linejoin:round; }
.c-ref { stroke:var(--muted); stroke-dasharray:5 4; } .c-reft { fill:var(--muted); } .c-a { fill:var(--a); } .c-b { fill:var(--b); }
.c-pa { fill:color-mix(in srgb, var(--a) 30%, transparent); } .c-pb { fill:color-mix(in srgb, var(--b) 30%, transparent); } .c-worm { stroke:var(--fg); stroke-width:2; fill:none; stroke-linejoin:round; }
.c-o { fill:var(--other); } .c-x { fill:var(--bad); } .c-r { fill:var(--good); } .c-q { fill:var(--muted); }
.legend { display:flex; flex-wrap:wrap; gap:6px 16px; font-size:13px; color:var(--muted); margin-bottom:8px; } .legend span { display:inline-flex; align-items:center; gap:7px; }
.sw { display:inline-block; width:11px; height:11px; border-radius:2px; flex:none; }
.scroll { overflow-x:auto; }
details > summary { cursor:pointer; list-style:none; padding:10px 0; display:flex; gap:10px; align-items:baseline; color:var(--muted); font-size:14px; }
details > summary::-webkit-details-marker { display:none; } details > summary::before { content:"+"; font-weight:850; color:var(--gold); width:12px; } details[open] > summary::before { content:"–"; }
table { width:100%; border-collapse:collapse; font-size:14px; } td, th { text-align:left; padding:8px 12px 8px 0; border-bottom:1px solid var(--line); } th { color:var(--muted); font-weight:650; font-size:12.5px; } .r { text-align:right; }
/* status */
.hero2 { max-width:1200px; margin:0 auto; padding:22px 26px 20px; display:grid; grid-template-columns:1fr auto; gap:20px; align-items:center; }
.hero2 .kicker { font-size:12px; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:#e9c25a; }
.hero2 .title { font-size:28px; font-weight:850; letter-spacing:-.03em; line-height:1.15; margin:4px 0; }
.hero2 .goal { color:#d9d4ca; max-width:64ch; }
.hero2 .big { text-align:right; } .hero2 .big b { font-size:68px; font-weight:850; letter-spacing:-.04em; line-height:1; font-variant-numeric:tabular-nums; }
.hero2 .big b small { font-size:28px; color:#ffffff88; } .hero2 .big div { font-size:12px; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:#d9d4ca; }
.ticker { max-width:1200px; margin:0 auto; display:flex; flex-wrap:wrap; border-top:1px solid #ffffff22; }
.ticker span { display:inline-flex; align-items:center; gap:8px; padding:10px 22px 10px 26px; font-size:13.5px; color:#d9d4ca; border-right:1px solid #ffffff22; }
.ticker b { color:#fff; } .ticker i { width:18px; height:18px; border-radius:50%; display:inline-grid; place-items:center; font-size:10px; font-weight:850; font-style:normal; color:#111111; }
.ticker i.good { background:#3f9a5c; } .ticker i.bad { background:#d0463c; color:#fff; } .ticker i.warn { background:#a87200; } .ticker i.info { background:#3f86d8; } .ticker i.none { background:#ffffff2b; color:#fff; }
.acgrid { display:grid; grid-template-columns:repeat(9, 1fr); gap:4px; margin-bottom:14px; }
.acgrid div { padding:8px 6px; border-radius:4px; text-align:center; font-size:12px; font-weight:800; }
.acgrid .good { background:var(--good); color:var(--on-good); } .acgrid .bad { background:var(--bad); color:var(--on-bad); } .acgrid .warn { background:var(--warn); color:var(--on-warn); } .acgrid .none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--muted); }
.aclist { list-style:none; margin:0; padding:0; } .aclist li { display:grid; grid-template-columns:52px 1fr auto; gap:12px; padding:8px 0; border-bottom:1px solid var(--line); font-size:14px; }
.aclist li b { font-weight:800; } .aclist li .who { font-size:12.5px; white-space:nowrap; font-weight:700; }
.hb { display:grid; grid-template-columns:minmax(80px, 110px) 1fr; gap:9px 12px; align-items:center; font-size:14px; }
.hb .bar { height:22px; background:var(--sunk); position:relative; border-radius:3px; }
.hb .bar i { position:absolute; inset:0 auto 0 0; background:var(--gold); border-radius:3px; } .hb .bar i.l { background:color-mix(in srgb, var(--gold) 45%, transparent); }
.hb .bar span { position:absolute; right:10px; top:2px; font-size:12.5px; font-weight:800; font-variant-numeric:tabular-nums; }
.rng { position:relative; height:24px; } .rng .t { position:absolute; left:0; right:0; top:11px; height:2px; background:var(--line); }
.rng .q { position:absolute; top:6px; height:12px; background:color-mix(in srgb, var(--gold) 40%, transparent); } .rng .m { position:absolute; top:2px; width:4px; height:20px; margin-left:-2px; background:var(--gold); }
.log { list-style:none; margin:0; padding:0; } .log li { display:grid; grid-template-columns:76px 1fr auto; gap:12px; padding:8px 0; border-bottom:1px solid var(--line); font-size:14px; }
.log li .d { color:var(--muted); font-size:12.5px; white-space:nowrap; }
.pill { display:inline-flex; align-items:center; gap:5px; font-size:11.5px; font-weight:800; letter-spacing:.06em; text-transform:uppercase; padding:2px 8px; border-radius:3px; white-space:nowrap; }
.pill.good { color:var(--good-fg); background:color-mix(in srgb, var(--good) 15%, transparent); } .pill.warn { color:var(--warn-fg); background:color-mix(in srgb, var(--warn) 18%, transparent); }
@media (max-width:640px) { .top { padding:0 12px; } .brand { margin-right:6px; } .top nav a { padding:14px 8px; } .clock { min-width:0; overflow:hidden; text-overflow:ellipsis; } main, .crumbs { padding-left:12px; padding-right:12px; }
  .score { grid-template-columns:1fr 1fr; } .mid { grid-column:1 / -1; grid-row:1; padding:16px 10px 12px; } .mid .nums { font-size:52px; }
  .side { padding:14px 16px !important; clip-path:none !important; } .side .deck { font-size:16px; } .prog { padding:10px 12px 12px; flex-wrap:wrap; }
  .np { grid-template-columns:1fr 44px 44px; } .np svg, .np .t { display:none; } .np .l { font-size:24px; }
  .hero2 { grid-template-columns:1fr; padding:18px 12px; } .hero2 .big { text-align:left; } .ticker span { padding:8px 12px; flex:1 1 45%; }
  .acgrid { grid-template-columns:repeat(5, 1fr); } .aclist li { grid-template-columns:48px 1fr; } .aclist li .who { grid-column:2; } .hb { grid-template-columns:1fr; gap:4px; }
  .log li { grid-template-columns:70px 1fr; } .log li .d { display:none; } }
"""
)


def momentum(w=1000, h=190):
    """Cumulative A wins minus B wins, in the order games finished: above zero A leads, below B leads."""
    order = sorted((g for g in D.games if g["state"] in ("done", "crashed")), key=lambda g: g["t_end"])
    y, pts = 0, [(0, 0)]
    for i, g in enumerate(order, 1):
        y += 1 if g["result"] == "A" else -1 if g["result"] == "B" else 0
        pts.append((i, y))
    L, R, T, B = 30, 8, 12, 24
    lim = max(6, max(abs(v) for _, v in pts) + 2)

    def sx(i):
        return L + i / D.TOTAL * (w - L - R)

    def sy(v):
        return T + (lim - v) / (2 * lim) * (h - T - B)

    path = " L".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in pts)
    out = [
        f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="lead in wins over the run, in finishing order">'
        f'<defs><clipPath id="up"><rect x="0" y="0" width="{w}" height="{sy(0):.1f}"/></clipPath>'
        f'<clipPath id="dn"><rect x="0" y="{sy(0):.1f}" width="{w}" height="{h}"/></clipPath></defs>'
    ]
    for v in (lim // 2 * 2, lim // 4 * 2, -lim // 4 * 2, -lim // 2 * 2):
        out.append(
            f'<line class="c-grid" x1="{L}" x2="{w - R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}"/><text class="c-t" x="{L - 6}" y="{sy(v) + 4:.1f}" text-anchor="end">{abs(v)}</text>'
        )
    area = f"M{sx(0):.1f},{sy(0):.1f} L{path} L{sx(pts[-1][0]):.1f},{sy(0):.1f} Z"
    out.append(
        f'<path class="c-pa" d="{area}" clip-path="url(#up)"/><path class="c-pb" d="{area}" clip-path="url(#dn)"/>'
    )
    out.append(
        f'<line class="c-zero" x1="{L}" x2="{w - R}" y1="{sy(0):.1f}" y2="{sy(0):.1f}"/><path class="c-worm" d="M{path}"/>'
    )
    out.append(
        f'<line class="c-grid" x1="{sx(len(order)):.1f}" x2="{sx(len(order)):.1f}" y1="{T}" y2="{h - B}" stroke-dasharray="3 3"/>'
    )
    out.append(
        f'<text class="c-t" x="{L + 4}" y="{T + 12}" style="fill:var(--a);font-weight:700">A ahead ↑</text>'
        f'<text class="c-t" x="{L + 4}" y="{h - B - 6}" style="fill:var(--b);font-weight:700">B ahead ↓</text>'
    )
    for x in (0, 50, 100, 150, 200):
        out.append(f'<text class="c-t" x="{sx(x):.1f}" y="{h - 6}" text-anchor="middle">{x}</text>')
    out.append(f'<text class="c-t" x="{sx(len(order)) + 6:.1f}" y="{T + 12}">now</text></svg>')
    return "".join(out)


def barcode(w=1000, h=120):
    """One bar per game in finishing order; height is game length, colour the winner. Running and queued games follow."""
    order = sorted((g for g in D.games if g["state"] in ("done", "crashed")), key=lambda g: g["t_end"])
    rest = [g for g in D.games if g["state"] == "running"] + [g for g in D.games if g["state"] == "queued"]
    L, B = 0, 18
    bw = (w - L) / D.TOTAL

    def sy(t):
        return (h - B) * min(t, 40) / 40

    out = [
        f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="every game in finishing order: bar height is turns, colour is the winner">'
    ]
    for i, g in enumerate(order + rest):
        x = L + i * bw
        if g["state"] in ("done", "crashed"):
            k = {"A": "c-a", "B": "c-b", "crash": "c-x"}.get(g["result"], "c-o")
            hh = sy(g["turns"]) if g["result"] != "timeout" else h - B
            t = f"game {g['game']} ({g['file']}) · {g['result']} · {g['turns']} turns"
            out.append(
                f'<rect class="{k}" x="{x + 0.4:.1f}" y="{h - B - hh:.1f}" width="{bw - 0.8:.2f}" height="{hh:.1f}"><title>{t}</title></rect>'
            )
            if g["result"] == "crash":
                out.append(
                    f'<text class="c-t" x="{x + bw / 2:.1f}" y="{h - B - hh - 4:.1f}" text-anchor="middle" style="fill:var(--bad-fg);font-weight:800">✕</text>'
                )
        else:
            k = "c-r" if g["state"] == "running" else "c-q"
            out.append(
                f'<rect class="{k}" x="{x + 0.4:.1f}" y="{h - B - 6:.1f}" width="{bw - 0.8:.2f}" height="6"><title>game {g["game"]} · {g["state"]}</title></rect>'
            )
    nd = len(order)
    out.append(
        f'<text class="c-t" x="0" y="{h - 4}">first finished</text><text class="c-t" x="{nd * bw:.1f}" y="{h - 4}" text-anchor="middle">now</text>'
        f'<text class="c-t" x="{w}" y="{h - 4}" text-anchor="end">game {D.TOTAL}</text></svg>'
    )
    return "".join(out)


def top(active):
    nav = "".join(
        f'<a href="#"{" class=on" if k == active else ""}>{t}</a>' for k, t in (("runs", "Runs"), ("status", "Status"))
    )
    return f'<header class="top"><a class="brand" href="#"><i></i>brewbot</a><nav>{nav}</nav><span class="clock">{"updated 12:04:31" if active == "runs" else "generated 12:04:31"}</span></header>'


def batch():
    C = D.C
    segs = [
        ("#3f86d8", C["A"]),
        ("#9a73c8", C["B"]),
        ("#8d877b", C["timeout"] + C["draw"]),
        ("#e0544a", C["crash"]),
        ("#4aa86a", C["running"]),
    ]
    board = (
        f'<div class="board"><div class="score"><div class="side a"><span class="who">Seat A</span><span class="deck">{esc(D.DECK_A)}</span>'
        f'<span class="pct">{D.PCT_A:.0f}% of decided games</span></div>'
        f'<div class="mid"><div class="st"><i></i>live · game {C["done"] + 1} of {D.TOTAL}</div><div class="nums"><span>{C["A"]}</span><span class="dash">–</span><span>{C["B"]}</span></div></div>'
        f'<div class="side b"><span class="who">Seat B</span><span class="deck">{esc(D.DECK_B)}</span><span class="pct">{D.PCT_B:.0f}% of decided games</span></div></div>'
        f'<div class="prog"><span><b>{C["done"]}</b> / {D.TOTAL} played</span><div class="track" aria-hidden="true">'
        + "".join(f'<i style="flex:{v};background:{c}"></i>' for c, v in segs if v)
        + f'<i style="flex:{C["queued"]}"></i></div>'
        f"<span><b>{D.RATE_ALL:.2f}</b> games/s · <b>≈ {D.fmt_s(D.ETA)}</b> to go</span></div></div>"
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    flash = f'<div class="flash" role="alert"><b>Crash</b><span>Game {crash["game"]} · seed {crash["seed"]} · turn {crash["turns"]} · <code>{esc(crash["error"])}</code></span><a href="#">Open game</a></div>'
    now = "".join(
        f'<a class="np" href="#"><div class="g"><b>Game {g["game"]}</b><div>seed {g["seed"]}</div></div><div class="l a">{g["life"][0]}</div>'
        f'{spark(g["series"], 300, 40)}<div class="l b">{g["life"][1]}</div><div class="t"><b>T{g["turn"]}</b><br>hand {g["hand"][0]}·{g["hand"][1]}</div></a>'
        for g in D.games
        if g["state"] == "running"
    )
    import statistics

    med = {k: statistics.median(g["turns"] for g in D.games if g.get("result") == k) for k in "AB"}
    lede = (
        f'<p class="lede"><b>{esc(D.DECK_B)}</b> leads {C["B"]}–{C["A"]} after {C["done"]} games. '
        f"Burn wins fast (median {med['A']:g} turns); Stompy wins the long ones (median {med['B']:g}). {C['timeout']} timeout, {C['draw']} draws, {C['crash']} crash.</p>"
    )
    files = "".join(
        f'<tr><td><code>{r["file"]}</code></td><td class="num">{r["seeds"]}</td><td class="r num">{r["done"]} / {r["total"]}</td><td class="r num">{r["kb"]} KB</td></tr>'
        for r in D.JVM_ROWS
    )
    body = (
        top("runs")
        + board
        + f'<div class="crumbs"><a href="#">Runs</a><span>/</span><h1>{D.RUN_ID}</h1><span>· seeds 3000–3199 · 4 JVMs · up to 100 turns · started {D.fmt_s(D.ELAPSED)} ago</span></div>'
        f"<main>{flash}"
        f'<section class="s"><div class="sh"><span class="n">01</span><h2>On the table now</h2><span class="aside">life totals, <span style="color:var(--a)">A</span> left · <span style="color:var(--b)">B</span> right</span></div><div class="now">{now}</div></section>'
        f'<section class="s"><div class="sh"><span class="n">02</span><h2>The story so far</h2><span class="aside">lead in wins, game by game</span></div>{lede}{momentum()}</section>'
        f'<section class="s"><div class="sh"><span class="n">03</span><h2>Every game</h2><span class="aside">bar height = turns · hover for details, click to open</span></div>'
        f'<div class="legend"><span><span class="sw" style="background:var(--a)"></span>A won</span><span><span class="sw" style="background:var(--b)"></span>B won</span>'
        f'<span><span class="sw" style="background:var(--other)"></span>timeout (full height) or draw</span><span><span class="sw" style="background:var(--bad)"></span>✕ crashed</span>'
        f'<span><span class="sw" style="background:var(--good)"></span>running</span><span><span class="sw" style="background:var(--sunk);box-shadow:inset 0 0 0 1px var(--muted)"></span>queued</span></div>{barcode()}</section>'
        f'<section class="s"><div class="cols"><div><div class="sh"><span class="n">04</span><h2>Game length</h2></div>'
        f'<div class="legend"><span><span class="sw" style="background:var(--a)"></span>A won</span><span><span class="sw" style="background:var(--b)"></span>B won</span></div>{hist_chart(520, 170)}</div>'
        f'<div><div class="sh"><span class="n">05</span><h2>Pace</h2><span class="aside">games/s per 5 s</span></div><div style="padding-top:22px">{rate_chart(520, 170)}</div></div></div></section>'
        f'<section class="s"><details><summary>Event files · 4, one per JVM</summary><div class="scroll"><table><tr><th>File</th><th>Seeds</th><th class="r">Games</th><th class="r">Size</th></tr>{files}</table></div></details></section>'
        "</main>"
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1b", LABEL, FILES, FILES[1][1]) + body)


def status():
    K = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}
    tick = [
        ("info", "●", "Task", "active · standard"),
        ("info", "●", "Handoff", "in progress"),
        ("none", "–", "Review", "none"),
        ("good", "✓", "Determinism", "PASS 10/10"),
        ("good", "✓", "Build", "ready"),
        ("warn", "!", "Tree", "3 changed"),
    ]
    board = (
        f'<div class="board"><div class="hero2"><div><div class="kicker">Current task · ui-polish</div><div class="title">UI polish</div>'
        f'<div class="goal">{esc(D.TASK["goal"])}</div></div><div class="big"><b>{n["PASS"]}<small>/9</small></b><div>criteria passing</div></div></div>'
        '<div class="ticker">'
        + "".join(
            f'<span><i class="{c}" aria-hidden="true">{s}</i>{label} <b>{v}</b></span>' for c, s, label, v in tick
        )
        + "</div></div>"
    )
    grid = "".join(
        f'<div class="{K[s][0]}" title="{i}: {s or "no entry"}">{i[3:]}<br>{K[s][1] or "·"}</div>'
        for i, t, s, w in D.ACS
    )
    lst = "".join(
        f'<li><b>{i}</b><span>{esc(t)}</span><span class="who {K[s][0] if s else "muted"}">{(K[s][1] + " " + s) if s else "no entry"}</span></li>'
        for i, t, s, w in D.ACS
    )
    tp = "".join(
        f'<div>{lab}</div><div style="display:flex;flex-direction:column;gap:4px"><div class="bar"><i style="width:{v / 1.4 * 100:.0f}%"></i><span>{v:.2f}</span></div>'
        + (
            f'<div class="bar"><i class="l" style="width:{a / 1.4 * 100:.0f}%"></i><span>{a:.2f}</span></div>'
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
    com = "".join(
        f'<li><code>{h}</code><span>{esc(s)}</span><span class="d">{d}</span></li>' for h, d, s in D.COMMITS[:5]
    )
    dec = "".join(
        f'<li><b>{i}</b><span>{esc(t)}</span><span class="pill good">{s}</span></li>' for i, t, s in D.DECISIONS
    )
    body = (
        top("status") + board + "<main>"
        f'<section class="s" style="border-top:0;margin-top:0"><div class="sh"><span class="n">01</span><h2>Acceptance criteria</h2><span class="aside">{n["PASS"]} pass · {n["FAIL"]} fail · {n["NOT RUN"]} not run · {n[None]} open</span></div>'
        f'<div class="acgrid">{grid}</div><details><summary>All nine, with who checked them</summary><ul class="aclist">{lst}</ul></details></section>'
        f'<section class="s"><div class="cols"><div><div class="sh"><span class="n">02</span><h2>Throughput</h2><span class="aside">games/s · Pi 5</span></div>'
        f'<div class="legend"><span><span class="sw" style="background:var(--gold)"></span>whole run</span><span><span class="sw" style="background:color-mix(in srgb, var(--gold) 45%, transparent)"></span>after the first 10</span></div><div class="hb">{tp}</div></div>'
        f'<div><div class="sh"><span class="n">03</span><h2>Clone time</h2><span class="aside">ms · median to p90</span></div><div class="hb">{cl}</div>'
        f'<p class="small muted">Max 284–286 ms, off the scale. Startup {D.INIT_S} s per JVM.</p></div></div></section>'
        f'<section class="s"><div class="cols"><div><div class="sh"><span class="n">04</span><h2>Recent commits</h2><span class="pill warn">3 uncommitted</span></div><ul class="log">{com}</ul>'
        f'<details><summary>3 earlier commits</summary></details></div><div><div class="sh"><span class="n">05</span><h2>Decisions</h2></div><ul class="log">{dec}</ul></div></div></section>'
        "</main>"
    )
    return doc("brewbot status", CSS, banner("round 1b", LABEL, FILES, FILES[0][1]) + body)
