# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direction E2: "Match report", refined. White (or night) ground, fine rules, finding-first headings,
one large picture per page drawn at real pixel size, seat colours from the mana palette (blue A, violet B)."""

import json
import statistics

from common import esc, themed, banner, doc
import data as D

LABEL = 'Direction E2 — "Match report", refined'
FILES = [("/status", "r1c-e2-report-status.html"), ("batch view (live)", "r1c-e2-report-batch.html")]

CSS = (
    """
/* VOICE work: a live sports-desk report on a simulation batch
   IDEA the broadcast "worm": the lead swinging game by game, with every result stamped beneath it
   PICTURE lead chart + results strip sharing one axis of games played, full width
   COLOUR white or night ground, ink, blue seat A, violet seat B, red only for crashes
   TYPE system sans, four sizes (40 / 20 / 16 / 13), tabular figures
   LAYOUT finding as title, a row of five figures, then the picture across the full width; phone stacks */
"""
    + themed(
        "--bg:#ffffff; --ink:#111318; --muted:#596070; --rule:#e3e5e9; --rule2:#c9cdd4; --tint:#f4f5f7;"
        "--a:#1f5fd6; --b:#7d3db5; --bad:#cc2a24; --good:#167a3a; --warn:#946200; --neutral:#7d838e; --track:#eceef1;",
        "--bg:#0e1116; --ink:#eef0f3; --muted:#a3a9b4; --rule:#252a32; --rule2:#39404a; --tint:#161a21;"
        "--a:#6b9fff; --b:#c08af0; --bad:#ff6b62; --good:#4cc274; --warn:#e8b54a; --neutral:#7f8691; --track:#1c2129;",
    )
    + """
* { box-sizing:border-box; min-width:0; }
body { margin:0; background:var(--bg); color:var(--ink); font:16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
  -webkit-font-smoothing:antialiased; overflow-x:clip; }
a { color:var(--a); text-decoration:none; } a:hover { text-decoration:underline; text-underline-offset:3px; }
code { font:13px ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.num, td, .fig b { font-variant-numeric:tabular-nums; }
.wrap { max-width:1240px; margin:0 auto; padding-left:max(4vw,16px); padding-right:max(4vw,16px); }
/* top bar */
.top { border-bottom:1px solid var(--rule); background:var(--bg); }
.top .wrap { display:flex; align-items:center; gap:28px; height:56px; }
.mark { display:flex; align-items:center; gap:10px; color:var(--ink); font-weight:750; font-size:17px; letter-spacing:-.02em; }
.mark:hover { text-decoration:none; }
.mark svg { width:22px; height:22px; flex:none; }
.top nav { display:flex; gap:22px; height:100%; }
.top nav a { display:flex; align-items:center; color:var(--muted); font-size:15px; font-weight:550; border-bottom:2px solid transparent; margin-bottom:-1px; }
.top nav a:hover { color:var(--ink); text-decoration:none; }
.top nav a.on { color:var(--ink); border-bottom-color:var(--ink); }
.live { margin-left:auto; display:flex; align-items:center; gap:8px; font-size:13px; color:var(--muted); white-space:nowrap; }
.live i { width:8px; height:8px; border-radius:50%; background:var(--good); }
@media (prefers-reduced-motion:no-preference) { .live i { animation:beat 2s ease-in-out infinite; } }
@keyframes beat { 50% { opacity:.35; } }
/* heading */
.head { padding-top:30px; display:grid; grid-template-columns:minmax(0,1fr) auto; gap:8px 24px; align-items:end; }
.crumb { font-size:13px; color:var(--muted); grid-column:1 / -1; }
.crumb a { color:var(--muted); }
h1 { font-size:clamp(28px, 4vw, 40px); line-height:1.08; letter-spacing:-.025em; font-weight:760; margin:0; }
.lede { grid-column:1 / -1; margin:6px 0 0; color:var(--muted); max-width:72ch; }
.lede b { color:var(--ink); font-weight:600; }
/* figure row */
.figs { display:grid; grid-template-columns:repeat(5, minmax(0,1fr)); margin:26px 0 0; border-top:1px solid var(--ink); }
.fig { padding:12px 18px 14px 0; border-right:1px solid var(--rule); }
.fig + .fig { padding-left:18px; }
.fig:last-child { border-right:0; }
.fig span { display:block; font-size:13px; color:var(--muted); }
.fig b { display:block; font-size:28px; line-height:1.15; font-weight:700; letter-spacing:-.02em; margin-top:2px; white-space:nowrap; }
.fig b small { font-size:16px; font-weight:500; color:var(--muted); letter-spacing:0; }
.fig em { display:block; font-style:normal; font-size:13px; color:var(--muted); margin-top:2px; }
.fig.bad b { color:var(--bad); }
.meter { display:flex; height:6px; margin-top:8px; background:var(--track); border-radius:3px; overflow:hidden; gap:1px; }
.meter i { display:block; }
/* sections */
section { padding:34px 0 8px; }
.sh { display:flex; align-items:baseline; gap:16px; flex-wrap:wrap; border-top:1px solid var(--rule2); padding-top:14px; margin-bottom:14px; }
h2 { font-size:20px; letter-spacing:-.015em; font-weight:700; margin:0; }
.sh p { margin:0; color:var(--muted); font-size:13px; }
.sh .right { margin-left:auto; }
.key { display:flex; flex-wrap:wrap; gap:4px 18px; font-size:13px; color:var(--muted); }
.key span { display:inline-flex; align-items:center; gap:7px; }
.key i { width:10px; height:10px; border-radius:2px; display:inline-block; }
/* charts drawn at pixel size */
.pic { position:relative; height:360px; }
.pic > svg, .chart > svg { position:absolute; inset:0; width:100%; height:100%; overflow:visible; }
.chart { position:relative; height:230px; }
svg text { font:13px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; fill:var(--muted); font-variant-numeric:tabular-nums;
  paint-order:stroke; stroke:var(--bg); stroke-width:4px; stroke-linejoin:round; }
svg text.strong { fill:var(--ink); font-weight:650; }
svg .rule { stroke:var(--rule); } svg .zero { stroke:var(--ink); stroke-width:1; }
/* crash line */
.crash { display:flex; flex-wrap:wrap; align-items:baseline; gap:4px 14px; padding:12px 0; margin-top:18px; border-top:2px solid var(--bad); border-bottom:1px solid var(--rule); }
.crash b { color:var(--bad); font-weight:700; } .crash code { color:var(--ink); } .crash a { margin-left:auto; white-space:nowrap; }
/* running games */
.rows { display:grid; }
.run { display:grid; grid-template-columns:minmax(120px, 1.1fr) 54px minmax(140px, 3fr) 54px minmax(110px, 1fr); gap:18px; align-items:center;
  padding:10px 0; border-bottom:1px solid var(--rule); color:var(--ink); }
.run:hover { background:var(--tint); text-decoration:none; }
.run .g b { font-weight:650; } .run .g span { display:block; font-size:13px; color:var(--muted); }
.run .l { font-size:28px; font-weight:700; letter-spacing:-.02em; text-align:center; line-height:1; font-variant-numeric:tabular-nums; }
.run .l.a { color:var(--a); } .run .l.b { color:var(--b); }
.run .sp { position:relative; height:44px; }
.run .t { text-align:right; font-size:13px; color:var(--muted); } .run .t b { display:block; font-size:16px; color:var(--ink); font-weight:650; }
.cols { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:0 48px; }
details { border-top:1px solid var(--rule2); margin-top:34px; }
summary { cursor:pointer; padding:14px 0; font-size:15px; font-weight:600; list-style:none; display:flex; gap:10px; align-items:baseline; }
summary::-webkit-details-marker { display:none; }
summary::before { content:"+"; width:14px; color:var(--muted); font-weight:500; }
details[open] summary::before { content:"−"; }
summary span { font-weight:400; color:var(--muted); font-size:13px; }
.scroll { overflow-x:auto; }
table { width:100%; border-collapse:collapse; font-size:14px; }
th, td { text-align:left; padding:8px 16px 8px 0; border-bottom:1px solid var(--rule); white-space:nowrap; }
th { font-weight:550; color:var(--muted); font-size:13px; } .r { text-align:right; }
/* status: criteria line */
.stations { display:grid; grid-template-columns:repeat(9, minmax(0,1fr)); margin-top:8px; }
.st { position:relative; padding:0 8px 0 0; color:var(--ink); }
.st::before { content:""; position:absolute; left:0; right:0; top:13px; height:4px; background:var(--rule2); }
.st:first-child::before { left:14px; } .st:last-child::before { right:calc(100% - 14px); }
.st .dot { position:relative; width:30px; height:30px; border-radius:50%; display:grid; place-items:center; font-size:14px; font-weight:800; color:#fff;
  background:var(--bg); box-shadow:inset 0 0 0 3px var(--rule2); }
.st.good .dot, .st.bad .dot, .st.warn .dot { color:var(--bg); }
.st.good .dot { background:var(--good); box-shadow:none; } .st.bad .dot { background:var(--bad); box-shadow:none; }
.st.warn .dot { background:var(--warn); box-shadow:none; } .st.none .dot { color:var(--muted); box-shadow:inset 0 0 0 3px var(--muted); }
.st .id { display:block; margin-top:10px; font-size:13px; color:var(--muted); font-variant-numeric:tabular-nums; }
.st .nm { display:block; font-size:15px; font-weight:650; line-height:1.25; letter-spacing:-.01em; }
.st .by { display:block; font-size:13px; margin-top:3px; color:var(--muted); }
.st.good .by { color:var(--good); } .st.bad .by { color:var(--bad); } .st.warn .by { color:var(--warn); }
/* dumbbells and ranges as HTML rows */
.dumb { display:grid; grid-template-columns:minmax(90px, max-content) minmax(0,1fr) max-content; gap:14px 16px; align-items:center; font-size:14px; }
.dumb .tr { position:relative; height:28px; }
.dumb .tr::before { content:""; position:absolute; left:0; right:0; top:13px; height:1px; background:var(--rule); }
.dumb .seg { position:absolute; top:12px; height:4px; background:var(--a); opacity:.35; border-radius:2px; }
.dumb .p { position:absolute; top:7px; width:14px; height:14px; margin-left:-7px; border-radius:50%; }
.dumb .p.lo { background:var(--bg); box-shadow:inset 0 0 0 3px var(--a); } .dumb .p.hi { background:var(--a); }
.dumb .p.ov { width:3px; height:20px; top:4px; margin-left:-1.5px; border-radius:1px; background:var(--ink); }
.dumb .v { text-align:right; white-space:nowrap; } .dumb .v b { font-weight:650; }
.axis { display:grid; grid-template-columns:minmax(90px, max-content) minmax(0,1fr) max-content; gap:0 16px; font-size:13px; color:var(--muted); margin-top:4px; }
.axis div { display:flex; justify-content:space-between; }
.list { list-style:none; margin:0; padding:0; }
.list li { display:grid; grid-template-columns:max-content minmax(0,1fr) max-content; gap:16px; padding:9px 0; border-bottom:1px solid var(--rule); font-size:15px; align-items:baseline; }
.list li code, .list li .d { color:var(--muted); } .list li .d { font-size:13px; white-space:nowrap; }
.ok { color:var(--good); } .no { color:var(--bad); } .wn { color:var(--warn); }
.foot { margin:40px 0 0; padding:16px 0 48px; border-top:1px solid var(--rule); font-size:13px; color:var(--muted); }
@media (max-width:900px) { .figs { grid-template-columns:repeat(3, minmax(0,1fr)); } .fig:nth-child(3) { border-right:0; }
  .fig:nth-child(4) { padding-left:0; } .fig:nth-child(n+4) { border-top:1px solid var(--rule); } .cols { grid-template-columns:minmax(0,1fr); }
  .stations { grid-template-columns:minmax(0,1fr); gap:0; } .st { display:grid; grid-template-columns:30px minmax(0,1fr); gap:0 14px; padding:0 0 14px; }
  .st::before { left:13px !important; right:auto !important; width:4px; height:auto; top:0; bottom:0; }
  .st:first-child::before { top:14px; } .st:last-child::before { bottom:calc(100% - 14px); }
  .st .id { margin-top:0; grid-column:2; grid-row:1; } .st .nm, .st .by { grid-column:2; } .st .dot { grid-row:1 / span 3; } }
@media (max-width:600px) { .head { grid-template-columns:minmax(0,1fr); } .figs { grid-template-columns:repeat(2, minmax(0,1fr)); }
  .fig, .fig + .fig { padding:10px 10px 12px 0; border-right:0; border-top:1px solid var(--rule); } .fig:nth-child(even) { padding-left:12px; border-left:1px solid var(--rule); }
  .fig b { font-size:24px; } .pic { height:300px; } .top nav { gap:16px; } .mark span { display:none; }
  .run { grid-template-columns:minmax(0,1fr) 44px 44px; gap:10px; } .run .sp, .run .t { display:none; } .run .l { font-size:24px; }
  .list li { grid-template-columns:max-content minmax(0,1fr); } .list li .d { display:none; } .crash a { margin-left:0; } }
"""
)

MARK = (
    '<svg viewBox="0 0 22 22" aria-hidden="true"><rect x="1" y="3" width="11" height="16" rx="2" fill="var(--a)" transform="rotate(-8 6.5 11)"/>'
    '<rect x="10" y="3" width="11" height="16" rx="2" fill="var(--b)" transform="rotate(8 15.5 11)"/></svg>'
)


def top(active, live):
    nav = "".join(
        f'<a href="#"{" class=on" if k == active else ""}>{t}</a>' for k, t in (("runs", "Runs"), ("status", "Status"))
    )
    right = (
        '<span class="live"><i></i>Live, updated 12:04:31</span>'
        if live
        else '<span class="live">Generated at 12:04:31</span>'
    )
    return f'<header class="top"><div class="wrap"><a class="mark" href="#">{MARK}<span>brewbot</span></a><nav>{nav}</nav>{right}</div></header>'


BATCH_JS = r"""
{
const S = JSON.parse(document.getElementById('data').textContent);
const css = n => `var(--${n})`;
const tick = (lo, hi, n) => { const r = (hi - lo) / n, m = 10 ** Math.floor(Math.log10(r)); const s = [1, 2, 5, 10].map(k => k * m).find(k => (hi - lo) / k <= n); const o = []; const top = Math.ceil(hi / s - 1e-9) * s; for (let v = Math.floor(lo / s + 1e-9) * s; v <= top + 1e-9; v += s) o.push(+v.toFixed(6)); return o; };
function mount(el, draw){ const ro = new ResizeObserver(() => draw(el.clientWidth, el.clientHeight)); ro.observe(el); }

// The picture: the lead in wins as games finish, and every result as a bar beneath it on the same axis.
mount(document.getElementById('worm'), (W, H) => {
  const el = document.getElementById('worm'), narrow = W < 560;
  const L = 34, R = narrow ? 12 : 70, T = 16, strip = Math.round(H * .26), gap = 26, B = 24;
  const wormH = H - T - strip - gap - B, n = S.total, fin = S.order.length;
  let y = 0; const pts = [[0, 0]]; S.order.forEach((g, i) => { y += g[0] === 'A' ? 1 : g[0] === 'B' ? -1 : 0; pts.push([i + 1, y]); });
  const lim = Math.max(6, Math.ceil((Math.max(...pts.map(p => Math.abs(p[1]))) + 1) / 2) * 2);
  const sx = i => L + i / n * (W - L - R), sy = v => T + (lim - v) / (2 * lim) * wormH;
  const line = pts.map(p => `${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(' L');
  let g = `<svg role="img" aria-label="Lead in wins after each finished game, and each game's result and length">`;
  g += `<defs><clipPath id="cu"><rect x="0" y="0" width="${W}" height="${sy(0)}"/></clipPath><clipPath id="cd"><rect x="0" y="${sy(0)}" width="${W}" height="${H}"/></clipPath>
        <pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="5" fill="var(--track)"/><rect width="2" height="5" fill="var(--neutral)"/></pattern></defs>`;
  g += `<rect x="${sx(fin)}" y="${T}" width="${sx(n) - sx(fin)}" height="${H - T - B}" fill="var(--tint)"/>`;
  for (const v of tick(-lim, lim, 4)) if (v) g += `<line class="rule" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 8}" y="${sy(v) + 4}" text-anchor="end">${Math.abs(v)}</text>`;
  const area = `M${sx(0)},${sy(0)} L${line} L${sx(fin)},${sy(0)} Z`;
  g += `<path d="${area}" fill="var(--a)" fill-opacity=".16" clip-path="url(#cu)"/><path d="${area}" fill="var(--b)" fill-opacity=".16" clip-path="url(#cd)"/>`;
  g += `<line class="zero" x1="${L}" x2="${W - R}" y1="${sy(0)}" y2="${sy(0)}"/>`;
  g += `<path d="M${line}" fill="none" stroke="var(--ink)" stroke-width="2.2" stroke-linejoin="round"/>`;
  g += `<text x="${L + 8}" y="${sy(lim) + 14}" style="fill:var(--a)" font-weight="650">${S.deckA} ahead</text>`;
  g += `<text x="${L + 8}" y="${sy(-lim) - 6}" style="fill:var(--b)" font-weight="650">${S.deckB} ahead</text>`;
  const last = pts[pts.length - 1], lead = last[1];
  g += `<circle cx="${sx(fin)}" cy="${sy(lead)}" r="5" fill="${lead >= 0 ? css('a') : css('b')}" stroke="var(--bg)" stroke-width="2"/>`;
  if (!narrow) g += `<text class="strong" x="${sx(fin) + 10}" y="${sy(lead) + 5}">${lead > 0 ? 'A' : lead < 0 ? 'B' : 'Level'}${lead ? ' +' + Math.abs(lead) : ''}</text>`;
  if (W - R - sx(fin) > 120) g += `<text x="${(sx(fin) + sx(n)) / 2}" y="${T + 18}" text-anchor="middle">${n - fin} still to play</text>`;
  // results strip
  const y0 = T + wormH + gap, bw = (W - L - R) / n, sh = v => Math.min(v, 40) / 40 * strip;
  g += `<text x="${L - 8}" y="${y0 + 10}" text-anchor="end">40</text><text x="${L - 8}" y="${y0 + strip}" text-anchor="end">0</text>`;
  g += `<text x="${L}" y="${y0 - 8}">Turns per game</text>`;
  S.order.forEach((r, i) => {
    const x = sx(i) + .5, h = r[0] === 'timeout' ? strip : Math.max(2, sh(r[1])), col = { A: css('a'), B: css('b'), crash: css('bad') }[r[0]] || css('neutral');
    g += `<rect x="${x.toFixed(1)}" y="${(y0 + strip - h).toFixed(1)}" width="${Math.max(1, bw - 1).toFixed(1)}" height="${h.toFixed(1)}" fill="${r[0] === 'timeout' ? 'url(#hatch)' : col}"><title>Game ${r[2]} (${r[4]}), seed ${r[3]}: ${r[0] === 'A' || r[0] === 'B' ? r[0] + ' won' : r[0]} in ${r[1]} turns</title></rect>`;
    if (r[0] === 'crash') g += `<line x1="${x + bw / 2}" x2="${x + bw / 2}" y1="${T}" y2="${y0 + strip}" stroke="var(--bad)" stroke-dasharray="3 3"/>
      <text x="${x + bw / 2 + 6}" y="${y0 - 8}" style="fill:var(--bad)" font-weight="650">Crash, game ${r[2]}</text>`;
  });
  for (let i = 0; i < S.running; i++) g += `<rect x="${sx(fin + i) + .5}" y="${y0 + strip - 4}" width="${Math.max(1, bw - 1)}" height="4" fill="var(--good)"/>`;
  g += `<line class="rule" x1="${L}" x2="${W - R}" y1="${y0 + strip + .5}" y2="${y0 + strip + .5}"/>`;
  for (const v of tick(0, n, narrow ? 2 : 4)) g += `<text x="${sx(v)}" y="${H - 4}" text-anchor="${v === 0 ? 'start' : v === n ? 'end' : 'middle'}">${v === 0 ? 'Game 1 to finish' : v}</text>`;
  el.innerHTML = g + '</svg>';
});

// Game length: A and B wins mirrored around one axis of turns, so the two shapes compare directly.
mount(document.getElementById('len'), (W, H) => {
  const el = document.getElementById('len'), L = 8, R = 8, T = 22, B = 24, mid = (H - B + T) / 2, half = (H - B - T) / 2 - 4;
  const bins = S.hist, mx = Math.max(...bins.flatMap(b => [b[1], b[2]])), bw = (W - L - R) / bins.length;
  let g = `<svg role="img" aria-label="Finished games by length, A wins above the axis and B wins below">`;
  bins.forEach((b, i) => { const x = L + i * bw + 1.5, w = bw - 3;
    if (b[1]) g += `<rect x="${x}" y="${mid - b[1] / mx * half}" width="${w}" height="${b[1] / mx * half}" fill="var(--a)" rx="1"><title>${b[0]}–${b[0] + 1} turns: ${b[1]} A wins</title></rect>`;
    if (b[2]) g += `<rect x="${x}" y="${mid + 1}" width="${w}" height="${b[2] / mx * half}" fill="var(--b)" rx="1"><title>${b[0]}–${b[0] + 1} turns: ${b[2]} B wins</title></rect>`;
    if (b[0] % (W < 420 ? 8 : 4) === 0) g += `<text x="${x + w / 2}" y="${H - 4}" text-anchor="middle">${b[0]}</text>`; });
  g += `<line class="zero" x1="${L}" x2="${W - R}" y1="${mid + .5}" y2="${mid + .5}"/>`;
  g += `<text x="${W - R}" y="${T - 6}" text-anchor="end" style="fill:var(--a)" font-weight="650">${S.deckA} wins, median ${S.medA} turns</text>`;
  g += `<text x="${W - R}" y="${H - B - 4}" text-anchor="end" style="fill:var(--b)" font-weight="650">${S.deckB} wins, median ${S.medB} turns</text>`;
  el.innerHTML = g + '</svg>';
});

// Pace: finished games per second in 5 s buckets, with the run's mean.
mount(document.getElementById('pace'), (W, H) => {
  const el = document.getElementById('pace'), L = 36, R = 8, T = 22, B = 24, P = S.rate, xm = P[P.length - 1][0];
  const yt = tick(0, Math.max(...P.map(p => p[1])) * 1.05, 3), ym = yt[yt.length - 1];
  const sx = x => L + x / xm * (W - L - R), sy = y => H - B - y / ym * (H - T - B);
  let d = `M${sx(0)},${sy(0)}`; let px = 0; for (const [x, y] of P) { d += ` L${sx(px)},${sy(y)} L${sx(x)},${sy(y)}`; px = x; }
  let g = `<svg role="img" aria-label="Games finished per second over the run">`;
  for (const v of yt) g += `<line class="rule" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 8}" y="${sy(v) + 4}" text-anchor="end">${v}</text>`;
  g += `<path d="${d} L${sx(xm)},${sy(0)} Z" fill="var(--ink)" fill-opacity=".08"/><path d="${d}" fill="none" stroke="var(--ink)" stroke-width="1.8" stroke-linejoin="round"/>`;
  g += `<line x1="${L}" x2="${W - R}" y1="${sy(S.mean)}" y2="${sy(S.mean)}" stroke="var(--a)" stroke-width="1.5" stroke-dasharray="5 4"/>`;
  g += `<text x="${W - R}" y="${sy(S.mean) - 8}" text-anchor="end" style="fill:var(--a)" font-weight="650">Mean ${S.mean.toFixed(2)} games/s</text>`;
  const step = xm / 60 > (W < 420 ? 2 : 4) ? 120 : 60;
  for (let x = 0; x <= xm; x += step) g += `<text x="${sx(x)}" y="${H - 4}" text-anchor="${x ? 'middle' : 'start'}">${x / 60} min</text>`;
  el.innerHTML = g + '</svg>';
});

// Life totals of each running game.
document.querySelectorAll('.sp[data-s]').forEach(el => mount(el, (W, H) => {
  const s = JSON.parse(el.dataset.s), n = s.length, sx = i => 3 + i / (n - 1) * (W - 6), sy = v => 3 + (1 - v / 20) * (H - 6);
  const pl = k => s.map((p, i) => `${sx(i).toFixed(1)},${sy(p[k]).toFixed(1)}`).join(' ');
  el.innerHTML = `<svg aria-hidden="true"><line x1="0" x2="${W}" y1="${sy(0)}" y2="${sy(0)}" class="rule"/>
    <polyline points="${pl(0)}" fill="none" stroke="var(--a)" stroke-width="2.2" stroke-linejoin="round"/>
    <polyline points="${pl(1)}" fill="none" stroke="var(--b)" stroke-width="2.2" stroke-linejoin="round"/></svg>`;
}));
}
"""


def batch():
    C = D.C
    order = sorted((g for g in D.games if g["state"] in ("done", "crashed")), key=lambda g: g["t_end"])
    med = {k: statistics.median(g["turns"] for g in D.games if g.get("result") == k) for k in "AB"}
    payload = {
        "total": D.TOTAL,
        "running": C["running"],
        "deckA": D.DECK_A,
        "deckB": D.DECK_B,
        "medA": med["A"],
        "medB": med["B"],
        "order": [[g["result"], g["turns"], g["game"], g["seed"], g["file"]] for g in order],
        "hist": [[lo, a, b] for lo, a, b in D.HIST],
        "rate": [[x, round(y, 3)] for x, y in D.RATE_PTS],
        "mean": round(D.RATE_ALL, 4),
    }
    y, signs = 0, []
    for g in order:
        y += 1 if g["result"] == "A" else -1 if g["result"] == "B" else 0
        sg = (y > 0) - (y < 0)
        if sg and (not signs or signs[-1] != sg):
            signs.append(sg)
    changes = len(signs) - 1
    bw = 30
    nb = int(D.ELAPSED // bw) + 1
    bk = [0] * nb
    for g in order:
        bk[min(nb - 1, int(g["t_end"] // bw))] += 1
    rate30 = [((i + 1) * bw, b / bw) for i, b in enumerate(bk)]
    payload["rate"] = [[x, round(v, 3)] for x, v in rate30]
    later = [v for x, v in rate30 if x > 60][:-1]
    steady = later and all(abs(v - D.RATE_ALL) <= 0.35 * D.RATE_ALL for v in later)
    pace_h = (
        f"Pace holds near {D.RATE_ALL:.2f} games a second" if steady else f"{D.RATE_ALL:.2f} games a second on average"
    )
    lead = "B" if C["B"] > C["A"] else "A"
    leader = D.DECK_B if lead == "B" else D.DECK_A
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
        f'<div class="figs"><div class="fig"><span>Played</span><b>{C["done"]}<small> of {D.TOTAL}</small></b>{meter}</div>'
        f'<div class="fig"><span>{esc(D.DECK_A)}</span><b style="color:var(--a)">{D.PCT_A:.0f}%</b><em>{C["A"]} wins</em></div>'
        f'<div class="fig"><span>{esc(D.DECK_B)}</span><b style="color:var(--b)">{D.PCT_B:.0f}%</b><em>{C["B"]} wins</em></div>'
        f'<div class="fig"><span>Time left</span><b>{round(D.ETA / 60)}<small> min</small></b><em>{D.RATE_ALL:.2f} games a second</em></div>'
        f'<div class="fig bad"><span>Crashed</span><b>{C["crash"]}</b><em>{C["timeout"]} timeout and {C["draw"]} draws</em></div></div>'
    )
    crash = next(g for g in D.games if g["state"] == "crashed")
    crashline = (
        f'<div class="crash" role="alert"><b>Game {crash["game"]} crashed on turn {crash["turns"]}</b>'
        f'<span><code>{esc(crash["error"])}</code></span><span class="num" style="color:var(--muted);font-size:13px">{crash["file"]}, seed {crash["seed"]}</span><a href="#">Open the game</a></div>'
    )
    runs = "".join(
        f'<a class="run" href="#"><div class="g"><b>Game {g["game"]}</b><span>Seed {g["seed"]}, {g["file"]}</span></div>'
        f'<div class="l a" title="{esc(D.DECK_A)} life">{g["life"][0]}</div><div class="sp" data-s="{esc(json.dumps([[20, 20]] + [list(p) for p in g["series"]]))}"></div>'
        f'<div class="l b" title="{esc(D.DECK_B)} life">{g["life"][1]}</div><div class="t"><b>Turn {g["turn"]}</b>Hands {g["hand"][0]} and {g["hand"][1]}</div></a>'
        for g in D.games
        if g["state"] == "running"
    )
    files = "".join(
        f'<tr><td><code>{r["file"]}</code></td><td class="num">{r["seeds"]}</td><td class="r num">{r["done"]} of {r["total"]}</td><td class="r num">{r["kb"]} KB</td></tr>'
        for r in D.JVM_ROWS
    )
    body = (
        top("runs", True) + '<main class="wrap">'
        f'<div class="head"><div class="crumb"><a href="#">Runs</a> / <code>{D.RUN_ID}</code></div>'
        f"<h1>{esc(leader)} leads {hi}–{lo}</h1>"
        f'<p class="lede"><b>{esc(D.DECK_A)}</b> against <b>{esc(D.DECK_B)}</b>, {D.TOTAL} games on seeds 3000 to 3199 across 4 JVMs, '
        f"capped at 100 turns. Started {round(D.ELAPSED / 60)} minutes ago.</p></div>"
        + figs
        + crashline
        + f'<section><div class="sh"><h2>{f"The lead has changed hands {changes} times" if changes > 1 else "The lead changed hands once" if changes == 1 else "One side has led throughout"}; {esc(leader.split()[-1])} is ahead now</h2><div class="key right">'
        f'<span><i style="background:var(--a)"></i>A won</span><span><i style="background:var(--b)"></i>B won</span><span><i style="background:var(--neutral)"></i>Draw</span>'
        f'<span><i style="background:repeating-linear-gradient(45deg, var(--neutral) 0 2px, var(--track) 2px 4px)"></i>Timeout</span><span><i style="background:var(--bad)"></i>Crash</span><span><i style="background:var(--good)"></i>Running</span></div></div>'
        f'<div class="pic" id="worm"></div></section>'
        f'<section><div class="sh"><h2>Running now</h2><p>Life totals by turn, A on the left and B on the right</p></div><div class="rows">{runs}</div></section>'
        f'<section class="cols"><div><div class="sh"><h2>Burn wins early, Stompy wins long games</h2><p>Finished games by length</p></div><div class="chart" id="len"></div></div>'
        f'<div><div class="sh"><h2>{pace_h}</h2><p>Games finished per second, 30 s buckets</p></div><div class="chart" id="pace"></div></div></section>'
        f'<details><summary>Event files <span>4, one per JVM</span></summary><div class="scroll"><table><tr><th>File</th><th>Seeds</th><th class="r">Games</th><th class="r">Size</th></tr>{files}</table></div></details>'
        '<p class="foot">Updates about once a second from the event files in <code>runs/</code>. Hover a bar for its game; click to open it.</p></main>'
        f'<script type="application/json" id="data">{json.dumps(payload)}</script><script>{BATCH_JS}</script>'
    )
    return doc(f"{D.RUN_ID} · batch", CSS, banner("round 1c", LABEL, FILES, FILES[1][1]) + body)


SHORT = {
    "AC-1": "Mockups approved",
    "AC-2": "Pages match mockups",
    "AC-3": "Routes unchanged",
    "AC-4": "Nothing external",
    "AC-5": "Themes and contrast",
    "AC-6": "Mockup route is safe",
    "AC-7": "Tests pass",
    "AC-8": "AGENTS.md line",
    "AC-9": "Protected files",
}


def status():
    K = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}
    st = "".join(
        f'<a class="st {K[s][0]}" href="#" title="{esc(t)}"><span class="dot" aria-hidden="true">{K[s][1]}</span><span class="id">{i}</span>'
        f'<span class="nm">{SHORT[i]}</span><span class="by">{(s.capitalize() if s != "NOT RUN" else "Not run") + ", " + w if s else "No entry yet"}</span></a>'
        for i, t, s, w in D.ACS
    )
    figs = (
        f'<div class="figs"><div class="fig"><span>Criteria passing</span><b>{n["PASS"]}<small> of 9</small></b><em class="no">{n["FAIL"]} failing, {n["NOT RUN"]} not run</em></div>'
        '<div class="fig"><span>Review</span><b style="color:var(--muted)">None</b><em>Not reviewed yet</em></div>'
        '<div class="fig"><span>Determinism</span><b class="ok">Pass</b><em>10 of 10 seeds identical</em></div>'
        '<div class="fig"><span>Build</span><b class="ok">Ready</b><em>Jar and 4 Forge modules</em></div>'
        '<div class="fig"><span>Working tree</span><b class="wn">3</b><em>Uncommitted changes</em></div></div>'
    )
    xmax = 1.4

    def pos(v):
        return f"{v / xmax * 100:.1f}%"

    rows = [("1 thread", 0.385, 1.006, 0.866), ("4 threads", 0.416, 1.263, 1.050)]
    dumb = "".join(
        f'<div>{lab}</div><div class="tr" title="first 10 games {a}, after them {b}, whole run {o} games/s">'
        f'<span class="seg" style="left:{pos(a)};width:calc({pos(b)} - {pos(a)})"></span><span class="p lo" style="left:{pos(a)}"></span>'
        f'<span class="p ov" style="left:{pos(o)}"></span><span class="p hi" style="left:{pos(b)}"></span></div>'
        f'<div class="v"><b>{b:.2f}</b> <span style="color:var(--muted)">from {a:.2f}</span></div>'
        for lab, a, b, o in rows
    )
    dumb += (
        f'<div>4 JVMs</div><div class="tr" title="whole run 0.59 games/s, combined"><span class="p ov" style="left:{pos(0.59)}"></span></div>'
        f'<div class="v"><b>0.59</b> <span style="color:var(--muted)">combined</span></div>'
    )
    cmax = 60

    def cpos(v):
        return f"{v / cmax * 100:.1f}%"

    clone = "".join(
        f'<div>{lab.split(" · ")[1]}</div><div class="tr" title="median {m}, mean {mean}, p90 {p}, max {x} ms">'
        f'<span class="seg" style="left:{cpos(m)};width:calc({cpos(p)} - {cpos(m)})"></span><span class="p hi" style="left:{cpos(m)}"></span>'
        f'<span class="p lo" style="left:{cpos(p)}"></span></div><div class="v"><b>{m:g}</b> <span style="color:var(--muted)">to {p:g} ms</span></div>'
        for lab, m, mean, p, x in D.CLONE
    )
    com = "".join(
        f'<li><code>{h}</code><span>{esc(s)}</span><span class="d">{d}</span></li>' for h, d, s in D.COMMITS[:6]
    )
    dec = "".join(
        f'<li><code>{i}</code><span>{esc(t)}</span><span class="d ok">{s}</span></li>' for i, t, s in D.DECISIONS
    )
    body = (
        top("status", False) + '<main class="wrap">'
        '<div class="head"><div class="crumb">Project status, branch <code>ui-polish</code></div>'
        f"<h1>UI polish: {n['PASS']} of 9 criteria pass, one fails</h1>"
        '<p class="lede">The task is active at the standard tier and the handoff says work is in progress. '
        "Nothing has been reviewed yet; the failing criterion is <b>AC-9</b>.</p></div>"
        + figs
        + f'<section><div class="sh"><h2>Acceptance criteria</h2><p>{esc(D.TASK["goal"])}</p></div><div class="stations">{st}</div></section>'
        '<section class="cols"><div><div class="sh"><h2>Throughput climbs about 2.6 to 3 times after the first 10 games</h2></div>'
        '<div class="key" style="margin-bottom:12px"><span><i style="background:var(--bg);box-shadow:inset 0 0 0 2px var(--a);border-radius:50%"></i>First 10 games</span>'
        '<span><i style="background:var(--a);border-radius:50%"></i>After them</span><span><i style="background:var(--ink);width:3px"></i>Whole run</span></div>'
        f'<div class="dumb">{dumb}</div><div class="axis"><span></span><div><span>0</span><span>0.5</span><span>1.0</span></div><span>games/s</span></div></div>'
        f'<div><div class="sh"><h2>Clones take 11 to 21 ms, with rare spikes to 286 ms</h2></div>'
        '<div class="key" style="margin-bottom:12px"><span><i style="background:var(--a);border-radius:50%"></i>Median</span>'
        '<span><i style="background:var(--bg);box-shadow:inset 0 0 0 2px var(--a);border-radius:50%"></i>90th percentile</span></div>'
        f'<div class="dumb">{clone}</div><div class="axis"><span></span><div><span>0</span><span>20</span><span>40</span><span>60</span></div><span>ms</span></div>'
        f'<p style="font-size:13px;color:var(--muted);margin:14px 0 0">Startup takes about {D.INIT_S} s per JVM. All 18 measurements are in <code>docs/research/measurements.csv</code>.</p></div></section>'
        f'<section class="cols"><div><div class="sh"><h2>Recent commits</h2><p class="right">3 uncommitted changes</p></div><ul class="list">{com}</ul></div>'
        f'<div><div class="sh"><h2>Decisions</h2><p class="right"><code>docs/DECISIONS.md</code></p></div><ul class="list">{dec}</ul></div></section>'
        '<p class="foot">Rebuilt from the repository on every request.</p></main>'
    )
    return doc("brewbot status", CSS, banner("round 1c", LABEL, FILES, FILES[0][1]) + body)
