# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction G: "Card frame". One large Magic card per page carries the main picture in its art box, the score in its
power/toughness box and the crash in its rules text. Everything else sits on the glowing ground with hairlines, no tiles.
The card tilts toward the pointer with a foil glare. Small charts open large in a dialog. Reuses F's palette and chart code."""

import json
import statistics

from common import esc, banner, doc
import data as D
import dir_h as H

LABEL = 'Direction G — "Card frame"'
FILES = [("/status", "r1f-g-card-status.html"), ("batch view (live)", "r1f-g-card-batch.html")]

# Card colours: the frame shades from seat A blue to seat B violet through gold, like a multicolour card.
LIGHT = H.LIGHT + (
    "--fa:#bcd0ea; --fm:#e6d29c; --fb:#d3c2e6; --box:#fbf6ea; --art:#fffdf8; --border:#16120e; --glowA:#3f86d855; --glowB:#9a73c855;"
)
DARK = H.DARK + (
    "--fa:#28405f; --fm:#5a4924; --fb:#44315c; --box:#1c1814; --art:#171411; --border:#050403; --glowA:#3f86d840; --glowB:#9a73c840;"
)

CSS = (
    f"""
/* VOICE everyday-work: a live view of simulated Magic games
   IDEA the run is a Magic card: art box = the live lead chart, P/T box = the score, rules text = what needs attention
   PICTURE one large card, tilting toward the pointer with a foil glare, on a glowing playmat
   COLOUR warm parchment or warm charcoal; card frame shading from seat A blue through gold to seat B violet
   TYPE system sans, 4 sizes (52 / 20 / 15 / 13), tabular figures
   LAYOUT laptop: card left, headline + cards in play + two small charts right; phone: headline, card, the rest */
:root {{ color-scheme:light; {LIGHT} }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme=light]) {{ color-scheme:dark; {DARK} }} }}
:root[data-theme=dark] {{ color-scheme:dark; {DARK} }}
"""
    + """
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
.plot { position:relative; height:130px; } .plot:not([data-draw]) { height:auto; padding-top:4px; }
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
"""
)

JS_ADD = r"""
// Hero charts: win rate with its 95% band (default) or the lead in wins, both scaled to games played so far.
const wilson = (k, n) => { const z = 1.96, p = k / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [c - h, c + h]; };
const side = (el, x, yA, yB) => `<text x="${x}" y="${yA}" style="fill:var(--a)" font-weight="700">A ahead</text><text x="${x}" y="${yB}" style="fill:var(--b)" font-weight="700">B ahead</text>`;
C.wr = (el, W, H, big) => {
  if (!S.order) return;
  const L = big ? 46 : 38, R = big ? 90 : 66, T = 8, B = big ? 26 : 20, y0 = .15, y1 = .85;
  let a = 0, n = 0; const pts = [];
  S.order.forEach(r => { if (r[0] !== 'A' && r[0] !== 'B') return; n++; if (r[0] === 'A') a++; if (n >= 5) { const w = wilson(a, n); pts.push([n, a / n, w[0], w[1]]); } });
  if (!pts.length) return;
  const sx = i => L + (i - 5) / Math.max(1, n - 5) * (W - L - R), sy = v => T + (y1 - Math.min(y1, Math.max(y0, v))) / (y1 - y0) * (H - T - B), f = v => v.toFixed(1);
  let g = `<svg role="img" aria-label="Seat A's share of decisive games as they finish, with its 95% confidence band">`;
  for (const v of [.25, .5, .75]) g += `<line class="${v === .5 ? 'zero' : 'rule'}" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 6}" y="${sy(v) + 4}" text-anchor="end">${v * 100}%</text>`;
  const band = 'M' + pts.map(p => `${f(sx(p[0]))},${f(sy(p[3]))}`).join(' L') + ' L' + pts.slice().reverse().map(p => `${f(sx(p[0]))},${f(sy(p[2]))}`).join(' L') + ' Z';
  g += `<path d="${band}" fill="var(--ink)" fill-opacity=".1"/><path d="M${pts.map(p => `${f(sx(p[0]))},${f(sy(p[1]))}`).join(' L')}" fill="none" stroke="var(--ink)" stroke-width="${big ? 2.6 : 2}" stroke-linejoin="round"/>`;
  const last = pts[pts.length - 1], lead = last[1] >= .5 ? 'A' : 'B', col = `var(--${lead.toLowerCase()})`, share = lead === 'A' ? last[1] : 1 - last[1], pm = (last[3] - last[2]) / 2;
  const ex = sx(last[0]), ey = sy(last[1]);
  g += `<circle cx="${ex}" cy="${ey}" r="${big ? 6 : 4.5}" fill="${col}" stroke="var(--surface)" stroke-width="2"/>`;
  g += `<text x="${ex + 10}" y="${ey - 2}" style="fill:${col}" font-weight="800">${lead} ${Math.round(share * 100)}%</text><text x="${ex + 10}" y="${ey + 14}">± ${Math.round(pm * 100)}</text>`;
  g += side(el, ex + 10, T + 12, H - B - 4);
  const wide = big && W > 640;
  g += `<text x="${L}" y="${H - 4}">${wide ? 'decisive games' : '5'}</text><text x="${W - R}" y="${H - 4}" text-anchor="end">${n}</text>`;
  if (wide) for (const v of tick(0, n, 5)) if (v > 10 && v < n - 8) g += `<text x="${sx(v)}" y="${H - 4}" text-anchor="middle">${v}</text>`;
  el.innerHTML = g + '</svg>';
};
C.lead2 = (el, W, H, big) => {
  if (!S.order) return;
  const L = big ? 52 : 44, R = big ? 90 : 66, T = 8, B = big ? 26 : 20, fin = S.order.length;
  let y = 0; const pts = [[0, 0]]; S.order.forEach((r, i) => { y += r[0] === 'A' ? 1 : r[0] === 'B' ? -1 : 0; pts.push([i + 1, y]); });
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
  g += `<circle cx="${ex}" cy="${ey}" r="${big ? 6 : 4.5}" fill="${col}" stroke="var(--surface)" stroke-width="2"/><text x="${ex + 10}" y="${ey + 4}" style="fill:${col}" font-weight="800">${e > 0 ? 'A +' + e : e < 0 ? 'B +' + (-e) : 'level'}</text>`;
  g += side(el, ex + 10, T + 12, H - B - 4);
  g += `<text x="${L}" y="${H - 4}">${big ? 'games played' : '0'}</text><text x="${W - R}" y="${H - 4}" text-anchor="end">${fin}</text>`;
  el.innerHTML = g + '</svg>';
};
let hero = 'wr';
const HK = { wr: '<span><i style="background:var(--ink);height:3px"></i>A share of decisive games</span><span><i style="background:color-mix(in srgb, var(--ink) 14%, transparent)"></i>95% range</span>',
             lead2: '<span><i style="background:var(--a)"></i>A ahead</span><span><i style="background:var(--b)"></i>B ahead</span>' };
C.hero = (el, W, H, big) => C[hero](el, W, H, big);
document.querySelectorAll('.tog button').forEach(b => {
  b.addEventListener('keydown', e => e.stopPropagation());
  b.addEventListener('click', e => { e.stopPropagation(); hero = b.dataset.v; const tile = b.closest('.chart'), p = tile.querySelector('.plot');
    tile.dataset.title = b.textContent; tile.setAttribute('aria-label', b.textContent + ', open larger'); tile.querySelector('.key').innerHTML = HK[hero];
    b.parentNode.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); C.hero(p, p.clientWidth, p.clientHeight, false); });
});
// Recorded throughput per run, from measurements.csv; a run more than 10% slower than the one before is shaded.
C.trend = (el, W, H, big) => {
  if (!S.trend) return;
  const P = S.trend, n = P.length, L = big ? 40 : 32, R = big ? 24 : 14, T = 20, B = big ? 26 : 20;
  const yt = tick(0, Math.max(...P.flatMap(p => [p[1], p[2]])) * 1.08, big ? 4 : 2), ym = yt[yt.length - 1];
  const sx = i => L + i / (n - 1) * (W - L - R), sy = v => H - B - v / ym * (H - T - B);
  let g = '<svg role="img" aria-label="Games per second for each recorded run, one and four threads">';
  for (const v of yt) g += `<line class="${v ? 'rule' : 'zero'}" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 6}" y="${sy(v) + 4}" text-anchor="end">${v}</text>`;
  [[2, 'var(--gold)', '4 threads'], [1, 'var(--neutral)', '1 thread']].forEach(([k, col, lab]) => {
    g += `<polyline points="${P.map((p, i) => `${sx(i).toFixed(1)},${sy(p[k]).toFixed(1)}`).join(' ')}" fill="none" stroke="${col}" stroke-width="${big ? 2.4 : 2}" stroke-linejoin="round"/>`;
    P.forEach((p, i) => { g += `<circle cx="${sx(i)}" cy="${sy(p[k])}" r="${big ? 4.5 : 3.2}" fill="${col}"><title>${p[0]}, ${lab}: ${p[k]} games/s</title></circle>`; }); });
  P.forEach((p, i) => { if (!i) return; const d = Math.max(1 - p[1] / P[i - 1][1], 1 - p[2] / P[i - 1][2]); if (d <= .1) return;
    g += `<rect x="${sx(i) - 9}" y="${T}" width="18" height="${H - T - B}" rx="4" fill="var(--bad)" fill-opacity=".12"><title>${p[0]}: ${Math.round(d * 100)}% slower than the run before</title></rect>`
      + `<text x="${sx(i)}" y="${T - 4}" text-anchor="middle" style="fill:var(--bad)" font-weight="800">−${Math.round(d * 100)}%</text>`; });
  P.forEach((p, i) => { if (big ? (i === 0 || p[0] !== P[i - 1][0]) : (i === 0 || i === n - 1)) g += `<text x="${sx(i)}" y="${H - 4}" text-anchor="${i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle'}">${p[0]}</text>`; });
  el.innerHTML = g + '</svg>';
};
"""

# The dialog also opens a larger HTML view when the source carries one in a <template class="big">.
JS = (
    H.JS.replace(
        "zb.innerHTML = p.innerHTML;", "zb.innerHTML = tile.querySelector('template.big')?.innerHTML || p.innerHTML;"
    )
    .replace("// HTML charts (rows of tracks)", JS_ADD + "// HTML charts (rows of tracks)")
    .replace('  if (big) g += `<text x="${L}" y="${H - 4}">turns</text>`;\n', "")
    .replace("if (b[0] % (W < 420 ? 12 : big ? 4 : 8) === 4)", "if ((b[0] - 4) % (W < 420 ? 12 : big ? 4 : 8) === 0)")
    .replace(
        "text-anchor=\"${x ? 'middle' : 'start'}\">${x / 60} min",
        "text-anchor=\"${x ? (sx(x) > W - R - 24 ? 'end' : 'middle') : 'start'}\">${x / 60} min",
    )
)

# The page and header are F's; only the shell around the card changes.
top = H.top


def plate(name, title, plot="", key="", draw=True, big=""):
    attr = f'data-draw="{name}"' if draw else ""
    return (
        f'<figure class="plate chart" tabindex="0" role="button" aria-label="{esc(title)}, open larger" data-title="{esc(title)}">'
        f'<div class="t"><h2>{esc(title)}</h2>{f"<span class=key>{key}</span>" if key else ""}<span class="zoom" aria-hidden="true">⤢</span></div>'
        f'<div class="plot" {attr}>{plot}</div>{f"<template class=big>{big}</template>" if big else ""}</figure>'
    )


def card(name, cost, art, art_title, art_key, typ, setsym, text, pt, collector, art_big="", tog=""):
    """The hero card. `art` is either a chart name drawn by JS or HTML; the art box opens larger like any chart."""
    draw = art if art.isidentifier() else ""
    # With a chart toggle inside, the art box is not itself a button (no nested controls): its zoom corner is.
    role = (
        ('class="art chart hastog"', '<button class="zoom" aria-label="Open larger">⤢</button>')
        if tog
        else (
            f'class="art chart" tabindex="0" role="button" aria-label="{esc(art_title)}, open larger"',
            '<span class="zoom" aria-hidden="true">⤢</span>',
        )
    )
    return (
        f'<div class="cardwrap"><article class="mtg"><div class="frame">'
        f'<div class="bar"><span class="nm">{name}</span>{cost}</div>'
        f'<figure {role[0]} style="margin:0 2.5%" data-title="{esc(art_title)}">'
        f'<span class="key" hidden>{art_key}</span>{tog}{role[1]}'
        f'<div class="plot" {f"data-draw={draw}" if draw else ""}>{"" if draw else art}</div>{f"<template class=big>{art_big}</template>" if art_big else ""}</figure>'
        f'<div class="bar"><span class="ty">{typ}</span><span class="set">{setsym}</span></div>'
        f'<div class="textbox">{text}</div></div>'
        f'<div class="pt">{pt}</div><div class="collector">{collector}</div></article></div>'
    )


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return c - h, c + h


def batch():
    C = D.C
    order = sorted((g for g in D.games if g["state"] in ("done", "crashed")), key=lambda g: g["t_end"])
    med = {k: statistics.median(g["turns"] for g in D.games if g.get("result") == k) for k in "AB"}
    bk = [0] * (int(D.ELAPSED // 30) + 1)
    for g in order:
        bk[min(len(bk) - 1, int(g["t_end"] // 30))] += 1
    payload = {
        "total": D.TOTAL,
        "running": C["running"],
        "medA": med["A"],
        "medB": med["B"],
        "order": [[g["result"], g["turns"], g["game"]] for g in order],
        "hist": [[lo, a, b] for lo, a, b in D.HIST],
        "rate": [[(i + 1) * 30, round(b / 30, 3)] for i, b in enumerate(bk)],
        "mean": round(D.RATE_ALL, 4),
    }
    short = {D.DECK_A: "Burn", D.DECK_B: "Stompy"}
    sa, sb = short[D.DECK_A], short[D.DECK_B]
    # The headline is the statistical verdict: is the leader's share clear of 50% at 95%?
    n = C["A"] + C["B"]
    lo, hi = wilson(C["A"], n)
    lead, share, cls = (sa, C["A"] / n, "a") if C["A"] >= C["B"] else (sb, C["B"] / n, "b")
    pm = round((hi - lo) / 2 * 100)
    verdict = "Too close to call" if lo <= 0.5 <= hi else f"{lead} is ahead"
    setsym = H.ring(
        [
            ("var(--a)", C["A"]),
            ("var(--b)", C["B"]),
            ("var(--neutral)", C["timeout"] + C["draw"]),
            ("var(--bad)", C["crash"]),
            ("var(--good)", C["running"]),
            ("transparent", C["queued"]),
        ],
        size=24,
        stroke=5,
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    seeds = sorted(g["seed"] for g in D.games)
    text = (
        f'<div class="ab"><span class="sym good" aria-hidden="true">▸</span><span><b>{C["done"]}</b> of {D.TOTAL} played, about {round(D.ETA / 60)} min left.</span></div>'
        f'<div class="ab" title="{esc(crash["error"])} · {crash["file"]}"><span class="sym bad" aria-hidden="true">✕</span>'
        f'<span>Seed {crash["seed"]} crashed on turn {crash["turns"]}. <a href="#">Open</a></span></div>'
        f'<div class="fl">Seeds {seeds[0]}–{seeds[-1]} on {len(D.JVM_ROWS)} JVMs.</div>'
    )
    key = (
        '<span><i style="background:var(--ink);height:3px"></i>A share of decisive games</span>'
        '<span><i style="background:color-mix(in srgb, var(--ink) 14%, transparent)"></i>95% range</span>'
    )
    tog = (
        '<div class="tog" role="group" aria-label="Chart"><button data-v="wr" aria-pressed="true">Win rate</button>'
        '<button data-v="lead2" aria-pressed="false">Lead</button></div>'
    )
    hero_card = card(
        f"{sa} vs {sb}",
        '<span class="cost" title="Mono-Red against Mono-Green"><i class="pip pR"></i><i class="pip pG"></i></span>',
        "hero",
        "Win rate",
        key,
        f"Sweep — {D.TOTAL} games",
        f'<span title="{C["done"]} of {D.TOTAL} done">{setsym}</span>',
        text,
        f'<span class="a" title="{C["A"]} {esc(D.DECK_A)} wins">{C["A"]}</span><span class="s">/</span><span class="b" title="{C["B"]} {esc(D.DECK_B)} wins">{C["B"]}</span>',
        f"{D.RUN_ID} · {C['done']}/{D.TOTAL}",
        tog=tog,
    )
    running = [g for g in D.games if g["state"] == "running"]
    minis = "".join(
        f'<a class="mini" href="#" title="Seed {g["seed"]}, {g["file"]}, turn {g["turn"]}" '
        f'aria-label="Seed {g["seed"]}, turn {g["turn"]}, life {g["life"][0]} to {g["life"][1]}"><div class="frame">'
        f'<div class="bar"><span class="nm">{g["seed"]}</span><span class="turn">T{g["turn"]}</span></div>'
        f'<div class="sp" data-draw="spark" data-s="{esc(json.dumps([[20, 20]] + [list(p) for p in g["series"]]))}"></div><div style="height:16px"></div></div>'
        f'<div class="pt"><span class="a">{g["life"][0]}</span><span class="s">/</span><span class="b">{g["life"][1]}</span></div></a>'
        for g in running
    )

    # One row per JVM: its games in seed order, then its count and file size. Queued games trail each row.
    def cell(g):
        k = {"queued": "Q", "running": "R", "crashed": "X"}.get(g["state"]) or {"A": "A", "B": "B"}.get(
            g["result"], "O"
        )
        t = f"Seed {g['seed']}: " + (
            {"Q": "queued", "R": "running", "X": f"crashed on turn {g.get('turns')}"}.get(k)
            or f"{g['result']}, {g['turns']} turns"
        )
        return f'<a class="{k}" href="#" title="{esc(t)}" aria-label="{esc(t)}"></a>'

    libkey = "".join(
        f'<span><i style="background:{c}"></i>{t}</span>'
        for c, t in (("var(--a)", "A won"), ("var(--b)", "B won"), ("var(--neutral)", "Other"), ("var(--bad)", "Crash"))
    )
    libkey += '<span><i style="box-shadow:inset 0 0 0 2px var(--good)"></i>Running</span><span><i style="box-shadow:inset 0 0 0 1px var(--neutral)"></i>Queued</span>'
    workers = "".join(
        f'<div class="wrow"><code title="{r["file"]}, seeds {r["seeds"]}">{r["file"].split(".")[0]}</code>'
        f'<div class="library">{"".join(cell(g) for g in sorted((g for g in D.games if g["file"] == r["file"]), key=lambda g: g["seed"]))}</div>'
        f'<span class="val"><b>{r["done"]}</b>/{r["total"]}<small>{r["kb"]} KB</small></span></div>'
        for r in D.JVM_ROWS
    )
    head = (
        f'<div class="head"><div class="crumb"><a href="#">Runs</a> / <code>{D.RUN_ID}</code></div><h1>{verdict}</h1>'
        f'<div class="sub"><b class="{cls}" style="color:var(--{cls})">{lead} {share * 100:.0f}% ± {pm}</b><span>{max(C["A"], C["B"])}–{min(C["A"], C["B"])}</span>'
        f'<span>{round(D.ETA / 60)} min left</span><span class="bad">1 crash</span></div></div>'
    )
    rest = (
        '<div class="rest"><div class="sh"><h2>In play</h2><span class="aside">life, A / B</span></div>'
        f'<div class="hand">{minis}</div><div class="plates">'
        + plate("len", "Game length", key="<span>turns</span>")
        + plate("pace", "Pace", key="<span>games/s</span>")
        + "</div></div>"
    )
    below = f'<section><div class="sh"><h2>Games by worker</h2><span class="key aside">{libkey}</span></div><div class="workers">{workers}</div></section>'
    body = (
        top("runs", True) + '<main class="wrap">'
        f'<section class="hero">{hero_card}{head}{rest}</section>'
        + below
        + '<div style="height:56px"></div></main>'
        + H.DIALOG
        + f'<script type="application/json" id="data">{json.dumps(payload)}</script><script>{JS}</script>'
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1f", LABEL, FILES, FILES[1][1]) + body)


# Synthetic: one row per recorded run of throughput_after10_threads1 / _threads4 (record-measurement.py's metrics).
TREND = [
    ["12-02", 1.006, 1.263],
    ["12-02", 0.99, 1.25],
    ["12-03", 1.01, 1.27],
    ["12-03", 1.02, 1.28],
    ["12-03", 0.87, 1.09],
    ["12-03", 1.0, 1.26],
    ["12-04", 1.03, 1.29],
    ["12-04", 1.02, 1.3],
]


def status():
    K = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "–")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}
    gems = "".join(
        f'<span class="gem {K[s][0]}" title="{i}: {esc(t)} ({(s + ", " + w) if s else "no entry yet"})"><b>{i[3:]}<span aria-hidden="true">{K[s][1]}</span></b>{H.SHORT[i]}</span>'
        for i, t, s, w in D.ACS
    )
    big = (
        '<div class="scroll"><table class="actable"><tr><th>Criterion</th><th>Result</th><th>What it asks</th></tr>'
        + "".join(f"<tr><td>{i}</td><td>{s or '–'}</td><td>{esc(t)}</td></tr>" for i, t, s, w in D.ACS)
        + "</table></div>"
    )
    setsym = H.ring(
        [
            ("var(--good)", n["PASS"]),
            ("var(--bad)", n["FAIL"]),
            ("var(--warn)", n["NOT RUN"]),
            ("transparent", n[None]),
        ],
        size=24,
        stroke=5,
    )
    text = f'<div>{esc(D.TASK["goal"])}</div><div class="fl">Branch <code>{D.TASK["branch"]}</code> · waiting on mockup approval.</div>'
    hero_card = card(
        "UI polish",
        '<span class="cost"><i class="pip pW"></i></span>',
        f'<div class="gems">{gems}</div>',
        "Acceptance criteria",
        "",
        "Task — Standard",
        f'<span title="{n["PASS"]} of 9 pass">{setsym}</span>',
        text,
        f'<span style="color:var(--good)">{n["PASS"]}</span><span class="s">/</span>9',
        f"TASK.md · {D.TASK['status']}",
        art_big=big,
    )

    def fact(cls, sym, k, v, t=""):
        return f'<div class="fact"{f" title={chr(34)}{t}{chr(34)}" if t else ""}><span class="orb {cls}" aria-hidden="true">{sym}</span><div><div class="k">{k}</div><div class="v">{v}</div></div></div>'

    facts = (
        '<div class="facts">'
        + fact("good", "✓", "Determinism", "Pass", "10 of 10 seeds identical")
        + fact("good", "✓", "Build", "Ready", "jar and 4 Forge modules")
        + fact("none", "–", "Review", "None")
        + fact("warn", "!", "Uncommitted", "3 files")
        + "</div>"
    )
    tkey = '<span><i style="background:var(--gold)"></i>4 threads</span><span><i style="background:var(--neutral)"></i>1 thread</span><span>games/s</span>'
    head = (
        f'<div class="head"><div class="crumb"><code>{D.TASK["branch"]}</code></div><h1>{n["PASS"]} of 9 criteria pass</h1>'
        f'<div class="sub"><span>Standard task</span><span><b>In progress</b></span><span>{n[None]} not started</span></div></div>'
    )
    rest = (
        '<div class="rest">'
        + facts
        + '<div class="plates">'
        + plate("trend", "Throughput by run", key=tkey).replace('class="plate chart"', 'class="plate chart full"')
        + "</div></div>"
    )
    com = "".join(
        f'<li><code>{h}</code><span>{esc(s)}</span><span class="d">{d[5:]}</span></li>' for h, d, s in D.COMMITS[:5]
    )
    dec = "".join(
        f'<li><code>{i}</code><span>{esc(t)}</span><span class="d ok">✓</span></li>' for i, t, s in D.DECISIONS
    )
    body = (
        top("status", False) + '<main class="wrap">'
        f'<section class="hero">{hero_card}{head}{rest}</section>'
        f'<div class="cols" style="margin-top:20px"><div><div class="sh"><h2>Commits</h2></div><ul class="list">{com}</ul></div>'
        f'<div><div class="sh"><h2>Decisions</h2></div><ul class="list">{dec}</ul></div></div>'
        '<div style="height:56px"></div></main>'
        + H.DIALOG
        + f'<script type="application/json" id="data">{json.dumps({"trend": TREND})}</script><script>{JS}</script>'
    )
    return doc("brewbot status", CSS, banner("round 1f", LABEL, FILES, FILES[0][1]) + body)
