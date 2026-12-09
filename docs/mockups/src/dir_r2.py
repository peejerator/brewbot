# SPDX-License-Identifier: AGPL-3.0-or-later
"""Round 2: all five pages in direction G ("Card frame") with their states, light and dark.

One file per page and state, linked to each other like the real site. The determinism and game pages use real
events from runs/determinism-20261202-230648 (fixture.json); batch and status data are synthetic (data.py)."""

import json
import pathlib
import random
import statistics

from common import esc, doc
import data as D
import dir_h as H
import dir_i as G

FX = json.loads((pathlib.Path(__file__).parent / "fixture.json").read_text())
RUN_DET = "determinism-20261202-230648"
DECK = {"A": "Mono-Red Burn", "B": "Mono-Green Stompy"}

PAGES = [
    ("Runs", [("list", "r2-runs.html"), ("empty", "r2-runs-empty.html")]),
    ("Batch", [("live", "r2-batch-live.html"), ("finished", "r2-batch-done.html"), ("waiting", "r2-batch-empty.html")]),
    ("Determinism", [("running", "r2-det-live.html"), ("pass", "r2-det-pass.html"), ("fail", "r2-det-fail.html")]),
    ("Game", [("live", "r2-game-live.html"), ("finished", "r2-game-done.html"), ("crashed", "r2-game-crash.html")]),
    ("Status", [("active task", "r2-status.html"), ("no task", "r2-status-none.html")]),
]

BANNER_CSS = """
.mk .pg { display:inline-flex; gap:6px; align-items:baseline; } .mk .pg b { color:#bbb; font-weight:600; }
"""


def banner(current):
    rows = "".join(
        f'<span class="pg"><b>{p}</b>'
        + " ".join(f'<a href="{f}"{" class=on" if f == current else ""}>{esc(s)}</a>' for s, f in st)
        + "</span>"
        for p, st in PAGES
    )
    return (
        '<div class="mk" role="note"><span>Mockup · round 2 · <b>Card frame</b> · sample data</span>'
        + rows
        + '<span class="sp"></span><span>theme <button data-t="auto" aria-pressed="true">auto</button> '
        '<button data-t="light" aria-pressed="false">light</button> <button data-t="dark" aria-pressed="false">dark</button></span>'
        '<a href="./">all mockups</a></div>'
    )


def top(active, right):
    nav = "".join(
        f'<a href="{h}"{" class=on" if k == active else ""}>{t}</a>'
        for k, t, h in (("runs", "Runs", "r2-runs.html"), ("status", "Status", "r2-status.html"))
    )
    return f'<header class="top"><div class="wrap"><a class="brand" href="r2-runs.html">{H.PIPS}<span>brewbot</span></a><nav class="seg">{nav}</nav>{right}</div></header>'


LIVE = '<span class="live" title="updated 12:04:31"><i></i>Live</span>'
STATIC = '<span class="live">updated 12:04:31</span>'

CSS = (
    G.CSS
    + BANNER_CSS
    + """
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
.turnlist summary { display:grid; grid-template-columns:72px 110px minmax(0,1fr) auto; gap:14px; align-items:center; padding:10px 6px; cursor:pointer; list-style:none; }
.turnlist summary::-webkit-details-marker { display:none; } .turnlist summary:hover { background:color-mix(in srgb, var(--ink) 4%, transparent); }
.turnlist .tn { font-weight:750; } .turnlist .ta { display:inline-flex; align-items:center; gap:7px; color:var(--muted); font-size:14px; }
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
"""
)

LIFE_JS = r"""
// Life totals by turn as two step lines, A and B; a cross marks a crash.
C.life = (el, W, H, big) => {
  if (!S.life) return;
  const P = [[0, 20, 20], ...S.life], n = Math.max(P[P.length - 1][0], 1), L = big ? 40 : 30, R = big ? 64 : 46, T = 10, B = big ? 26 : 20;
  const vals = P.flatMap(p => [p[1], p[2]]), yt = tick(Math.min(0, ...vals), Math.max(20, ...vals), big ? 5 : 3), y0 = yt[0], y1 = yt[yt.length - 1];
  const sx = t => L + t / n * (W - L - R), sy = v => T + (y1 - v) / (y1 - y0) * (H - T - B);
  let g = '<svg role="img" aria-label="Life totals of A and B after each turn">';
  for (const v of yt) g += `<line class="${v === 0 ? 'zero' : 'rule'}" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L - 6}" y="${sy(v) + 4}" text-anchor="end">${v}</text>`;
  const ends = [];
  [[1, 'var(--a)', 'A'], [2, 'var(--b)', 'B']].forEach(([k, col, nm]) => {
    let d = `M${sx(0)},${sy(20)}`; for (let i = 1; i < P.length; i++) d += ` L${sx(P[i][0]).toFixed(1)},${sy(P[i - 1][k]).toFixed(1)} L${sx(P[i][0]).toFixed(1)},${sy(P[i][k]).toFixed(1)}`;
    g += `<path d="${d}" fill="none" stroke="${col}" stroke-width="${big ? 2.6 : 2.2}" stroke-linejoin="round"/>`;
    const last = P[P.length - 1]; ends.push([sy(last[k]), col, `${nm} ${last[k]}`]); });
  if (Math.abs(ends[0][0] - ends[1][0]) < 15) { const m = (ends[0][0] + ends[1][0]) / 2, up = ends[0][0] <= ends[1][0] ? 0 : 1; ends[up][0] = m - 8; ends[1 - up][0] = m + 8; }
  const ex = sx(P[P.length - 1][0]);
  for (const [y, col, t] of ends) g += `<text x="${ex + 8}" y="${y + 4}" style="fill:${col}" font-weight="800">${t}</text>`;
  if (S.crash) g += `<line x1="${ex}" x2="${ex}" y1="${T}" y2="${H - B}" stroke="var(--bad)" stroke-dasharray="3 3"/><text x="${ex}" y="${H - B - 6}" text-anchor="middle" style="fill:var(--bad)" font-weight="900">✕</text>`;
  if (S.live) g += `<line x1="${ex}" x2="${ex}" y1="${T}" y2="${H - B}" stroke="var(--good)" stroke-dasharray="3 3"/>`;
  g += `<text x="${L}" y="${H - 4}">${big ? 'turn 0' : '0'}</text><text x="${ex}" y="${H - 4}" text-anchor="middle">${n}</text>`;
  if (big) for (const v of tick(0, n, 6)) if (v > 1 && v < n - 1) g += `<text x="${sx(v)}" y="${H - 4}" text-anchor="middle">${v}</text>`;
  el.innerHTML = g + '</svg>';
};
"""

PAGE_JS = r"""
document.getElementById('hidephase')?.addEventListener('change', e => document.getElementById('turns').classList.toggle('nophase', e.target.checked));
"""

JS = G.JS.replace("// HTML charts (rows of tracks)", LIFE_JS + "// HTML charts (rows of tracks)") + PAGE_JS


def page(title, current, active, right, body, payload=None):
    return doc(
        title,
        CSS,
        banner(current)
        + top(active, right)
        + '<main class="wrap">'
        + body
        + '<div style="height:56px"></div></main>'
        + H.DIALOG
        + f'<script type="application/json" id="data">{json.dumps(payload or {})}</script><script>{JS}</script>',
    )


def back(label=""):
    return (
        f'<div class="cardwrap down"><div class="back" role="img" aria-label="{esc(label or "A face-down card")}"><div class="in"><div class="oval">'
        f"{H.PIPS}<b>brewbot</b></div></div></div></div>"
    )


def orb(kind, sym):
    return f'<span class="orb {kind}" aria-hidden="true">{sym}</span>'


def fact(cls, sym, k, v, t=""):
    return f'<div class="fact"{f" title={chr(34)}{esc(t)}{chr(34)}" if t else ""}>{orb(cls, sym)}<div><div class="k">{k}</div><div class="v">{v}</div></div></div>'


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return c - h, c + h


def mins(s):
    return f"{int(s // 60)} min {int(s % 60)} s" if s >= 60 else f"{s:.0f} s"


# ------------------------------------------------------------------ run list

RUNS = [
    ("sweep-burn-vs-stompy", "batch", "live", 4, "5.6 MB", "1 s ago", "r2-batch-live.html"),
    ("determinism-20261204-120112", "determinism", "live", 9, "184 KB", "2 s ago", "r2-det-live.html"),
    ("sweep-burn-vs-elves", "batch", "done", 4, "8.1 MB", "2 h ago", "r2-batch-done.html"),
    ("determinism-20261203-181540", "determinism", "done", 20, "402 KB", "18 h ago", "r2-det-fail.html"),
    (RUN_DET, "determinism", "done", 20, "401 KB", "1 d ago", "r2-det-pass.html"),
    ("determinism-20261202-230107", "determinism", "stopped", 7, "141 KB", "1 d ago", "r2-det-live.html"),
    ("overhead-20261202-202535-pair1", "batch", "done", 1, "96 KB", "1 d ago", "r2-batch-done.html"),
    ("scratch", "batch", "empty", 0, "0 KB", "1 d ago", "r2-batch-empty.html"),
]
STATE = {
    "live": ("on", "●", "live"),
    "done": ("good", "✓", "finished"),
    "stopped": ("warn", "!", "stopped"),
    "empty": ("none", "–", "empty"),
}


def runs_page():
    live = [r for r in RUNS if r[2] == "live"]
    strips = "".join(
        f'<a class="strip" href="{h}"><div class="frame"><div class="bar"><span class="dot" aria-hidden="true"></span><span class="nm">{esc(i)}</span>'
        f'</div><div class="bar row2"><span><b>{k}</b></span><span><b>{n}</b> event files</span><span><b>{s}</b></span>'
        f"<span>written <b>{a}</b></span></div></div></a>"
        for i, k, st, n, s, a, h in live
    )
    rows = "".join(
        f'<li><a href="{h}" aria-label="{esc(i)}, {k}, {STATE[st][2]}">{orb(STATE[st][0], STATE[st][1])}'
        f'<span class="idc"><span class="id">{esc(i)}</span><span class="m">{k} · {n} files · {s}</span></span><span class="kind">{k}</span>'
        f'<span class="n">{n}</span><span class="n">{s}</span><span class="ago">{a}</span></a></li>'
        for i, k, st, n, s, a, h in RUNS
    )
    body = (
        f'<div class="pagehead"><h1>Runs</h1><div class="sub"><span><b>{len(RUNS)}</b> in runs/</span><span><b>{len(live)}</b> live</span></div></div>'
        f'<div class="sh"><h2>Live now</h2><span class="aside">updates by itself</span></div><div class="strips">{strips}</div>'
        '<div class="sh" style="margin-top:40px"><h2>All runs</h2><span class="aside">newest first</span></div>'
        '<ul class="runs"><li class="hd" aria-hidden="true"><span></span><span>Run</span><span>Kind</span><span>Files</span><span>Size</span><span>Last write</span></li>'
        f"{rows}</ul>"
    )
    return page("brewbot runs", "r2-runs.html", "runs", LIVE, body)


def runs_empty_page():
    body = (
        '<section class="hero">'
        + back("No runs yet")
        + '<div class="head"><h1>No runs yet</h1><p class="note">Runs appear here by themselves as soon as a batch or a determinism check starts writing events.</p>'
        '<div class="cmd"><div>A batch with events<pre>java -jar engine-spike/target/engine-spike.jar … --events runs/&lt;name&gt;</pre></div>'
        '<div>The determinism check<pre>scripts/determinism-check.sh</pre></div></div></div><div class="rest"></div></section>'
    )
    return page("brewbot runs", "r2-runs-empty.html", "runs", LIVE, body)


# ------------------------------------------------------------------ batch


def live_set():
    return {
        "games": D.games,
        "C": D.C,
        "total": D.TOTAL,
        "elapsed": D.ELAPSED,
        "eta": D.ETA,
        "jvms": D.JVM_ROWS,
        "run": D.RUN_ID,
        "decks": (D.DECK_A, D.DECK_B),
        "short": ("Burn", "Stompy"),
        "seeds": (3000, 3199),
        "finished": False,
    }


def done_set():
    """A finished 200-game sweep: Burn against Elves, four JVMs, two crashes."""
    R = random.Random(11)
    games = []
    for j in range(4):
        t = 12.0
        for i in range(50):
            seed = 4000 + j * 50 + i
            u = R.random()
            res = (
                "crash"
                if (j, i) in ((1, 21), (3, 8))
                else "timeout"
                if u < 0.012
                else "draw"
                if u < 0.03
                else ("B" if R.random() < 0.585 else "A")
            )
            turns = (
                100
                if res == "timeout"
                else R.randint(5, 10)
                if res == "crash"
                else max(4, round(R.gauss(11.5, 2.4) if res == "A" else R.gauss(14.5, 2.8)))
            )
            ms = turns * R.uniform(330, 470)
            t += ms / 1000 + R.uniform(0.2, 0.6)
            games.append(
                {
                    "game": i,
                    "seed": seed,
                    "file": f"w{j}.jsonl",
                    "jvm": j,
                    "state": "crashed" if res == "crash" else "done",
                    "result": res,
                    "turns": turns,
                    "ms": ms,
                    "t_end": t,
                    "life": [0, 0],
                    "error": "NullPointerException in ComputerUtilMana.payManaCost" if res == "crash" else None,
                }
            )
    C = {k: sum(1 for g in games if g["result"] == k) for k in ("A", "B", "timeout", "draw", "crash")}
    C.update(done=len(games), running=0, queued=0)
    kb = [1980, 2044, 2101, 2007]
    jv = [
        {"file": f"w{j}.jsonl", "seeds": f"{4000 + j * 50}–{4049 + j * 50}", "done": 50, "total": 50, "kb": kb[j]}
        for j in range(4)
    ]
    return {
        "games": games,
        "C": C,
        "total": 200,
        "elapsed": max(g["t_end"] for g in games),
        "eta": 0,
        "jvms": jv,
        "run": "sweep-burn-vs-elves",
        "decks": ("Mono-Red Burn", "Elves"),
        "short": ("Burn", "Elves"),
        "seeds": (4000, 4199),
        "finished": True,
    }


def batch_page(X, current):
    C, games = X["C"], X["games"]
    sa, sb = X["short"]
    order = sorted((g for g in games if g["state"] in ("done", "crashed")), key=lambda g: g["t_end"])
    med = {k: statistics.median(g["turns"] for g in games if g.get("result") == k) for k in "AB"}
    hist = [
        [
            lo,
            sum(1 for g in order if g["result"] == "A" and lo <= g["turns"] < lo + 2),
            sum(1 for g in order if g["result"] == "B" and lo <= g["turns"] < lo + 2),
        ]
        for lo in range(4, 42, 2)
    ]
    bk = [0] * (int(X["elapsed"] // 30) + 1)
    for g in order:
        bk[min(len(bk) - 1, int(g["t_end"] // 30))] += 1
    rate = len(order) / X["elapsed"]
    payload = {
        "total": X["total"],
        "running": C["running"],
        "medA": med["A"],
        "medB": med["B"],
        "order": [[g["result"], g["turns"], g["game"]] for g in order],
        "hist": hist,
        "rate": [[(i + 1) * 30, round(b / 30, 3)] for i, b in enumerate(bk)],
        "mean": round(rate, 4),
    }
    n = C["A"] + C["B"]
    lo, hi = wilson(C["A"], n)
    lead, share, cls = (sa, C["A"] / n, "a") if C["A"] >= C["B"] else (sb, C["B"] / n, "b")
    verdict = (
        "Too close to call" if lo <= 0.5 <= hi else f"{lead} is ahead" if not X["finished"] else f"{lead} won the sweep"
    )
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
    crashes = [g for g in games if g["state"] == "crashed"]
    first = (
        f'<div class="ab"><span class="sym good" aria-hidden="true">✓</span><span>Finished in {mins(X["elapsed"])}.</span></div>'
        if X["finished"]
        else f'<div class="ab"><span class="sym good" aria-hidden="true">▸</span><span><b>{C["done"]}</b> of {X["total"]} played, about {round(X["eta"] / 60)} min left.</span></div>'
    )
    if len(crashes) == 1:
        g = crashes[0]
        crash_line = (
            f'<div class="ab" title="{esc(g["error"])} · {g["file"]}"><span class="sym bad" aria-hidden="true">✕</span>'
            f'<span>Seed {g["seed"]} crashed after turn {g["turns"]}. <a href="r2-game-crash.html">Open</a></span></div>'
        )
    elif crashes:
        crash_line = (
            f'<div class="ab"><span class="sym bad" aria-hidden="true">✕</span><span>{len(crashes)} crashes: seeds '
            + ", ".join(f'<a href="r2-game-crash.html">{g["seed"]}</a>' for g in crashes)
            + ".</span></div>"
        )
    else:
        crash_line = ""

    text = first + crash_line + f'<div class="fl">Seeds {X["seeds"][0]}–{X["seeds"][1]} on {len(X["jvms"])} JVMs</div>'
    key = (
        '<span><i style="background:var(--ink);height:3px"></i>A share of decisive games</span>'
        '<span><i style="background:color-mix(in srgb, var(--ink) 14%, transparent)"></i>95% range</span>'
    )
    tog = (
        '<div class="tog" role="group" aria-label="Chart"><button data-v="wr" aria-pressed="true">Win rate</button>'
        '<button data-v="lead2" aria-pressed="false">Lead</button></div>'
    )
    card = G.card(
        f"{sa} vs {sb}",
        '<span class="cost" title="seat A, seat B"><i class="pip pU"></i><i class="pip pB"></i></span>',
        "hero",
        "Win rate",
        key,
        f"Sweep — {X['total']} games",
        f'<span title="{C["done"]} of {X["total"]} done">{setsym}</span>',
        text,
        f'<span class="a" title="{C["A"]} {esc(X["decks"][0])} wins">{C["A"]}</span><span class="s">/</span><span class="b" title="{C["B"]} {esc(X["decks"][1])} wins">{C["B"]}</span>',
        f"{X['run']} · {C['done']}/{X['total']}",
        tog=tog,
    )
    running = [g for g in games if g["state"] == "running"]
    minis = "".join(
        f'<a class="mini" href="r2-game-live.html" title="Seed {g["seed"]}, {g["file"]}, turn {g["turn"]}" '
        f'aria-label="Seed {g["seed"]}, turn {g["turn"]}, life {g["life"][0]} to {g["life"][1]}"><div class="frame">'
        f'<div class="bar"><span class="nm">{g["seed"]}</span><span class="turn">T{g["turn"]}</span></div>'
        f'<div class="sp" data-draw="spark" data-s="{esc(json.dumps([[20, 20]] + [list(p) for p in g["series"]]))}"></div><div style="height:16px"></div></div>'
        f'<div class="pt"><span class="a">{g["life"][0]}</span><span class="s">/</span><span class="b">{g["life"][1]}</span></div></a>'
        for g in running
    )

    def cell(g):
        k = {"queued": "Q", "running": "R", "crashed": "X"}.get(g["state"]) or {"A": "A", "B": "B"}.get(
            g["result"], "O"
        )
        t = f"Seed {g['seed']}: " + (
            {"Q": "queued", "R": "running", "X": f"crashed on turn {g.get('turns')}"}.get(k)
            or f"{g['result']}, {g['turns']} turns"
        )
        href = {"X": "r2-game-crash.html", "R": "r2-game-live.html", "Q": "#"}.get(k, "r2-game-done.html")
        return f'<a class="{k}" href="{href}" title="{esc(t)}" aria-label="{esc(t)}"></a>'

    libkey = "".join(
        f'<span><i style="background:{c}"></i>{t}</span>'
        for c, t in (("var(--a)", "A won"), ("var(--b)", "B won"), ("var(--neutral)", "Other"), ("var(--bad)", "Crash"))
    )
    libkey += '<span><i style="box-shadow:inset 0 0 0 2px var(--good)"></i>Running</span><span><i style="box-shadow:inset 0 0 0 1px var(--neutral)"></i>Queued</span>'
    workers = "".join(
        f'<div class="wrow"><code title="{r["file"]}, seeds {r["seeds"]}">{r["file"].split(".")[0]}</code>'
        f'<div class="library">{"".join(cell(g) for g in sorted((g for g in games if g["file"] == r["file"]), key=lambda g: g["seed"]))}</div>'
        f'<span class="val"><b>{r["done"]}</b>/{r["total"]}<small>{r["kb"]} KB</small></span></div>'
        for r in X["jvms"]
    )
    played_note = "all done" if X["finished"] else f"{C['running']} running · {C['queued']} queued"
    rate_note = "over the run" if X["finished"] else f"≈ {round(X['eta'] / 60)} min left"
    figs = (
        '<div class="figs">'
        f"<div><span>Played</span><b>{C['done']}<small> / {X['total']}</small></b><em>{played_note}</em></div>"
        f"<div><span>Timeouts, draws</span><b>{C['timeout'] + C['draw']}</b><em>{C['timeout']} · {C['draw']}</em></div>"
        f'<div class="{"bad" if C["crash"] else ""}"><span>Crashes</span><b>{C["crash"]}</b><em>{", ".join(str(g["seed"]) for g in crashes) or "none"}</em></div>'
        f"<div><span>Throughput</span><b>{rate:.2f}<small> games/s</small></b><em>{rate_note}</em></div></div>"
    )
    head = (
        f'<div class="head"><div class="crumb"><a href="r2-runs.html">Runs</a> / <code>{X["run"]}</code></div><h1>{verdict}</h1>'
        f'<div class="sub"><b style="color:var(--{cls})">{lead} {share * 100:.0f}% ± {round((hi - lo) / 2 * 100)}</b><span>{max(C["A"], C["B"])}–{min(C["A"], C["B"])}</span>'
        f"<span>{esc(X['decks'][0])} vs {esc(X['decks'][1])}</span></div>{figs}</div>"
    )
    inplay = (
        f'<div class="sh"><h2>In play</h2><span class="aside">life, A / B</span></div><div class="hand">{minis}</div>'
        if running
        else ""
    )
    rest = (
        '<div class="rest">'
        + inplay
        + '<div class="plates">'
        + G.plate("len", "Game length", key="<span>turns</span>")
        + G.plate("pace", "Pace", key="<span>games/s</span>")
        + "</div></div>"
    )
    below = f'<section><div class="sh"><h2>Games by worker</h2><span class="key aside">{libkey}</span></div><div class="workers">{workers}</div></section>'
    body = f'<section class="hero">{card}{head}{rest}</section>' + below
    return page(f"{X['run']} · batch", current, "runs", STATIC if X["finished"] else LIVE, body, payload)


def batch_empty_page():
    body = (
        '<section class="hero">'
        + back("No events yet")
        + '<div class="head"><div class="crumb"><a href="r2-runs.html">Runs</a> / <code>sweep-burn-vs-faeries</code></div><h1>Waiting for the first events</h1>'
        '<p class="note">The JVMs are loading Forge\'s card database (about 12 s). The card turns over when the first game starts.</p>'
        '<div class="figs"><div><span>Event files</span><b>0</b></div><div><span>Games</span><b>–</b></div></div></div><div class="rest"></div></section>'
    )
    return page("sweep-burn-vs-faeries · batch", "r2-batch-empty.html", "runs", LIVE, body)


# ------------------------------------------------------------------ determinism


def det_set(state):
    """Per seed: (run1, run2) each None (no file), {"turns": [...], "end": {...} or None}; plus the first diverging turn."""
    rows = []
    for s in range(1, 11):
        r1, r2 = (dict(FX["seeds"][str(s)][k]) for k in "12")
        div = None
        if state == "live":
            if s == 5:
                r2 = {"turns": r2["turns"][:6], "end": None}
            elif s > 5:
                r1 = r2 = None
        if state == "fail" and s == 7:
            t = [list(x) for x in r2["turns"]]
            for x in t[5:]:
                x[2] = [x[2][0] + 3, x[2][1]]
            r2 = {"turns": t[:14], "end": {**r2["end"], "turns": 14, "life": [-2, 7]}}
            div = 6
        rows.append((s, r1, r2, div))
    return rows


def det_page(state, current):
    rows = det_set(state)

    def done(r):
        return r is not None and r["end"] is not None

    same = sum(1 for s, a, b, d in rows if done(a) and done(b) and d is None)
    diff = sum(1 for s, a, b, d in rows if d is not None)
    pend = 10 - same - diff
    mx = 22

    def lane(r, d):
        if r is None:
            return '<i class="wait"></i>'
        n = len(r["turns"]) or 1
        st = f"width:{n / mx * 100:.1f}%;--n:{n}" + (f";--d:{(d - 1) / n * 100:.1f}%" if d else "")
        return f'<i class="{"diff" if d else "" if r["end"] else "run"}" style="{st}"></i>'

    lanes = "".join(
        f'<div class="lane" title="Seed {s}: {"different from turn " + str(d) if d else "same" if done(a) and done(b) else "pending"}"><span class="sd">{s}</span>'
        f'<div class="tw">{lane(a, d)}{lane(b, d)}</div></div>'
        for s, a, b, d in rows
    )
    lanes = f'<div class="lanes">{lanes}<div class="ax"><span>turn 1</span><span>{mx}</span></div></div>'
    setsym = H.ring([("var(--good)", same), ("var(--bad)", diff), ("transparent", pend)], size=24, stroke=5)
    if state == "pass":
        h1, line = (
            "All 10 seeds identical",
            '<div class="ab"><span class="sym good" aria-hidden="true">✓</span><span><b>determinism: PASS</b> (10 seeds)</span></div>',
        )
    elif state == "fail":
        h1, line = (
            "Seed 7 diverges at turn 6",
            (
                '<div class="ab"><span class="sym bad" aria-hidden="true">✕</span><span><b>determinism: FAIL</b>. Seed 7 differs '
                "from turn 6.</span></div>"
            ),
        )
    else:
        h1, line = (
            f"{same} of 10 seeds match so far",
            f'<div class="ab"><span class="sym good" aria-hidden="true">▸</span><span>Seed 5, second JVM, turn {len(rows[4][2]["turns"]) + 1}.</span></div>',
        )
    text = line + '<div class="fl">Per-turn event streams, timings excluded.</div>'
    run = (
        RUN_DET
        if state == "pass"
        else "determinism-20261203-181540"
        if state == "fail"
        else "determinism-20261204-120112"
    )
    pt_col = "var(--bad)" if diff else "var(--good)"
    card = G.card(
        "Determinism check",
        '<span class="cost"><i class="pip pU"></i><i class="pip pU"></i></span>',
        lanes,
        "Event streams by seed",
        "",
        "Check — 10 seeds × 2 JVMs",
        f'<span title="{same} same, {diff} different, {pend} pending">{setsym}</span>',
        text,
        f'<span style="color:{pt_col}">{same}</span><span class="s">/</span>10',
        run,
    )
    script = "PASS" if state == "pass" else "FAIL" if state == "fail" else "running"
    facts = (
        '<div class="facts">'
        + fact("good" if same else "none", "✓", "Same", f"{same}", "identical event streams")
        + fact(
            "bad" if diff else "none", "✕" if diff else "–", "Different", f"{diff}", "first diverging turn in the table"
        )
        + fact("none", "…" if pend else "–", "Pending", f"{pend}", "waiting for both runs")
        + fact(
            {"PASS": "good", "FAIL": "bad"}.get(script, "on"),
            {"PASS": "✓", "FAIL": "✕"}.get(script, "●"),
            "Script",
            script,
        )
        + "</div>"
    )
    head = (
        f'<div class="head"><div class="crumb"><a href="r2-runs.html">Runs</a> / <code>{run}</code></div><h1>{h1}</h1>'
        f'<div class="sub"><span>Mono-Red Burn vs Mono-Green Stompy</span><span>seeds 1–10</span></div></div>'
    )

    def desc(r, link):
        if r is None:
            return "<span>not started</span>"
        if r["end"] is None:
            return f'<b class="up">● turn {len(r["turns"]) + 1}</b><a href="r2-game-live.html">turns →</a>'
        e = r["end"]
        return f'{"A" if e["result"] == "A" else "B"} won in {e["turns"]} turns <span>· life {e["life"][0]} / {e["life"][1]}</span><a href="{link}">turns →</a>'

    def verdict(a, b, d):
        if d:
            return f'<span class="chip bad">DIFF</span><span class="from">from turn {d}</span>'
        return (
            '<span class="chip good">SAME</span>'
            if done(a) and done(b)
            else '<span class="chip live">running</span>'
            if a or b
            else '<span class="chip none">pending</span>'
        )

    pairs = "".join(
        f'<li><span class="s">{s}</span><span>{verdict(a, b, d)}</span><span class="j"><em>JVM 1 · </em>{desc(a, "r2-game-done.html")}</span>'
        f'<span class="j"><em>JVM 2 · </em>{desc(b, "r2-game-done.html")}</span></li>'
        if a or b
        else f'<li class="nos"><span class="s">{s}</span><span>{verdict(a, b, d)}</span><span class="j">not started</span><span class="j"></span></li>'
        for s, a, b, d in rows
    )
    log = [f"events: runs/{run}"]
    for s, a, b, d in rows:
        if done(a) and done(b):
            e = a["end"]
            if d:
                log += [
                    f"DIFF  seed={s} events: first diverging turn {d} (event {d + 1}: turn vs turn)",
                    f"      run1: game=0 seed={s} result={e['result']} winner={DECK[e['result']]} turns={e['turns']} life={','.join(map(str, e['life']))}",
                    f"      run2: game=0 seed={s} result={b['end']['result']} winner={DECK[b['end']['result']]} turns={b['end']['turns']} life={','.join(map(str, b['end']['life']))}",
                ]
            else:
                log.append(
                    f"SAME  game=0 seed={s} result={e['result']} winner={DECK[e['result']]} turns={e['turns']} life={','.join(map(str, e['life']))}"
                )
    if state != "live":
        log.append("determinism: PASS (10 seeds)" if not diff else "determinism: FAIL")
    loghtml = "\n".join(
        f'<span class="{"ok2" if line.startswith("SAME") or "PASS" in line else "bad2" if line.startswith("DIFF") or "FAIL" in line else ""}">{esc(line)}</span>'
        for line in log
    )
    below = (
        '<section><div class="sh"><h2>Seed pairs</h2><span class="aside">first JVM, second JVM</span></div><ul class="pairs">'
        '<li class="hd" aria-hidden="true"><span>Seed</span><span>Event streams</span><span>JVM 1</span><span>JVM 2</span></li>'
        + pairs
        + "</ul></section>"
        f'<details class="files"><summary>Script output <span class="aside" style="margin-left:8px;font-weight:500;color:var(--muted)">determinism.log</span></summary><pre>{loghtml}</pre></details>'
    )
    rest = '<div class="rest">' + facts + "</div>"
    body = f'<section class="hero">{card}{head}{rest}</section>' + below
    return page(f"{run} · determinism", current, "runs", STATIC if state != "live" else LIVE, body)


# ------------------------------------------------------------------ game

KIND = {
    "Damage": "dmg",
    "Life": "life",
    "Land": "land",
    "Add To Stack": "cast",
    "Resolve Stack": "res",
    "Combat": "cmb",
    "Game Outcome": "out",
    "Match Result": "out",
    "Turn": "turnl",
    "Phase": "phase",
    "Mana": "phase",
}


def log_row(line):
    import re

    i = line.find(": ")
    k, t = (line[:i], line[i + 2 :]) if 0 < i < 24 else ("", line)
    # Card names as Forge logs them, "Name (id)", are set in bold with the id faint.
    tx = re.sub(
        r"([A-Z][A-Za-z',\- ]*?) \((\d+)\)",
        lambda m: f'<span class="cn">{m.group(1)}</span> <span class="cid">({m.group(2)})</span>',
        esc(t),
    )
    return f'<div class="ll {KIND.get(k, "")}"><span class="lk">{esc(k)}</span><span class="tx">{tx}</span></div>'


def game_page(state, current):
    ev = FX["game"]
    start = next(e for e in ev if e["type"] == "run_start")
    turns = [e for e in ev if e["type"] == "turn"]
    end = next(e for e in ev if e["type"] == "game_end")
    if state == "live":
        turns, end = turns[:9], None
    elif state == "crash":
        turns = turns[:7]
        end = {
            "result": "crash",
            "turns": 7,
            "life": [p["life"] for p in turns[-1]["players"]],
            "ms": 3120.4,
            "error": 'java.lang.NullPointerException: Cannot invoke "forge.game.mana.ManaPool.getAmountOfColor(byte)" because "pool" is null'
            " at forge.ai.ComputerUtilMana.payManaCost(ComputerUtilMana.java:812)",
        }
    last = turns[-1]
    lives = [p["life"] for p in last["players"]] if end is None else end["life"]
    nxt = "B" if last["active"] == "A" else "A"
    payload = {
        "life": [[e["turn"], e["players"][0]["life"], e["players"][1]["life"]] for e in turns],
        "crash": state == "crash",
        "live": state == "live",
    }
    if state == "done":
        h1, line = (
            f"{'Stompy' if end['result'] == 'B' else 'Burn'} won on turn {end['turns']}",
            f'<div class="ab"><span class="sym good" aria-hidden="true">✓</span><span>{end["result"]} won on turn {end["turns"]} in {end["ms"] / 1000:.1f} s.</span></div>',
        )
    elif state == "crash":
        h1, line = (
            f"Crashed after turn {end['turns']}",
            (
                f'<div class="ab"><span class="sym bad" aria-hidden="true">✕</span><span>Crashed after turn {end["turns"]}, '
                f'{end["ms"] / 1000:.1f} s in.</span></div><div class="errline">NullPointerException in ComputerUtilMana.payManaCost</div>'
            ),
        )
    else:
        h1, line = (
            f"Turn {last['turn'] + 1}, {nxt} to play",
            f'<div class="ab"><span class="sym good" aria-hidden="true">▸</span><span>Turn {last["turn"] + 1} in progress.</span></div>',
        )
    text = line + '<div class="fl">seed10-run1.jsonl · game 0</div>'
    setsym = orb(
        "good" if state == "done" else "bad" if state == "crash" else "on",
        "✓" if state == "done" else "✕" if state == "crash" else "●",
    ).replace("orb", "orb sm")
    card = G.card(
        f"Seed {start['seed']} · game 0",
        '<span class="cost"><i class="pip pU"></i><i class="pip pB"></i></span>',
        "life",
        "Life totals by turn",
        '<span><i style="background:var(--a)"></i>A · Mono-Red Burn</span><span><i style="background:var(--b)"></i>B · Mono-Green Stompy</span>',
        "Burn vs Stompy",
        setsym,
        text,
        f'<span class="a">{lives[0]}</span><span class="s">/</span><span class="b">{lives[1]}</span>',
        RUN_DET,
    )
    seats = ""
    for i, (nm, col) in enumerate((("A", "var(--a)"), ("B", "var(--b)"))):
        p = last["players"][i]
        tags = ('<span class="tag win">winner</span>' if end and end["result"] == nm else "") + (
            '<span class="tag">to play</span>' if not end and nxt == nm else ""
        )
        seats += (
            f'<div class="seatrow" style="--pc:{col}"><div class="who"><b>{nm}</b>{DECK[nm]}{tags}</div>'
            f'<div class="life">{lives[i]}<small>life</small></div><div class="zones">'
            + "".join(
                f"<div><b>{p[z]}</b><span>{z}</span></div>" for z in ("hand", "library", "battlefield", "graveyard")
            )
            + "</div></div>"
        )
    head = (
        f'<div class="head"><div class="crumb"><a href="r2-runs.html">Runs</a> / <a href="r2-det-pass.html">{RUN_DET}</a> / seed10-run1.jsonl / game 0</div>'
        f'<h1>{h1}</h1><div class="sub"><span>seed <b>{start["seed"]}</b></span><span>Mono-Red Burn vs Mono-Green Stompy</span>'
        + (f"<span>{end['ms'] / 1000:.1f} s</span>" if end else "")
        + "</div></div>"
    )
    rows, prev = [], None
    for e in turns:
        ln = e["log"]
        delta = ""
        for i, p in enumerate(e["players"]):
            d = p["life"] - prev["players"][i]["life"] if prev else 0
            delta += (
                f'<span><span class="sw" style="background:var(--{"a" if i == 0 else "b"})"></span> {p["name"]} <b>{p["life"]}</b>'
                + (f' <span class="{"dn" if d < 0 else "up"}">{"−" if d < 0 else "+"}{abs(d)}</span>' if d else "")
                + "</span>"
            )
        rows.append((e, delta, len(ln)))
        prev = e
    turnhtml = "".join(
        f'<details{" open" if e is turns[-1] else ""}><summary><span class="tn">Turn {e["turn"]}</span><span class="ta"><span class="sw" style="background:var(--{"a" if e["active"] == "A" else "b"})"></span>'
        f'{e["active"]}\'s turn</span><span class="tl">{delta}</span><span class="tc">{nl} lines</span></summary>'
        f'<div class="log">{"".join(log_row(line) for line in e["log"])}</div></details>'
        for e, delta, nl in reversed(rows)
    )
    if state == "crash":
        turnhtml = (
            f'<details open><summary><span class="tn" style="color:var(--bad)">Crash</span><span class="ta">after turn 7</span><span class="tl"></span><span class="tc"></span></summary>'
            f'<div class="log"><div class="ll dmg"><span class="lk">error</span><span class="tx" style="word-break:break-word">{esc(end["error"])}</span></div></div></details>'
        ) + turnhtml.replace("<details open>", "<details>", 1)
    below = (
        '<section><div class="sh"><h2>Turns</h2><label class="switch aside"><input type="checkbox" id="hidephase" checked> Hide phase lines</label></div>'
        f'<div class="turnlist nophase" id="turns">{turnhtml}</div></section>'
    )
    body = (
        f'<section class="hero">{card}{head}<div class="rest"><div class="seats">{seats}</div></div></section>' + below
    )
    return page("game 0 · seed10-run1.jsonl", current, "runs", LIVE if state == "live" else STATIC, body, payload)


# ------------------------------------------------------------------ status


def status_page(active, current):
    K = {"PASS": ("good", "✓"), "FAIL": ("bad", "✕"), "NOT RUN": ("warn", "!"), None: ("none", "–")}
    n = {k: sum(1 for a in D.ACS if a[2] == k) for k in ("PASS", "FAIL", "NOT RUN", None)}
    if active:
        gems = "".join(
            f'<span class="gem {K[s][0]}" title="{i}: {esc(t)} ({(s + ", " + w) if s else "no entry yet"})"><b>{i[3:]}<span aria-hidden="true">{K[s][1]}</span></b>{H.SHORT[i]}</span>'
            for i, t, s, w in D.ACS
        )
        big = (
            '<div class="scroll"><table class="actable"><tr><th>Criterion</th><th>Result</th><th>What it asks</th><th>Evidence</th></tr>'
            + "".join(
                f'<tr><td>{i}</td><td>{s or "–"}</td><td>{esc(t)}</td><td class="small">{"implementer: unit tests, Pi 5" if s else "no validation entry"}</td></tr>'
                for i, t, s, w in D.ACS
            )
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
        text = f'<div>{esc(D.TASK["goal"])}</div><div class="fl">Handoff in progress · updated 2026-12-04</div>'
        hero = G.card(
            "UI polish",
            '<span class="cost"><i class="pip pW"></i></span>',
            f'<div class="gems">{gems}</div>',
            "Acceptance criteria",
            "",
            "Task — Standard",
            f'<span title="{n["PASS"]} of 9 pass">{setsym}</span>',
            text,
            f'<span style="color:var(--good)">{n["PASS"]}</span><span class="s">/</span>9',
            "TASK.md · active",
            art_big=big,
        )
        h1 = f"{n['PASS']} of 9 criteria pass"
        sub = f'<span>Standard task</span><span><b>In progress</b></span><span class="bad">{n["FAIL"]} failing</span><span>{n[None]} not started</span>'
    else:
        hero = back("No active task")
        h1, sub = "No active task", "<span>TASK.md and HANDOFF.md are neutral</span>"
    facts = (
        '<div class="facts">'
        + fact(
            "good",
            "✓",
            "Determinism",
            '<a href="r2-det-pass.html" style="color:inherit">Pass</a>',
            f"{RUN_DET}: PASS (10 seeds)",
        )
        + fact("good", "✓", "Build", "Ready", "jar and 4 Forge modules")
        + fact("none", "–", "Review", "None", "no review recorded")
        + (fact("warn", "!", "Uncommitted", "3 files") if active else fact("good", "✓", "Working tree", "Clean"))
        + "</div>"
    )
    tkey = '<span><i style="background:var(--gold)"></i>4 threads</span><span><i style="background:var(--neutral)"></i>1 thread</span><span>games/s</span>'
    head = f'<div class="head"><div class="crumb">branch <code>{"ui-polish" if active else "main"}</code></div><h1>{h1}</h1><div class="sub">{sub}</div>{facts}</div>'
    rest = (
        '<div class="rest"><div class="plates">'
        + G.plate("trend", "Throughput by run", key=tkey).replace('class="plate chart"', 'class="plate chart full"')
        + "</div></div>"
    )
    entries = "".join(
        f'<li><span>{f"<span class={chr(34)}chip {K[s][0]}{chr(34)}>{s}</span>"}</span><span>{i}: {esc(t)} <span class="who">· {w}</span></span></li>'
        for i, t, s, w in D.ACS
        if s
    )
    meas = [
        line.split(",", 6)
        for line in (pathlib.Path(__file__).parents[3] / "docs/research/measurements.csv").read_text().splitlines()[1:]
    ]
    mtable = (
        '<div class="scroll"><table><tr><th>Date</th><th>Metric</th><th class="r">Value</th><th>Source</th></tr>'
        + "".join(
            f'<tr><td>{esc(r[0])}</td><td><code>{esc(r[3])}</code></td><td class="r num">{esc(r[4])} {esc(r[5])}</td><td class="small">{esc(r[6])}</td></tr>'
            for r in meas
        )
        + "</table></div>"
    )
    build = (
        '<div class="kv"><span>Java build</span><span><span class="ok">✓</span> <code>engine-spike/target/engine-spike.jar</code></span>'
        "<span>Forge in ~/.m2</span><span>"
        + "".join(
            f'<div><code>{m}</code> <span class="muted">2.0.17-SNAPSHOT</span></div>'
            for m in ("forge-core", "forge-game", "forge-ai", "forge-gui")
        )
        + "</span>"
        f'<span>Last determinism run</span><span><span class="ok">✓</span> <a href="r2-det-pass.html">{RUN_DET}</a> · determinism: PASS (10 seeds)</span></div>'
    )
    com = "".join(
        f'<li><code>{h}</code><span>{esc(s)}</span><span class="d">{d[5:]}</span></li>' for h, d, s in D.COMMITS[:5]
    )
    dec = "".join(
        f'<li><code>{i}</code><span>{esc(t)}</span><span class="d ok">✓</span></li>' for i, t, s in D.DECISIONS
    )
    below = (
        (
            f'<div class="cols"><div><div class="sh"><h2>Validation</h2><span class="aside">HANDOFF.md · {len([a for a in D.ACS if a[2]])} entries</span></div>'
            f'<ul class="entries">{entries}</ul></div>'
            if active
            else '<div class="cols"><div><div class="sh"><h2>Validation</h2></div><p class="note">No task, so no validation entries.</p></div>'
        )
        + f'<div><div class="sh"><h2>Build and checks</h2></div>{build}</div></div>'
        f'<div class="cols"><div><div class="sh"><h2>Commits</h2><span class="aside">last 5</span></div><ul class="list">{com}</ul></div>'
        f'<div><div class="sh"><h2>Decisions</h2><span class="aside">docs/DECISIONS.md</span></div><ul class="list">{dec}</ul></div></div>'
        f'<details class="files"><summary>Measurements <span class="aside" style="margin-left:8px;font-weight:500;color:var(--muted)">{len(meas)} rows · docs/research/measurements.csv</span></summary>{mtable}</details>'
        + (
            '<details class="files"><summary>Uncommitted changes <span class="aside" style="margin-left:8px;font-weight:500;color:var(--muted)">3 files</span></summary>'
            "<pre> M HANDOFF.md\n M docs/mockups/src/dir_r2.py\n?? docs/mockups/r2-status.html</pre></details>"
            if active
            else ""
        )
    )
    body = f'<section class="hero">{hero}{head}{rest}</section>' + below
    return page(
        "brewbot status", current, "status", '<span class="live">generated 12:04:31</span>', body, {"trend": G.TREND}
    )


BUILD = [
    ("r2-runs.html", runs_page),
    ("r2-runs-empty.html", runs_empty_page),
    ("r2-batch-live.html", lambda: batch_page(live_set(), "r2-batch-live.html")),
    ("r2-batch-done.html", lambda: batch_page(done_set(), "r2-batch-done.html")),
    ("r2-batch-empty.html", batch_empty_page),
    ("r2-det-live.html", lambda: det_page("live", "r2-det-live.html")),
    ("r2-det-pass.html", lambda: det_page("pass", "r2-det-pass.html")),
    ("r2-det-fail.html", lambda: det_page("fail", "r2-det-fail.html")),
    ("r2-game-live.html", lambda: game_page("live", "r2-game-live.html")),
    ("r2-game-done.html", lambda: game_page("done", "r2-game-done.html")),
    ("r2-game-crash.html", lambda: game_page("crash", "r2-game-crash.html")),
    ("r2-status.html", lambda: status_page(True, "r2-status.html")),
    ("r2-status-none.html", lambda: status_page(False, "r2-status-none.html")),
]
