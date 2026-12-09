# SPDX-License-Identifier: AGPL-3.0-or-later
"""The shared look of brewbot's web pages (scripts/serve.py and scripts/statuspage.py).

Design approved in docs/mockups/r2-*.html (direction G, "Card frame"): each page leads with one Magic card
whose art box holds the main chart, on a warm ground with hairlines instead of boxes. Light and dark follow
prefers-color-scheme. Charts are inline SVG drawn in the browser at their real size; any chart opens larger
in a dialog. Seat colours: blue is player A, violet is player B. Standard library only, nothing external.
"""

from __future__ import annotations

import html
import json
import math

CSS = r"""
/* Approved in docs/mockups/r2-*.html. Seat A blue, seat B violet; good green, bad red, warn gold. */
:root { color-scheme:light; --bg:#f2ede3; --glow1:#e9c25a33; --glow2:#3f86d822; --glow3:#9a73c822; --surface:#fffdf8; --raised:#ffffff; --sunk:#ece5d7;--line:#e2d8c5; --line2:#cbbd9f; --ink:#1c1814; --muted:#62584b; --a:#1f5fa8; --b:#6d4a91; --good:#2d7a45; --bad:#b9322a;--warn:#966600; --neutral:#7f7663; --gold:#8a6a1f; --frame:#2b241d; --on:#ffffff; --shadow:0 1px 2px #3b2d1a0f, 0 8px 24px #3b2d1a12;--fa:#bcd0ea; --fm:#e6d29c; --fb:#d3c2e6; --box:#fbf6ea; --art:#fffdf8; --border:#16120e; --glowA:#3f86d855; --glowB:#9a73c855; }
@media (prefers-color-scheme: dark) { :root { color-scheme:dark; --bg:#0f0d0b; --glow1:#c9a75a1f; --glow2:#3f86d826; --glow3:#9a73c826; --surface:#1a1714; --raised:#221e1a; --sunk:#26211c;--line:#2f2924; --line2:#463d34; --ink:#f1ebe1; --muted:#b2a796; --a:#6aa3ec; --b:#bb94e4; --good:#56bd75; --bad:#ef665a;--warn:#e2b24a; --neutral:#857b6c; --gold:#d6b464; --frame:#060504; --on:#0f0d0b; --shadow:0 1px 2px #0006, 0 10px 30px #0008;--fa:#28405f; --fm:#5a4924; --fb:#44315c; --box:#1c1814; --art:#171411; --border:#050403; --glowA:#3f86d840; --glowB:#9a73c840; } }

* { box-sizing:border-box; min-width:0; }
body { margin:0; color:var(--ink); font:15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif; -webkit-font-smoothing:antialiased;
  overflow-x:clip; background:var(--bg); }
a { color:var(--a); text-decoration:none; }
code { font:12.5px ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.num, td { font-variant-numeric:tabular-nums; }
.wrap { max-width:1180px; margin:0 auto; padding-left:max(4vw,16px); padding-right:max(4vw,16px); }
/* header: transparent, frosted once content slides under it */
.top { position:sticky; top:0; z-index:20; backdrop-filter:saturate(1.4) blur(14px); -webkit-backdrop-filter:saturate(1.4) blur(14px);
  background:color-mix(in srgb, var(--bg) 70%, transparent); border-bottom:1px solid color-mix(in srgb, var(--line) 60%, transparent); }
.top .wrap { display:flex; align-items:center; gap:22px; height:58px; }
.brand { display:flex; align-items:center; gap:10px; color:var(--ink); font-weight:800; font-size:18px; letter-spacing:-.03em; }
.pips { display:inline-flex; gap:3px; }
.pip { width:12px; height:12px; border-radius:50%; box-shadow:inset 0 -2px 3px #0003, inset 0 2px 2px #fff6; }
.pW { background:radial-gradient(circle at 35% 30%, #fff4c8, #e9c25a 60%); } .pU { background:radial-gradient(circle at 35% 30%, #bcd8ff, #3f86d8 60%); }
.pB { background:radial-gradient(circle at 35% 30%, #e3d2f7, #8d63bf 60%); } .pR { background:radial-gradient(circle at 35% 30%, #ffc6bd, #dc4b40 60%); }
.pG { background:radial-gradient(circle at 35% 30%, #c9efd3, #3f9a5c 60%); }
.seg { display:flex; gap:4px; }
.seg a { padding:6px 12px; border-radius:999px; color:var(--muted); font-weight:600; font-size:14px; transition:color .15s, background .15s; }
.seg a:hover { color:var(--ink); } .seg a.on { color:var(--ink); background:color-mix(in srgb, var(--ink) 8%, transparent); }
.live { margin-left:auto; display:flex; align-items:center; gap:8px; font-size:13px; color:var(--muted); white-space:nowrap; }
.live i { width:8px; height:8px; border-radius:50%; background:var(--good); box-shadow:0 0 0 4px color-mix(in srgb, var(--good) 22%, transparent); }
@media (prefers-reduced-motion:no-preference) { .live i { animation:beat 2s ease-in-out infinite; } }
@keyframes beat { 50% { box-shadow:0 0 0 7px color-mix(in srgb, var(--good) 0%, transparent); } }

/* hero: the card on a playmat glow, the headline beside it */
.hero { position:relative; display:grid; grid-template-columns:minmax(0,420px) minmax(0,1fr); grid-template-areas:"card head" "card rest";
  grid-template-rows:auto 1fr; gap:8px 64px; padding:40px 0 24px; }
.hero::before { content:""; position:absolute; z-index:-1; left:-10%; top:-60px; width:70%; height:120%; pointer-events:none; filter:blur(60px);
  background:radial-gradient(40% 45% at 30% 40%, var(--glowA), transparent 70%), radial-gradient(40% 45% at 55% 70%, var(--glowB), transparent 70%),
  radial-gradient(35% 30% at 45% 20%, var(--glow1), transparent 70%); }
.hero > .cardwrap { grid-area:card; } .hero > .head { grid-area:head; } .hero > .rest { grid-area:rest; }
.crumb { font-size:13px; color:var(--muted); margin-bottom:10px; } .crumb a { color:var(--muted); }
h1 { font-size:clamp(34px, 5vw, 56px); line-height:1.02; letter-spacing:-.04em; font-weight:850; margin:0; }
h1 .a { color:var(--a); } h1 .b { color:var(--b); }
.sub { margin-top:12px; font-size:17px; color:var(--muted); display:flex; flex-wrap:wrap; gap:4px 18px; }
.sub b { color:var(--ink); font-weight:700; } .sub .bad { color:var(--bad); font-weight:700; }
h2 { font-size:15px; font-weight:700; letter-spacing:-.01em; margin:0; }
.sh { display:flex; align-items:baseline; gap:12px; margin:34px 0 14px; } .sh .aside { margin-left:auto; font-size:13px; color:var(--muted); }

/* the card */
.mtg { position:relative; width:100%; aspect-ratio:63/88; border-radius:4.2%/3%; padding:3.6% 3.6% 7%;
  background:var(--border); color:var(--ink); box-shadow:0 1px 0 #ffffff14 inset, 0 50px 80px -30px var(--glowB), 0 30px 60px -30px var(--glowA), 0 12px 24px -10px #0006; }
.mtg .frame { height:100%; display:grid; grid-template-rows:auto minmax(0,1fr) auto auto; gap:2.2%; padding:3.2% 3.2% 4%; border-radius:2.2%/1.6%;
  background:linear-gradient(165deg, var(--fa), var(--fm) 50%, var(--fb)); box-shadow:inset 0 0 0 1px #ffffff2a, inset 0 2px 0 #ffffff33; }
.bar { display:flex; align-items:center; gap:10px; padding:7px 12px; border-radius:10px / 50%; background:var(--raised);
  box-shadow:0 1px 0 #ffffff55 inset, 0 0 0 1px #0000002a, 0 2px 4px #0003; }
.bar .nm { font-weight:800; font-size:clamp(16px, 1.8vw, 20px); letter-spacing:-.03em; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.bar .cost { margin-left:auto; display:inline-flex; gap:3px; flex:none; } .bar .cost .pip { width:18px; height:18px; }
.bar .ty { font-weight:650; font-size:14px; }
.set { margin-left:auto; width:24px; height:24px; flex:none; } .set svg { width:24px; height:24px; transform:rotate(-90deg); }
.art { position:relative; margin:0 2.5%; border-radius:3px; background:var(--art); --surface:var(--art);
  box-shadow:0 0 0 2px #0000003a, 0 0 0 3px #ffffff30, inset 0 2px 6px #0000001f; cursor:zoom-in; }
.art .plot { position:absolute; inset:12px 8px 8px 4px; height:auto; }
.art > .key { display:none; } /* the art box's legend is only for the enlarged view */ .art.hastog .plot { top:44px; }
.zoom { border:0; cursor:zoom-in; }
.art .zoom { position:absolute; right:8px; top:8px; z-index:2; }
.tog { position:absolute; left:8px; top:8px; z-index:2; display:flex; gap:2px; padding:3px; border-radius:999px; background:color-mix(in srgb, var(--ink) 7%, transparent); }
.tog button { font:600 13px system-ui, sans-serif; color:var(--muted); background:none; border:0; border-radius:999px; padding:4px 11px; cursor:pointer; }
.tog button[aria-pressed=true] { background:var(--raised); color:var(--ink); box-shadow:0 1px 3px #0002; }
.tog button:focus-visible { outline:2px solid var(--a); outline-offset:1px; }
.textbox { margin:0 2.5%; padding:10px 14px 12px; border-radius:3px; background:var(--box); font-size:14.5px; line-height:1.45;
  box-shadow:0 0 0 1px #0000002a, inset 0 1px 4px #0000000f; display:grid; gap:6px; }
.textbox .fl { font-style:italic; color:var(--muted); font-size:13.5px; border-top:1px solid var(--line); padding-top:6px; }
.textbox .ab { display:flex; gap:8px; align-items:baseline; }
.sym { width:18px; height:18px; border-radius:50%; display:inline-grid; place-items:center; flex:none; font-size:11px; font-weight:900; color:var(--on);
  transform:translateY(3px); box-shadow:inset 0 -2px 3px #0003, inset 0 1px 2px #fff5; }
.sym.bad { background:var(--bad); } .sym.good { background:var(--good); } .sym.n { background:var(--neutral); }
.textbox a { font-weight:700; color:var(--bad); }
.pt { position:absolute; right:5%; bottom:2.2%; padding:4px 14px; border-radius:10px / 40%; background:var(--raised); font-weight:850; font-size:clamp(20px, 2.2vw, 26px);
  letter-spacing:-.03em; font-variant-numeric:tabular-nums; box-shadow:0 1px 0 #ffffff55 inset, 0 0 0 1px #0000002a, 0 2px 6px #0004; }
.pt .a { color:var(--a); } .pt .b { color:var(--b); } .pt .s { color:var(--muted); font-weight:600; margin:0 1px; }
.collector { position:absolute; left:6%; bottom:2.6%; font:11px/1.2 ui-monospace, Menlo, Consolas, monospace; color:#d8cdbb; letter-spacing:.02em; }

/* cards in play: a fanned hand */
.hand { display:grid; grid-template-columns:repeat(4, minmax(0,138px)); gap:12px; padding:4px 0; }
.mini { position:relative; aspect-ratio:63/88; padding:5px 5px 12px; border-radius:9px;
  background:var(--border); color:var(--ink); transition:transform .2s cubic-bezier(.2,.8,.2,1); box-shadow:0 10px 20px -8px #0007; }
.mini:hover, .mini:focus-visible { transform:translateY(-4px); }
.mini .frame { height:100%; display:grid; grid-template-rows:auto minmax(0,1fr) auto; gap:4px; padding:4px; border-radius:5px;
  background:linear-gradient(165deg, var(--fa), var(--fm) 50%, var(--fb)); }
.mini .bar { padding:3px 6px; border-radius:6px / 50%; gap:4px; } .mini .bar .nm { font-size:12.5px; letter-spacing:-.01em; }
.mini .turn { margin-left:auto; min-width:22px; height:18px; padding:0 5px; border-radius:9px; display:inline-grid; place-items:center; font-size:11px; font-weight:850;
  color:var(--on); background:var(--good); box-shadow:inset 0 -2px 3px #0003, inset 0 1px 2px #fff5; }
.mini .sp { position:relative; background:var(--art); border-radius:2px; box-shadow:0 0 0 1px #0000002a; }
.mini .sp svg { position:absolute; inset:0; width:100%; height:100%; }
.mini .pt { right:8px; bottom:3px; padding:1px 8px; font-size:15px; border-radius:6px / 40%; transform:none; }
.mini::after { content:""; position:absolute; inset:0; border-radius:inherit; pointer-events:none; mix-blend-mode:soft-light; opacity:0;
  background:linear-gradient(115deg, transparent 20%, #ff8ad8 35%, #8ad8ff 45%, #b8ff8a 55%, transparent 70%) 100% 0 / 250% 100%; transition:opacity .2s; }
.mini:hover::after { opacity:.6; }
@media (prefers-reduced-motion:no-preference) { .mini:hover::after { animation:foil 1.4s ease-in-out infinite alternate; } }
@keyframes foil { to { background-position:0 0; } }

/* small charts on the ground: a hairline, a title, the plot; click to open large */
.plates { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:28px; margin-top:28px; }
.plate { margin:0; padding:12px 0 0; border-top:1px solid var(--line2); cursor:zoom-in; border-radius:2px; transition:background .2s; }
.plate:hover { background:linear-gradient(color-mix(in srgb, var(--ink) 4%, transparent), transparent); }
.plate:focus-visible, .art:focus-visible, .mini:focus-visible { outline:3px solid var(--a); outline-offset:3px; }
.plate .t { display:flex; align-items:center; gap:10px; margin-bottom:6px; }
.zoom { margin-left:auto; width:28px; height:28px; border-radius:9px; display:grid; place-items:center; color:var(--muted); font-size:14px;
  background:color-mix(in srgb, var(--ink) 7%, transparent); }
.plate:hover .zoom, .art:hover .zoom { color:var(--ink); }
.plot { position:relative; height:130px; }
.plot > svg { position:absolute; inset:0; width:100%; height:100%; overflow:visible; }
svg text { font:12.5px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; fill:var(--muted); font-variant-numeric:tabular-nums;
  paint-order:stroke; stroke:var(--surface); stroke-width:4px; stroke-linejoin:round; }
.plate { --surface:var(--bg); }
dialog svg text { stroke:var(--raised); font-size:13.5px; }
svg .rule { stroke:var(--line); } svg .zero { stroke:var(--line2); }
.key { display:flex; flex-wrap:wrap; gap:4px 14px; font-size:13px; color:var(--muted); } .key span { display:inline-flex; align-items:center; gap:6px; }
.key i { width:10px; height:10px; border-radius:3px; display:inline-block; }
dialog { width:min(1100px, calc(100vw - 32px)); max-height:calc(100vh - 32px); border:0; border-radius:26px; padding:22px 24px 26px; background:var(--raised); color:var(--ink);
  box-shadow:0 30px 80px #0006; }
dialog::backdrop { background:color-mix(in srgb, var(--bg) 55%, transparent); backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px); }
dialog .t { display:flex; align-items:center; gap:12px; margin-bottom:14px; flex-wrap:wrap; } dialog h2 { font-size:20px; }
dialog .close { margin-left:auto; width:36px; height:36px; border-radius:12px; border:0; background:var(--sunk); color:var(--ink); font-size:18px; cursor:pointer; }
dialog .big { position:relative; height:min(62vh, 520px); overflow:auto; } dialog .big > svg { position:absolute; inset:0; width:100%; height:100%; overflow:visible; }
@media (prefers-reduced-motion:no-preference) { dialog[open] { animation:pop .22s cubic-bezier(.2,.8,.2,1); } }
@keyframes pop { from { opacity:0; transform:translateY(10px) scale(.98); } }

/* below the fold: hairline lists, no boxes */
details.files { margin-top:36px; border-top:1px solid var(--line2); }
details.files summary { cursor:pointer; list-style:none; padding:14px 0; font-weight:700; display:flex; gap:10px; align-items:center; }
details.files summary::-webkit-details-marker { display:none; } details.files summary::after { content:"⌄"; margin-left:auto; color:var(--muted); transition:transform .15s; }
details.files[open] summary::after { transform:rotate(180deg); }
.scroll { overflow-x:auto; } table { width:100%; border-collapse:collapse; font-size:14px; }
th, td { text-align:left; padding:9px 12px 9px 0; border-top:1px solid var(--line); white-space:nowrap; } th { color:var(--muted); font-weight:600; font-size:13px; } .r { text-align:right; }
.cols { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:28px 48px; }
.list { list-style:none; margin:0; padding:0; } .list li { display:grid; grid-template-columns:max-content minmax(0,1fr) max-content; gap:12px; padding:10px 0;
  border-top:1px solid var(--line); font-size:14px; align-items:baseline; }
.list .d { color:var(--muted); font-size:13px; } .ok { color:var(--good); font-weight:700; }

/* status: criteria in the art box, facts and charts beside the card */
.gems { position:absolute; inset:0; display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); grid-template-rows:repeat(3, minmax(0,1fr)); gap:8px; }
.gem { display:flex; flex-direction:column; justify-content:space-between; padding:8px 10px; border-radius:10px; color:var(--on); font-weight:700; font-size:13px; line-height:1.2;
  box-shadow:inset 0 -3px 6px #0002, inset 0 1px 2px #fff4; }
.gem b { font-size:18px; display:flex; justify-content:space-between; align-items:center; letter-spacing:-.02em; }
.gem.good { background:var(--good); } .gem.bad { background:var(--bad); } .gem.warn { background:var(--warn); }
.gem.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--neutral); }
.facts { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:0 28px; margin-top:28px; }
.fact { display:flex; align-items:center; gap:12px; padding:12px 0; border-top:1px solid var(--line2); }
.orb { width:34px; height:34px; border-radius:50%; display:grid; place-items:center; font-weight:900; font-size:15px; color:var(--on); flex:none;
  box-shadow:inset 0 -3px 6px #0003, inset 0 2px 3px #fff5; }
.orb.good { background:var(--good); } .orb.warn { background:var(--warn); } .orb.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--neutral); }
.fact .k { font-size:13px; color:var(--muted); } .fact .v { font-size:20px; font-weight:800; letter-spacing:-.02em; line-height:1.1; }
.rows { display:grid; grid-template-columns:max-content minmax(0,1fr) max-content; gap:10px 14px; align-items:center; font-size:14px; }
.track { position:relative; height:24px; } .track::before { content:""; position:absolute; left:0; right:0; top:11px; height:2px; border-radius:1px; background:var(--line); }
.track .s { position:absolute; top:10px; height:4px; border-radius:2px; background:color-mix(in srgb, var(--a) 40%, transparent); }
.track .p { position:absolute; top:5px; width:14px; height:14px; margin-left:-7px; border-radius:50%; }
.track .lo { background:var(--bg); box-shadow:inset 0 0 0 3px var(--a); } .track .hi { background:var(--a); }
dialog .track .lo { background:var(--raised); }
.rows .val { font-weight:750; text-align:right; }
.actable { width:100%; } .actable td { white-space:normal; vertical-align:top; } .actable td:first-child { white-space:nowrap; font-weight:700; }

/* every game: one small card back per game; workers: one progress row per JVM */
.below { display:grid; grid-template-columns:minmax(0,2fr) minmax(0,1fr); gap:28px 48px; margin-top:12px; }
.library { display:grid; grid-template-columns:repeat(auto-fill, minmax(17px, 1fr)); gap:4px; }
.library a { aspect-ratio:5/7; border-radius:3px; transition:transform .12s; }
.library a:hover, .library a:focus-visible { transform:scale(1.6); position:relative; z-index:2; box-shadow:0 4px 10px #0004; }
.library .A { background:var(--a); } .library .B { background:var(--b); } .library .O { background:var(--neutral); } .library .X { background:var(--bad); }
.library .R { box-shadow:inset 0 0 0 2px var(--good); } .library .Q { box-shadow:inset 0 0 0 1px var(--neutral); }
.wk { display:grid; grid-template-columns:max-content minmax(0,1fr) max-content; gap:10px 12px; align-items:center; font-size:14px; }
.wk .bar2 { height:8px; border-radius:4px; background:var(--sunk); overflow:hidden; } .wk .bar2 i { display:block; height:100%; background:var(--good); border-radius:4px; }
.wk .val { color:var(--muted); font-variant-numeric:tabular-nums; } .wk .val b { color:var(--ink); }
.plate.full { grid-column:1 / -1; }
.art:not(.hastog) .zoom { display:none; } /* the whole box opens larger; no corner icon over the criteria */
.workers { display:grid; gap:10px; }
.wrow { display:grid; grid-template-columns:28px minmax(0,1fr) 112px; gap:14px; align-items:center; }
.wrow .library { grid-template-columns:repeat(50, minmax(0,1fr)); gap:3px; }
.wrow .val { font-size:14px; color:var(--muted); font-variant-numeric:tabular-nums; } .wrow .val b { color:var(--ink); }
.wrow .val small { display:block; font-size:13px; }
@media (max-width:860px) { .wrow .library { grid-template-columns:repeat(25, minmax(0,1fr)); } }
@media (max-width:600px) { .wrow { grid-template-columns:minmax(0,1fr) max-content; gap:6px 10px; } .wrow .library { grid-column:1 / -1; grid-row:2; }
  .wrow .val small { display:inline; margin-left:8px; } }
.plate.full .plot { height:210px; }
.plate .t, .sh { flex-wrap:wrap; }
@media (max-width:600px) { dialog .t .key { order:3; width:100%; } }
.mini .frame { position:relative; }
@media (max-width:600px) {
  .mtg { aspect-ratio:auto; padding-bottom:30px; } .mtg .frame { height:auto; gap:8px; grid-template-rows:auto 250px auto auto; }
  .mini .turn { position:absolute; z-index:2; right:7px; top:31px; } .mini .bar .nm { overflow:visible; }
  .plate .t .key, .sh .key { order:3; width:100%; margin-left:0; }
}
@media (max-width:860px) { .below { grid-template-columns:minmax(0,1fr); } }
@media (max-width:860px) {
  .hero { grid-template-columns:minmax(0,1fr); grid-template-areas:"head" "card" "rest"; grid-template-rows:none; gap:24px; padding-top:24px; }
  .cardwrap { width:100%; max-width:400px; margin:0 auto; }
  .hand { justify-content:center; }
  .mini .bar .nm { font-size:11.5px; } .mini .pt { font-size:13px; padding:1px 6px; right:6px; }
}
@media (max-width:600px) {
  .plates, .cols, .facts { grid-template-columns:minmax(0,1fr); } .brand span { display:none; }
  .bar .nm { font-size:16px; } .textbox { font-size:13.5px; padding:8px 11px 10px; } .gem { font-size:12px; padding:6px 7px; } .gem b { font-size:15px; }
  .list li { grid-template-columns:max-content minmax(0,1fr); } .list li .d { display:none; } dialog { padding:16px; border-radius:20px; }
}

/* card back: a face-down card for "nothing here yet" */
.back { position:relative; width:100%; aspect-ratio:63/88; border-radius:4.2%/3%; padding:3.6%; background:var(--border);
  box-shadow:0 50px 80px -30px var(--glowB), 0 30px 60px -30px var(--glowA), 0 12px 24px -10px #0006; }
.back .in { height:100%; border-radius:2.2%/1.6%; display:grid; place-items:center; overflow:hidden;
  background:radial-gradient(ellipse 80% 60% at 50% 50%, #8a5a2b, #4a2c16 60%, #2a170b); box-shadow:inset 0 0 0 2px #c9a25a55; }
.back .oval { width:72%; aspect-ratio:3/4; border-radius:50%; display:grid; place-items:center; align-content:center; gap:10%;
  background:radial-gradient(ellipse at 45% 40%, #e3c47e, #b88a3e 55%, #7a5222); box-shadow:inset 0 0 0 4px #f0dba066, inset 0 0 30px #5a3a1288, 0 0 40px #0008; }
.back .oval .pips { gap:8%; width:70%; justify-content:center; } .back .oval .pip { width:16%; height:auto; aspect-ratio:1; }
.back .oval b { font-size:clamp(20px, 2.6vw, 32px); font-weight:900; letter-spacing:-.04em; color:#2b1a0c; }
.cardwrap.down { max-width:360px; }
.note { font-size:16px; color:var(--muted); max-width:46ch; margin:14px 0 0; }
.cmd { margin-top:18px; display:grid; gap:10px; max-width:560px; }
.cmd div { font-size:13px; color:var(--muted); } .cmd pre { margin:4px 0 0; padding:10px 14px; border-radius:10px; overflow-x:auto;
  background:color-mix(in srgb, var(--ink) 6%, transparent); font:13px ui-monospace, Menlo, Consolas, monospace; color:var(--ink); }

/* run list: live runs as wide card strips, then every run as a hairline row */
.pagehead { padding:40px 0 8px; } .pagehead .sub { margin-top:8px; }
.strips { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(100%, 420px), 1fr)); gap:16px; }
.strip { display:block; padding:6px; border-radius:16px; background:var(--border); color:var(--ink); box-shadow:0 16px 30px -18px var(--glowA), 0 6px 14px -8px #0005;
  transition:transform .2s cubic-bezier(.2,.8,.2,1); }
.strip:hover { transform:translateY(-3px); }
.strip .frame { padding:7px; border-radius:11px; background:linear-gradient(165deg, var(--fa), var(--fm) 50%, var(--fb)); display:grid; gap:7px; }
.strip .bar { padding:9px 14px; } .strip .bar .nm { font-size:17px; overflow:hidden; text-overflow:ellipsis; } .strip .row2 { display:flex; gap:6px 16px; flex-wrap:wrap; font-size:14px; }
.strip .row2 span { color:var(--muted); } .strip .row2 b { color:var(--ink); }
.dot { width:10px; height:10px; border-radius:50%; flex:none; background:var(--good); box-shadow:0 0 0 4px color-mix(in srgb, var(--good) 22%, transparent); }
@media (prefers-reduced-motion:no-preference) { .dot { animation:beat 2s ease-in-out infinite; } }
.runs { list-style:none; margin:0; padding:0; }
.runs li a { display:grid; grid-template-columns:34px minmax(0,1fr) 120px 70px 80px 100px; gap:14px; align-items:center; padding:12px 6px; color:var(--ink);
  border-top:1px solid var(--line); border-radius:6px; transition:background .15s; }
.runs li a:hover { background:color-mix(in srgb, var(--ink) 4%, transparent); }
.runs .orb { width:28px; height:28px; font-size:13px; }
.runs .idc { display:block; min-width:0; } .runs .id { display:block; font-weight:700; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .runs .m { color:var(--muted); font-size:13px; display:none; }
.runs .n { text-align:right; font-variant-numeric:tabular-nums; color:var(--muted); font-size:14px; } .runs .ago { text-align:right; color:var(--muted); font-size:14px; }
.kind { justify-self:start; font-size:12.5px; font-weight:650; padding:3px 10px; border-radius:999px; background:color-mix(in srgb, var(--ink) 7%, transparent); color:var(--ink); }
.orb.on { background:var(--good); } .orb.bad { background:var(--bad); }
.runs .hd { display:grid; grid-template-columns:34px minmax(0,1fr) 120px 70px 80px 100px; gap:14px; padding:0 6px 8px; font-size:13px; color:var(--muted); }
.runs .hd span:nth-child(n+4) { text-align:right; }

/* batch: figures row */
.figs { display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:0 22px; margin-top:24px; }
.figs > div { border-top:1px solid var(--line2); padding-top:10px; }
.figs span { display:block; font-size:13px; color:var(--muted); } .figs b { display:block; font-size:24px; font-weight:800; letter-spacing:-.03em; line-height:1.2; font-variant-numeric:tabular-nums; }
.figs b small { font-size:14px; color:var(--muted); font-weight:600; letter-spacing:0; } .figs em { display:block; font-style:normal; font-size:13px; color:var(--muted); }
.figs .bad b { color:var(--bad); }

/* determinism: two lanes per seed, one per JVM; each turn a segment, red from the first diverging turn */
.lanes { position:absolute; inset:0; display:grid; grid-template-rows:repeat(10, minmax(0,1fr)) auto; gap:3px; font-size:12.5px; }
.lane { display:grid; grid-template-columns:22px minmax(0,1fr); gap:8px; align-items:center; }
.lane .sd { text-align:right; color:var(--muted); font-variant-numeric:tabular-nums; font-weight:650; }
.lane .tw { display:grid; gap:2px; }
.lane i { display:block; height:7px; border-radius:2px; background-color:var(--good);
  background-image:repeating-linear-gradient(90deg, transparent 0 calc(100% / var(--n) - 1.5px), var(--art) 0 calc(100% / var(--n))); }
.lane i.diff { background-color:transparent; background-image:repeating-linear-gradient(90deg, transparent 0 calc(100% / var(--n) - 1.5px), var(--art) 0 calc(100% / var(--n))),
  linear-gradient(90deg, var(--good) var(--d), var(--bad) var(--d)); }
.lane i.run { background-color:color-mix(in srgb, var(--good) 45%, transparent); box-shadow:inset 0 0 0 1px var(--good); }
.lane i.wait { height:5px; width:100%; background:none; border:1px dashed var(--neutral); }
.lane.big i { height:14px; } .lanes .ax { display:flex; justify-content:space-between; padding-left:30px; color:var(--muted); }
dialog .lanes { position:relative; inset:auto; height:100%; font-size:14px; gap:6px; } dialog .lane i { height:13px; }
.pairs { list-style:none; margin:0; padding:0; }
.pairs li { display:grid; grid-template-columns:60px 170px minmax(0,1fr) minmax(0,1fr); gap:16px; align-items:baseline; padding:11px 0; border-top:1px solid var(--line); font-size:14px; }
.pairs .hd { color:var(--muted); font-size:13px; border-top:0; padding-bottom:6px; }
.pairs .s { font-weight:800; font-variant-numeric:tabular-nums; } .pairs .j { color:var(--ink); } .pairs .j span { color:var(--muted); }
.pairs .j a { font-weight:650; margin-left:6px; white-space:nowrap; } .pairs .j em { font-style:normal; display:none; color:var(--muted); }
.chip { white-space:nowrap; display:inline-flex; align-items:center; gap:6px; font-size:12.5px; font-weight:800; padding:2px 10px; border-radius:999px; color:var(--on); }
.chip.good { background:var(--good); } .chip.bad { background:var(--bad); } .chip.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--neutral); }
.chip.live { background:color-mix(in srgb, var(--good) 18%, transparent); color:var(--ink); box-shadow:inset 0 0 0 1px var(--good); }
.from { font-size:13px; color:var(--bad); font-weight:700; margin-left:6px; }
details.files pre { margin:0 0 12px; padding:12px 14px; border-radius:10px; overflow-x:auto; background:color-mix(in srgb, var(--ink) 5%, transparent);
  font:12.5px/1.6 ui-monospace, Menlo, Consolas, monospace; } .ok2 { color:color-mix(in srgb, var(--good) 85%, var(--ink)); font-weight:700; } .bad2 { color:var(--bad); font-weight:700; }

/* game: the two seats, then the turn log */
.seats { margin-top:26px; display:grid; gap:0; }
.seatrow { display:grid; grid-template-columns:minmax(0,1fr) auto; gap:6px 18px; align-items:end; padding:14px 0 14px 16px; border-top:1px solid var(--line2);
  box-shadow:inset 3px 0 0 var(--pc); }
.seatrow .who { display:flex; align-items:center; gap:8px; flex-wrap:wrap; font-size:14px; color:var(--muted); grid-column:1 / -1; }
.seatrow .who b { color:var(--ink); font-size:16px; }
.seatrow .life { font-size:44px; font-weight:850; letter-spacing:-.04em; line-height:1; color:var(--pc); font-variant-numeric:tabular-nums; }
.seatrow .life small { font-size:14px; color:var(--muted); font-weight:600; letter-spacing:0; margin-left:4px; }
.zones { display:flex; gap:18px; } .zones div { display:flex; flex-direction:column; align-items:flex-end; } .zones b { font-size:18px; font-variant-numeric:tabular-nums; }
.zones span { font-size:12.5px; color:var(--muted); }
.tag { font-size:12px; font-weight:750; padding:2px 9px; border-radius:999px; background:color-mix(in srgb, var(--ink) 8%, transparent); color:var(--ink); }
.tag.win { background:var(--good); color:var(--on); }
.turnlist details { border-top:1px solid var(--line); }
.turnlist summary { display:grid; grid-template-columns:72px 150px minmax(0,1fr) auto; gap:14px; align-items:center; padding:10px 6px; cursor:pointer; list-style:none; }
.turnlist summary::-webkit-details-marker { display:none; } .turnlist summary:hover { background:color-mix(in srgb, var(--ink) 4%, transparent); }
.turnlist .tn { font-weight:750; } .turnlist .ta { display:inline-flex; align-items:center; gap:7px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; color:var(--muted); font-size:14px; }
.turnlist .tl { display:flex; gap:16px; font-size:14px; flex-wrap:wrap; } .turnlist .tc { color:var(--muted); font-size:13px; }
.sw { width:9px; height:9px; border-radius:50%; display:inline-block; flex:none; }
.dn { color:var(--bad); font-weight:700; } .up { color:var(--good); font-weight:700; }
.log { padding:2px 6px 14px 92px; font:13px/1.65 ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.ll { display:grid; grid-template-columns:118px minmax(0,1fr); gap:12px; } .ll .lk { color:var(--muted); text-align:right; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.ll .cn { font-weight:700; color:var(--ink); } .ll .cid { color:var(--muted); }
.ll.dmg .tx, .ll.life .tx { color:var(--bad); } .ll.cast .lk { color:color-mix(in srgb, var(--gold) 78%, var(--ink)); font-weight:700; } .ll.land .lk { color:var(--good); font-weight:700; }
.ll.out .tx { font-weight:800; } .ll.turnl .tx { font-weight:700; } .ll.phase { color:var(--muted); }
.nophase .ll.phase { display:none; }
.switch { display:inline-flex; align-items:center; gap:8px; font-size:14px; color:var(--muted); cursor:pointer; } .switch input { accent-color:var(--a); width:16px; height:16px; }
.errline { margin-top:4px; font:12.5px ui-monospace, Menlo, Consolas, monospace; color:var(--bad); word-break:break-word; }

details.files { overflow:hidden; } .scroll { max-width:100%; }
.orb.sm { width:22px; height:22px; font-size:11px; } .small { font-size:13px; }
/* status: validation entries and build rows */
.entries { list-style:none; margin:0; padding:0; } .entries li { display:grid; grid-template-columns:84px minmax(0,1fr); gap:12px; padding:10px 0; border-top:1px solid var(--line); font-size:14px; }
.entries .who { color:var(--muted); font-size:13px; } .kv { display:grid; grid-template-columns:150px minmax(0,1fr); gap:6px 16px; font-size:14px; }
.kv > span:nth-child(odd) { color:var(--muted); } .kv code { font-size:12.5px; } .muted { color:var(--muted); }
.chip.warn { background:var(--warn); }

@media (max-width:860px) {
  .figs { grid-template-columns:repeat(2, minmax(0,1fr)); gap:14px 22px; }
  .pairs li { grid-template-columns:52px minmax(0,1fr); } .pairs li .j { grid-column:1 / -1; } .pairs .j em { display:inline; } .pairs .hd { display:none !important; } .pairs .nos .j { display:none; }
}
@media (max-width:600px) {
  .runs li a { grid-template-columns:30px minmax(0,1fr) auto; } .runs .kind, .runs .n, .runs .hd { display:none; } .runs .m { display:block; }
  .turnlist summary { grid-template-columns:auto minmax(0,1fr) auto; } .turnlist .ta { display:none; } .log { padding-left:6px; } .ll { grid-template-columns:minmax(0,1fr); gap:0; }
  .ll .lk { text-align:left; font-size:11.5px; } .seatrow { grid-template-columns:minmax(0,1fr); } .zones { gap:14px; } .zones div { align-items:flex-start; }
  .entries li { grid-template-columns:minmax(0,1fr); gap:4px; } .kv { grid-template-columns:minmax(0,1fr); gap:2px; } .kv > span:nth-child(even) { margin-bottom:8px; }
}

.textbox .goal { display:-webkit-box; -webkit-line-clamp:4; -webkit-box-orient:vertical; overflow:hidden; }
.gem .gl { display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; font-size:12px; font-weight:650; }
.actable ul.ev { margin:6px 0 0; padding-left:18px; font-size:13px; color:var(--muted); } .actable .chip { margin:0 4px 4px 0; }
.list.mockups li { grid-template-columns:minmax(0,1fr); }
.d .chip { font-size:11.5px; }
[hidden] { display:none !important; }
.nochart { position:absolute; inset:0; display:grid; place-items:center; text-align:center; padding:12px; color:var(--muted); font-size:14px; }
.live.err { color:var(--bad); } .live:empty { display:none; }
/* pointer tracing: crosshair and one tooltip per chart */
.tip { position:absolute; z-index:6; pointer-events:none; min-width:120px; padding:7px 11px 8px; border-radius:10px; background:var(--raised); color:var(--ink);
  box-shadow:0 0 0 1px var(--line2), 0 8px 22px #0003; font-size:13px; line-height:1.35; white-space:nowrap; }
.tip .tt { color:var(--muted); font-size:12.5px; margin-bottom:3px; } .tip .tf { color:var(--muted); font-size:12px; margin-top:4px; } .tip .tn { white-space:normal; width:220px; line-height:1.35; }
abbr.pm { text-decoration:underline dotted; text-underline-offset:3px; cursor:help; }
.tip > div:not(.tt):not(.tf) { display:flex; align-items:center; gap:7px; } .tip i { width:12px; height:3px; border-radius:2px; flex:none; }
.tip i.nk { background:color-mix(in srgb, var(--ink) 16%, transparent); height:8px; } .tip b { font-weight:800; font-variant-numeric:tabular-nums; } .tip span { color:var(--muted); }
.plot { touch-action:pan-y; }
.empty { padding:24px 0; color:var(--muted); }
"""

# Chart library, loaded before each page's own script. UI.chart(el, kind, data) draws one chart into el and
# redraws it when el changes size; a .chart element opens its chart (or its <template class="big">) in a dialog.
JS = r"""
const UI = (() => {
const tick = (lo, hi, n) => { if (hi <= lo) hi = lo + 1; const r = (hi - lo) / n, m = 10 ** Math.floor(Math.log10(r)); const s = [1, 2, 5, 10].map(k => k * m).find(k => (hi - lo) / k <= n);
  const o = []; const top = Math.ceil(hi / s - 1e-9) * s; for (let v = Math.floor(lo / s + 1e-9) * s; v <= top + 1e-9; v += s) o.push(+v.toFixed(6)); return o; };
const wilson = (k, n) => { const z = 1.96, p = k / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [c - h, c + h]; };
// Seat labels: charts show the decks' names (d.na, d.nb) where the page knows them, else the seats A and B.
const nm = (d, k) => (k === 'A' ? d.na : k === 'B' ? d.nb : null) || k;
const X = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const side = (x, yA, yB, ey, d) => (Math.abs(ey - yA) > 30 ? `<text x="${x}" y="${yA}" style="fill:var(--a)" font-weight="700">${X(nm(d, 'A'))} ahead</text>` : '')
  + (Math.abs(ey - yB) > 30 ? `<text x="${x}" y="${yB}" style="fill:var(--b)" font-weight="700">${X(nm(d, 'B'))} ahead</text>` : '');
const C = {};
// Seat A's share of decisive games as they finish, with its 95% Wilson band. d.order: [[result, turns], ...] in finishing order.
C.wr = (el, W, H, big, d) => {
  const L = big ? 46 : 38, R = big ? 90 : 66, T = 8, B = big ? 26 : 20;
  let a = 0, n = 0; const pts = [];
  (d.order || []).forEach(r => { if (r[0] !== 'A' && r[0] !== 'B') return; n++; if (r[0] === 'A') a++; if (n >= 5) { const w = wilson(a, n); pts.push([n, a / n, w[0], w[1]]); } });
  if (!pts.length) { el.innerHTML = '<div class="nochart">The win rate appears after five decisive games.</div>'; return; }
  // 15% to 85%, widened in steps of 5% when the line itself goes further; the early, wide band is clipped.
  const lineLo = Math.min(...pts.map(p => p[1])), lineHi = Math.max(...pts.map(p => p[1]));
  const y0 = Math.max(0, Math.min(.15, Math.floor((lineLo - .05) * 20) / 20)), y1 = Math.min(1, Math.max(.85, Math.ceil((lineHi + .05) * 20) / 20));
  const sx = i => L + (i - 5) / Math.max(1, n - 5) * (W - L - R), sy = v => T + (y1 - Math.min(y1, Math.max(y0, v))) / (y1 - y0) * (H - T - B), f = v => v.toFixed(1);
  let g = `<svg role="img" aria-label="Seat A's share of decisive games as they finish, with its 95% confidence band">`;
  for (const v of [0, .25, .5, .75, 1]) if (v >= y0 && v <= y1) g += `<line class="${v === .5 ? 'zero' : 'rule'}" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 6}" y="${sy(v) + 4}" text-anchor="end">${v * 100}%</text>`;
  const band = 'M' + pts.map(p => `${f(sx(p[0]))},${f(sy(p[3]))}`).join(' L') + ' L' + pts.slice().reverse().map(p => `${f(sx(p[0]))},${f(sy(p[2]))}`).join(' L') + ' Z';
  g += `<path d="${band}" fill="var(--ink)" fill-opacity=".1"/><path d="M${pts.map(p => `${f(sx(p[0]))},${f(sy(p[1]))}`).join(' L')}" fill="none" stroke="var(--ink)" stroke-width="${big ? 2.6 : 2}" stroke-linejoin="round"/>`;
  const last = pts[pts.length - 1], lead = last[1] >= .5 ? 'A' : 'B', col = `var(--${lead.toLowerCase()})`, share = lead === 'A' ? last[1] : 1 - last[1], pm = (last[3] - last[2]) / 2;
  const ex = sx(last[0]), ey = sy(last[1]);
  g += `<circle cx="${ex}" cy="${ey}" r="${big ? 6 : 4.5}" fill="${col}" stroke="var(--surface)" stroke-width="2"/>`;
  g += `<text x="${ex + 10}" y="${ey - 2}" style="fill:${col}" font-weight="800">${X(nm(d, lead))} ${Math.round(share * 100)}%</text><text x="${ex + 10}" y="${ey + 14}">± ${Math.round(pm * 100)}</text>`;
  g += side(ex + 10, T + 12, H - B - 4, ey, d);
  el._hov = { T, B, xs: pts.map(p => sx(p[0])), at: i => { const p = pts[i]; return { title: `After ${p[0]} decisive games`, dots: [[sy(p[1]), 'var(--ink)']],
    rows: [['var(--ink)', `${Math.round(p[1] * 100)}%`, `${nm(d, 'A')} share`], ['', `${Math.round(p[2] * 100)}–${Math.round(p[3] * 100)}%`, '95% range']],
    foot: `The shaded band and the ± are the margin of error: ${nm(d, 'A')}'s true share is very likely inside it. It narrows as games finish.` }; } };
  const wide = big && W > 640;
  g += `<text x="${L}" y="${H - 4}">${wide ? 'decisive games' : '5'}</text><text x="${W - R}" y="${H - 4}" text-anchor="end">${n}</text>`;
  if (wide) for (const v of tick(0, n, 5)) if (v > 10 && v < n - 8) g += `<text x="${sx(v)}" y="${H - 4}" text-anchor="middle">${v}</text>`;
  el.innerHTML = g + '</svg>';
};
// The lead in wins (A wins minus B wins) as games finish.
C.lead = (el, W, H, big, d) => {
  const order = d.order || [];
  if (!order.length) { el.innerHTML = '<div class="nochart">No finished games yet.</div>'; return; }
  const L = big ? 52 : 44, R = big ? 90 : 66, T = 8, B = big ? 26 : 20, fin = order.length;
  let y = 0; const pts = [[0, 0]]; order.forEach((r, i) => { y += r[0] === 'A' ? 1 : r[0] === 'B' ? -1 : 0; pts.push([i + 1, y]); });
  const mx = Math.max(4, ...pts.map(p => Math.abs(p[1]))), st = tick(0, mx, big ? 3 : 2).filter(v => v), lim = Math.max(st[st.length - 1], mx + 1);
  const sx = i => L + i / fin * (W - L - R), sy = v => T + (lim - v) / (2 * lim) * (H - T - B), id = big ? 'z' : 's';
  const line = pts.map(p => `${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(' L'), area = `M${sx(0)},${sy(0)} L${line} L${sx(fin)},${sy(0)} Z`;
  let g = `<svg role="img" aria-label="Lead in wins as games finish"><defs><clipPath id="u${id}"><rect width="${W}" height="${sy(0)}"/></clipPath><clipPath id="d${id}"><rect y="${sy(0)}" width="${W}" height="${H}"/></clipPath></defs>`;
  for (const v of st) g += `<line class="rule" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><line class="rule" x1="${L}" x2="${W - R}" y1="${sy(-v)}" y2="${sy(-v)}"/>`
    + `<text x="${L - 6}" y="${sy(v) + 4}" text-anchor="end" style="fill:var(--a)">+${v}</text><text x="${L - 6}" y="${sy(-v) + 4}" text-anchor="end" style="fill:var(--b)">+${v}</text>`;
  g += `<path d="${area}" fill="var(--a)" fill-opacity=".22" clip-path="url(#u${id})"/><path d="${area}" fill="var(--b)" fill-opacity=".22" clip-path="url(#d${id})"/>`;
  g += `<line class="zero" x1="${L}" x2="${W - R}" y1="${sy(0)}" y2="${sy(0)}"/><text x="${L - 6}" y="${sy(0) + 4}" text-anchor="end">0</text>`;
  g += `<path d="M${line}" fill="none" stroke="var(--ink)" stroke-width="${big ? 2.4 : 2}" stroke-linejoin="round"/>`;
  const e = pts[pts.length - 1][1], ex = sx(fin), ey = sy(e), col = e >= 0 ? 'var(--a)' : 'var(--b)';
  g += `<circle cx="${ex}" cy="${ey}" r="${big ? 6 : 4.5}" fill="${col}" stroke="var(--surface)" stroke-width="2"/><text x="${ex + 10}" y="${ey + 4}" style="fill:${col}" font-weight="800">${e > 0 ? X(nm(d, 'A')) + ' +' + e : e < 0 ? X(nm(d, 'B')) + ' +' + (-e) : 'level'}</text>`;
  g += side(ex + 10, T + 12, H - B - 4, ey, d);
  g += `<text x="${L}" y="${H - 4}">${big ? 'games played' : '0'}</text><text x="${W - R}" y="${H - 4}" text-anchor="end">${fin}</text>`;
  el._hov = { T, B, xs: pts.slice(1).map(p => sx(p[0])), at: i => { const v = pts[i + 1][1], r = order[i];
    return { title: `After game ${i + 1}`, dots: [[sy(v), v > 0 ? 'var(--a)' : v < 0 ? 'var(--b)' : 'var(--ink)']],
      rows: [[v > 0 ? 'var(--a)' : v < 0 ? 'var(--b)' : 'var(--ink)', v > 0 ? nm(d, 'A') + ' +' + v : v < 0 ? nm(d, 'B') + ' +' + (-v) : 'level', 'lead'],
             [r[0] === 'A' ? 'var(--a)' : r[0] === 'B' ? 'var(--b)' : '', r[0] === 'A' || r[0] === 'B' ? nm(d, r[0]) + ' won' : String(r[0]), r[1] != null ? `game ${i + 1}, ${r[1]} turns` : `game ${i + 1}`]] }; } };
  el.innerHTML = g + '</svg>';
};
// Finished games by length in two-turn bins: A wins above the line, B wins below. d.hist: [[from, A, B], ...].
C.len = (el, W, H, big, d) => {
  const bins = d.hist || [], mx = Math.max(0, ...bins.flatMap(b => [b[1], b[2]]));
  if (!mx) { el.innerHTML = '<div class="nochart">No decided games yet.</div>'; return; }
  const L = 6, R = 6, T = big ? 26 : 18, B = big ? 26 : 20, mid = (T + H - B) / 2, half = (H - B - T) / 2 - 2, bw = (W - L - R) / bins.length;
  let g = '<svg role="img" aria-label="Finished games by length: A wins above the line, B wins below">';
  bins.forEach((b, i) => { const x = L + i * bw + 1.5, w = Math.max(1, bw - 3);
    if (b[1]) g += `<rect x="${x}" y="${mid - b[1] / mx * half}" width="${w}" height="${b[1] / mx * half}" rx="2" fill="var(--a)"><title>${b[0]}–${b[0] + 1} turns: ${b[1]} ${X(nm(d, 'A'))} wins</title></rect>`;
    if (b[2]) g += `<rect x="${x}" y="${mid + 1}" width="${w}" height="${b[2] / mx * half}" rx="2" fill="var(--b)"><title>${b[0]}–${b[0] + 1} turns: ${b[2]} ${X(nm(d, 'B'))} wins</title></rect>`;
    if ((b[0] - bins[0][0]) % (W < 420 ? 12 : big ? 4 : 8) === 0) g += `<text x="${x + w / 2}" y="${H - 4}" text-anchor="middle">${b[0]}</text>`; });
  g += `<line class="zero" x1="${L}" x2="${W - R}" y1="${mid + .5}" y2="${mid + .5}"/>`;
  el._hov = { T, B, band: bw, xs: bins.map((b, i) => L + i * bw + bw / 2), at: i => { const b = bins[i];
    return { title: `${b[0]}–${b[0] + 1} turns`, rows: [['var(--a)', String(b[1]), `${nm(d, 'A')} wins`], ['var(--b)', String(b[2]), `${nm(d, 'B')} wins`]] }; } };
  g += `<text x="${W - R}" y="${T - 6}" text-anchor="end" style="fill:var(--a)" font-weight="700">${X(nm(d, 'A'))} · median ${d.medA ?? '–'}</text>`;
  g += `<text x="${W - R}" y="${H - B - 2}" text-anchor="end" style="fill:var(--b)" font-weight="700">${X(nm(d, 'B'))} · median ${d.medB ?? '–'}</text>`;
  el.innerHTML = g + '</svg>';
};
// Games finished per second in time buckets, with the run's mean. d.rate: [[seconds, games/s], ...], d.mean.
C.pace = (el, W, H, big, d) => {
  const P = d.rate || [];
  if (!P.length) { el.innerHTML = '<div class="nochart">No finished games yet.</div>'; return; }
  const L = big ? 38 : 30, R = 6, T = 18, B = big ? 26 : 20, xm = P[P.length - 1][0], yt = tick(0, Math.max(...P.map(p => p[1]), d.mean || 0) * 1.05, big ? 4 : 2), ym = yt[yt.length - 1];
  const sx = x => L + x / xm * (W - L - R), sy = y => H - B - y / ym * (H - T - B), mins = xm >= 120;
  let p = `M${sx(0)},${sy(0)}`, px = 0; for (const [x, y] of P) { p += ` L${sx(px)},${sy(y)} L${sx(x)},${sy(y)}`; px = x; }
  let g = '<svg role="img" aria-label="Games finished per second over the run">';
  for (const v of yt) g += `<line class="rule" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 7}" y="${sy(v) + 4}" text-anchor="end">${v}</text>`;
  g += `<path d="${p} L${sx(xm)},${sy(0)} Z" fill="var(--gold)" fill-opacity=".22"/><path d="${p}" fill="none" stroke="var(--gold)" stroke-width="2.2" stroke-linejoin="round"/>`;
  el._hov = { T, B, band: 0, xs: P.map((p, i) => sx(((i ? P[i - 1][0] : 0) + p[0]) / 2)), at: i => { const a = i ? P[i - 1][0] : 0, b = P[i][0], u = x => mins ? `${+(x / 60).toFixed(1)} min` : `${Math.round(x)} s`;
    return { title: `${u(a)} – ${u(b)}`, dots: [[sy(P[i][1]), 'var(--gold)']], rows: [['var(--gold)', P[i][1].toFixed(2), 'games/s'], ...(d.mean ? [['var(--ink)', d.mean.toFixed(2), 'run mean']] : [])] }; } };
  if (d.mean) g += `<line x1="${L}" x2="${W - R}" y1="${sy(d.mean)}" y2="${sy(d.mean)}" stroke="var(--ink)" stroke-dasharray="4 4"/><text x="${W - R}" y="${sy(d.mean) - 7}" text-anchor="end" style="fill:var(--ink)" font-weight="700">mean ${d.mean.toFixed(2)}</text>`;
  const unit = mins ? 60 : 1, step = tick(0, xm / unit, big ? 8 : 3)[1] * unit || xm;
  for (let x = 0; x <= xm + 1e-9; x += step) g += `<text x="${sx(x)}" y="${H - 4}" text-anchor="${x ? (sx(x) > W - R - 24 ? 'end' : 'middle') : 'start'}">${+(x / unit).toFixed(1)} ${mins ? 'min' : 's'}</text>`;
  el.innerHTML = g + '</svg>';
};
// Life totals of A and B after each turn as step lines. d.life: [[turn, A, B], ...]; d.crash and d.live mark the end.
C.life = (el, W, H, big, d) => {
  if (!d.life || !d.life.length) { el.innerHTML = '<div class="nochart">No completed turn yet.</div>'; return; }
  const P = [[0, 20, 20], ...d.life], n = Math.max(P[P.length - 1][0], 1), L = big ? 40 : 30, T = 10, B = big ? 26 : 20;
  const endw = Math.max(...['A', 'B'].map((k, j) => `${nm(d, k)} ${P[P.length - 1][j + 1]}`.length)), R = Math.max(big ? 64 : 46, 14 + endw * (big ? 8.4 : 7.8));
  const vals = P.flatMap(p => [p[1], p[2]]), yt = tick(Math.min(0, ...vals), Math.max(20, ...vals), big ? 5 : 3), y0 = yt[0], y1 = yt[yt.length - 1];
  const sx = t => L + t / n * (W - L - R), sy = v => T + (y1 - v) / (y1 - y0) * (H - T - B);
  let g = '<svg role="img" aria-label="Life totals of A and B after each turn">';
  for (const v of yt) g += `<line class="${v === 0 ? 'zero' : 'rule'}" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 6}" y="${sy(v) + 4}" text-anchor="end">${v}</text>`;
  const ends = [];
  [[1, 'var(--a)', 'A'], [2, 'var(--b)', 'B']].forEach(([k, col, s]) => {
    let p = `M${sx(0)},${sy(20)}`; for (let i = 1; i < P.length; i++) p += ` L${sx(P[i][0]).toFixed(1)},${sy(P[i - 1][k]).toFixed(1)} L${sx(P[i][0]).toFixed(1)},${sy(P[i][k]).toFixed(1)}`;
    g += `<path d="${p}" fill="none" stroke="${col}" stroke-width="${big ? 2.6 : 2.2}" stroke-linejoin="round"/>`;
    const last = P[P.length - 1]; ends.push([sy(last[k]), col, `${X(nm(d, s))} ${last[k]}`]); });
  if (Math.abs(ends[0][0] - ends[1][0]) < 15) { const m = (ends[0][0] + ends[1][0]) / 2, up = ends[0][0] <= ends[1][0] ? 0 : 1; ends[up][0] = m - 8; ends[1 - up][0] = m + 8; }
  const ex = sx(P[P.length - 1][0]);
  for (const [y, col, t] of ends) g += `<text x="${ex + 8}" y="${y + 4}" style="fill:${col}" font-weight="800">${t}</text>`;
  if (d.crash) g += `<line x1="${ex}" x2="${ex}" y1="${T}" y2="${H - B}" stroke="var(--bad)" stroke-dasharray="3 3"/><text x="${ex}" y="${H - B - 6}" text-anchor="middle" style="fill:var(--bad)" font-weight="900">✕</text>`;
  if (d.live) g += `<line x1="${ex}" x2="${ex}" y1="${T}" y2="${H - B}" stroke="var(--good)" stroke-dasharray="3 3"/>`;
  g += `<text x="${L}" y="${H - 4}">${big ? 'turn 0' : '0'}</text><text x="${ex}" y="${H - 4}" text-anchor="middle">${n}</text>`;
  if (big) for (const v of tick(0, n, 6)) if (v > 1 && v < n - 1) g += `<text x="${sx(v)}" y="${H - 4}" text-anchor="middle">${v}</text>`;
  if (d.sel != null) { const s = P.findIndex(p => p[0] === d.sel); if (s > 0) g += `<rect x="${sx(P[s - 1][0])}" y="${T}" width="${sx(P[s][0]) - sx(P[s - 1][0])}" height="${H - T - B}" fill="var(--gold)" fill-opacity=".16"/>`
    + `<line x1="${sx(P[s][0])}" x2="${sx(P[s][0])}" y1="${T}" y2="${H - B}" stroke="var(--gold)" stroke-width="2"/>`; }
  el._hov = { T, B, pick: d.pick, xs: P.slice(1).map(p => sx(p[0])), at: i => { const p = P[i + 1], q = P[i], dl = k => p[k] - q[k];
    const row = (k, s) => [`var(--${s.toLowerCase()})`, String(p[k]), `${nm(d, s)}${dl(k) ? ` (${dl(k) > 0 ? '+' : '−'}${Math.abs(dl(k))})` : ''}`];
    return { title: `After turn ${p[0]}${d.active && d.active[i] ? `, ${nm(d, d.active[i])}'s turn` : ''}`, dots: [[sy(p[1]), 'var(--a)'], [sy(p[2]), 'var(--b)']], rows: [row(1, 'A'), row(2, 'B')] }; } };
  el.innerHTML = g + '</svg>';
};
// Recorded throughput per run (measurements.csv), one line per thread count; a run more than 10% slower than
// the one before is shaded. d.runs: [[label, {series: value}], ...], d.series: [[key, label, colour], ...].
C.trend = (el, W, H, big, d) => {
  const P = d.runs || [], n = P.length, S = d.series || [];
  const vals = P.flatMap(p => S.map(s => p[1][s[0]]).filter(v => v != null));
  if (n < 2 || !vals.length) { el.innerHTML = '<div class="nochart">The trend appears after two recorded runs.</div>'; return; }
  const L = big ? 40 : 32, R = big ? 24 : 14, T = 20, B = big ? 26 : 20;
  const yt = tick(0, Math.max(...vals) * 1.08, big ? 4 : 2), ym = yt[yt.length - 1];
  const sx = i => L + i / (n - 1) * (W - L - R), sy = v => H - B - v / ym * (H - T - B);
  let g = '<svg role="img" aria-label="Games per second for each recorded run">';
  for (const v of yt) g += `<line class="${v ? 'rule' : 'zero'}" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 6}" y="${sy(v) + 4}" text-anchor="end">${v}</text>`;
  for (const [k, lab, col] of S) {
    const pts = P.map((p, i) => [i, p[1][k]]).filter(q => q[1] != null);
    g += `<polyline points="${pts.map(([i, v]) => `${sx(i).toFixed(1)},${sy(v).toFixed(1)}`).join(' ')}" fill="none" stroke="${col}" stroke-width="${big ? 2.4 : 2}" stroke-linejoin="round"/>`;
    for (const [i, v] of pts) g += `<circle cx="${sx(i)}" cy="${sy(v)}" r="${big ? 4.5 : 3.2}" fill="${col}"><title>${P[i][0]}, ${lab}: ${v} games/s</title></circle>`;
  }
  P.forEach((p, i) => { if (!i) return; const drops = S.map(s => p[1][s[0]] != null && P[i - 1][1][s[0]] ? 1 - p[1][s[0]] / P[i - 1][1][s[0]] : 0), dr = Math.max(...drops); if (dr <= .1) return;
    g += `<rect x="${sx(i) - 9}" y="${T}" width="18" height="${H - T - B}" rx="4" fill="var(--bad)" fill-opacity=".12"><title>${p[0]}: ${Math.round(dr * 100)}% slower than the run before</title></rect>`
      + `<text x="${sx(i)}" y="${T - 4}" text-anchor="middle" style="fill:var(--bad)" font-weight="800">−${Math.round(dr * 100)}%</text>`; });
  el._hov = { T, B, xs: P.map((p, i) => sx(i)), at: i => ({ title: P[i][0], dots: S.filter(s => P[i][1][s[0]] != null).map(s => [sy(P[i][1][s[0]]), s[2]]),
    rows: S.filter(s => P[i][1][s[0]] != null).map(s => [s[2], String(P[i][1][s[0]]), `${s[1]}, games/s`]) }) };
  P.forEach((p, i) => { if (big ? (i === 0 || p[0] !== P[i - 1][0]) : (i === 0 || i === n - 1)) g += `<text x="${sx(i)}" y="${H - 4}" text-anchor="${i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle'}">${p[0]}</text>`; });
  el.innerHTML = g + '</svg>';
};

function redraw(el){ const W = el.clientWidth, H = el.clientHeight; el._hov = null; if (W && H && C[el._kind]) { C[el._kind](el, W, H, !!el._big, el._d || {}); if (el._hx != null) trace(el, el._hx); } }
// Pointer tracing: a chart sets el._hov = { xs: [x of each data position], at(i) -> { title, rows: [[colour, value, label]], dots: [[y, colour]] },
// T, B (plot top and bottom margins), band (width of a highlighted column, for bars), pick(i) (optional: a click selects position i) }.
// A crosshair snaps to the nearest position and one tooltip lists every series there.
function near(h, x){ let b = 0; h.xs.forEach((v, i) => { if (Math.abs(v - x) < Math.abs(h.xs[b] - x)) b = i; }); return b; }
function trace(el, x){
  const h = el._hov, svg = el.querySelector(':scope > svg'); el.querySelector(':scope > .tip')?.remove(); svg?.querySelector('.hov')?.remove();
  if (!h || !h.xs.length || !svg) return;
  const i = near(h, x), px = h.xs[i], W = el.clientWidth, H = el.clientHeight, a = h.at(i), NS = 'http://www.w3.org/2000/svg';
  const g = document.createElementNS(NS, 'g'); g.setAttribute('class', 'hov');
  const mk = (t, at) => { const n = document.createElementNS(NS, t); for (const k in at) n.setAttribute(k, at[k]); g.appendChild(n); };
  if (h.band) mk('rect', { x: px - h.band / 2, y: h.T || 0, width: h.band, height: H - (h.T || 0) - (h.B || 0), fill: 'var(--ink)', 'fill-opacity': .07 });
  else mk('line', { x1: px, x2: px, y1: h.T || 0, y2: H - (h.B || 0), stroke: 'var(--ink)', 'stroke-opacity': .45, 'stroke-width': 1 });
  for (const [y, c] of a.dots || []) mk('circle', { cx: px, cy: y, r: 5, fill: c, stroke: 'var(--surface)', 'stroke-width': 2 });
  svg.appendChild(g);
  const tip = document.createElement('div'); tip.className = 'tip';
  const hd = document.createElement('div'); hd.className = 'tt'; hd.textContent = a.title; tip.appendChild(hd);
  for (const [c, v, l] of a.rows || []) { const r = document.createElement('div'), k = document.createElement('i'), b = document.createElement('b'), s = document.createElement('span');
    if (c) k.style.background = c; else k.className = 'nk'; b.textContent = v; s.textContent = l; r.append(k, b, s); tip.appendChild(r); }
  for (const [t, c] of [[a.foot, 'tf tn'], [h.pick && 'Click to show this turn', 'tf']]) if (t) { const f = document.createElement('div'); f.className = c; f.textContent = t; tip.appendChild(f); }
  el.appendChild(tip);
  const tw = tip.offsetWidth; tip.style.left = Math.max(0, Math.min(W - tw, px + 14 + tw > W ? px - 14 - tw : px + 14)) + 'px'; tip.style.top = (h.T || 0) + 'px';
}
function untrace(el){ el._hx = null; el.querySelector(':scope > .tip')?.remove(); el.querySelector(':scope > svg .hov')?.remove(); }
function hoverable(el){
  if (el._hl) return; el._hl = true;
  el.addEventListener('pointermove', e => { if (!el._hov) return; el._hx = e.clientX - el.getBoundingClientRect().left; trace(el, el._hx); });
  el.addEventListener('pointerleave', () => untrace(el));
  el.addEventListener('click', e => { const h = el._hov; if (!h || !h.pick || !h.xs.length) return; e.stopPropagation(); h.pick(near(h, e.clientX - el.getBoundingClientRect().left)); }, true);
}
// Draws (or redraws with new data) one chart and keeps it sized to its element.
function chart(el, kind, data){ if (!el) return; el._kind = kind; el._d = data; hoverable(el); if (!el._ro) { el._ro = new ResizeObserver(() => redraw(el)); el._ro.observe(el); } redraw(el); }

// Any .chart opens larger: JS charts are redrawn at dialog size, HTML charts (or a <template class="big">) are copied in.
const dlg = document.getElementById('zoom'), zb = document.getElementById('zb'); let zro = null;
function open(tile){
  if (!dlg) return;
  const p = tile.querySelector('.plot'); document.getElementById('zt').textContent = tile.dataset.title || '';
  document.getElementById('zk').innerHTML = tile.querySelector('.key')?.innerHTML || '';
  zb.innerHTML = ''; zb.style.height = ''; zb._hov = null; zb._hx = null; zro?.disconnect(); zro = null;
  if (p && p._kind) { zb._kind = p._kind; zb._d = p._d; zb._big = true; hoverable(zb); dlg.showModal(); zro = new ResizeObserver(() => redraw(zb)); zro.observe(zb); }
  else { zb._kind = null; zb.innerHTML = tile.querySelector('template.big')?.innerHTML || p?.innerHTML || ''; zb.style.height = 'auto'; dlg.showModal(); }
}
// The art box's legend for each chart of the Win rate / Lead toggle.
const keys = (v, d) => v === 'wr' ? `<span><i style="background:var(--ink);height:3px"></i>${X(nm(d, 'A'))} share of decisive games</span><span><i style="background:color-mix(in srgb, var(--ink) 14%, transparent)"></i>95% range</span>`
  : v === 'lead' ? `<span><i style="background:var(--a)"></i>${X(nm(d, 'A'))} ahead</span><span><i style="background:var(--b)"></i>${X(nm(d, 'B'))} ahead</span>` : '';
document.addEventListener('click', e => {
  const b = e.target.closest('.tog button');
  if (b) { const tile = b.closest('.chart'), p = tile.querySelector('.plot'); tile.dataset.title = b.textContent; tile.querySelector('.key').innerHTML = keys(b.dataset.v, p._d || {});
    b.parentNode.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); chart(p, b.dataset.v, p._d); return; }
  const t = e.target.closest('.chart');
  if (t && !e.target.closest('a')) open(t);
});
document.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches?.('.chart[tabindex]')) { e.preventDefault(); open(e.target); } });
dlg?.querySelector('.close').addEventListener('click', () => dlg.close());
dlg?.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
dlg?.addEventListener('close', () => { zro?.disconnect(); zro = null; untrace(zb); });
// Charts whose data the server wrote into the page: <div class="plot" data-chart="trend" data-src="id of a JSON script">.
document.querySelectorAll('[data-chart]').forEach(el => chart(el, el.dataset.chart, JSON.parse(document.getElementById(el.dataset.src)?.textContent || '{}')));
return { chart, tick, wilson, keys };
})();
"""

PIPS = (
    '<span class="pips" aria-hidden="true"><i class="pip pW"></i><i class="pip pU"></i><i class="pip pB"></i>'
    '<i class="pip pR"></i><i class="pip pG"></i></span>'
)
SEATS = '<span class="cost" title="seat A, seat B"><i class="pip pU"></i><i class="pip pB"></i></span>'
DIALOG = (
    '<dialog id="zoom" aria-labelledby="zt"><div class="t"><h2 id="zt"></h2><span class="key" id="zk"></span>'
    '<button class="close" aria-label="Close">✕</button></div><div class="big" id="zb"></div></dialog>'
)
NAV = (("runs", "/", "Runs"), ("status", "/status", "Status"))


def esc(s: object) -> str:
    return html.escape(str(s))


def page(title: str, body: str, script: str = "", active: str = "", attrs: str = "", data: dict | None = None) -> str:
    """A whole page: header with the Runs/Status switch and the update clock, `body`, the chart dialog,
    optional JSON `data` (each key becomes a <script type="application/json" id=key>), then the scripts."""
    nav = "".join(f'<a href="{h}"{" class=on" if k == active else ""}>{t}</a>' for k, h, t in NAV)
    blobs = "".join(
        f'<script type="application/json" id="{esc(k)}">{_json(v)}</script>' for k, v in (data or {}).items()
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{esc(title)}</title><style>{CSS}</style></head><body{(' ' + attrs) if attrs else ''}>"
        f'<header class="top"><div class="wrap"><a class="brand" href="/">{PIPS}<span>brewbot</span></a><nav class="seg">{nav}</nav>'
        f'<span class="live" id="clock"></span></div></header><main class="wrap">{body}<div style="height:56px"></div></main>{DIALOG}'
        f"{blobs}<script>{JS}{script}</script></body></html>"
    )


def _json(v) -> str:
    """JSON safe inside a <script> element."""
    return json.dumps(v).replace("</", "<\\/")


def orb(kind: str, sym: str, small: bool = False) -> str:
    return f'<span class="orb {kind}{" sm" if small else ""}" aria-hidden="true">{sym}</span>'


def fact(kind: str, sym: str, label: str, value: str, title: str = "", vid: str = "") -> str:
    t = f' title="{esc(title)}"' if title else ""
    return (
        f'<div class="fact"{t}>{orb(kind, sym)}<div><div class="k">{label}</div>'
        f'<div class="v"{f" id={chr(34)}{vid}{chr(34)}" if vid else ""}>{value}</div></div></div>'
    )


def ring(parts: list[tuple[str, float]], size: int = 24, stroke: int = 5) -> str:
    """A small progress ring (the card's set symbol): one arc per (colour, count), in order."""
    r = (size - stroke) / 2
    c = 2 * math.pi * r
    tot = sum(v for _, v in parts) or 1
    out, off = (
        [
            f'<svg viewBox="0 0 {size} {size}" aria-hidden="true"><circle cx="{size / 2}" cy="{size / 2}" r="{r}" fill="none" '
            f'stroke="var(--sunk)" stroke-width="{stroke}"/>'
        ],
        0.0,
    )
    for col, v in parts:
        if v:
            ln = v / tot * c
            out.append(
                f'<circle cx="{size / 2}" cy="{size / 2}" r="{r}" fill="none" stroke="{col}" stroke-width="{stroke}" '
                f'stroke-dasharray="{max(0.1, ln - 1.5):.2f} {c:.2f}" stroke-dashoffset="{-off:.2f}"/>'
            )
            off += ln
    return "".join(out) + "</svg>"


def plate(
    title: str, plot: str = "", key: str = "", pid: str = "", big: str = "", full: bool = False, attrs: str = ""
) -> str:
    """A small chart on the ground (hairline, title, plot) that opens larger on click."""
    return (
        f'<figure class="plate chart{" full" if full else ""}" tabindex="0" role="button" aria-label="{esc(title)}, open larger" data-title="{esc(title)}">'
        f'<div class="t"><h2>{esc(title)}</h2>{f"<span class=key>{key}</span>" if key else ""}<span class="zoom" aria-hidden="true">⤢</span></div>'
        f'<div class="plot"{f" id={chr(34)}{pid}{chr(34)}" if pid else ""}{(" " + attrs) if attrs else ""}>{plot}</div>{f"<template class=big>{big}</template>" if big else ""}</figure>'
    )


def card(
    name: str = "",
    cost: str = "",
    art: str = "",
    art_title: str = "",
    art_key: str = "",
    typ: str = "",
    setsym: str = "",
    text: str = "",
    pt: str = "",
    collector: str = "",
    art_big: str = "",
    tog: str = "",
    hidden: bool = False,
) -> str:
    """The hero card. Its parts carry ids (c-name, c-art, c-type, c-set, c-text, c-pt, c-col) for pages that fill them
    in the browser. The art box opens larger like any chart; with a chart toggle inside, its zoom corner does."""
    role = (
        ('class="art chart hastog"', '<button class="zoom" aria-label="Open larger">⤢</button>')
        if tog
        else (
            f'class="art chart" tabindex="0" role="button" aria-label="{esc(art_title)}, open larger"',
            '<span class="zoom" aria-hidden="true">⤢</span>',
        )
    )
    return (
        f'<div class="cardwrap" id="c-wrap"{" hidden" if hidden else ""}><article class="mtg"><div class="frame">'
        f'<div class="bar"><span class="nm" id="c-name">{name}</span>{cost}</div>'
        f'<figure {role[0]} style="margin:0 2.5%" data-title="{esc(art_title)}">'
        f'<span class="key">{art_key}</span>{tog}{role[1]}<div class="plot" id="c-art">{art}</div>'
        f"{f'<template class=big>{art_big}</template>' if art_big else ''}</figure>"
        f'<div class="bar"><span class="ty" id="c-type">{typ}</span><span class="set" id="c-set">{setsym}</span></div>'
        f'<div class="textbox" id="c-text">{text}</div></div>'
        f'<div class="pt" id="c-pt">{pt}</div><div class="collector" id="c-col">{collector}</div></article></div>'
    )


def back(label: str = "A face-down card", hidden: bool = False, bid: str = "c-back") -> str:
    """A face-down card: what the page shows while there is nothing to show yet."""
    return (
        f'<div class="cardwrap down" id="{bid}"{" hidden" if hidden else ""}><div class="back" role="img" aria-label="{esc(label)}">'
        f'<div class="in"><div class="oval">{PIPS}<b>brewbot</b></div></div></div></div>'
    )


TOGGLE = (
    '<div class="tog" role="group" aria-label="Chart"><button data-v="wr" aria-pressed="true">Win rate</button>'
    '<button data-v="lead" aria-pressed="false">Lead</button></div>'
)
