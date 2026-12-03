#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Serve brewbot's live run views and project status page over HTTP (standard library only).

Usage: scripts/serve.py [--host ADDR] [--port N] [--runs DIR]

By default it listens only on this machine's Tailscale IPv4 address (`tailscale ip -4`),
port 8000, so it is reachable from the tailnet but not from the local network. If
`tailscale` is unavailable it listens on 127.0.0.1 and says so. It listens on all
interfaces only when given `--host 0.0.0.0` or `--host ::`. There is no login: tailnet
ACLs are the access control. Pages:

  /                      runs in runs/ (live and past)
  /run/<id>              batch view, or determinism view for runs/determinism-*
  /run/<id>/game?file=F&game=N   one game: life totals by turn and each turn's log lines
  /status                project status, rebuilt from the repository on each request
  /mockups/              design mockups: static files directly inside docs/mockups/

Browsers poll about once a second and fetch only bytes appended since their last request
(/api/tail). Pages load nothing from outside this server.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import socket
import subprocess
import sys
import time
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runevents  # noqa: E402
import statuspage  # noqa: E402
from statuspage import esc, page  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# Run and event-file names: the characters the runner accepts in --label (Main.java), so any label it
# writes can be served, minus "." and "..". Names never contain a path separator.
NAME_RE = re.compile(r"^(?!\.\.?$)[A-Za-z0-9._-]{1,200}$")
TAIL_CHUNK = 4 * 1024 * 1024
# Mockup files: no leading dot (hidden files), no path separator, and one of these extensions.
MOCKUP_RE = re.compile(r"^(?!\.)[A-Za-z0-9._-]{1,200}$")
MOCKUP_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml",
                ".png": "image/png", ".md": "text/plain; charset=utf-8", ".txt": "text/plain; charset=utf-8"}
LIVE_SECONDS = 120


# ------------------------------------------------------------------ address selection

def tailscale_ipv4() -> str | None:
    try:
        out = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    for line in out.stdout.split():
        try:
            if isinstance(ipaddress.ip_address(line.strip()), ipaddress.IPv4Address):
                return line.strip()
        except ValueError:
            continue
    return None


def choose_host(requested: str | None, lookup=tailscale_ipv4) -> tuple[str, str]:
    """Returns the address to listen on and a sentence saying why."""
    if requested is not None:
        if requested.strip() == "":
            raise ValueError("--host must not be empty; use --host 0.0.0.0 to listen on all interfaces")
        note = " (all interfaces, as requested)" if requested in ("0.0.0.0", "::") else ""
        return requested, f"listening on {requested}{note} (--host)"
    ip = lookup()
    if ip:
        return ip, f"listening on the Tailscale address {ip} (from `tailscale ip -4`)"
    return "127.0.0.1", "tailscale is unavailable: listening on 127.0.0.1 only (use --host to override)"


# ------------------------------------------------------------------ runs

def run_kind(run_dir: Path) -> str:
    return "determinism" if run_dir.name.startswith("determinism-") else "batch"


def tail_has_run_end(p: Path) -> bool:
    try:
        with open(p, "rb") as f:
            size = f.seek(0, 2)
            f.seek(max(0, size - 8192))
            return b'"type":"run_end"' in f.read()
    except OSError:
        return False


def list_runs(runs: Path) -> list[dict]:
    if not runs.is_dir():
        return []
    out = []
    now = time.time()
    for d in runs.iterdir():
        if not d.is_dir() or not NAME_RE.match(d.name):
            continue
        files = runevents.run_files(d)
        mtime = runevents.last_modified(d)
        unfinished = [f for f in files if not tail_has_run_end(f)]
        if run_kind(d) == "determinism":
            log = statuspage.read_text(d / "determinism.log")
            done = "determinism: " in log
            state = "done" if done else ("live" if now - mtime < LIVE_SECONDS else "stopped")
        elif not files:
            state = "empty"
        elif unfinished:
            state = "live" if now - mtime < LIVE_SECONDS else "stopped"
        else:
            state = "done"
        out.append({"id": d.name, "kind": run_kind(d), "files": len(files), "state": state, "mtime": mtime,
                    "bytes": sum(f.stat().st_size for f in files)})
    out.sort(key=lambda r: r["mtime"], reverse=True)
    return out


# ------------------------------------------------------------------ client script

JS = r"""
const $ = (s, e=document) => e.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const body = document.body.dataset;
function clock(msg, ok){ const c = $('#clock'); if (c) { c.textContent = msg; c.className = ok ? 'ok' : 'err'; } }
const pill = (t, k='') => `<span class="pill ${k}">${esc(t)}</span>`;
const PCOL = ['var(--s1)', 'var(--s2)'];
const fmtN = (v, d=0) => v == null || !isFinite(v) ? '–' : Number(v).toFixed(d);
function ago(sec){ sec = Math.max(0, Math.round(sec));
  if (sec < 60) return sec + ' s ago'; if (sec < 3600) return Math.round(sec/60) + ' min ago';
  if (sec < 86400) return Math.round(sec/3600) + ' h ago'; return Math.round(sec/86400) + ' d ago'; }
const resultText = (r, decks) => r === 'A' || r === 'B' ? `${r} won` : r === 'timeout' ? 'timed out' : r === 'draw' ? 'draw' : r === 'crash' ? 'crashed' : String(r ?? '');

// Fetches only the bytes appended to one event file since the previous call.
class Tailer {
  constructor(run, file){ this.run = run; this.file = file; this.offset = 0; }
  async poll(){
    const out = [];
    for (let i = 0; i < 50; i++) {
      const r = await fetch(`/api/tail?run=${encodeURIComponent(this.run)}&file=${encodeURIComponent(this.file)}&offset=${this.offset}`);
      if (r.status === 409) { location.reload(); return out; }
      if (!r.ok) throw new Error(`${r.status} for ${this.file}`);
      const next = +r.headers.get('X-Next-Offset');
      const text = await r.text();
      this.offset = next;
      for (const line of text.split('\n')) { if (line.trim()) { try { out.push(JSON.parse(line)); } catch (e) {} } }
      if (r.headers.get('X-More') !== '1') break;
    }
    return out;
  }
}

async function every(ms, fn){
  for (;;) {
    try { await fn(); clock('updated ' + new Date().toLocaleTimeString(), true); }
    catch (e) { clock('update failed: ' + e.message, false); }
    await new Promise(r => setTimeout(r, ms));
  }
}

// ---- charts: inline SVG line chart with a crosshair tooltip
function niceTicks(lo, hi, n=4){
  if (hi <= lo) hi = lo + 1;
  const raw = (hi - lo) / n, mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => (hi - lo) / s <= n) || 10 * mag;
  const t = []; for (let v = Math.floor(lo / step) * step; v <= Math.ceil(hi / step) * step + step / 2; v += step) t.push(+v.toFixed(10));
  return t;
}
function lineChart(el, series, opts){
  const W = Math.max(320, el.clientWidth || 640), H = opts.height || 220, L = 40, R = opts.right ?? 16, T = 10, B = 28;
  const xs = [...new Set(series.flatMap(s => s.points.map(p => p[0])))].sort((a, b) => a - b), ys = series.flatMap(s => s.points.map(p => p[1]));
  if (!xs.length) { el.innerHTML = `<div class="empty">${esc(opts.empty || 'No data yet.')}</div>`; return; }
  let x0 = xs[0], x1 = xs[xs.length - 1]; if (x1 === x0) x1 = x0 + 1;
  const yt = niceTicks(Math.min(0, ...ys), Math.max(...ys, opts.ymax ?? 0)), y0 = yt[0], y1 = yt[yt.length - 1];
  const sx = x => L + (x - x0) / (x1 - x0) * (W - L - R), sy = y => H - B - (y - y0) / (y1 - y0) * (H - T - B);
  let g = `<svg role="img" aria-label="${esc(opts.label || '')}" viewBox="0 0 ${W} ${H}">`;
  for (const v of yt) g += `<line class="${v === 0 ? 'axis' : 'grid-line'}" x1="${L}" x2="${W-R}" y1="${sy(v)}" y2="${sy(v)}"/><text x="${L-8}" y="${sy(v)+4}" text-anchor="end">${v}</text>`;
  const xt = opts.intx ? niceTicks(x0, x1, Math.min(8, Math.max(2, Math.round((W - L - R) / 70)))).filter(v => v >= x0 && v <= x1 && Number.isInteger(v)) : [x0, x1];
  for (const v of xt) g += `<text x="${sx(v)}" y="${H-8}" text-anchor="middle">${esc(opts.xfmt ? opts.xfmt(v) : v)}</text>`;
  const dots = xs.length <= 40;
  for (const s of series) {
    if (!s.points.length) continue;
    g += `<polyline fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="${s.points.map(p => sx(p[0]).toFixed(1)+','+sy(p[1]).toFixed(1)).join(' ')}"/>`;
    if (dots) for (const p of s.points) g += `<circle cx="${sx(p[0]).toFixed(1)}" cy="${sy(p[1]).toFixed(1)}" r="3.5" fill="${s.color}" stroke="var(--card)" stroke-width="2"/>`;
  }
  g += `<line class="xh" y1="${T}" y2="${H-B}" visibility="hidden"/><g class="hl"></g><rect class="hit" x="${L}" y="0" width="${W-L-R}" height="${H}" fill="transparent"/></svg>`;
  el.innerHTML = `<div class="chart">${g}<div class="tip"></div></div>`;
  const svg = el.querySelector('svg'), tip = el.querySelector('.tip'), xh = el.querySelector('.xh'), hl = el.querySelector('.hl');
  const move = ev => {
    const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
    const xv = x0 + (px - L) / (W - L - R) * (x1 - x0);
    const x = xs.reduce((a, b) => Math.abs(b - xv) < Math.abs(a - xv) ? b : a);
    xh.setAttribute('x1', sx(x)); xh.setAttribute('x2', sx(x)); xh.setAttribute('visibility', 'visible');
    const vals = series.map(s => [s, s.points.find(p => p[0] === x)]).filter(v => v[1]);
    hl.innerHTML = vals.map(([s, p]) => `<circle cx="${sx(x)}" cy="${sy(p[1])}" r="5" fill="${s.color}" stroke="var(--card)" stroke-width="2"/>`).join('');
    tip.innerHTML = `<b>${esc(opts.tipx ? opts.tipx(x) : x)}</b>` + vals.map(([s, p]) => `<div class="row"><span class="sw" style="background:${s.color}"></span>${esc(s.name)} <b class="num" style="margin-left:auto;padding-left:12px">${esc(opts.tipy ? opts.tipy(p[1]) : p[1])}</b></div>`).join('');
    tip.style.display = 'block';
    const left = sx(x) * r.width / W, tw = tip.offsetWidth;
    tip.style.left = (left + 12 + tw > r.width ? left - tw - 12 : left + 12) + 'px'; tip.style.top = '6px';
  };
  const leave = () => { tip.style.display = 'none'; xh.setAttribute('visibility', 'hidden'); hl.innerHTML = ''; };
  svg.addEventListener('pointermove', move); svg.addEventListener('pointerleave', leave);
}
const legend = series => '<div class="legend">' + series.map(s => `<span><span class="sw" style="background:${s.color}"></span>${esc(s.name)}</span>`).join('') + '</div>';
const statTile = (k, v, d='') => `<div class="stat"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${d}</div></div>`;

// ---- run list
async function runList(){
  await every(2000, async () => {
    const runs = await (await fetch('/api/runs')).json(), now = Date.now() / 1000;
    const st = { live: ['live', 'live'], done: ['finished', 'good'], stopped: ['stopped', 'warn'], empty: ['empty', ''] };
    $('#runs').innerHTML = runs.length ? '<table><tr><th>State</th><th>Run</th><th>Kind</th><th class="r">Event files</th><th class="r">Size</th><th class="r">Last write</th></tr>' +
      runs.map(r => `<tr><td class="nw">${pill(...(st[r.state] || [r.state, '']))}</td><td><a href="/run/${encodeURIComponent(r.id)}"><b>${esc(r.id)}</b></a></td>
        <td><span class="tag">${esc(r.kind)}</span></td><td class="r num">${r.files}</td><td class="r num nw">${r.bytes < 1048576 ? (r.bytes/1024).toFixed(0) + ' KB' : (r.bytes/1048576).toFixed(1) + ' MB'}</td>
        <td class="r nw muted" title="${esc(new Date(r.mtime*1000).toLocaleString())}">${ago(now - r.mtime)}</td></tr>`).join('') + '</table>'
      : '<div class="empty">No runs yet. Start one with <code>--events runs/&lt;name&gt;</code> or <code>scripts/determinism-check.sh</code>.</div>';
    const live = runs.filter(r => r.state === 'live').length;
    $('#runsub').textContent = `${runs.length} run${runs.length === 1 ? '' : 's'} in runs/` + (live ? ` · ${live} live` : '');
  });
}

// ---- shared run state built from events
function newRun(){ return { files: {}, tailers: {}, ends: [], starts: [] }; }
function apply(run, file, evs){
  const f = run.files[file] ??= { start: null, end: null, games: {} };
  for (const ev of evs) {
    const g = ev.game !== undefined ? (f.games[ev.game] ??= { file, game: ev.game, seed: ev.seed, state: 'queued', turns: [], last: null }) : null;
    switch (ev.type) {
      case 'run_start': f.start = ev; run.starts.push(ev.t); break;
      case 'run_end': f.end = ev; break;
      case 'game_start': g.state = 'running'; g.t0 = ev.t; break;
      case 'turn': g.turns.push(ev); g.last = ev; break;
      case 'game_end': g.end = ev; g.state = ev.result === 'crash' ? 'crashed' : 'done'; run.ends.push(ev.t); break;
    }
  }
}
async function pollRun(run, id){
  const info = await (await fetch(`/api/files?run=${encodeURIComponent(id)}`)).json();
  let changed = false;
  for (const name of info.files) {
    const t = run.tailers[name] ??= new Tailer(id, name);
    const evs = await t.poll();
    if (evs.length) { apply(run, name, evs); changed = true; }
  }
  return [changed, info];
}

// ---- batch view
async function batchView(){
  const id = body.run, run = newRun();
  await every(1000, async () => {
    const [changed] = await pollRun(run, id);
    if (changed || !run.rendered) { run.rendered = true; renderBatch(run, id); }
  });
}
function lifeBars(players, maxLife){
  return '<div class="lifes">' + players.map((life, i) => {
    const w = Math.max(0, Math.min(100, life / maxLife * 100));
    return `<div class="lr"><span class="sw" style="background:${PCOL[i]}"></span><div class="lb"><i style="width:${w}%;background:${PCOL[i]}"></i></div><span class="num ${life <= 0 ? 'bad' : ''}">${life}</span></div>`;
  }).join('') + '</div>';
}
function renderBatch(run, id){
  const files = Object.entries(run.files);
  let games = [], decks = null, total = 0, threads = 0, maxTurns = null, seeds = [];
  const c = { A: 0, B: 0, timeout: 0, draw: 0, crash: 0, running: 0, done: 0 }, turnsDone = [];
  for (const [name, f] of files) {
    if (f.start) { decks = decks || [f.start.deck_a, f.start.deck_b]; total += f.start.games; threads += f.start.threads; maxTurns = f.start.max_turns;
      seeds.push(f.start.seed, f.start.seed + f.start.games - 1);
      for (let i = 0; i < f.start.games; i++) f.games[i] ??= { file: name, game: i, seed: f.start.seed + i, state: 'queued', turns: [], last: null }; }
    for (const g of Object.values(f.games)) { games.push(g);
      if (g.state === 'running') c.running++;
      if (g.end) { c.done++; const r = g.end.result; c[r] = (c[r] || 0) + 1; turnsDone.push(g.end.turns); } }
  }
  games.sort((a, b) => a.seed - b.seed || a.file.localeCompare(b.file));
  const ended = files.length > 0 && files.every(([, f]) => f.end);
  const dn = decks || ['A', 'B'];
  $('#state').innerHTML = files.length ? pill(ended ? 'finished' : 'live', ended ? 'good' : 'live') : '';
  $('#subtitle').innerHTML = decks ? `<b>${esc(dn[0])}</b> <span class="faint">vs</span> <b>${esc(dn[1])}</b> · ${total} games, seeds ${Math.min(...seeds)}–${Math.max(...seeds)} · ${threads} thread${threads === 1 ? '' : 's'}`
    + (files.length > 1 ? ` in ${files.length} JVMs` : '') + (maxTurns ? ` · up to ${maxTurns} turns` : '') : 'Waiting for the first events…';

  // games/s over time: completions per time bucket since the run started
  const t0 = Math.min(...run.starts), ends = [...run.ends].sort((a, b) => a - b);
  let pts = [];
  if (ends.length) { const span = Math.max(1, (ends[ends.length-1] - t0) / 1000), w = Math.max(5, span / 30);
    const n = Math.ceil(span / w), b = new Array(n).fill(0);
    for (const e of ends) b[Math.min(n - 1, Math.floor((e - t0) / 1000 / w))]++;
    pts = b.map((k, i) => [Math.round((i + 1) * w), +(k / w).toFixed(3)]); }
  const overall = ends.length ? ends.length / Math.max(0.001, (ends[ends.length-1] - t0) / 1000) : null;
  const after10 = files.map(([, f]) => f.end && f.end.throughput_after10).filter(v => v);
  const pct = k => c.done ? ` · ${Math.round(k / c.done * 100)}%` : '';
  const meanTurns = turnsDone.length ? turnsDone.reduce((a, b) => a + b, 0) / turnsDone.length : null;
  $('#stats').innerHTML =
    statTile('Games done', `${c.done}<small> / ${total}</small>`, `${c.running} running · ${Math.max(0, total - c.done - c.running)} queued`) +
    statTile(`<span class="sw" style="background:${PCOL[0]}"></span>A wins`, c.A, `${esc(dn[0])}${pct(c.A)}`) +
    statTile(`<span class="sw" style="background:${PCOL[1]}"></span>B wins`, c.B, `${esc(dn[1])}${pct(c.B)}`) +
    statTile('Timeouts and draws', c.timeout + c.draw, `${c.timeout} timeouts · ${c.draw} draws`) +
    statTile('Crashes', `<span class="${c.crash ? 'bad' : ''}">${c.crash}</span>`, c.crash ? 'see red tiles below' : 'none') +
    statTile('Throughput', `${fmtN(overall, 2)}<small> games/s</small>`, after10.length ? `${after10.map(v => v.toFixed(3)).join(', ')} after the first 10` : (meanTurns ? `mean ${meanTurns.toFixed(1)} turns` : 'since run start'));

  // progress: one segment per outcome, in a fixed order
  const segs = [['A wins', c.A, PCOL[0]], ['B wins', c.B, PCOL[1]], ['timeouts and draws', c.timeout + c.draw, 'var(--faint)'], ['crashes', c.crash, 'var(--bad)'],
                ['running', c.running, 'color-mix(in srgb, var(--good) 45%, transparent)']];
  $('#progress').innerHTML = `<div class="prog">` + segs.filter(s => s[1]).map(s => `<i title="${s[1]} ${esc(s[0])}" style="flex:${s[1]};background:${s[2]}"></i>`).join('')
    + (total - c.done - c.running > 0 ? `<i title="${total - c.done - c.running} queued" style="flex:${total - c.done - c.running};background:var(--sunk)"></i>` : '') + '</div>'
    + `<div class="legend" style="margin:8px 0 0">` + segs.map(s => `<span><span class="sw" style="background:${s[2]}"></span>${esc(s[0])} <b class="num">${s[1]}</b></span>`).join('')
    + `<span><span class="sw" style="background:var(--sunk);box-shadow:inset 0 0 0 1px var(--line2)"></span>queued <b class="num">${Math.max(0, total - c.done - c.running)}</b></span></div>`;
  lineChart($('#rate'), [{ name: 'games/s', color: 'var(--s1)', points: pts }],
    { height: 180, label: 'games per second over time', intx: true, xfmt: x => x + ' s', tipx: x => `${x} s after start`, tipy: y => y + ' games/s', empty: 'No finished games yet.' });
  $('#ratenote').textContent = pts.length > 1 ? `completions per ${pts[0][0]} s bucket` : '';

  const maxLife = Math.max(20, ...games.flatMap(g => g.turns.length ? g.turns[0].players.map(p => p.life) : []));
  $('#tiles').innerHTML = games.map(g => {
    const lives = g.end ? g.end.life : g.last ? g.last.players.map(p => p.life) : null;
    let foot = '', st = '';
    if (g.state === 'queued') { st = '<span class="faint">○ queued</span>'; }
    else if (g.state === 'running') { st = '<span class="good">● running</span>'; foot = `turn ${g.last ? g.last.turn + 1 : 1}`; }
    else if (g.state === 'crashed') { st = '<span class="bad">✕ crashed</span>'; foot = g.end.error || 'crash'; }
    else { const r = g.end.result; st = r === 'A' || r === 'B' ? `<span class="win"><span class="sw" style="background:${PCOL[r === 'A' ? 0 : 1]}"></span>${r} won</span>` : `<span class="warn">! ${esc(resultText(r))}</span>`;
      foot = `${g.end.turns} turns · ${(g.end.ms / 1000).toFixed(1)} s`; }
    return `<a class="tile ${g.state}" href="/run/${encodeURIComponent(id)}/game?file=${encodeURIComponent(g.file)}&game=${g.game}" title="${esc(g.file)}, game ${g.game}">
      <div class="tt"><b>#${g.game}</b><span class="faint num" title="seed ${g.seed}">${g.seed}</span><span class="st">${st}</span></div>
      ${lives ? lifeBars(lives, maxLife) : '<div class="lifes ph"></div>'}<div class="tf">${esc(foot)}</div></a>`;
  }).join('') || '<div class="empty">No games yet.</div>';
  $('#gamecount').textContent = `${games.length} games · click a tile for its turns`;
}

// ---- determinism view
// Same rule as scripts/runevents.py stream(): drop timing fields and Forge's "Match Duration" log line.
const strip = e => { const o = {}; for (const k in e) if (k !== 't' && k !== 'ms') o[k] = e[k];
  if (Array.isArray(o.log)) o.log = o.log.filter(l => !String(l).startsWith('Game Outcome: Match Duration'));
  return JSON.stringify(o); };
function divergence(a, b){
  let last = 0;
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    const x = a[i], y = b[i];
    if (x && y && strip(x) === strip(y)) { if (x.type === 'turn') last = x.turn; continue; }
    const ts = [x, y].filter(e => e && e.type === 'turn').map(e => e.turn);
    return ts.length ? Math.min(...ts) : last + 1;
  }
  return null;
}
async function determinismView(){
  const id = body.run, run = newRun(), streams = {}, logT = new Tailer(id, 'determinism.log'); let logText = '';
  await every(1000, async () => {
    const info = await (await fetch(`/api/files?run=${encodeURIComponent(id)}`)).json();
    for (const name of info.files) {
      const t = run.tailers[name] ??= new Tailer(id, name);
      const evs = await t.poll(); apply(run, name, evs);
      (streams[name] ??= []).push(...evs.filter(e => ['game_start', 'turn', 'game_end'].includes(e.type)));
    }
    if (info.has_log) { const r = await fetch(`/api/tail?run=${encodeURIComponent(id)}&file=determinism.log&offset=${logT.offset}`);
      if (r.ok) { logT.offset = +r.headers.get('X-Next-Offset'); logText += await r.text(); } }
    const seeds = {};
    for (const name of info.files) { const m = name.match(/^seed(-?\d+)-run(\d+)\.jsonl$/); if (m) (seeds[m[1]] ??= {})[m[2]] = name; }
    const n = { same: 0, diff: 0, pending: 0 };
    const rows = Object.keys(seeds).sort((a, b) => a - b).map(s => {
      const r = seeds[s], f1 = r[1] && run.files[r[1]], f2 = r[2] && run.files[r[2]];
      const done = f => f && Object.values(f.games).some(g => g.end);
      const desc = f => { if (!f) return '<span class="faint">not started</span>'; const g = Object.values(f.games)[0];
        if (!g) return '<span class="faint">starting</span>'; if (!g.end) return `<span class="good">● turn ${g.last ? g.last.turn + 1 : 1}</span>`;
        return `${esc(resultText(g.end.result))} in ${g.end.turns} turns <span class="muted num">· life ${g.end.life.join(' / ')}</span>`; };
      let verdict = pill('pending');
      if (done(f1) && done(f2)) { const d = divergence(streams[r[1]], streams[r[2]]);
        if (d === null) { verdict = pill('SAME', 'good'); n.same++; } else { verdict = pill('DIFF', 'bad') + ` <span class="small">from turn <b>${d}</b></span>`; n.diff++; } }
      else n.pending++;
      const link = nm => nm ? ` <a class="small" href="/run/${encodeURIComponent(id)}/game?file=${encodeURIComponent(nm)}&game=0">turns →</a>` : '';
      return `<tr><td class="num"><b>${esc(s)}</b></td><td>${verdict}</td><td>${desc(f1)}${link(r[1])}</td><td>${desc(f2)}${link(r[2])}</td></tr>`;
    });
    $('#pairs').innerHTML = rows.length ? '<table><tr><th>Seed</th><th>Event streams</th><th>JVM 1</th><th>JVM 2</th></tr>' + rows.join('') + '</table>'
      : '<div class="empty">No event files yet.</div>';
    const sum = logText.split('\n').find(l => l.startsWith('determinism: '));
    $('#state').innerHTML = sum ? pill(sum.includes('PASS') ? 'PASS' : 'FAIL', sum.includes('PASS') ? 'good' : 'bad') : pill('running', 'live');
    $('#stats').innerHTML = statTile('Seeds', Object.keys(seeds).length, 'each played in two JVMs') +
      statTile('Same', `<span class="${n.same ? 'good' : ''}">${n.same}</span>`, 'identical event streams') +
      statTile('Different', `<span class="${n.diff ? 'bad' : ''}">${n.diff}</span>`, n.diff ? 'first diverging turn in the table' : 'none') +
      statTile('Pending', n.pending, n.pending ? 'waiting for both runs' : 'all compared') +
      statTile('Script', sum ? pill(sum.includes('PASS') ? 'PASS' : 'FAIL', sum.includes('PASS') ? 'good' : 'bad') : pill('running', 'live'), esc(sum || 'determinism-check.sh'));
    $('#log').textContent = logText || '(no output yet)';
  });
}

// ---- game detail
const KIND = { 'Damage': 'dmg', 'Life': 'dmg', 'Land': 'land', 'Add To Stack': 'cast', 'Resolve Stack': 'res', 'Combat': 'cmb', 'Game Outcome': 'out', 'Match Result': 'out', 'Turn': 'turn' };
function logRow(l){
  const i = l.indexOf(': '), k = i > 0 && i < 24 ? l.slice(0, i) : '', t = k ? l.slice(i + 2) : l;
  return `<div class="ll ${KIND[k] || ''}"><span class="lk">${esc(k)}</span><span>${esc(t)}</span></div>`;
}
async function gameView(){
  const id = body.run, file = body.file, idx = +body.game, t = new Tailer(id, file);
  let g = { turns: [] }, start = null; const open = new Set(); let touched = false;
  $('#hidephase').addEventListener('change', () => render());
  $('#turns').addEventListener('toggle', e => { const n = +e.target.dataset.turn; touched = true; e.target.open ? open.add(n) : open.delete(n); }, true);
  function render(){
    const last = g.turns[g.turns.length - 1];
    const names = last ? last.players.map(p => p.name) : ['A', 'B'];
    const deck = n => start ? (n === 'A' ? start.deck_a : start.deck_b) : '';
    $('#state').innerHTML = g.end ? (g.end.result === 'crash' ? pill('crashed', 'bad') : pill('finished', 'good')) : g.started ? pill('live', 'live') : pill('queued');
    $('#subtitle').innerHTML = `seed <b class="num">${esc(g.seed ?? '')}</b>` + (start ? ` · <b>${esc(start.deck_a)}</b> <span class="faint">vs</span> <b>${esc(start.deck_b)}</b>` : '')
      + (g.end ? ` · ${esc(resultText(g.end.result))} after ${g.end.turns} turns in ${(g.end.ms / 1000).toFixed(1)} s` : last ? ` · turn ${last.turn + 1} in progress` : '')
      + (g.end && g.end.error ? `<div class="bad">error: ${esc(g.end.error)}</div>` : '');
    $('#players').innerHTML = names.map((n, i) => {
      const p = last ? last.players[i] : null, life = g.end ? g.end.life[i] : p ? p.life : null;
      const won = g.end && g.end.result === n;
      return `<div class="player" style="--pc:${PCOL[i]}"><div class="pn"><span class="sw" style="background:${PCOL[i]}"></span><b>${esc(n)}</b><span class="muted">${esc(deck(n))}</span>
        ${won ? pill('winner', 'good') : ''}${last && last.active === n && !g.end ? '<span class="tag">active</span>' : ''}</div>
        <div class="pl"><div class="life num ${life != null && life <= 0 ? 'bad' : ''}">${life ?? '–'}<small> life</small></div>
        <div class="zones">${['hand', 'library', 'battlefield', 'graveyard'].map(z => `<div><b class="num">${p ? p[z] : '–'}</b><span>${z}</span></div>`).join('')}</div></div></div>`;
    }).join('');
    const series = names.map((n, i) => ({ name: `${n}${deck(n) ? ' · ' + deck(n) : ''}`, color: PCOL[i], points: g.turns.map(e => [e.turn, e.players[i].life]) }));
    $('#lifelegend').innerHTML = legend(series);
    lineChart($('#life'), series, { height: 230, ymax: 20, intx: true, label: 'life totals by turn', tipx: x => `after turn ${x}`, tipy: y => `${y} life`, empty: 'No completed turn yet.' });
    const hide = $('#hidephase').checked;
    if (!touched && last) { open.clear(); open.add(last.turn); }
    $('#turns').innerHTML = g.turns.slice().reverse().map((e, j, arr) => {
      const prev = g.turns[g.turns.indexOf(e) - 1];
      const lines = e.log.filter(l => !(hide && l.startsWith('Phase: ')));
      const ai = names.indexOf(e.active);
      const lifeTxt = e.players.map((p, i) => { const d = prev ? p.life - prev.players[i].life : 0;
        return `<span class="nw"><span class="sw" style="background:${PCOL[i]}"></span> ${esc(p.name)} <b class="num">${p.life}</b>${d ? ` <span class="${d < 0 ? 'bad' : 'good'} num">${d > 0 ? '+' : '−'}${Math.abs(d)}</span>` : ''}</span>`; }).join('');
      return `<details class="turn" data-turn="${e.turn}" ${open.has(e.turn) ? 'open' : ''}><summary><span class="tn num">Turn ${e.turn}</span>
        <span class="ta"><span class="sw" style="background:${PCOL[ai] || 'var(--faint)'}"></span>${esc(e.active)}'s turn</span><span class="tl">${lifeTxt}</span>
        <span class="tc faint small">${lines.length} lines</span></summary><div class="log">${lines.map(logRow).join('') || '<div class="faint">no log lines</div>'}</div></details>`;
    }).join('') || '<div class="empty">No completed turn yet.</div>';
  }
  await every(1000, async () => {
    const evs = await t.poll(); let changed = false;
    for (const ev of evs) {
      if (ev.type === 'run_start') { start = ev; changed = true; }
      if (ev.game !== idx) continue; changed = true; g.seed = ev.seed;
      if (ev.type === 'game_start') g.started = true; else if (ev.type === 'turn') g.turns.push(ev); else if (ev.type === 'game_end') g.end = ev;
    }
    if (changed || !g.rendered) { g.rendered = true; render(); }
  });
}

({ runs: runList, batch: batchView, determinism: determinismView, game: gameView })[body.view]?.();
"""

EXTRA_CSS = """
.prog { display:flex; gap:2px; height:12px; border-radius:6px; overflow:hidden; background:var(--sunk); }
.prog i { display:block; min-width:3px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(168px, 1fr)); gap:10px; }
.tile { display:flex; flex-direction:column; gap:7px; color:var(--fg); background:var(--card); border:1px solid var(--line); border-radius:9px;
  padding:9px 11px; transition:border-color .12s, transform .12s; }
.tile:hover { text-decoration:none; border-color:var(--accent); transform:translateY(-1px); }
.tile .tt { display:flex; align-items:baseline; gap:7px; font-size:12.5px; white-space:nowrap; min-width:0; }
.tile .tt .faint { overflow:hidden; text-overflow:ellipsis; min-width:0; } .tile .tt b { font-size:13.5px; }
.tile .st { margin-left:auto; font-size:11.5px; font-weight:600; white-space:nowrap; display:inline-flex; align-items:center; gap:5px; }
.tile .tf { font-size:11.5px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-height:1.4em; }
.tile.queued { background:transparent; border-style:dashed; } .tile.queued .tt b { color:var(--muted); }
.tile.running { box-shadow:inset 3px 0 0 var(--good); } .tile.crashed { border-color:var(--bad); box-shadow:inset 3px 0 0 var(--bad); }
.tile.crashed .tf { color:var(--bad-fg); }
.lifes { display:flex; flex-direction:column; gap:4px; } .lifes.ph { height:30px; }
.lr { display:grid; grid-template-columns:10px 1fr 2.2em; gap:6px; align-items:center; font-size:12px; }
.lr .num { text-align:right; font-weight:600; }
.lb { height:6px; border-radius:3px; background:var(--sunk); overflow:hidden; box-shadow:inset 0 0 0 1px var(--line); } .lb i { display:block; height:100%; border-radius:3px; }
.win { color:var(--fg); display:inline-flex; align-items:center; gap:5px; }
.players { display:grid; grid-template-columns:repeat(auto-fit, minmax(300px, 1fr)); gap:16px; margin-bottom:16px; }
.player { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; box-shadow:inset 0 3px 0 var(--pc); }
.pn { display:flex; align-items:center; gap:8px; flex-wrap:wrap; } .pn b { font-size:15px; }
.pl { display:flex; align-items:flex-end; gap:20px; margin-top:8px; flex-wrap:wrap; }
.life { font-size:38px; font-weight:700; letter-spacing:-.03em; line-height:1; } .life small { font-size:13px; font-weight:500; color:var(--muted); letter-spacing:0; }
.zones { display:flex; gap:18px; } .zones div { display:flex; flex-direction:column; } .zones b { font-size:17px; } .zones span { font-size:11.5px; color:var(--muted); }
.turn { border-top:1px solid var(--line); } .turn:first-child { border-top:0; }
.turn > summary { display:flex; align-items:center; gap:14px; padding:9px 16px; flex-wrap:wrap; }
.turn > summary:hover { background:var(--sunk); }
.turn .tn { font-weight:650; min-width:4.6em; } .turn .ta { display:inline-flex; align-items:center; gap:6px; min-width:7.5em; color:var(--muted); }
.turn .tl { display:flex; gap:16px; } .turn .tl .sw { width:8px; height:8px; } .turn .tc { margin-left:auto; }
.log { padding:4px 16px 14px 46px; font:12.5px/1.6 ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.ll { display:grid; grid-template-columns:110px 1fr; gap:10px; } .ll .lk { color:var(--faint); text-align:right; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.ll.dmg span:last-child { color:var(--bad-fg); } .ll.cast span:last-child { color:var(--accent); } .ll.out span:last-child { font-weight:700; }
.ll.turn span:last-child { font-weight:650; }
"""


def view_page(title: str, view: str, body_html: str, **data: str) -> str:
    attrs = " ".join(f'data-{k}="{esc(v)}"' for k, v in {"view": view, **data}.items())
    html_ = page(title, body_html, JS, active="runs")
    html_ = html_.replace("<body>", f"<body {attrs}>", 1)
    return html_.replace("</style>", EXTRA_CSS + "</style>", 1)


# ------------------------------------------------------------------ HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "brewbot-serve"
    runs: Path = ROOT / "runs"
    root: Path = ROOT

    def log_message(self, fmt, *args):  # quieter than the default: only errors
        pass

    def send(self, status: int, body: bytes, ctype: str, headers: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def html(self, text: str, status: int = 200):
        self.send(status, text.encode("utf-8"), "text/html; charset=utf-8")

    def json(self, obj, status: int = 200):
        self.send(status, json.dumps(obj).encode("utf-8"), "application/json")

    def not_found(self, what: str = "not found"):
        self.html(page("not found", f'<div class="phead"><h1>Not found</h1></div><p class="sub">{esc(what)}</p>'
                          '<p><a href="/">← Runs</a></p>'), 404)

    def mockup_file(self, name: str) -> Path | None:
        """A regular file directly inside docs/mockups/ (not a symlink, not hidden), else None."""
        base = self.root / "docs" / "mockups"
        if not MOCKUP_RE.match(name) or Path(name).suffix.lower() not in MOCKUP_TYPES:
            return None
        p = base / name
        try:
            if p.is_symlink() or not p.is_file() or p.resolve().parent != base.resolve():
                return None
        except OSError:
            return None
        return p

    def mockups(self, parts: list[str]):
        if len(parts) == 2:
            p = self.mockup_file(parts[1])
            if p is None:
                return self.not_found("no such mockup")
            return self.send(200, p.read_bytes(), MOCKUP_TYPES[p.suffix.lower()])
        base = self.root / "docs" / "mockups"
        names = sorted(p.name for p in base.iterdir() if self.mockup_file(p.name) and p.suffix == ".html") \
            if base.is_dir() else []
        items = "".join(f'<tr><td><a href="/mockups/{esc(n)}">{esc(n)}</a></td></tr>' for n in names)
        return self.html(page("brewbot mockups",
            '<div class="phead"><h1>Mockups</h1></div><p class="sub">Static design mockups with synthetic data, '
            'from docs/mockups/.</p><div class="card">'
            + (f"<table>{items}</table>" if items else '<div class="empty">No mockups in docs/mockups/.</div>')
            + "</div>"))

    def run_dir(self, name: str) -> Path | None:
        if not NAME_RE.match(name):
            return None
        d = self.runs / name
        return d if d.is_dir() else None

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            self.route()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:  # noqa: BLE001 - report, keep serving
            traceback.print_exc()
            try:
                self.html(page("error", "<p>Internal error; see the server's output.</p>"), 500)
            except OSError:
                pass

    def route(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        parts = [unquote(p) for p in u.path.split("/") if p]
        if not parts:
            return self.html(view_page("brewbot runs", "runs",
                '<div class="phead"><h1>Runs</h1></div><p class="sub" id="runsub">Loading…</p>'
                '<div class="card" id="runs"><div class="empty">Loading…</div></div>'
                '<p class="faint small">Event directories under runs/. Live runs update by themselves.</p>'))
        if parts == ["status"]:
            return self.html(statuspage.render(self.root, runs=self.runs))
        if parts and parts[0] == "mockups" and len(parts) <= 2:
            return self.mockups(parts)
        if parts == ["api", "runs"]:
            return self.json(list_runs(self.runs))
        if parts == ["api", "files"]:
            d = self.run_dir(q.get("run", ""))
            if d is None:
                return self.json({"error": "no such run"}, 404)
            return self.json({"kind": run_kind(d), "files": [p.name for p in runevents.run_files(d)],
                              "has_log": (d / "determinism.log").is_file()})
        if parts == ["api", "tail"]:
            return self.tail(q)
        if len(parts) >= 2 and parts[0] == "run":
            d = self.run_dir(parts[1])
            if d is None:
                return self.not_found("no such run")
            crumbs = f'<div class="crumbs"><a href="/">Runs</a><span>/</span>'
            if len(parts) == 2:
                head = (f'{crumbs}{esc(d.name)}</div><div class="phead"><h1><code>{esc(d.name)}</code></h1>'
                        '<span id="state"></span></div>')
                if run_kind(d) == "determinism":
                    return self.html(view_page(f"{d.name} · determinism", "determinism",
                        head + '<p class="sub">Determinism check: each seed is played in two separate JVMs and their '
                        'per-turn event streams are compared, timings excluded.</p><div class="stats" id="stats"></div>'
                        '<div class="card"><div class="card-h"><h2>Seed pairs</h2></div><div id="pairs"><div class="empty">Loading…</div></div></div>'
                        '<div class="card"><details><summary class="card-h"><h2>Script output</h2><span class="aside">determinism.log</span></summary>'
                        '<div class="card-b"><pre id="log"></pre></div></details></div>', run=d.name))
                return self.html(view_page(f"{d.name} · batch", "batch",
                    head + '<p class="sub" id="subtitle">Loading…</p><div class="stats" id="stats"></div>'
                    '<div class="card"><div class="card-h"><h2>Progress</h2></div><div class="card-b" id="progress"></div></div>'
                    '<div class="card"><div class="card-h"><h2>Games per second over time</h2><span class="aside" id="ratenote"></span></div>'
                    '<div class="card-b" id="rate"></div></div>'
                    '<div class="card"><div class="card-h"><h2>Games</h2><span class="aside" id="gamecount"></span></div>'
                    '<div class="card-b"><div id="tiles" class="tiles"></div></div></div>', run=d.name))
            if len(parts) == 3 and parts[2] == "game":
                f, g = q.get("file", ""), q.get("game", "")
                if not NAME_RE.match(f) or not f.endswith(".jsonl") or not (d / f).is_file() or not g.isdigit():
                    return self.not_found("no such game")
                return self.html(view_page(f"game {g} · {d.name}", "game",
                    f'{crumbs}<a href="/run/{esc(d.name)}">{esc(d.name)}</a><span>/</span>{esc(f)}<span>/</span>game {esc(g)}</div>'
                    f'<div class="phead"><h1>Game {esc(g)}</h1><span id="state"></span></div><p class="sub" id="subtitle">Loading…</p>'
                    '<div class="players" id="players"></div>'
                    '<div class="card"><div class="card-h"><h2>Life totals by turn</h2><span class="aside">at the end of each turn</span></div>'
                    '<div class="card-b"><div id="lifelegend"></div><div id="life"></div></div></div>'
                    '<div class="card"><div class="card-h"><h2>Turns</h2><label class="aside"><input type="checkbox" id="hidephase" checked> '
                    'hide phase lines</label></div><div id="turns"></div></div>', run=d.name, file=f, game=g))
        return self.not_found()

    def tail(self, q: dict):
        d = self.run_dir(q.get("run", ""))
        name = q.get("file", "")
        if d is None or not NAME_RE.match(name) or not (name.endswith(".jsonl") or name == "determinism.log"):
            return self.json({"error": "no such file"}, 404)
        p = d / name
        if not p.is_file():
            return self.json({"error": "no such file"}, 404)
        try:
            offset = int(q.get("offset", "0"))
        except ValueError:
            offset = -1
        with open(p, "rb") as f:
            size = f.seek(0, 2)
            if offset < 0 or offset > size:
                return self.json({"error": "offset beyond end of file", "size": size}, 409)
            f.seek(offset)
            data = f.read(TAIL_CHUNK)
        end = data.rfind(b"\n") + 1  # only complete lines; a partial last line is sent on a later request
        more = offset + len(data) < size and end > 0
        self.send(200, data[:end], "text/plain; charset=utf-8",
                  {"X-Next-Offset": str(offset + end), "X-More": "1" if more else "0"})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def make_server(host: str, port: int, runs: Path, root: Path = ROOT) -> Server:
    handler = type("BoundHandler", (Handler,), {"runs": runs, "root": root})
    cls = Server
    if ":" in host:
        cls = type("Server6", (Server,), {"address_family": socket.AF_INET6})
    return cls((host, port), handler)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--host", help="address to listen on (default: the `tailscale ip -4` address, else 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--runs", type=Path, default=ROOT / "runs", help="events directory (default: runs/)")
    args = ap.parse_args(argv)
    try:
        host, why = choose_host(args.host)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    srv = make_server(host, args.port, args.runs.resolve())
    shown = f"[{host}]" if ":" in host else host
    print(f"{why}\nserving http://{shown}:{srv.server_address[1]}/  (runs: {args.runs})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
