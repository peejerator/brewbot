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
LIGHT = H.LIGHT + ("--fa:#bcd0ea; --fm:#e6d29c; --fb:#d3c2e6; --box:#fbf6ea; --art:#fffdf8; --border:#16120e; --glowA:#3f86d855; --glowB:#9a73c855;")
DARK = H.DARK + ("--fa:#28405f; --fm:#5a4924; --fb:#44315c; --box:#1c1814; --art:#171411; --border:#050403; --glowA:#3f86d840; --glowB:#9a73c840;")

CSS = f"""
/* VOICE everyday-work: a live view of simulated Magic games
   IDEA the run is a Magic card: art box = the live lead chart, P/T box = the score, rules text = what needs attention
   PICTURE one large card, tilting toward the pointer with a foil glare, on a glowing playmat
   COLOUR warm parchment or warm charcoal; card frame shading from seat A blue through gold to seat B violet
   TYPE system sans, 4 sizes (52 / 20 / 15 / 13), tabular figures
   LAYOUT laptop: card left, headline + cards in play + two small charts right; phone: headline, card, the rest */
:root {{ color-scheme:light; {LIGHT} }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme=light]) {{ color-scheme:dark; {DARK} }} }}
:root[data-theme=dark] {{ color-scheme:dark; {DARK} }}
""" + """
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
.cardwrap { perspective:1400px; }
.mtg { --rx:0deg; --ry:0deg; --mx:50%; --my:30%; position:relative; width:100%; aspect-ratio:63/88; border-radius:4.2%/3%; padding:3.6% 3.6% 7%;
  background:var(--border); color:var(--ink); transform:rotateX(var(--rx)) rotateY(var(--ry)); transform-style:preserve-3d; transition:transform .5s cubic-bezier(.2,.8,.2,1);
  box-shadow:0 1px 0 #ffffff14 inset, 0 50px 80px -30px var(--glowB), 0 30px 60px -30px var(--glowA), 0 12px 24px -10px #0006; }
.mtg.moving { transition:transform .08s linear; }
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
.art .plot { position:absolute; inset:10px 10px 8px 4px; }
.art .zoom { position:absolute; right:8px; top:8px; z-index:2; }
.textbox { margin:0 2.5%; padding:10px 14px 12px; border-radius:3px; background:var(--box); font-size:14.5px; line-height:1.45;
  box-shadow:0 0 0 1px #0000002a, inset 0 1px 4px #0000000f; display:grid; gap:6px; }
.textbox .fl { font-style:italic; color:var(--muted); font-size:13.5px; border-top:1px solid var(--line); padding-top:6px; }
.textbox .ab { display:flex; gap:8px; align-items:baseline; }
.sym { width:18px; height:18px; border-radius:50%; display:inline-grid; place-items:center; flex:none; font-size:11px; font-weight:900; color:var(--on);
  transform:translateY(3px); box-shadow:inset 0 -2px 3px #0003, inset 0 1px 2px #fff5; }
.sym.bad { background:var(--bad); } .sym.good { background:var(--good); } .sym.n { background:var(--neutral); }
.textbox a { font-weight:700; color:var(--bad); }
.pt { position:absolute; right:5%; bottom:2.2%; padding:4px 14px; border-radius:10px / 40%; background:var(--raised); font-weight:850; font-size:clamp(20px, 2.2vw, 26px);
  letter-spacing:-.03em; font-variant-numeric:tabular-nums; box-shadow:0 1px 0 #ffffff55 inset, 0 0 0 1px #0000002a, 0 2px 6px #0004; transform:translateZ(30px); }
.pt .a { color:var(--a); } .pt .b { color:var(--b); } .pt .s { color:var(--muted); font-weight:600; margin:0 1px; }
.collector { position:absolute; left:6%; bottom:2.6%; font:11px/1.2 ui-monospace, Menlo, Consolas, monospace; color:#d8cdbb; letter-spacing:.02em; }
/* foil: a rainbow band and a glare that follow the pointer */
.mtg::after { content:""; position:absolute; inset:0; border-radius:inherit; pointer-events:none; opacity:0; transition:opacity .3s;
  background:radial-gradient(circle at var(--mx) var(--my), #ffffff55, transparent 38%),
  linear-gradient(115deg, transparent 25%, #ff8ad855 38%, #8ad8ff55 48%, #b8ff8a55 58%, transparent 72%) calc(var(--mx) * 1.2) 0 / 220% 100%;
  mix-blend-mode:soft-light; }
.mtg:hover::after, .mtg.moving::after { opacity:1; }

/* cards in play: a fanned hand */
.hand { display:flex; justify-content:flex-start; padding:10px 0 6px 26px; }
.mini { --r:0deg; --y:0px; position:relative; flex:none; width:clamp(104px, 11vw, 138px); aspect-ratio:63/88; margin-left:-26px; padding:5px 5px 12px; border-radius:9px;
  background:var(--border); color:var(--ink); transform:translateY(var(--y)) rotate(var(--r)); transform-origin:50% 120%;
  transition:transform .25s cubic-bezier(.2,.8,.2,1); box-shadow:0 10px 20px -8px #0007; }
.mini:hover, .mini:focus-visible { transform:translateY(-18px) rotate(0); z-index:5; }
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
.gem.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--line2); }
.facts { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:0 28px; margin-top:28px; }
.fact { display:flex; align-items:center; gap:12px; padding:12px 0; border-top:1px solid var(--line2); }
.orb { width:34px; height:34px; border-radius:50%; display:grid; place-items:center; font-weight:900; font-size:15px; color:var(--on); flex:none;
  box-shadow:inset 0 -3px 6px #0003, inset 0 2px 3px #fff5; }
.orb.good { background:var(--good); } .orb.warn { background:var(--warn); } .orb.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--line2); }
.fact .k { font-size:13px; color:var(--muted); } .fact .v { font-size:20px; font-weight:800; letter-spacing:-.02em; line-height:1.1; }
.rows { display:grid; grid-template-columns:max-content minmax(0,1fr) max-content; gap:10px 14px; align-items:center; font-size:14px; }
.track { position:relative; height:24px; } .track::before { content:""; position:absolute; left:0; right:0; top:11px; height:2px; border-radius:1px; background:var(--line); }
.track .s { position:absolute; top:10px; height:4px; border-radius:2px; background:color-mix(in srgb, var(--a) 40%, transparent); }
.track .p { position:absolute; top:5px; width:14px; height:14px; margin-left:-7px; border-radius:50%; }
.track .lo { background:var(--bg); box-shadow:inset 0 0 0 3px var(--a); } .track .hi { background:var(--a); }
dialog .track .lo { background:var(--raised); }
.rows .val { font-weight:750; text-align:right; }
.actable { width:100%; } .actable td { white-space:normal; vertical-align:top; } .actable td:first-child { white-space:nowrap; font-weight:700; }

@media (max-width:860px) {
  .hero { grid-template-columns:minmax(0,1fr); grid-template-areas:"head" "card" "rest"; grid-template-rows:none; gap:24px; padding-top:24px; }
  .cardwrap { width:100%; max-width:400px; margin:0 auto; }
  .hand { justify-content:center; }
}
@media (max-width:600px) {
  .plates, .cols, .facts { grid-template-columns:minmax(0,1fr); } .brand span { display:none; }
  .bar .nm { font-size:16px; } .textbox { font-size:13.5px; padding:8px 11px 10px; } .gem { font-size:12px; padding:6px 7px; } .gem b { font-size:15px; }
  .list li { grid-template-columns:max-content minmax(0,1fr); } .list li .d { display:none; } dialog { padding:16px; border-radius:20px; }
}
"""

# The dialog also opens a larger HTML view when the source carries one in a <template class="big">.
JS = H.JS.replace("zb.innerHTML = p.innerHTML;", "zb.innerHTML = tile.querySelector('template.big')?.innerHTML || p.innerHTML;") + r"""
{
// The hero card tilts toward the pointer and its foil follows; off when the system asks for reduced motion.
const card = document.querySelector('.mtg');
if (card && matchMedia('(prefers-reduced-motion: no-preference)').matches && matchMedia('(hover: hover)').matches) {
  card.addEventListener('pointermove', e => { const r = card.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    card.classList.add('moving'); card.style.setProperty('--ry', `${(x - .5) * 10}deg`); card.style.setProperty('--rx', `${(.5 - y) * 8}deg`);
    card.style.setProperty('--mx', `${x * 100}%`); card.style.setProperty('--my', `${y * 100}%`); });
  card.addEventListener('pointerleave', () => { card.classList.remove('moving'); card.style.setProperty('--rx', '0deg'); card.style.setProperty('--ry', '0deg'); });
}
}
"""

# The page and header are F's; only the shell around the card changes.
top = H.top


def plate(name, title, plot="", key="", draw=True, big=""):
    attr = f'data-draw="{name}"' if draw else ""
    return (f'<figure class="plate chart" tabindex="0" role="button" aria-label="{esc(title)}, open larger" data-title="{esc(title)}">'
            f'<div class="t"><h2>{esc(title)}</h2>{f"<span class=key>{key}</span>" if key else ""}<span class="zoom" aria-hidden="true">⤢</span></div>'
            f'<div class="plot" {attr}>{plot}</div>{f"<template class=big>{big}</template>" if big else ""}</figure>')


def card(name, cost, art, art_title, art_key, typ, setsym, text, pt, collector, art_big=""):
    """The hero card. `art` is either a chart name drawn by JS or HTML; the art box opens larger like any chart."""
    draw = art if art.isidentifier() else ""
    return (f'<div class="cardwrap"><article class="mtg"><div class="frame">'
            f'<div class="bar"><span class="nm">{name}</span>{cost}</div>'
            f'<figure class="art chart" style="margin:0 2.5%" tabindex="0" role="button" aria-label="{esc(art_title)}, open larger" data-title="{esc(art_title)}">'
            f'<span class="key" hidden>{art_key}</span><span class="zoom" aria-hidden="true">⤢</span>'
            f'<div class="plot" {f"data-draw={draw}" if draw else ""}>{"" if draw else art}</div>{f"<template class=big>{art_big}</template>" if art_big else ""}</figure>'
            f'<div class="bar"><span class="ty">{typ}</span><span class="set">{setsym}</span></div>'
            f'<div class="textbox">{text}</div></div>'
            f'<div class="pt">{pt}</div><div class="collector">{collector}</div></article></div>')


def batch():
    C = D.C
    order = sorted((g for g in D.games if g["state"] in ("done", "crashed")), key=lambda g: g["t_end"])
    med = {k: statistics.median(g["turns"] for g in D.games if g.get("result") == k) for k in "AB"}
    bk = [0] * (int(D.ELAPSED // 30) + 1)
    for g in order:
        bk[min(len(bk) - 1, int(g["t_end"] // 30))] += 1
    payload = {"total": D.TOTAL, "running": C["running"], "medA": med["A"], "medB": med["B"],
               "order": [[g["result"], g["turns"], g["game"]] for g in order], "hist": [[lo, a, b] for lo, a, b in D.HIST],
               "rate": [[(i + 1) * 30, round(b / 30, 3)] for i, b in enumerate(bk)], "mean": round(D.RATE_ALL, 4)}
    short = {D.DECK_A: "Burn", D.DECK_B: "Stompy"}
    sa, sb = short[D.DECK_A], short[D.DECK_B]
    lead_b = C["B"] > C["A"]
    setsym = H.ring([("var(--a)", C["A"]), ("var(--b)", C["B"]), ("var(--neutral)", C["timeout"] + C["draw"]), ("var(--bad)", C["crash"]),
                     ("var(--good)", C["running"]), ("transparent", C["queued"])], size=24, stroke=5)
    crash = next(g for g in D.games if g["state"] == "crashed")
    seeds = sorted(g["seed"] for g in D.games)
    text = (f'<div class="ab"><span class="sym good" aria-hidden="true">▸</span><span><b>{C["done"]}</b> of {D.TOTAL} played, about {round(D.ETA / 60)} min left.</span></div>'
            f'<div class="ab" title="{esc(crash["error"])} · {crash["file"]}"><span class="sym bad" aria-hidden="true">✕</span>'
            f'<span>Seed {crash["seed"]} crashed on turn {crash["turns"]}. <a href="#">Open</a></span></div>'
            f'<div class="fl">Seeds {seeds[0]}–{seeds[-1]} on {len(D.JVM_ROWS)} JVMs.</div>')
    key = "".join(f'<span><i style="background:{c}"></i>{t}</span>' for c, t in (("var(--a)", f"A {sa}"), ("var(--b)", f"B {sb}"), ("var(--neutral)", "Other"), ("var(--bad)", "Crash"), ("var(--good)", "Running")))
    hero_card = card(f"{sa} vs {sb}", '<span class="cost" title="Mono-Red against Mono-Green"><i class="pip pR"></i><i class="pip pG"></i></span>',
                     "lead", "Lead", key, f"Sweep — {D.TOTAL} games", f'<span title="{C["done"]} of {D.TOTAL} done">{setsym}</span>', text,
                     f'<span class="a" title="{C["A"]} {esc(D.DECK_A)} wins">{C["A"]}</span><span class="s">/</span><span class="b" title="{C["B"]} {esc(D.DECK_B)} wins">{C["B"]}</span>',
                     f'{D.RUN_ID} · {C["done"]}/{D.TOTAL}')
    running = [g for g in D.games if g["state"] == "running"]
    fan = [(-9, 10), (-3, 2), (3, 2), (9, 10)]
    minis = "".join(
        f'<a class="mini" href="#" style="--r:{r}deg;--y:{y}px;z-index:{i + 1}" title="Seed {g["seed"]}, {g["file"]}, turn {g["turn"]}" '
        f'aria-label="Seed {g["seed"]}, turn {g["turn"]}, life {g["life"][0]} to {g["life"][1]}"><div class="frame">'
        f'<div class="bar"><span class="nm">{g["seed"]}</span><span class="turn">T{g["turn"]}</span></div>'
        f'<div class="sp" data-draw="spark" data-s="{esc(json.dumps([[20, 20]] + [list(p) for p in g["series"]]))}"></div><div style="height:16px"></div></div>'
        f'<div class="pt"><span class="a">{g["life"][0]}</span><span class="s">/</span><span class="b">{g["life"][1]}</span></div></a>'
        for i, (g, (r, y)) in enumerate(zip(running, fan)))
    files = "".join(f'<tr><td><code>{r["file"]}</code></td><td class="num">{r["seeds"]}</td><td class="r num">{r["done"]} / {r["total"]}</td><td class="r num">{r["kb"]} KB</td></tr>' for r in D.JVM_ROWS)
    lead = f'<span class="b">{sb}</span> leads {C["B"]}–{C["A"]}' if lead_b else f'<span class="a">{sa}</span> leads {C["A"]}–{C["B"]}'
    head = (f'<div class="head"><div class="crumb"><a href="#">Runs</a> / <code>{D.RUN_ID}</code></div><h1>{lead}</h1>'
            f'<div class="sub"><span><b>{C["done"]}</b> of {D.TOTAL}</span><span>{round(D.ETA / 60)} min left</span><span class="bad">1 crash</span></div></div>')
    rest = ('<div class="rest"><div class="sh"><h2>In play</h2><span class="aside">life, A / B</span></div>'
            f'<div class="hand">{minis}</div><div class="plates">'
            + plate("len", "Game length") + plate("pace", "Pace", key='<span>games/s</span>') + '</div></div>')
    body = (top("runs", True) + '<main class="wrap">' f'<section class="hero">{hero_card}{head}{rest}</section>'
            f'<details class="files"><summary>Event files</summary><div class="scroll"><table><tr><th>File</th><th>Seeds</th><th class="r">Games</th><th class="r">Size</th></tr>{files}</table></div></details>'
            '<div style="height:56px"></div></main>' + H.DIALOG +
            f'<script type="application/json" id="data">{json.dumps(payload)}</script><script>{JS}</script>')
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1f", LABEL, FILES, FILES[1][1]) + body)


def status():
    K = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "–")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}
    gems = "".join(f'<a class="gem {K[s][0]}" href="#" title="{i}: {esc(t)} ({(s + ", " + w) if s else "no entry yet"})"><b>{i[3:]}<span aria-hidden="true">{K[s][1]}</span></b>{H.SHORT[i]}</a>'
                   for i, t, s, w in D.ACS)
    big = ('<div class="scroll"><table class="actable"><tr><th>Criterion</th><th>Result</th><th>What it asks</th></tr>'
           + "".join(f'<tr><td>{i}</td><td>{s or "–"}</td><td>{esc(t)}</td></tr>' for i, t, s, w in D.ACS) + '</table></div>')
    setsym = H.ring([("var(--good)", n["PASS"]), ("var(--bad)", n["FAIL"]), ("var(--warn)", n["NOT RUN"]), ("transparent", n[None])], size=24, stroke=5)
    text = (f'<div>{esc(D.TASK["goal"])}</div><div class="fl">Branch <code>{D.TASK["branch"]}</code> · waiting on mockup approval.</div>')
    hero_card = card("UI polish", '<span class="cost"><i class="pip pW"></i></span>', f'<div class="gems">{gems}</div>', "Acceptance criteria", "",
                     "Task — Standard", f'<span title="{n["PASS"]} of 9 pass">{setsym}</span>', text,
                     f'<span style="color:var(--good)">{n["PASS"]}</span><span class="s">/</span>9', f'TASK.md · {D.TASK["status"]}', art_big=big)
    def fact(cls, sym, k, v, t=""):
        return f'<div class="fact"{f" title={chr(34)}{t}{chr(34)}" if t else ""}><span class="orb {cls}" aria-hidden="true">{sym}</span><div><div class="k">{k}</div><div class="v">{v}</div></div></div>'
    facts = ('<div class="facts">' + fact("good", "✓", "Determinism", "Pass", "10 of 10 seeds identical") + fact("good", "✓", "Build", "Ready", "jar and 4 Forge modules")
             + fact("none", "–", "Review", "None") + fact("warn", "!", "Uncommitted", "3 files") + '</div>')
    xm = 1.4
    pos = lambda v: f"{v / xm * 100:.1f}%"
    tp = "".join(f'<span>{lab}</span><div class="track" title="first 10 games {a}, after {b} games/s"><span class="s" style="left:{pos(a)};width:calc({pos(b)} - {pos(a)})"></span>'
                 f'<span class="p lo" style="left:{pos(a)}"></span><span class="p hi" style="left:{pos(b)}"></span></div><span class="val">{b:.2f}</span>'
                 for lab, a, b in (("1 thread", 0.385, 1.006), ("4 threads", 0.416, 1.263)))
    cl = "".join(f'<span>{lab.split(" · ")[1]}</span><div class="track" title="median {m}, p90 {p}, max {x} ms"><span class="s" style="left:{m / 60 * 100:.1f}%;width:{(p - m) / 60 * 100:.1f}%"></span>'
                 f'<span class="p hi" style="left:{m / 60 * 100:.1f}%"></span><span class="p lo" style="left:{p / 60 * 100:.1f}%"></span></div><span class="val">{m:g} ms</span>'
                 for lab, m, mean, p, x in D.CLONE)
    ringi = "background:var(--bg);box-shadow:inset 0 0 0 2px var(--a);border-radius:50%"
    head = (f'<div class="head"><div class="crumb"><code>{D.TASK["branch"]}</code></div><h1>{n["PASS"]} of 9 criteria pass</h1>'
            f'<div class="sub"><span>Standard task</span><span><b>In progress</b></span><span>{n[None]} not started</span></div></div>')
    rest = ('<div class="rest">' + facts + '<div class="plates">'
            + plate("tp", "Throughput", f'<div class="rows">{tp}</div>', f'<span><i style="{ringi}"></i>First 10</span><span><i style="background:var(--a);border-radius:50%"></i>After</span>', draw=False)
            + plate("cl", "Clone time", f'<div class="rows">{cl}</div>', f'<span><i style="background:var(--a);border-radius:50%"></i>Median</span><span><i style="{ringi}"></i>p90</span>', draw=False)
            + '</div></div>')
    com = "".join(f'<li><code>{h}</code><span>{esc(s)}</span><span class="d">{d[5:]}</span></li>' for h, d, s in D.COMMITS[:5])
    dec = "".join(f'<li><code>{i}</code><span>{esc(t)}</span><span class="d ok">✓</span></li>' for i, t, s in D.DECISIONS)
    body = (top("status", False) + '<main class="wrap">' f'<section class="hero">{hero_card}{head}{rest}</section>'
            f'<div class="cols" style="margin-top:20px"><div><div class="sh"><h2>Commits</h2></div><ul class="list">{com}</ul></div>'
            f'<div><div class="sh"><h2>Decisions</h2></div><ul class="list">{dec}</ul></div></div>'
            '<div style="height:56px"></div></main>' + H.DIALOG +
            f'<script type="application/json" id="data">{{}}</script><script>{JS}</script>')
    return doc("brewbot status", CSS, banner("round 1f", LABEL, FILES, FILES[0][1]) + body)
