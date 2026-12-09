# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction F: "Modern Magic". B's warm palette, mana colours and card motifs, made modern: system sans,
bento grid of tiles, frosted sticky header, soft glow background, foil sheen on live game cards,
small charts that open large in a dialog on click. Text kept as short as E3."""

import json
import statistics

from common import esc, banner, doc
import data as D

LABEL = 'Direction F — "Modern Magic"'
FILES = [("/status", "r1e-f-modern-status.html"), ("batch view (live)", "r1e-f-modern-batch.html")]

LIGHT = (
    "--bg:#f2ede3; --glow1:#e9c25a33; --glow2:#3f86d822; --glow3:#9a73c822; --surface:#fffdf8; --raised:#ffffff; --sunk:#ece5d7;"
    "--line:#e2d8c5; --line2:#cbbd9f; --ink:#1c1814; --muted:#62584b; --a:#1f5fa8; --b:#6d4a91; --good:#2d7a45; --bad:#b9322a;"
    "--warn:#966600; --neutral:#7f7663; --gold:#8a6a1f; --frame:#2b241d; --on:#ffffff; --shadow:0 1px 2px #3b2d1a0f, 0 8px 24px #3b2d1a12;"
)
DARK = (
    "--bg:#0f0d0b; --glow1:#c9a75a1f; --glow2:#3f86d826; --glow3:#9a73c826; --surface:#1a1714; --raised:#221e1a; --sunk:#26211c;"
    "--line:#2f2924; --line2:#463d34; --ink:#f1ebe1; --muted:#b2a796; --a:#6aa3ec; --b:#bb94e4; --good:#56bd75; --bad:#ef665a;"
    "--warn:#e2b24a; --neutral:#857b6c; --gold:#d6b464; --frame:#060504; --on:#0f0d0b; --shadow:0 1px 2px #0006, 0 10px 30px #0008;"
)

CSS = (
    f"""
/* VOICE everyday-work: a live view of simulated Magic games
   IDEA a modern deckbuilding app: tiles like a binder, live games as foil cards on the table
   PICTURE the scoreboard tile, seat A against seat B, with progress as a mana-coloured ring
   COLOUR warm parchment or warm charcoal, blue seat A, violet seat B, green/red/gold for status
   TYPE system sans, 4 sizes (40 / 20 / 15 / 13), tabular figures
   LAYOUT bento grid: wide scoreboard tile + stacked figure tiles; cards row; small chart tiles; phone: one column */
:root {{ color-scheme:light; {LIGHT} }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme=light]) {{ color-scheme:dark; {DARK} }} }}
:root[data-theme=dark] {{ color-scheme:dark; {DARK} }}
"""
    + """
* { box-sizing:border-box; min-width:0; }
body { margin:0; color:var(--ink); font:15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif; -webkit-font-smoothing:antialiased;
  overflow-x:clip; background:var(--bg); background-image:radial-gradient(60vw 40vw at 0% 0%, var(--glow2), transparent 70%),
  radial-gradient(50vw 40vw at 100% 0%, var(--glow3), transparent 70%), radial-gradient(70vw 50vw at 50% 110%, var(--glow1), transparent 70%); background-attachment:fixed; }
a { color:var(--a); text-decoration:none; }
code { font:12.5px ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.num, td { font-variant-numeric:tabular-nums; }
.wrap { max-width:1240px; margin:0 auto; padding-left:max(4vw,16px); padding-right:max(4vw,16px); }
/* frosted header */
.top { position:sticky; top:0; z-index:20; backdrop-filter:saturate(1.4) blur(14px); -webkit-backdrop-filter:saturate(1.4) blur(14px);
  background:color-mix(in srgb, var(--bg) 72%, transparent); border-bottom:1px solid color-mix(in srgb, var(--line) 70%, transparent); }
.top .wrap { display:flex; align-items:center; gap:22px; height:60px; }
.brand { display:flex; align-items:center; gap:10px; color:var(--ink); font-weight:800; font-size:18px; letter-spacing:-.03em; }
.pips { display:inline-flex; gap:3px; }
.pip { width:12px; height:12px; border-radius:50%; box-shadow:inset 0 -2px 3px #0003, inset 0 2px 2px #fff6; }
.pW { background:radial-gradient(circle at 35% 30%, #fff4c8, #e9c25a 60%); } .pU { background:radial-gradient(circle at 35% 30%, #bcd8ff, #3f86d8 60%); }
.pB { background:radial-gradient(circle at 35% 30%, #e3d2f7, #8d63bf 60%); } .pR { background:radial-gradient(circle at 35% 30%, #ffc6bd, #dc4b40 60%); }
.pG { background:radial-gradient(circle at 35% 30%, #c9efd3, #3f9a5c 60%); }
.seg { display:flex; padding:4px; gap:2px; border-radius:999px; background:color-mix(in srgb, var(--sunk) 80%, transparent); box-shadow:inset 0 0 0 1px var(--line); }
.seg a { padding:6px 14px; border-radius:999px; color:var(--muted); font-weight:600; font-size:14px; transition:background .15s, color .15s; }
.seg a:hover { color:var(--ink); }
.seg a.on { background:var(--raised); color:var(--ink); box-shadow:0 1px 3px #0000001f; }
.live { margin-left:auto; display:flex; align-items:center; gap:8px; font-size:13px; color:var(--muted); white-space:nowrap; }
.live i { width:8px; height:8px; border-radius:50%; background:var(--good); box-shadow:0 0 0 4px color-mix(in srgb, var(--good) 22%, transparent); }
@media (prefers-reduced-motion:no-preference) { .live i { animation:beat 2s ease-in-out infinite; } }
@keyframes beat { 50% { box-shadow:0 0 0 7px color-mix(in srgb, var(--good) 0%, transparent); } }
/* heading */
.head { display:flex; align-items:flex-end; gap:12px 20px; flex-wrap:wrap; padding:28px 0 18px; }
.head .crumb { width:100%; font-size:13px; color:var(--muted); } .head .crumb a { color:var(--muted); }
h1 { font-size:clamp(28px, 4.2vw, 40px); line-height:1.05; letter-spacing:-.035em; font-weight:800; margin:0; }
h2 { font-size:15px; font-weight:700; letter-spacing:-.01em; margin:0; }
.chip { display:inline-flex; align-items:center; gap:7px; padding:5px 12px; border-radius:999px; font-size:13px; font-weight:650; background:var(--raised);
  box-shadow:inset 0 0 0 1px var(--line), var(--shadow); white-space:nowrap; }
.chip.live { color:var(--good); } .chip.live::before { content:""; width:7px; height:7px; border-radius:50%; background:var(--good); }
/* bento */
.bento { display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:14px; }
.tile { position:relative; background:var(--surface); border-radius:22px; padding:18px 20px; box-shadow:inset 0 0 0 1px var(--line), var(--shadow); min-width:0; }
.tile.w2 { grid-column:span 2; } .tile.w4 { grid-column:1 / -1; } .tile.h2 { grid-row:span 2; }
.tile .t { display:flex; align-items:center; gap:10px; margin-bottom:10px; } .tile .t .aside { margin-left:auto; font-size:13px; color:var(--muted); }
.k { font-size:13px; color:var(--muted); font-weight:550; }
.v { font-size:34px; font-weight:800; letter-spacing:-.04em; line-height:1.05; font-variant-numeric:tabular-nums; }
.v small { font-size:16px; color:var(--muted); font-weight:600; letter-spacing:-.01em; }
.stack { display:grid; gap:14px; grid-template-rows:repeat(2, minmax(0,1fr)); }
/* scoreboard */
.score { display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr); align-items:center; gap:10px; padding:22px; overflow:hidden; }
.score::before { content:""; position:absolute; inset:0; border-radius:inherit; pointer-events:none;
  background:linear-gradient(100deg, color-mix(in srgb, var(--a) 16%, transparent), transparent 40%, transparent 60%, color-mix(in srgb, var(--b) 16%, transparent)); }
.seat { position:relative; display:flex; flex-direction:column; gap:2px; }
.seat.b { text-align:right; align-items:flex-end; }
.seat .who { display:inline-flex; align-items:center; gap:7px; font-size:13px; font-weight:650; color:var(--muted); }
.seat .deck { font-size:17px; font-weight:750; letter-spacing:-.02em; line-height:1.2; }
.seat .w { font-size:clamp(44px, 6vw, 64px); font-weight:850; letter-spacing:-.05em; line-height:1; font-variant-numeric:tabular-nums; margin-top:6px; }
.seat.a .w { color:var(--a); } .seat.b .w { color:var(--b); }
.seat .p { font-size:14px; color:var(--muted); font-weight:600; }
.dot { width:10px; height:10px; border-radius:50%; display:inline-block; flex:none; }
.ringbox { position:relative; width:150px; height:150px; }
.ringbox svg { width:150px; height:150px; transform:rotate(-90deg); }
.ringbox .c { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }
.ringbox .c b { font-size:30px; font-weight:850; letter-spacing:-.04em; line-height:1; } .ringbox .c span { font-size:13px; color:var(--muted); }
/* crash tile */
.tile.crash { background:color-mix(in srgb, var(--bad) 9%, var(--surface)); box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--bad) 40%, transparent), var(--shadow); }
.tile.crash .v { color:var(--bad); } .tile.crash a { font-weight:650; color:var(--bad); }
.x { width:22px; height:22px; border-radius:50%; background:var(--bad); color:var(--on); display:inline-grid; place-items:center; font-size:12px; font-weight:900; }
/* live game cards with foil */
.hand { display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:14px; }
.card { position:relative; display:flex; flex-direction:column; gap:5px; padding:6px; border-radius:16px; background:var(--frame); color:var(--ink); overflow:hidden;
  box-shadow:var(--shadow); transition:transform .2s cubic-bezier(.2,.8,.2,1), box-shadow .2s; }
.card > div { position:relative; background:var(--raised); border-radius:10px; }
.card:hover { transform:translateY(-4px) rotate(-.6deg); }
.card::after { content:""; position:absolute; inset:0; border-radius:inherit; pointer-events:none; mix-blend-mode:soft-light; opacity:.55;
  background:linear-gradient(115deg, transparent 20%, #ff8ad8 35%, #8ad8ff 45%, #b8ff8a 55%, transparent 70%); background-size:250% 100%; background-position:100% 0; }
@media (prefers-reduced-motion:no-preference) { .card:hover::after { animation:foil 1.4s ease-in-out infinite alternate; } }
@keyframes foil { to { background-position:0 0; } }
.card .tb { display:flex; justify-content:space-between; align-items:center; padding:7px 10px; font-weight:750; font-size:15px; }
.card .turn { font-size:12.5px; font-weight:750; padding:2px 9px; border-radius:999px; color:var(--on); background:var(--good); }
.card .art { height:66px; background:var(--sunk); }
.card .pt { display:flex; justify-content:space-between; align-items:baseline; padding:6px 12px; font-size:26px; font-weight:850; letter-spacing:-.03em; font-variant-numeric:tabular-nums; }
.card .pt .a { color:var(--a); } .card .pt .b { color:var(--b); } .card .pt small { font-size:13px; font-weight:600; color:var(--muted); letter-spacing:0; }
/* chart tiles: small in place, large in a dialog */
.chart { cursor:zoom-in; transition:transform .2s cubic-bezier(.2,.8,.2,1), box-shadow .2s; }
.chart:hover { transform:translateY(-2px); box-shadow:inset 0 0 0 1px var(--line2), var(--shadow); }
.chart:focus-visible { outline:3px solid var(--a); outline-offset:2px; }
.zoom { margin-left:auto; width:30px; height:30px; border-radius:10px; display:grid; place-items:center; color:var(--muted); background:var(--sunk); border:0; font-size:15px; cursor:pointer; }
.chart:hover .zoom { color:var(--ink); }
.plot { position:relative; height:150px; } .plot.tall { height:190px; } .plot:not([data-draw]) { height:auto; padding-top:4px; }
.plot > svg { position:absolute; inset:0; width:100%; height:100%; overflow:visible; }
svg text { font:12.5px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; fill:var(--muted); font-variant-numeric:tabular-nums;
  paint-order:stroke; stroke:var(--surface); stroke-width:4px; stroke-linejoin:round; }
dialog svg text { stroke:var(--raised); font-size:13.5px; }
svg .rule { stroke:var(--line); } svg .zero { stroke:var(--line2); }
dialog { width:min(1100px, calc(100vw - 32px)); max-height:calc(100vh - 32px); border:0; border-radius:26px; padding:22px 24px 26px; background:var(--raised); color:var(--ink);
  box-shadow:0 30px 80px #0006; }
dialog::backdrop { background:color-mix(in srgb, var(--bg) 55%, transparent); backdrop-filter:blur(8px); -webkit-backdrop-filter:blur(8px); }
dialog .t { display:flex; align-items:center; gap:12px; margin-bottom:14px; } dialog h2 { font-size:20px; }
dialog .close { margin-left:auto; width:36px; height:36px; border-radius:12px; border:0; background:var(--sunk); color:var(--ink); font-size:18px; cursor:pointer; }
dialog .big { position:relative; height:min(62vh, 520px); } dialog .big > svg { position:absolute; inset:0; width:100%; height:100%; overflow:visible; }
@media (prefers-reduced-motion:no-preference) { dialog[open] { animation:pop .22s cubic-bezier(.2,.8,.2,1); } }
@keyframes pop { from { opacity:0; transform:translateY(10px) scale(.98); } }
.key { display:flex; flex-wrap:wrap; gap:4px 14px; font-size:13px; color:var(--muted); } .key span { display:inline-flex; align-items:center; gap:6px; }
.key i { width:10px; height:10px; border-radius:3px; display:inline-block; }
/* every game as a card back */
.library { display:grid; grid-template-columns:repeat(auto-fill, minmax(18px, 1fr)); gap:4px; }
.library a { aspect-ratio:5/7; border-radius:4px; transition:transform .12s; }
.library a:hover { transform:scale(1.5); position:relative; z-index:2; box-shadow:0 4px 10px #0004; }
.library .A { background:var(--a); } .library .B { background:var(--b); } .library .O { background:var(--neutral); } .library .X { background:var(--bad); }
.library .R { background:var(--surface); box-shadow:inset 0 0 0 2px var(--good); } .library .Q { background:var(--sunk); box-shadow:inset 0 0 0 1px var(--muted); }
details.tile { padding:0; } details.tile summary { cursor:pointer; list-style:none; padding:16px 20px; font-weight:700; display:flex; gap:10px; align-items:center; }
details.tile summary::-webkit-details-marker { display:none; } details.tile summary::after { content:"⌄"; margin-left:auto; color:var(--muted); transition:transform .15s; }
details.tile[open] summary::after { transform:rotate(180deg); }
.scroll { overflow-x:auto; } table { width:100%; border-collapse:collapse; font-size:14px; }
th, td { text-align:left; padding:9px 20px; border-top:1px solid var(--line); white-space:nowrap; } th { color:var(--muted); font-weight:600; font-size:13px; } .r { text-align:right; }
/* status */
.orb { width:38px; height:38px; border-radius:50%; display:grid; place-items:center; font-weight:900; font-size:16px; color:var(--on); flex:none;
  box-shadow:inset 0 -3px 6px #0003, inset 0 2px 3px #fff5; }
.orb.good { background:var(--good); } .orb.bad { background:var(--bad); } .orb.warn { background:var(--warn); } .orb.none { background:var(--sunk); color:var(--muted); box-shadow:inset 0 0 0 1px var(--muted); }
.fact { display:flex; align-items:center; gap:12px; }
.fact .v { font-size:22px; letter-spacing:-.02em; }
.taskcard { display:flex; flex-direction:column; gap:6px; padding:8px; border-radius:24px; background:var(--frame); box-shadow:var(--shadow); color:var(--ink); }
.taskcard > div { background:var(--raised); border-radius:14px; }
.taskcard .tb { display:flex; align-items:center; gap:10px; padding:12px 16px; font-size:20px; font-weight:800; letter-spacing:-.03em; }
.taskcard .tb .pips { margin-left:auto; }
.taskcard .body { padding:14px 16px 16px; display:grid; gap:12px; }
.bar9 { display:grid; grid-template-columns:repeat(9, minmax(0,1fr)); gap:5px; }
.bar9 a { display:flex; flex-direction:column; gap:6px; align-items:center; font-size:12.5px; color:var(--muted); font-weight:650; }
.bar9 a i { width:100%; height:34px; border-radius:9px; display:grid; place-items:center; font-style:normal; font-weight:900; color:var(--on); }
.bar9 .good i { background:var(--good); } .bar9 .bad i { background:var(--bad); } .bar9 .warn i { background:var(--warn); } .bar9 .none i { background:var(--sunk); box-shadow:inset 0 0 0 1px var(--muted); }
.bar9 a:hover i { transform:translateY(-2px); } .bar9 a i { transition:transform .15s; }
.taskcard .ptl { display:flex; justify-content:space-between; align-items:center; padding:10px 16px; }
.taskcard .ptl b { font-size:28px; font-weight:850; letter-spacing:-.04em; }
.rows { display:grid; grid-template-columns:max-content minmax(0,1fr) max-content; gap:12px 14px; align-items:center; font-size:14px; }
.track { position:relative; height:26px; } .track::before { content:""; position:absolute; left:0; right:0; top:12px; height:2px; border-radius:1px; background:var(--line); }
.track .s { position:absolute; top:11px; height:4px; border-radius:2px; background:color-mix(in srgb, var(--a) 40%, transparent); }
.track .p { position:absolute; top:6px; width:14px; height:14px; margin-left:-7px; border-radius:50%; }
.track .lo { background:var(--surface); box-shadow:inset 0 0 0 3px var(--a); } .track .hi { background:var(--a); }
.rows .val { font-weight:750; text-align:right; }
.list { list-style:none; margin:0; padding:0; } .list li { display:grid; grid-template-columns:max-content minmax(0,1fr) max-content; gap:12px; padding:9px 0;
  border-top:1px solid var(--line); font-size:14px; align-items:baseline; } .list li:first-child { border-top:0; }
.list code, .list .d { color:var(--muted); } .list .d { font-size:13px; white-space:nowrap; } .ok { color:var(--good); }
@media (max-width:980px) { .bento { grid-template-columns:repeat(2, minmax(0,1fr)); } .tile.w2 { grid-column:1 / -1; } .hand { grid-template-columns:repeat(2, minmax(0,1fr)); } }
@media (max-width:600px) { .bento { grid-template-columns:minmax(0,1fr); } .tile, .tile.w2 { grid-column:auto; } .tile.h2 { grid-row:auto; }
  .score { grid-template-columns:1fr 1fr; padding:18px; } .score .ringbox { grid-column:1 / -1; grid-row:1; margin:0 auto; } .seg a { padding:6px 10px; }
  .brand span { display:none; } .bar9 { grid-template-columns:repeat(5, minmax(0,1fr)); } .hand { grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:10px; }
  .list li { grid-template-columns:max-content minmax(0,1fr); } .list li .d { display:none; } dialog { padding:16px; border-radius:20px; } }
"""
)

PIPS = '<span class="pips" aria-hidden="true"><i class="pip pW"></i><i class="pip pU"></i><i class="pip pB"></i><i class="pip pR"></i><i class="pip pG"></i></span>'


def top(active, live):
    nav = "".join(
        f'<a href="#"{" class=on" if k == active else ""}>{t}</a>' for k, t in (("runs", "Runs"), ("status", "Status"))
    )
    right = '<span class="live"><i></i>Live</span>' if live else '<span class="live">Updated 12:04</span>'
    return f'<header class="top"><div class="wrap"><a class="brand" href="#">{PIPS}<span>brewbot</span></a><nav class="seg">{nav}</nav>{right}</div></header>'


DIALOG = (
    '<dialog id="zoom" aria-labelledby="zt"><div class="t"><h2 id="zt"></h2><span class="key" id="zk"></span>'
    '<button class="close" aria-label="Close">✕</button></div><div class="big" id="zb"></div></dialog>'
)

# Chart drawers take (element, width, height, big). Small tiles get fewer labels; the dialog gets them all.
JS = r"""
{
const S = JSON.parse(document.getElementById('data').textContent);
const tick = (lo, hi, n) => { const r = (hi - lo) / n, m = 10 ** Math.floor(Math.log10(r)); const s = [1, 2, 5, 10].map(k => k * m).find(k => (hi - lo) / k <= n); const o = []; const top = Math.ceil(hi / s - 1e-9) * s; for (let v = Math.floor(lo / s + 1e-9) * s; v <= top + 1e-9; v += s) o.push(+v.toFixed(6)); return o; };
const C = {};
C.lead = (el, W, H, big) => {
  if (!S.order) return;
  const L = big ? 40 : 30, R = big ? 60 : 10, T = 12, strip = Math.round(H * (big ? .26 : .3)), gap = big ? 30 : 12, B = big ? 26 : 6;
  const wh = H - T - strip - gap - B, n = S.total, fin = S.order.length;
  let y = 0; const pts = [[0, 0]]; S.order.forEach((g, i) => { y += g[0] === 'A' ? 1 : g[0] === 'B' ? -1 : 0; pts.push([i + 1, y]); });
  const lim = Math.max(6, Math.ceil((Math.max(...pts.map(p => Math.abs(p[1]))) + 1) / 2) * 2);
  const sx = i => L + i / n * (W - L - R), sy = v => T + (lim - v) / (2 * lim) * wh, line = pts.map(p => `${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(' L');
  const id = big ? 'z' : 's';
  let g = `<svg role="img" aria-label="Lead in wins as games finish, and each game's length and winner"><defs><clipPath id="u${id}"><rect width="${W}" height="${sy(0)}"/></clipPath><clipPath id="d${id}"><rect y="${sy(0)}" width="${W}" height="${H}"/></clipPath></defs>`;
  for (const v of tick(-lim, lim, big ? 4 : 2)) if (v) g += `<line class="rule" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 7}" y="${sy(v) + 4}" text-anchor="end">${Math.abs(v)}</text>`;
  const area = `M${sx(0)},${sy(0)} L${line} L${sx(fin)},${sy(0)} Z`;
  g += `<path d="${area}" fill="var(--a)" fill-opacity=".22" clip-path="url(#u${id})"/><path d="${area}" fill="var(--b)" fill-opacity=".22" clip-path="url(#d${id})"/>`;
  g += `<line class="zero" x1="${L}" x2="${W - R}" y1="${sy(0)}" y2="${sy(0)}"/><path d="M${line}" fill="none" stroke="var(--ink)" stroke-width="${big ? 2.4 : 2}" stroke-linejoin="round"/>`;
  g += `<text x="${L + 6}" y="${T + 12}" style="fill:var(--a)" font-weight="700">A ahead</text><text x="${L + 6}" y="${T + wh - 4}" style="fill:var(--b)" font-weight="700">B ahead</text>`;
  const lead = pts[pts.length - 1][1];
  g += `<circle cx="${sx(fin)}" cy="${sy(lead)}" r="${big ? 6 : 4.5}" fill="${lead >= 0 ? 'var(--a)' : 'var(--b)'}" stroke="var(--surface)" stroke-width="2"/>`;
  if (big) g += `<text x="${sx(fin) + 10}" y="${sy(lead) + 5}" style="fill:var(--ink)" font-weight="700">${lead > 0 ? 'A +' + lead : lead < 0 ? 'B +' + (-lead) : 'level'}</text>`;
  const y0 = T + wh + gap, bw = (W - L - R) / n;
  S.order.forEach((r, i) => { const h = r[0] === 'timeout' ? strip : Math.max(2, Math.min(r[1], 40) / 40 * strip), col = { A: 'var(--a)', B: 'var(--b)', crash: 'var(--bad)' }[r[0]] || 'var(--neutral)';
    g += `<rect x="${(sx(i) + .4).toFixed(1)}" y="${(y0 + strip - h).toFixed(1)}" width="${Math.max(1, bw - .8).toFixed(2)}" height="${h.toFixed(1)}" rx="${bw > 4 ? 1.5 : 0}" fill="${col}"><title>Game ${r[2]}: ${r[0] === 'A' || r[0] === 'B' ? r[0] + ' won' : r[0]}, ${r[1]} turns</title></rect>`;
    if (r[0] === 'crash') g += `<text x="${sx(i) + bw / 2}" y="${y0 - 3}" text-anchor="middle" style="fill:var(--bad)" font-weight="900">✕</text>`; });
  for (let i = 0; i < S.running; i++) g += `<rect x="${sx(fin + i) + .4}" y="${y0 + strip - 4}" width="${Math.max(1, bw - .8)}" height="4" fill="var(--good)"/>`;
  if (big) { for (const v of tick(0, n, 4)) g += `<text x="${sx(v)}" y="${H - 6}" text-anchor="${v ? (v === n ? 'end' : 'middle') : 'start'}">${v ? v : 'games'}</text>`;
    g += `<text x="${L - 7}" y="${y0 + 10}" text-anchor="end">40</text><text x="${L - 7}" y="${y0 + strip}" text-anchor="end">turns</text>`; }
  el.innerHTML = g + '</svg>';
};
C.len = (el, W, H, big) => {
  if (!S.hist) return;
  const L = 6, R = 6, T = big ? 26 : 18, B = big ? 26 : 20, mid = (T + H - B) / 2, half = (H - B - T) / 2 - 2, bins = S.hist, mx = Math.max(...bins.flatMap(b => [b[1], b[2]])), bw = (W - L - R) / bins.length;
  let g = '<svg role="img" aria-label="Finished games by length: A wins above the line, B wins below">';
  bins.forEach((b, i) => { const x = L + i * bw + 1.5, w = bw - 3;
    if (b[1]) g += `<rect x="${x}" y="${mid - b[1] / mx * half}" width="${w}" height="${b[1] / mx * half}" rx="2" fill="var(--a)"><title>${b[0]}–${b[0] + 1} turns: ${b[1]} A wins</title></rect>`;
    if (b[2]) g += `<rect x="${x}" y="${mid + 1}" width="${w}" height="${b[2] / mx * half}" rx="2" fill="var(--b)"><title>${b[0]}–${b[0] + 1} turns: ${b[2]} B wins</title></rect>`;
    if (b[0] % (W < 420 ? 12 : big ? 4 : 8) === 4) g += `<text x="${x + w / 2}" y="${H - 4}" text-anchor="middle">${b[0]}</text>`; });
  g += `<line class="zero" x1="${L}" x2="${W - R}" y1="${mid + .5}" y2="${mid + .5}"/>`;
  g += `<text x="${W - R}" y="${T - 6}" text-anchor="end" style="fill:var(--a)" font-weight="700">A · median ${S.medA}</text>`;
  g += `<text x="${W - R}" y="${H - B - 2}" text-anchor="end" style="fill:var(--b)" font-weight="700">B · median ${S.medB}</text>`;
  if (big) g += `<text x="${L}" y="${H - 4}">turns</text>`;
  el.innerHTML = g + '</svg>';
};
C.pace = (el, W, H, big) => {
  if (!S.rate) return;
  const L = big ? 38 : 30, R = 6, T = 18, B = big ? 26 : 20, P = S.rate, xm = P[P.length - 1][0], yt = tick(0, Math.max(...P.map(p => p[1])) * 1.05, big ? 4 : 2), ym = yt[yt.length - 1];
  const sx = x => L + x / xm * (W - L - R), sy = y => H - B - y / ym * (H - T - B);
  let d = `M${sx(0)},${sy(0)}`, px = 0; for (const [x, y] of P) { d += ` L${sx(px)},${sy(y)} L${sx(x)},${sy(y)}`; px = x; }
  let g = '<svg role="img" aria-label="Games finished per second over the run">';
  for (const v of yt) g += `<line class="rule" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 7}" y="${sy(v) + 4}" text-anchor="end">${v}</text>`;
  g += `<path d="${d} L${sx(xm)},${sy(0)} Z" fill="var(--gold)" fill-opacity=".22"/><path d="${d}" fill="none" stroke="var(--gold)" stroke-width="2.2" stroke-linejoin="round"/>`;
  g += `<line x1="${L}" x2="${W - R}" y1="${sy(S.mean)}" y2="${sy(S.mean)}" stroke="var(--ink)" stroke-dasharray="4 4"/><text x="${W - R}" y="${sy(S.mean) - 7}" text-anchor="end" style="fill:var(--ink)" font-weight="700">mean ${S.mean.toFixed(2)}</text>`;
  const step = xm / 60 > (big ? 8 : 3) ? 120 : 60;
  for (let x = 0; x <= xm; x += step) g += `<text x="${sx(x)}" y="${H - 4}" text-anchor="${x ? 'middle' : 'start'}">${x / 60} min</text>`;
  el.innerHTML = g + '</svg>';
};
C.spark = (el, W, H) => { const s = JSON.parse(el.dataset.s), n = s.length, sx = i => 4 + i / (n - 1) * (W - 8), sy = v => 6 + (1 - v / 20) * (H - 12);
  const pl = k => s.map((p, i) => `${sx(i).toFixed(1)},${sy(p[k]).toFixed(1)}`).join(' ');
  el.innerHTML = `<svg aria-hidden="true"><polyline points="${pl(0)}" fill="none" stroke="var(--a)" stroke-width="2.4" stroke-linejoin="round"/><polyline points="${pl(1)}" fill="none" stroke="var(--b)" stroke-width="2.4" stroke-linejoin="round"/></svg>`; };
// HTML charts (rows of tracks) are copied into the dialog as they are.
const mount = (el, fn, big) => { const ro = new ResizeObserver(() => fn(el, el.clientWidth, el.clientHeight, big)); ro.observe(el); return ro; };
document.querySelectorAll('[data-draw]').forEach(el => mount(el, C[el.dataset.draw], false));
const dlg = document.getElementById('zoom'), zb = document.getElementById('zb');
let zro = null;
document.querySelectorAll('.chart').forEach(tile => {
  const open = () => { document.getElementById('zt').textContent = tile.dataset.title; document.getElementById('zk').innerHTML = tile.querySelector('.key')?.innerHTML || '';
    const p = tile.querySelector('.plot'); zb.innerHTML = ''; zb.style.height = '';
    if (p.dataset.draw) { dlg.showModal(); zro = mount(zb, C[p.dataset.draw], true); } else { zb.innerHTML = p.innerHTML; zb.style.height = 'auto'; dlg.showModal(); } };
  tile.addEventListener('click', e => { if (!e.target.closest('a')) open(); });
  tile.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
});
dlg?.querySelector('.close').addEventListener('click', () => dlg.close());
dlg?.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
dlg?.addEventListener('close', () => { zro?.disconnect(); zro = null; });
}
"""


def chart_tile(name, title, plot, cls="", key="", tall=False, draw=True):
    attr = f'data-draw="{name}"' if draw else ""
    return (
        f'<figure class="tile chart {cls}" tabindex="0" role="button" aria-label="{esc(title)}, open larger" data-title="{esc(title)}" style="margin:0">'
        f'<div class="t"><h2>{esc(title)}</h2>{f"<span class=key>{key}</span>" if key else ""}<span class="zoom" aria-hidden="true">⤢</span></div>'
        f'<div class="plot{" tall" if tall else ""}" {attr}>{plot}</div></figure>'
    )


def ring(parts, size=150, stroke=14):
    import math

    r = (size - stroke) / 2
    c = 2 * math.pi * r
    tot = sum(v for _, v in parts)
    out, off = (
        [
            f'<svg viewBox="0 0 {size} {size}" aria-hidden="true"><circle cx="{size / 2}" cy="{size / 2}" r="{r}" fill="none" stroke="var(--sunk)" stroke-width="{stroke}"/>'
        ],
        0,
    )
    for col, v in parts:
        if v:
            ln = v / tot * c
            out.append(
                f'<circle cx="{size / 2}" cy="{size / 2}" r="{r}" fill="none" stroke="{col}" stroke-width="{stroke}" stroke-linecap="butt" '
                f'stroke-dasharray="{max(0.1, ln - 1.5):.2f} {c:.2f}" stroke-dashoffset="{-off:.2f}"/>'
            )
            off += ln
    return "".join(out) + "</svg>"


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
    rg = ring(
        [
            ("var(--a)", C["A"]),
            ("var(--b)", C["B"]),
            ("var(--neutral)", C["timeout"] + C["draw"]),
            ("var(--bad)", C["crash"]),
            ("var(--good)", C["running"]),
            ("transparent", C["queued"]),
        ]
    )
    score = (
        f'<div class="tile w2 h2 score"><div class="seat a"><span class="who"><i class="dot" style="background:var(--a)"></i>A</span>'
        f'<span class="deck">{esc(D.DECK_A)}</span><span class="w">{C["A"]}</span><span class="p">{D.PCT_A:.0f}%</span></div>'
        f'<div class="ringbox">{rg}<div class="c"><b class="num">{C["done"]}</b><span>of {D.TOTAL}</span></div></div>'
        f'<div class="seat b"><span class="who">B<i class="dot" style="background:var(--b)"></i></span>'
        f'<span class="deck">{esc(D.DECK_B)}</span><span class="w">{C["B"]}</span><span class="p">{D.PCT_B:.0f}%</span></div></div>'
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    side = (
        f'<div class="tile" title="{D.RATE_ALL:.2f} games a second"><div class="k">Left</div><div class="v">{round(D.ETA / 60)}<small> min</small></div></div>'
        f'<div class="tile" title="{C["timeout"]} timeout, {C["draw"]} draws"><div class="k">Running</div><div class="v">{C["running"]}<small> · {C["queued"]} queued</small></div></div>'
        f'<div class="tile crash w2" title="{esc(crash["error"])} · {crash["file"]}, seed {crash["seed"]}"><div class="t"><span class="x" aria-hidden="true">✕</span><h2>Game {crash["game"]} crashed on turn {crash["turns"]}</h2>'
        f'<a class="aside" href="#">Open</a></div><code>{esc(crash["error"].split()[0])}</code></div>'
    )
    cards = "".join(
        f'<a class="card" href="#" title="seed {g["seed"]}, {g["file"]}"><div class="tb"><span>Game {g["game"]}</span><span class="turn">T{g["turn"]}</span></div>'
        f'<div class="art" data-draw="spark" data-s="{esc(json.dumps([[20, 20]] + [list(p) for p in g["series"]]))}"></div>'
        f'<div class="pt"><span class="a">{g["life"][0]}</span><small>life</small><span class="b">{g["life"][1]}</span></div></a>'
        for g in D.games
        if g["state"] == "running"
    )
    lib = []
    for g in D.games:
        k = {"queued": "Q", "running": "R", "crashed": "X"}.get(g["state"]) or {"A": "A", "B": "B"}.get(
            g["result"], "O"
        )
        t = f"Game {g['game']} ({g['file']}): " + (
            {"Q": "queued", "R": "running", "X": "crashed"}.get(k) or f"{g['result']}, {g['turns']} turns"
        )
        lib.append(f'<a class="{k}" href="#" title="{esc(t)}" aria-label="{esc(t)}"></a>')
    key = "".join(
        f'<span><i style="background:{c}"></i>{t}</span>'
        for c, t in (
            ("var(--a)", "A"),
            ("var(--b)", "B"),
            ("var(--neutral)", "Other"),
            ("var(--bad)", "Crash"),
            ("var(--good)", "Running"),
        )
    )
    files = "".join(
        f'<tr><td><code>{r["file"]}</code></td><td class="num">{r["seeds"]}</td><td class="r num">{r["done"]} / {r["total"]}</td><td class="r num">{r["kb"]} KB</td></tr>'
        for r in D.JVM_ROWS
    )
    leader = D.DECK_B if C["B"] > C["A"] else D.DECK_A
    body = (
        top("runs", True) + '<main class="wrap">'
        f'<div class="head"><div class="crumb"><a href="#">Runs</a> / <code>{D.RUN_ID}</code></div><h1>{esc(leader)} leads</h1><span class="chip live">Live</span></div>'
        f'<div class="bento">{score}{side}</div>'
        f'<div class="t" style="display:flex;align-items:center;margin:26px 0 12px"><h2>Running</h2></div><div class="hand">{cards}</div>'
        '<div class="bento" style="margin-top:26px">'
        + chart_tile("lead", "Lead", "", "w2", key, tall=True)
        + chart_tile("len", "Game length", "", tall=True)
        + chart_tile("pace", "Pace", "", tall=True)
        + f'<div class="tile w4"><div class="t"><h2>Every game</h2><span class="key" style="margin-left:auto">{key}</span></div><div class="library">{"".join(lib)}</div></div>'
        + f'<details class="tile w4"><summary>Event files</summary><div class="scroll"><table><tr><th>File</th><th>Seeds</th><th class="r">Games</th><th class="r">Size</th></tr>{files}</table></div></details>'
        '</div><div style="height:56px"></div></main>'
        + DIALOG
        + f'<script type="application/json" id="data">{json.dumps(payload)}</script><script>{JS}</script>'
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1e", LABEL, FILES, FILES[1][1]) + body)


SHORT = {
    "AC-1": "Mockups",
    "AC-2": "Match mockups",
    "AC-3": "Routes",
    "AC-4": "Nothing external",
    "AC-5": "Contrast",
    "AC-6": "Mockup route",
    "AC-7": "Tests",
    "AC-8": "AGENTS.md",
    "AC-9": "Protected files",
}


def status():
    K = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}
    bar = "".join(
        f'<a class="{K[s][0]}" href="#" title="{i} {SHORT[i]}: {esc(t)} ({(s + ", " + w) if s else "no entry yet"})"><i aria-hidden="true">{K[s][1]}</i>{i[3:]}</a>'
        for i, t, s, w in D.ACS
    )
    card = (
        f'<div class="tile w2 h2" style="padding:0;background:none;box-shadow:none"><div class="taskcard" style="height:100%">'
        f'<div class="tb" title="{esc(D.TASK["goal"])}"><span>UI polish</span>{PIPS}</div>'
        f'<div class="body"><div class="k">Acceptance criteria</div><div class="bar9">{bar}</div></div>'
        f'<div class="ptl"><span class="k">standard · in progress</span><b class="num">{n["PASS"]}/9</b></div></div></div>'
    )

    def fact(cls, sym, k, v, t=""):
        return f'<div class="tile fact"{f" title={chr(34)}{t}{chr(34)}" if t else ""}><span class="orb {cls}" aria-hidden="true">{sym}</span><div><div class="k">{k}</div><div class="v">{v}</div></div></div>'

    facts = (
        fact("good", "✓", "Determinism", "Pass", "10 of 10 seeds identical")
        + fact("good", "✓", "Build", "Ready", "jar and 4 Forge modules")
        + fact("none", "–", "Review", "None")
        + fact("warn", "!", "Uncommitted", "3")
    )
    xm = 1.4

    def pos(v):
        return f"{v / xm * 100:.1f}%"

    tp = "".join(
        f'<span>{lab}</span><div class="track" title="first 10 games {a}, after {b} games/s"><span class="s" style="left:{pos(a)};width:calc({pos(b)} - {pos(a)})"></span>'
        f'<span class="p lo" style="left:{pos(a)}"></span><span class="p hi" style="left:{pos(b)}"></span></div><span class="val">{b:.2f}</span>'
        for lab, a, b in (("1 thread", 0.385, 1.006), ("4 threads", 0.416, 1.263))
    )
    tp = f'<div class="rows">{tp}</div>'
    cl = "".join(
        f'<span>{lab.split(" · ")[1]}</span><div class="track" title="median {m}, p90 {p}, max {x} ms"><span class="s" style="left:{m / 60 * 100:.1f}%;width:{(p - m) / 60 * 100:.1f}%"></span>'
        f'<span class="p hi" style="left:{m / 60 * 100:.1f}%"></span><span class="p lo" style="left:{p / 60 * 100:.1f}%"></span></div><span class="val">{m:g} ms</span>'
        for lab, m, mean, p, x in D.CLONE
    )
    cl = f'<div class="rows">{cl}</div>'
    ringi = "background:var(--surface);box-shadow:inset 0 0 0 2px var(--a);border-radius:50%"
    com = "".join(
        f'<li><code>{h}</code><span>{esc(s)}</span><span class="d">{d[5:]}</span></li>' for h, d, s in D.COMMITS[:5]
    )
    dec = "".join(
        f'<li><code>{i}</code><span>{esc(t)}</span><span class="d ok">✓</span></li>' for i, t, s in D.DECISIONS
    )
    body = (
        top("status", False) + '<main class="wrap">'
        '<div class="head"><div class="crumb"><code>ui-polish</code></div><h1>Project status</h1></div>'
        f'<div class="bento">{card}{facts}</div><div class="bento" style="margin-top:14px">'
        + chart_tile(
            "tp",
            "Throughput",
            tp,
            "w2",
            f'<span><i style="{ringi}"></i>First 10</span><span><i style="background:var(--a);border-radius:50%"></i>After</span>',
            draw=False,
        )
        + chart_tile(
            "cl",
            "Clone time",
            cl,
            "w2",
            f'<span><i style="background:var(--a);border-radius:50%"></i>Median</span><span><i style="{ringi}"></i>p90</span>',
            draw=False,
        )
        + f'<div class="tile w2"><div class="t"><h2>Commits</h2></div><ul class="list">{com}</ul></div>'
        + f'<div class="tile w2"><div class="t"><h2>Decisions</h2></div><ul class="list">{dec}</ul></div>'
        '</div><div style="height:56px"></div></main>'
        + DIALOG
        + f'<script type="application/json" id="data">{{}}</script><script>{JS}</script>'
    )
    return doc("brewbot status", CSS, banner("round 1e", LABEL, FILES, FILES[0][1]) + body)
