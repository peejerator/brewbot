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
NAME_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,200}$")
TAIL_CHUNK = 4 * 1024 * 1024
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
function clock(msg){ const c = $('#clock'); if (c) c.textContent = msg; }

// Fetches only the bytes appended to one event file since the previous call.
class Tailer {
  constructor(run, file){ this.run = run; this.file = file; this.offset = 0; this.partial = ''; }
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
    try { await fn(); clock('updated ' + new Date().toLocaleTimeString()); }
    catch (e) { clock('update failed: ' + e.message); }
    await new Promise(r => setTimeout(r, ms));
  }
}

// ---- charts (inline SVG; a <title> on each mark is its tooltip)
function lineChart(series, opts){
  // series: [{name, color, points:[[x,y],...]}]
  const W = opts.width || 640, H = opts.height || 200, L = 40, R = 70, T = 10, B = 26;
  const xs = series.flatMap(s => s.points.map(p => p[0])), ys = series.flatMap(s => s.points.map(p => p[1]));
  if (!xs.length) return '<p class="muted small">No data yet.</p>';
  let x0 = Math.min(...xs), x1 = Math.max(...xs); if (x1 === x0) x1 = x0 + 1;
  let y0 = Math.min(0, ...ys), y1 = Math.max(...ys); if (y1 === y0) y1 = y0 + 1;
  const sx = x => L + (x - x0) / (x1 - x0) * (W - L - R), sy = y => H - B - (y - y0) / (y1 - y0) * (H - T - B);
  let g = `<svg role="img" viewBox="0 0 ${W} ${H}" width="100%" style="max-width:${W}px">`;
  const ticks = 4;
  for (let i = 0; i <= ticks; i++) { const v = y0 + (y1 - y0) * i / ticks, y = sy(v);
    g += `<line class="grid-line" x1="${L}" x2="${W-R}" y1="${y}" y2="${y}"/><text x="${L-6}" y="${y+4}" text-anchor="end">${+v.toFixed(opts.ydp ?? 0)}</text>`; }
  g += `<text x="${L}" y="${H-6}">${esc(opts.xfmt ? opts.xfmt(x0) : x0)}</text><text x="${W-R}" y="${H-6}" text-anchor="end">${esc(opts.xfmt ? opts.xfmt(x1) : x1)}</text>`;
  if (opts.xlabel) g += `<text x="${(L+W-R)/2}" y="${H-6}" text-anchor="middle">${esc(opts.xlabel)}</text>`;
  if (y0 < 0) g += `<line x1="${L}" x2="${W-R}" y1="${sy(0)}" y2="${sy(0)}" stroke="var(--muted)" stroke-width="1"/>`;
  for (const s of series) {
    if (!s.points.length) continue;
    g += `<polyline fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round" points="${s.points.map(p => sx(p[0]).toFixed(1)+','+sy(p[1]).toFixed(1)).join(' ')}"/>`;
    for (const p of s.points) g += `<circle cx="${sx(p[0]).toFixed(1)}" cy="${sy(p[1]).toFixed(1)}" r="4" fill="${s.color}" stroke="var(--bg)" stroke-width="2"><title>${esc(s.name)}: ${esc(opts.tip ? opts.tip(p) : p[1])}</title></circle>`;
    const last = s.points[s.points.length-1];
    if (series.length > 1) g += `<text x="${sx(last[0])+8}" y="${sy(last[1])+4}" style="fill:var(--fg)">${esc(s.name)} ${last[1]}</text>`;
  }
  return g + '</svg>';
}
function legend(series){ return '<div class="small">' + series.map(s => `<span style="margin-right:1em"><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${s.color}"></span> ${esc(s.name)}</span>`).join('') + '</div>'; }
const pill = (t, k='') => `<span class="pill ${k}">${esc(t)}</span>`;
const fmtTime = t => new Date(t).toLocaleTimeString();

// ---- run list
async function runList(){
  await every(2000, async () => {
    const runs = await (await fetch('/api/runs')).json();
    $('#runs').innerHTML = runs.length ? '<table><tr><th>Run</th><th>Kind</th><th>State</th><th>Files</th><th>Size</th><th>Last write</th></tr>' +
      runs.map(r => `<tr><td><a href="/run/${encodeURIComponent(r.id)}">${esc(r.id)}</a></td><td>${esc(r.kind)}</td><td>${pill(r.state, {live:'good', stopped:'warn'}[r.state] || '')}</td><td>${r.files}</td><td>${(r.bytes/1024).toFixed(0)} KB</td><td class="small">${esc(new Date(r.mtime*1000).toLocaleString())}</td></tr>`).join('') + '</table>'
      : '<p class="muted">No runs yet. Start one with <code>--events runs/&lt;name&gt;</code> or <code>scripts/determinism-check.sh</code>.</p>';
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
    if (changed) renderBatch(run, id);
  });
}
function renderBatch(run, id){
  const files = Object.entries(run.files);
  let games = [], decks = null, total = 0;
  const c = { A: 0, B: 0, timeout: 0, draw: 0, crash: 0, running: 0, done: 0 };
  for (const [name, f] of files) {
    if (f.start) { decks = decks || [f.start.deck_a, f.start.deck_b]; total += f.start.games;
      for (let i = 0; i < f.start.games; i++) f.games[i] ??= { file: name, game: i, seed: f.start.seed + i, state: 'queued', turns: [], last: null }; }
    for (const g of Object.values(f.games)) { games.push(g);
      if (g.state === 'running') c.running++;
      if (g.end) { c.done++; const r = g.end.result; c[r] = (c[r] || 0) + 1; } }
  }
  games.sort((a, b) => a.seed - b.seed || a.file.localeCompare(b.file));
  const ended = files.every(([, f]) => f.end);
  // games/s over time: completions per time bucket since the run started
  const t0 = Math.min(...run.starts), ends = [...run.ends].sort((a, b) => a - b);
  let pts = [];
  if (ends.length) { const span = Math.max(1, (ends[ends.length-1] - t0) / 1000), w = Math.max(5, span / 30);
    const n = Math.ceil(span / w), b = new Array(n).fill(0);
    for (const e of ends) b[Math.min(n - 1, Math.floor((e - t0) / 1000 / w))]++;
    pts = b.map((k, i) => [Math.round((i + 1) * w), +(k / w).toFixed(3)]); }
  const overall = ends.length ? (ends.length / Math.max(0.001, (ends[ends.length-1] - t0) / 1000)).toFixed(3) : '–';
  const dn = decks || ['A', 'B'];
  $('#summary').innerHTML = `<p>${pill(ended ? 'finished' : 'running', ended ? '' : 'good')} ${c.done} of ${total} games done, ${c.running} running.
    Wins: <b>A</b> ${esc(dn[0])} <b>${c.A}</b> · <b>B</b> ${esc(dn[1])} <b>${c.B}</b> · timeouts <b>${c.timeout}</b> · draws <b>${c.draw}</b> ·
    crashes <b class="${c.crash ? 'bad' : ''}">${c.crash}</b> · ${overall} games/s overall</p>` +
    files.filter(([, f]) => f.end).map(([n, f]) => `<div class="small muted">${esc(n)}: ${f.end.throughput.toFixed(3)} games/s over ${f.end.games} games` +
      (f.end.throughput_after10 ? `, ${f.end.throughput_after10.toFixed(3)} after the first 10` : '') + `, mean ${f.end.mean_turns.toFixed(1)} turns</div>`).join('');
  $('#rate').innerHTML = lineChart([{ name: 'games/s', color: 'var(--s1)', points: pts }],
    { height: 180, ydp: 2, xfmt: x => x + ' s', xlabel: 'seconds since start', tip: p => `${p[1]} games/s in the bucket ending at ${p[0]} s` });
  const label = { queued: '', running: 'good', done: '', crashed: 'bad' };
  $('#tiles').innerHTML = games.map(g => {
    const life = g.end ? g.end.life.join(' – ') : g.last ? g.last.players.map(p => p.life).join(' – ') : '';
    const turn = g.end ? `${g.end.turns} turns` : g.last ? `turn ${g.last.turn + 1}` : '';
    const res = g.end ? (g.end.result === 'crash' ? 'crash: ' + (g.end.error || '') : g.end.result === 'A' || g.end.result === 'B' ? 'won by ' + g.end.result : g.end.result) : '';
    return `<a class="tile ${g.state}" href="/run/${encodeURIComponent(id)}/game?file=${encodeURIComponent(g.file)}&game=${g.game}">
      <div><b>#${g.game}</b> <span class="muted small">seed ${g.seed}</span></div>
      <div>${pill(g.state, label[g.state])}</div><div class="small">${esc(turn)}</div><div class="small">life ${esc(life || '–')}</div><div class="small muted">${esc(res)}</div></a>`;
  }).join('');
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
      logT.offset = +r.headers.get('X-Next-Offset'); logText += await r.text(); }
    const seeds = {};
    for (const name of info.files) { const m = name.match(/^seed(-?\d+)-run(\d+)\.jsonl$/); if (m) (seeds[m[1]] ??= {})[m[2]] = name; }
    const rows = Object.keys(seeds).sort((a, b) => a - b).map(s => {
      const r = seeds[s], f1 = r[1] && run.files[r[1]], f2 = r[2] && run.files[r[2]];
      const done = f => f && Object.values(f.games).some(g => g.end);
      const desc = f => { if (!f) return '<span class="muted">not started</span>'; const g = Object.values(f.games)[0];
        if (!g) return pill('starting'); if (!g.end) return pill('running', 'good') + ` turn ${g.last ? g.last.turn + 1 : 1}`;
        return `${esc(g.end.result)} in ${g.end.turns} turns, life ${g.end.life.join(',')}`; };
      let verdict = pill('pending');
      if (done(f1) && done(f2)) { const d = divergence(streams[r[1]], streams[r[2]]);
        verdict = d === null ? pill('SAME', 'good') : pill('DIFF', 'bad') + ` first diverging turn <b>${d}</b>`; }
      const link = n => n ? `<a class="small" href="/run/${encodeURIComponent(id)}/game?file=${encodeURIComponent(n)}&game=0">detail</a>` : '';
      return `<tr><td><b>${esc(s)}</b></td><td>${desc(f1)} ${link(r[1])}</td><td>${desc(f2)} ${link(r[2])}</td><td>${verdict}</td></tr>`;
    });
    $('#pairs').innerHTML = '<table><tr><th>Seed</th><th>Run 1</th><th>Run 2</th><th>Event streams (timings excluded)</th></tr>' + rows.join('') + '</table>';
    const sum = logText.split('\n').find(l => l.startsWith('determinism: '));
    $('#detsum').innerHTML = sum ? pill(sum.includes('PASS') ? 'PASS' : 'FAIL', sum.includes('PASS') ? 'good' : 'bad') + ' ' + esc(sum) : pill('running', 'good');
    $('#log').textContent = logText;
  });
}

// ---- game detail
async function gameView(){
  const id = body.run, file = body.file, idx = +body.game, t = new Tailer(id, file);
  let g = { turns: [] }, start = null;
  $('#hidephase').addEventListener('change', () => render());
  function render(){
    const names = g.turns.length ? g.turns[0].players.map(p => p.name) : ['A', 'B'];
    const deck = n => start ? (n === 'A' ? start.deck_a : start.deck_b) : n;
    const colors = ['var(--s1)', 'var(--s2)'];
    const series = names.map((n, i) => ({ name: n + ' (' + deck(n) + ')', color: colors[i % 2], points: g.turns.map(e => [e.turn, e.players[i].life]) }));
    const state = g.end ? (g.end.result === 'crash' ? pill('crashed', 'bad') : pill('done')) : g.started ? pill('running', 'good') : pill('queued');
    $('#head').innerHTML = `${state} seed ${esc(g.seed ?? '')}` + (g.end ? ` · result <b>${esc(g.end.result)}</b> (${esc(g.end.winner)}) in ${g.end.turns} turns, life ${g.end.life.join(' – ')}, ${(g.end.ms/1000).toFixed(1)} s` + (g.end.error ? ' · error ' + esc(g.end.error) : '') : '');
    $('#life').innerHTML = legend(series) + lineChart(series, { height: 220, xlabel: 'turn', tip: p => `life ${p[1]} after turn ${p[0]}` });
    const hide = $('#hidephase').checked;
    $('#turns').innerHTML = g.turns.slice().reverse().map(e => {
      const lines = e.log.filter(l => !(hide && l.startsWith('Phase: ')));
      return `<details ${e === g.turns[g.turns.length-1] ? 'open' : ''}><summary><b>Turn ${e.turn}</b> (${esc(e.active)}) · ` +
        e.players.map(p => `${esc(p.name)}: life ${p.life}, hand ${p.hand}, library ${p.library}, battlefield ${p.battlefield}, graveyard ${p.graveyard}`).join(' · ') +
        `</summary><pre>${esc(lines.join('\n')) || '<span class="muted">no log lines</span>'}</pre></details>`;
    }).join('') || '<p class="muted">No completed turn yet.</p>';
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
.tiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(128px, 1fr)); gap:.5em; }
.tile { display:block; text-decoration:none; color:var(--fg); background:var(--card); border-radius:8px; padding:.45em .6em; border-left:4px solid var(--line); }
.tile.running { border-left-color:var(--good); } .tile.crashed { border-left-color:var(--bad); } .tile.done { border-left-color:var(--s1); }
.tile.queued { opacity:.6; }
details > summary { cursor:pointer; padding:.25em 0; }
"""


def view_page(title: str, view: str, body_html: str, **data: str) -> str:
    attrs = " ".join(f'data-{k}="{esc(v)}"' for k, v in {"view": view, **data}.items())
    html_ = page(title, body_html, JS)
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
        self.html(page("not found", f"<p>{esc(what)}</p>"), 404)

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
            return self.html(view_page("brewbot runs", "runs", '<h1>Runs</h1><div id="runs"><p class="muted">Loading…</p></div>'))
        if parts == ["status"]:
            return self.html(statuspage.render(self.root, runs=self.runs))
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
            if len(parts) == 2:
                if run_kind(d) == "determinism":
                    return self.html(view_page(f"{d.name} · determinism", "determinism",
                        f'<h1>Determinism run <code>{esc(d.name)}</code></h1><p id="detsum"></p>'
                        '<p class="muted small">Each seed is played in two separate JVMs; their per-turn event streams are compared with timings excluded.</p>'
                        '<div id="pairs"><p class="muted">Loading…</p></div><h2>Script output</h2><pre id="log"></pre>', run=d.name))
                return self.html(view_page(f"{d.name} · batch", "batch",
                    f'<h1>Run <code>{esc(d.name)}</code></h1><div id="summary"><p class="muted">Loading…</p></div>'
                    '<h2>Games per second over time</h2><div id="rate"></div><h2>Games</h2><div id="tiles" class="tiles"></div>',
                    run=d.name))
            if len(parts) == 3 and parts[2] == "game":
                f, g = q.get("file", ""), q.get("game", "")
                if not NAME_RE.match(f) or not f.endswith(".jsonl") or not (d / f).is_file() or not g.isdigit():
                    return self.not_found("no such game")
                return self.html(view_page(f"game {g} · {d.name}", "game",
                    f'<p class="small"><a href="/run/{esc(d.name)}">← {esc(d.name)}</a> · <code>{esc(f)}</code></p>'
                    f'<h1>Game {esc(g)}</h1><p id="head"></p><h2>Life totals by turn</h2><div id="life"></div>'
                    '<h2>Turns</h2><label class="small"><input type="checkbox" id="hidephase" checked> hide phase lines</label>'
                    '<div id="turns"></div>', run=d.name, file=f, game=g))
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
