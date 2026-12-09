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
  /run/<id>/game?file=F&game=N   one game: life totals by turn, a turn-by-turn replay of the board
                                 (rebuilt from the log lines), and each turn's log lines
  /status                project status, rebuilt from the repository on each request
  /mockups/              design mockups: static files directly inside docs/mockups/

Every chart traces the pointer (crosshair and tooltip). Browsers poll about once a second and fetch only bytes appended since their last request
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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runevents  # noqa: E402
import statuspage  # noqa: E402
import ui  # noqa: E402
from ui import esc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# Run and event-file names: the characters the runner accepts in --label (Main.java), so any label it
# writes can be served, minus "." and "..". Names never contain a path separator.
NAME_RE = re.compile(r"^(?!\.\.?$)[A-Za-z0-9._-]{1,200}$")
TAIL_CHUNK = 4 * 1024 * 1024
# Mockup files: no leading dot (hidden files), no path separator, and one of these extensions.
MOCKUP_RE = re.compile(r"^(?!\.)[A-Za-z0-9._-]{1,200}$")
MOCKUP_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".md": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
}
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
        out.append(
            {
                "id": d.name,
                "kind": run_kind(d),
                "files": len(files),
                "state": state,
                "mtime": mtime,
                "bytes": sum(f.stat().st_size for f in files),
            }
        )
    out.sort(key=lambda r: r["mtime"], reverse=True)
    return out


# ------------------------------------------------------------------ client script

# The live views. Each polls about once a second (the run list every 2 s), fetches only the bytes appended
# since its last request, and fills the page skeleton that route() serves. Charts come from ui.JS (UI.chart).
JS = r"""
const $ = (s, e=document) => e.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const body = document.body.dataset;
function clock(msg, ok){ const c = $('#clock'); if (c) { c.innerHTML = (ok ? '<i></i>' : '') + esc(msg); c.className = 'live' + (ok ? '' : ' err'); } }
// Sets an element's HTML only when it changed, so open <details> and focus survive the next poll.
function put(id, h){ const e = document.getElementById(id); if (e && e._h !== h) { e.innerHTML = h; e._h = h; } }
function show(id, on){ const e = document.getElementById(id); if (e) e.hidden = !on; }
function ago(sec){ sec = Math.max(0, Math.round(sec));
  if (sec < 60) return sec + ' s ago'; if (sec < 3600) return Math.round(sec/60) + ' min ago';
  if (sec < 86400) return Math.round(sec/3600) + ' h ago'; return Math.round(sec/86400) + ' d ago'; }
const size = b => b < 1048576 ? Math.round(b / 1024) + ' KB' : (b / 1048576).toFixed(1) + ' MB';
const dur = s => s >= 60 ? `${Math.floor(s / 60)} min ${Math.round(s % 60)} s` : `${Math.round(s)} s`;
const short = d => String(d ?? '').trim().split(/\s+/).pop() || '';
// What the pages call the two seats: each deck's short name ("Mono-Red Burn" -> "Burn"), with the seat letter added in a
// mirror match, or "Seat A" / "Seat B" before the run_start event names the decks.
const labels = ds => { const s = (ds || ['', '']).map(short); return s[0] && s[1] && s[0] !== s[1] ? s : s.map((x, i) => (x || 'Seat') + ' ' + 'AB'[i]); };
const resultText = (r, L) => r === 'A' || r === 'B' ? `${L ? L['AB'.indexOf(r)] : r} won` : r === 'timeout' ? 'timed out' : r === 'draw' ? 'draw' : r === 'crash' ? 'crashed' : String(r ?? '');
const orb = (k, s) => `<span class="orb ${k}" aria-hidden="true">${s}</span>`;
const fact = (k, s, label, v, t='') => `<div class="fact"${t ? ` title="${esc(t)}"` : ''}>${orb(k, s)}<div><div class="k">${label}</div><div class="v">${v}</div></div></div>`;
const line = (k, s, h) => `<div class="ab"><span class="sym ${k}" aria-hidden="true">${s}</span><span>${h}</span></div>`;
const gameHref = (id, file, game) => `/run/${encodeURIComponent(id)}/game?file=${encodeURIComponent(file)}&game=${game}`;
// The card's set symbol: a small ring with one arc per (colour, count).
function ring(parts){ const r = 9.5, c = 2 * Math.PI * r, tot = parts.reduce((a, p) => a + p[1], 0) || 1; let off = 0;
  let g = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="${r}" fill="none" stroke="var(--sunk)" stroke-width="5"/>`;
  for (const [col, v] of parts) if (v) { const ln = v / tot * c; g += `<circle cx="12" cy="12" r="${r}" fill="none" stroke="${col}" stroke-width="5" stroke-dasharray="${Math.max(.1, ln - 1.5).toFixed(2)} ${c.toFixed(2)}" stroke-dashoffset="${(-off).toFixed(2)}"/>`; off += ln; }
  return g + '</svg>'; }
// Both players' life over a game's turns, for the small cards of games in play.
function spark(turns){ const pts = [[20, 20], ...turns.map(t => t.players.map(p => p.life))]; if (pts.length < 2) return '';
  const n = pts.length, all = pts.flat(), lo = Math.min(0, ...all), hi = Math.max(20, ...all), sx = i => (i / (n - 1) * 100).toFixed(1), sy = v => (4 + (hi - v) / (hi - lo) * 32).toFixed(1);
  const pl = (k, col) => `<polyline points="${pts.map((p, i) => sx(i) + ',' + sy(p[k])).join(' ')}" fill="none" stroke="${col}" stroke-width="2.2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>`;
  return `<svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true">${pl(0, 'var(--a)')}${pl(1, 'var(--b)')}</svg>`; }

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

// ---- run list
async function runList(){
  const st = { live: ['on', '●', 'live'], done: ['good', '✓', 'finished'], stopped: ['warn', '!', 'stopped'], empty: ['none', '–', 'empty'] };
  await every(2000, async () => {
    const runs = await (await fetch('/api/runs')).json(), now = Date.now() / 1000;
    show('runs-empty', !runs.length); show('runs-list', runs.length > 0);
    if (!runs.length) return;
    const live = runs.filter(r => r.state === 'live'), files = n => `${n} file${n === 1 ? '' : 's'}`;
    put('runsub', `<span><b>${runs.length}</b> in runs/</span><span><b>${live.length}</b> live</span>`);
    put('live', live.length ? '<div class="sh"><h2>Live now</h2><span class="aside">updates by itself</span></div><div class="strips">' + live.map(r =>
      `<a class="strip" href="/run/${encodeURIComponent(r.id)}"><div class="frame"><div class="bar"><span class="dot" aria-hidden="true"></span><span class="nm">${esc(r.id)}</span></div>
      <div class="bar row2"><span><b>${esc(r.kind)}</b></span><span><b>${r.files}</b> event file${r.files === 1 ? '' : 's'}</span><span><b>${size(r.bytes)}</b></span>
      <span>written <b>${ago(now - r.mtime)}</b></span></div></div></a>`).join('') + '</div>' : '');
    put('runs', '<li class="hd" aria-hidden="true"><span></span><span>Run</span><span>Kind</span><span>Files</span><span>Size</span><span>Last write</span></li>' + runs.map(r => {
      const [k, s, t] = st[r.state] || ['none', '?', r.state];
      return `<li><a href="/run/${encodeURIComponent(r.id)}" aria-label="${esc(r.id)}, ${esc(r.kind)}, ${esc(t)}">${orb(k, s)}<span class="idc"><span class="id">${esc(r.id)}</span>
        <span class="m">${esc(r.kind)} · ${files(r.files)} · ${size(r.bytes)}</span></span><span class="kind">${esc(r.kind)}</span><span class="n">${r.files}</span>
        <span class="n">${size(r.bytes)}</span><span class="ago" title="${esc(new Date(r.mtime * 1000).toLocaleString())}">${ago(now - r.mtime)}</span></a></li>`; }).join(''));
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
function renderBatch(run, id){
  const files = Object.entries(run.files);
  let games = [], decks = null, total = 0, threads = 0, maxTurns = null, seeds = [];
  const c = { A: 0, B: 0, timeout: 0, draw: 0, crash: 0, running: 0, done: 0 };
  for (const [name, f] of files) {
    if (f.start) { decks = decks || [f.start.deck_a, f.start.deck_b]; total += f.start.games; threads += f.start.threads; maxTurns = f.start.max_turns;
      seeds.push(f.start.seed, f.start.seed + f.start.games - 1);
      for (let i = 0; i < f.start.games; i++) f.games[i] ??= { file: name, game: i, seed: f.start.seed + i, state: 'queued', turns: [], last: null }; }
    for (const g of Object.values(f.games)) { games.push(g);
      if (g.state === 'running') c.running++;
      if (g.end) { c.done++; const r = g.end.result; c[r] = (c[r] || 0) + 1; } }
  }
  if (!decks) return;  // no run_start yet: the card stays face down
  show('c-back', false); show('c-wrap', true); show('note', false); show('plates', true); show('workers-s', true);
  games.sort((a, b) => a.seed - b.seed || a.file.localeCompare(b.file));
  const ended = files.every(([, f]) => f.end), queued = Math.max(0, total - c.done - c.running);
  const [sa, sb] = labels(decks), finished = games.filter(g => g.end).sort((a, b) => a.end.t - b.end.t);
  const order = finished.map(g => [g.end.result, g.end.turns]);

  // pace: completions per time bucket since the run started
  const t0 = Math.min(...run.starts), ends = [...run.ends].sort((a, b) => a - b);
  let rate = [], mean = null;
  if (ends.length) { const span = Math.max(1, (ends[ends.length - 1] - t0) / 1000), w = Math.max(5, span / 30), n = Math.ceil(span / w), b = new Array(n).fill(0);
    for (const e of ends) b[Math.min(n - 1, Math.floor((e - t0) / 1000 / w))]++;
    rate = b.map((k, i) => [Math.round((i + 1) * w), +(k / w).toFixed(3)]); mean = ends.length / span; }
  const eta = mean ? (total - c.done) / mean : null;
  const after10 = files.map(([, f]) => f.end && f.end.throughput_after10).filter(v => v);

  // verdict: is the leader's share of decisive games clear of 50% at 95%?
  const n = c.A + c.B, [lo, hi] = n ? UI.wilson(c.A, n) : [0, 1], aLead = c.A >= c.B, lead = aLead ? sa : sb, share = n ? (aLead ? c.A : c.B) / n : 0;
  const h1 = !n ? 'No decisive game yet' : lo <= .5 && .5 <= hi ? 'Too close to call' : ended ? `${lead} won the run` : `${lead} is ahead`;
  put('h1', esc(h1));
  const [rl, rh] = aLead ? [lo, hi] : [1 - hi, 1 - lo];
  const pmNote = `Margin of error, in points: with 95% confidence ${lead}'s true win rate in this matchup is between ${Math.round(rl * 100)}% and ${Math.round(rh * 100)}%. It narrows as more games finish; while the range includes 50%, the run is too close to call.`;
  put('sub', (n ? `<b style="color:var(--${aLead ? 'a' : 'b'})">${esc(lead)} ${Math.round(share * 100)}% <abbr class="pm" title="${esc(pmNote)}">± ${Math.round((hi - lo) / 2 * 100)}</abbr></b><span class="num">${Math.max(c.A, c.B)}–${Math.min(c.A, c.B)}</span>` : '')
    + `<span>${esc(decks[0])} vs ${esc(decks[1])}</span>`);
  const crashes = games.filter(g => g.state === 'crashed');
  put('figs', `<div><span>Played</span><b>${c.done}<small> / ${total}</small></b><em>${ended ? 'all done' : `${c.running} running · ${queued} queued`}</em></div>`
    + `<div><span>Timeouts, draws</span><b>${c.timeout + c.draw}</b><em>${c.timeout} · ${c.draw}</em></div>`
    + `<div class="${c.crash ? 'bad' : ''}"><span>Crashes</span><b>${c.crash}</b><em>${crashes.slice(0, 4).map(g => g.seed).join(', ') + (crashes.length > 4 ? ' …' : '') || 'none'}</em></div>`
    + `<div><span>Throughput</span><b>${mean ? mean.toFixed(2) : '–'}<small> games/s</small></b><em>${after10.length ? 'after 10: ' + after10.map(v => v.toFixed(2)).join(', ') : ended ? 'over the run' : eta != null ? `≈ ${dur(eta)} left` : 'since the start'}</em></div>`);

  // the card
  put('c-name', `<span title="${esc(decks[0])} vs ${esc(decks[1])}">${esc(sa)} vs ${esc(sb)}</span>`);
  put('c-type', `Batch — ${total} games`);
  put('c-set', `<span title="${c.done} of ${total} done">${ring([['var(--a)', c.A], ['var(--b)', c.B], ['var(--neutral)', c.timeout + c.draw], ['var(--bad)', c.crash], ['var(--good)', c.running], ['transparent', queued]])}</span>`);
  const first = ended ? line('good', '✓', `Finished in ${dur((ends[ends.length - 1] - t0) / 1000)}.`)
    : line('good', '▸', `<b>${c.done}</b> of ${total} played${eta != null ? `, about ${dur(eta)} left` : ''}.`);
  const crashLine = crashes.length === 1 ? line('bad', '✕', `Seed ${crashes[0].seed} crashed after turn ${crashes[0].end.turns}. <a href="${gameHref(id, crashes[0].file, crashes[0].game)}">Open</a>`)
    : crashes.length ? line('bad', '✕', `${crashes.length} crashes: seeds ${crashes.slice(0, 4).map(g => `<a href="${gameHref(id, g.file, g.game)}">${g.seed}</a>`).join(', ')}${crashes.length > 4 ? ' …' : ''}.`) : '';
  put('c-text', first + crashLine + `<div class="fl" title="${threads} thread${threads === 1 ? '' : 's'} in total${maxTurns ? ', up to ' + maxTurns + ' turns' : ''}">Seeds ${Math.min(...seeds)}–${Math.max(...seeds)} on ${files.length} JVM${files.length === 1 ? '' : 's'}</div>`);
  put('c-pt', `<span class="a" title="${c.A} ${esc(decks[0])} wins">${c.A}</span><span class="s">/</span><span class="b" title="${c.B} ${esc(decks[1])} wins">${c.B}</span>`);
  put('c-col', `${esc(id)} · ${c.done}/${total}`);
  const art = $('#c-art'); UI.chart(art, art._kind || 'wr', { order, na: sa, nb: sb }); art.closest('.chart').querySelector('.key').innerHTML = UI.keys(art._kind, art._d);

  // games in play, as small cards
  const running = games.filter(g => g.state === 'running');
  put('inplay', running.length ? `<div class="sh"><h2>In play</h2><span class="aside">life, ${esc(sa)} / ${esc(sb)}</span></div><div class="hand">` + running.slice(0, 8).map(g => {
    const life = g.last ? g.last.players.map(p => p.life) : [20, 20], turn = g.last ? g.last.turn + 1 : 1;
    return `<a class="mini" href="${gameHref(id, g.file, g.game)}" title="Seed ${g.seed}, ${esc(g.file)}, turn ${turn}" aria-label="Seed ${g.seed}, turn ${turn}, life ${esc(sa)} ${life[0]}, ${esc(sb)} ${life[1]}">
      <div class="frame"><div class="bar"><span class="nm">${g.seed}</span><span class="turn">T${turn}</span></div><div class="sp">${spark(g.turns)}</div><div style="height:16px"></div></div>
      <div class="pt"><span class="a">${life[0]}</span><span class="s">/</span><span class="b">${life[1]}</span></div></a>`; }).join('') + '</div>'
    + (running.length > 8 ? `<p class="note">and ${running.length - 8} more in play</p>` : '') : '');

  // small charts
  const turnsOf = k => finished.filter(g => g.end.result === k).map(g => g.end.turns).sort((a, b) => a - b);
  const median = v => v.length ? (v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2) : null;
  const ta = turnsOf('A'), tb = turnsOf('B'), all = ta.concat(tb), b0 = all.length ? Math.floor(Math.min(...all) / 2) * 2 : 0, b1 = all.length ? Math.max(...all, b0 + 16) : 0;
  const hist = []; for (let v = b0; v <= b1; v += 2) hist.push([v, ta.filter(t => t >= v && t < v + 2).length, tb.filter(t => t >= v && t < v + 2).length]);
  UI.chart($('#len'), 'len', { hist, medA: median(ta), medB: median(tb), na: sa, nb: sb });
  UI.chart($('#pace'), 'pace', { rate, mean });

  // every game, one row per JVM
  const LIBKEY = L => [['var(--a)', `${L[0]} won`], ['var(--b)', `${L[1]} won`], ['var(--neutral)', 'Other'], ['var(--bad)', 'Crash']].map(([c, t]) => `<span><i style="background:${c}"></i>${esc(t)}</span>`).join('')
    + '<span><i style="box-shadow:inset 0 0 0 2px var(--good)"></i>Running</span><span><i style="box-shadow:inset 0 0 0 1px var(--neutral)"></i>Queued</span>';
  put('libkey', LIBKEY([sa, sb]));
  const cell = g => { const k = { queued: 'Q', running: 'R', crashed: 'X' }[g.state] || ({ A: 'A', B: 'B' }[g.end.result] || 'O');
    const t = `Seed ${g.seed}: ` + ({ Q: 'queued', R: `running, turn ${g.last ? g.last.turn + 1 : 1}`, X: `crashed after turn ${g.end ? g.end.turns : '?'}` }[k] || `${resultText(g.end.result, [sa, sb])}, ${g.end.turns} turns, ${(g.end.ms / 1000).toFixed(1)} s`);
    return k === 'Q' ? `<span class="Q" title="${esc(t)}"></span>` : `<a class="${k}" href="${gameHref(id, g.file, g.game)}" title="${esc(t)}" aria-label="${esc(t)}"></a>`; };
  put('workers', files.map(([name, f]) => { const gs = Object.values(f.games).sort((a, b) => a.seed - b.seed), done = gs.filter(g => g.end).length;
    return `<div class="wrow"><code title="${esc(name)}${f.start ? `, seeds ${f.start.seed}–${f.start.seed + f.start.games - 1}` : ''}">${esc(name.replace(/\.jsonl$/, ''))}</code>
      <div class="library" style="--cols:${Math.max(1, Math.min(50, gs.length))};--colsm:${Math.max(1, Math.min(25, gs.length))}">${gs.map(cell).join('')}</div>
      <span class="val"><b>${done}</b>/${f.start ? f.start.games : gs.length}<small>${size(run.tailers[name]?.offset || 0)}</small></span></div>`; }).join(''));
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
    renderDeterminism(id, run, streams, logText, info);
  });
}
function renderDeterminism(id, run, streams, logText, info){
  const seeds = {};
  for (const name of info.files) { const m = name.match(/^seed(-?\d+)-run(\d+)\.jsonl$/); if (m) (seeds[m[1]] ??= {})[m[2]] = name; }
  const keys = Object.keys(seeds).sort((a, b) => a - b), N = keys.length;
  const sum = logText.split('\n').find(l => l.startsWith('determinism: '));
  const script = sum ? (sum.includes('PASS') ? 'PASS' : 'FAIL') : 'running';
  if (!N && !sum) return;  // nothing yet: the card stays face down
  show('c-back', false); show('c-wrap', true); show('note', false);
  const game = f => f && Object.values(f.games)[0], done = f => !!(game(f) && game(f).end);
  const n = { same: 0, diff: 0, pending: 0 }; let firstDiff = null, maxT = 1;
  const rows = keys.map(s => {
    const r = seeds[s], f1 = r[1] && run.files[r[1]], f2 = r[2] && run.files[r[2]];
    let d = null, v = 'pending';
    if (done(f1) && done(f2)) { d = divergence(streams[r[1]], streams[r[2]]); if (d === null) { v = 'same'; n.same++; } else { v = 'diff'; n.diff++; firstDiff ??= [s, d]; } }
    else n.pending++;
    for (const f of [f1, f2]) if (game(f)) maxT = Math.max(maxT, game(f).turns.length);
    return { s, r, f1, f2, d, v };
  });
  const lane = (f, d) => { const g = game(f); if (!g) return '<i class="wait"></i>'; const k = Math.max(1, g.turns.length);
    return `<i class="${d ? 'diff' : g.end ? '' : 'run'}" style="width:${(k / maxT * 100).toFixed(1)}%;--n:${k}${d ? `;--d:${((d - 1) / k * 100).toFixed(1)}%` : ''}"></i>`; };
  put('c-art', `<div class="lanes" style="grid-template-rows:repeat(${N}, minmax(0,1fr)) auto">` + rows.map(x =>
    `<div class="lane" title="Seed ${esc(x.s)}: ${x.v === 'diff' ? 'different from turn ' + x.d : x.v}"><span class="sd">${esc(x.s)}</span><div class="tw">${lane(x.f1, x.d)}${lane(x.f2, x.d)}</div></div>`).join('')
    + `<div class="ax"><span>turn 1</span><span>${maxT}</span></div></div>`);
  put('c-type', `Check — ${N} seed${N === 1 ? '' : 's'} × 2 JVMs`);
  put('c-set', `<span title="${n.same} same, ${n.diff} different, ${n.pending} pending">${ring([['var(--good)', n.same], ['var(--bad)', n.diff], ['transparent', n.pending]])}</span>`);
  const running = rows.find(x => x.v === 'pending' && (game(x.f1) || game(x.f2)));
  const runningText = running ? (() => { const f = done(running.f1) ? running.f2 : running.f1, g = game(f); return `Seed ${esc(running.s)}, ${f === running.f2 ? 'second' : 'first'} JVM, turn ${g ? g.turns.length + 1 : 1}.`; })() : 'Comparing as both runs of a seed finish.';
  put('c-text', (script === 'PASS' ? line('good', '✓', `<b>${esc(sum)}</b>`) : script === 'FAIL' ? line('bad', '✕', `<b>determinism: FAIL</b>${firstDiff ? `. Seed ${esc(firstDiff[0])} differs from turn ${firstDiff[1]}.` : ''}`)
    : line('good', '▸', runningText)) + '<div class="fl">Per-turn event streams, timings excluded.</div>');
  put('c-pt', `<span style="color:var(--${n.diff ? 'bad' : 'good'})">${n.same}</span><span class="s">/</span>${N}`);
  put('c-col', esc(id));
  put('h1', esc(n.diff ? (n.diff === 1 ? `Seed ${firstDiff[0]} diverges at turn ${firstDiff[1]}` : `${n.diff} of ${N} seeds diverge`)
    : script === 'PASS' || (!n.pending && N) ? `All ${N} seeds identical` : `${n.same} of ${N} seeds match so far`));
  put('facts', fact(n.same ? 'good' : 'none', '✓', 'Same', n.same, 'identical event streams') + fact(n.diff ? 'bad' : 'none', n.diff ? '✕' : '–', 'Different', n.diff, 'first diverging turn in the table')
    + fact('none', n.pending ? '…' : '–', 'Pending', n.pending, 'waiting for both runs') + fact({ PASS: 'good', FAIL: 'bad' }[script] || 'on', { PASS: '✓', FAIL: '✕' }[script] || '●', 'Script', script, sum || 'determinism-check.sh'));
  const desc = (f, nm) => { const g = game(f); if (!g) return f ? '<span>starting</span>' : '<span>not started</span>';
    if (!g.end) return `<b class="up">● turn ${g.turns.length + 1}</b><a href="${gameHref(id, nm, 0)}">turns →</a>`;
    return `${esc(resultText(g.end.result, f.start && labels([f.start.deck_a, f.start.deck_b])))} in ${g.end.turns} turns <span>· life ${g.end.life.join(' / ')}</span><a href="${gameHref(id, nm, 0)}">turns →</a>`; };
  const verdict = x => x.v === 'diff' ? `<span class="chip bad">DIFF</span><span class="from">from turn ${x.d}</span>` : x.v === 'same' ? '<span class="chip good">SAME</span>'
    : game(x.f1) || game(x.f2) ? '<span class="chip live">running</span>' : '<span class="chip none">pending</span>';
  put('pairs', '<li class="hd" aria-hidden="true"><span>Seed</span><span>Event streams</span><span>JVM 1</span><span>JVM 2</span></li>' + rows.map(x => x.f1 || x.f2
    ? `<li><span class="s">${esc(x.s)}</span><span>${verdict(x)}</span><span class="j"><em>JVM 1 · </em>${desc(x.f1, x.r[1])}</span><span class="j"><em>JVM 2 · </em>${desc(x.f2, x.r[2])}</span></li>`
    : `<li class="nos"><span class="s">${esc(x.s)}</span><span>${verdict(x)}</span><span class="j">not started</span><span class="j"></span></li>`).join(''));
  put('log', logText ? logText.split('\n').map(l => `<span class="${l.startsWith('SAME') || l.includes('PASS') ? 'ok2' : l.startsWith('DIFF') || l.includes('FAIL') ? 'bad2' : ''}">${esc(l)}</span>`).join('\n') : '(no output yet)');
}

// ---- game detail
const KIND = { 'Damage': 'dmg', 'Life': 'life', 'Land': 'land', 'Add To Stack': 'cast', 'Resolve Stack': 'res', 'Combat': 'cmb', 'Game Outcome': 'out', 'Match Result': 'out',
               'Turn': 'turnl', 'Phase': 'phase', 'Mana': 'phase' };
// Card names as Forge logs them, "Name (id)", in bold with the id faint.
function cards(t){ let out = '', i = 0; for (const m of t.matchAll(/([A-Z][A-Za-z',\- ]*?) \((\d+)\)/g)) {
  out += esc(t.slice(i, m.index)) + `<span class="cn">${esc(m[1])}</span> <span class="cid">(${m[2]})</span>`; i = m.index + m[0].length; } return out + esc(t.slice(i)); }
function logRow(l){
  const i = l.indexOf(': '), k = i > 0 && i < 24 ? l.slice(0, i) : '', t = k ? l.slice(i + 2) : l;
  return `<div class="ll ${KIND[k] || ''}"><span class="lk">${esc(k)}</span><span class="tx">${cards(t)}</span></div>`;
}
// Board after each turn, rebuilt from the log lines; the event's battlefield counts stay authoritative.
function replay(turns, names){
  const P = n => names.indexOf(n), board = [[], []], states = []; let pending = [];
  const idn = /^(.+?) \((\d+)\)$/;
  const find = (nm, id) => { for (const s of [0, 1]) { const c = board[s].find(c => c.id === id); if (c) return [s, c]; }
    for (const s of [0, 1]) { const c = board[s].find(c => c.id == null && c.name === nm); if (c) { c.id = id; return [s, c]; } } return null; };
  const list = s => s.replace(/\.$/, '').split(/, | and /).map(x => x.trim().match(idn)).filter(Boolean).map(m => [m[1], m[2]]);
  for (const e of turns) {
    for (const s of [0, 1]) for (const c of board[s]) { c.isNew = false; c.att = false; c.blk = false; c.dmg = 0; }
    const acts = [], gone = [[], []];
    const lines = e.log.flatMap(l => l.split('\n'));
    let k = '';
    for (const raw of lines) {
      const i = raw.indexOf(': '); let t = raw;
      if (i > 0 && i < 24) { k = raw.slice(0, i); t = raw.slice(i + 2); }  // continuation lines keep the previous key
      let m;
      if (k === 'Land' && (m = t.match(/^(\S+) played (.+) \((\d+)\)$/))) {
        const s = P(m[1]); if (s < 0) continue; board[s].push({ name: m[2], id: m[3], land: true, isNew: true }); acts.push({ k: 'land', s, name: m[2] });
      } else if (k === 'Add To Stack' && (m = t.match(/^(\S+) cast (.+?)(?: targeting \[(.*)\])?$/))) {
        const s = P(m[1]); if (s < 0) continue; pending.push({ s, name: m[2] }); acts.push({ k: 'cast', s, name: m[2], target: m[3] ? m[3].replace(/ \(\d+\)/g, '') : '' });
      } else if (k === 'Resolve Stack' && (m = t.match(/^([^()\[]+?) - (Creature|Artifact|Enchantment|Planeswalker|Legendary)\b\s*(.*)$/))) {
        const j = pending.findIndex(p => p.name === m[1]); const s = j >= 0 ? pending[j].s : -1; if (j >= 0) pending.splice(j, 1);
        if (s >= 0) { const pt = (m[3].match(/(\d+) \/ (\d+)/) || []).slice(1).join('/'); board[s].push({ name: m[1], id: null, pt, isNew: true }); }
      } else if (k === 'Resolve Stack' && (m = t.match(/^(.+?) \((\d+)\) - Attach .+? \((\d+)\) to (.+?) \((\d+)\)\.?$/))) {
        const j = pending.findIndex(p => p.name === m[1]); const s = j >= 0 ? pending[j].s : -1; if (j >= 0) pending.splice(j, 1);
        if (s >= 0 && !find(m[1], m[2])) board[s].push({ name: m[1], id: m[2], aura: m[4], isNew: true });
      } else if (k === 'Combat' && (m = t.match(/^(\S+) assigned (.+) to attack (\S+?)\.?$/))) {
        const s = P(m[1]); const xs = list(m[2]); for (const [nm, id] of xs) { const f = find(nm, id); if (f) f[1].att = true; }
        acts.push({ k: 'attack', s, names: xs.map(x => x[0]), target: m[3] });
      } else if (k === 'Combat' && (m = t.match(/^(\S+) assigned (.+) to block (.+) \((\d+)\)\.?$/))) {
        const s = P(m[1]); const xs = list(m[2]); for (const [nm, id] of xs) { const f = find(nm, id); if (f) f[1].blk = true; }
        acts.push({ k: 'block', s, names: xs.map(x => x[0]), target: m[3] });
      } else if (k === 'Damage' && (m = t.match(/^(.+?) \((\d+)\) deals (\d+) (combat |non-combat )?damage to (.+?)\.?$/))) {
        const f = find(m[1], m[2]); const tm = m[5].match(idn); let ts = P(m[5]);
        if (tm) { const g = find(tm[1], tm[2]); if (g) { g[1].dmg += +m[3]; ts = g[0]; } }
        acts.push({ k: 'dmg', s: f ? f[0] : -1, name: m[1], n: +m[3], combat: m[4] === 'combat ', target: tm ? tm[1] : m[5], ts, player: !tm });
      } else if (k === 'Zone Change' && (m = t.match(/^(.+?) \((\d+)\) was put into (\w+) from Battlefield/))) {
        const f = find(m[1], m[2]); if (f) { board[f[0]].splice(board[f[0]].indexOf(f[1]), 1); gone[f[0]].push(f[1].name); }
        acts.push({ k: 'die', s: f ? f[0] : -1, name: m[1], to: m[3] });
      } else if (k === 'Life' && (m = t.match(/^(?:Life: )?(\S+) (-?\d+) > (-?\d+)$/))) {
        acts.push({ k: 'life', s: P(m[1]), from: +m[2], to: +m[3] });
      }
    }
    pending = [];  // spells resolve within the turn they are cast
    // Reconcile with the authoritative count: drop unidentified creatures first, then the oldest; pad with unknown cards.
    const st = e.players.map((p, s) => {
      const want = p.battlefield; let cards = board[s];
      while (cards.length > want) { let j = cards.findIndex(c => !c.land && c.id == null); if (j < 0) j = cards.findIndex(c => !c.land); if (j < 0) j = 0; cards.splice(j, 1); }
      const unknown = Math.max(0, want - cards.length);
      return { cards: cards.map(c => ({ ...c })), unknown, gone: gone[s] };
    });
    states.push({ turn: e.turn, active: e.active, players: e.players, sides: st, acts });
  }
  return states;
}

// ---- turn replay: the board after each turn, step by step
const BASIC = { Mountain: 'pR', Forest: 'pG', Island: 'pU', Plains: 'pW', Swamp: 'pB' };
const ACT = { land: ['◆', 'played'], cast: ['✦', 'cast'], attack: ['⚔', ''], block: ['⛊', ''], dmg: ['✸', ''], die: ['✕', ''] };
function actChip(a, names, raw){  // names: the seats' labels; raw: their names in the events (A, B)
  const seat = n => names[raw.indexOf(n)] ?? n;
  const who = a.s === 0 || a.s === 1 ? a.s : -1, c = who < 0 ? 'n' : who ? 'b' : 'a', nm = who < 0 ? '' : `<b>${esc(names[who])}</b> `;
  let t = '';
  if (a.k === 'land') t = `${nm}played <span class="cn">${esc(a.name)}</span>`;
  else if (a.k === 'cast') t = `${nm}cast <span class="cn">${esc(a.name)}</span>${a.target ? ` → ${esc(a.target.split(', ').map(seat).join(', '))}` : ''}`;
  else if (a.k === 'attack') t = `${a.names.map(n => `<span class="cn">${esc(n)}</span>`).join(', ')} attack${a.names.length === 1 ? 's' : ''} <b>${esc(seat(a.target))}</b>`;
  else if (a.k === 'block') t = `${a.names.map(n => `<span class="cn">${esc(n)}</span>`).join(', ')} block${a.names.length === 1 ? 's' : ''} ${esc(a.target)}`;
  else if (a.k === 'dmg') t = `<span class="cn">${esc(a.name)}</span> deals <b class="dn">${a.n}</b> to ${a.player ? `<b>${esc(seat(a.target))}</b>` : `<span class="cn">${esc(a.target)}</span>`}`;
  else if (a.k === 'die') t = `<span class="cn">${esc(a.name)}</span> ${a.to === 'Graveyard' ? 'died' : `went to ${esc(a.to.toLowerCase())}`}`;
  else return '';
  return `<li class="act ${a.k} s${c}"><span class="ai" aria-hidden="true">${ACT[a.k][0]}</span><span>${t}</span></li>`;
}
function permCard(c, s){
  const st = [c.isNew ? 'new' : '', c.att ? 'att' : '', c.blk ? 'blk' : ''].filter(Boolean).join(' ');
  const badges = (c.att ? '<i class="bd att" title="attacking">⚔</i>' : '') + (c.blk ? '<i class="bd blk" title="blocking">⛊</i>' : '') + (c.dmg ? `<i class="bd dmg" title="damage taken this turn">−${c.dmg}</i>` : '');
  const tip = `${c.name}${c.pt ? ` ${c.pt}` : ''}${c.aura ? `, on ${c.aura}` : ''}${c.isNew ? ', new this turn' : ''}${c.att ? ', attacked' : ''}${c.blk ? ', blocked' : ''}${c.dmg ? `, took ${c.dmg} damage` : ''}`;
  return `<div class="pc ${st}" title="${esc(tip)}"><span class="pn">${esc(c.name)}</span>${c.aura ? `<span class="on">on ${esc(c.aura)}</span>` : ''}${c.pt ? `<span class="pp">${esc(c.pt)}</span>` : ''}${badges}</div>`;
}
function sideHtml(st, s, prev, names, decks, live, active){
  const side = st.sides[s], p = st.players[s], was = prev ? prev.players[s].life : 20, d = p.life - was;
  const perms = side.cards.filter(c => !c.land), lands = {};
  for (const c of side.cards.filter(c => c.land)) { const l = lands[c.name] ??= { n: 0, nw: 0 }; l.n++; if (c.isNew) l.nw++; }
  const backs = (n, cls) => Array.from({ length: Math.min(n, 8) }, (_, k) => `<i class="cb" style="--i:${k}"></i>`).join('');
  const zone = (k, n, cls) => `<div class="zn ${cls}" title="${n} card${n === 1 ? '' : 's'} in ${k}"><span class="stk">${n ? backs(n) : '<i class="cb none"></i>'}</span><span class="zc"><b>${n}</b> ${k}</span></div>`;
  return `<div class="side s${s ? 'b' : 'a'}${active ? ' turn' : ''}" style="--pc:var(--${s ? 'b' : 'a'})">
    <div class="seat"><div class="who"><b>${esc(decks[s] || names[s])}</b><span>seat ${esc(p.name)}</span>${active ? '<span class="tag">active</span>' : ''}</div>
      <div class="lf"><span class="v${p.life <= 0 ? ' dead' : ''}">${p.life}</span>${d ? `<span class="${d < 0 ? 'dn' : 'up'}">${d > 0 ? '+' : '−'}${Math.abs(d)}</span>` : ''}<small>life</small></div>
      <div class="zns">${zone('hand', p.hand, 'zh')}${zone('library', p.library, 'zl')}${zone('graveyard', p.graveyard, 'zg')}</div></div>
    <div class="field"><div class="perms">${perms.map(c => permCard(c, s)).join('')}${Array.from({ length: side.unknown }, () => '<div class="pc unk" title="A permanent the log does not name"><span class="pn">?</span></div>').join('')}${perms.length || side.unknown ? '' : '<span class="nil">no creatures or other permanents</span>'}</div>
      <div class="lands">${Object.entries(lands).map(([n, l]) => `<span class="ld${l.nw ? ' new' : ''}" title="${esc(n)}: ${l.n}${l.nw ? `, ${l.nw} played this turn` : ''}"><i class="pip ${BASIC[n] || 'pN'}"></i>${esc(n)} <b>×${l.n}</b>${l.nw ? '<em>+1</em>' : ''}</span>`).join('') || '<span class="nil">no lands</span>'}</div>
      ${side.gone.length ? `<div class="gone">left play: ${side.gone.map(n => `<span class="cn">${esc(n)}</span>`).join(', ')}</div>` : ''}</div></div>`;
}
async function gameView(){
  const id = body.run, file = body.file, idx = +body.game, t = new Tailer(id, file);
  let g = { turns: [] }, start = null; const open = new Set(); let touched = false;
  const deck = n => start ? (n === 'A' ? start.deck_a : n === 'B' ? start.deck_b : '') : '';
  const lab = n => (start ? labels([start.deck_a, start.deck_b]) : ['A', 'B'])['AB'.indexOf(n)] ?? n;
  let sel = null, timer = null, states = [];  // sel: index into states, null follows the latest turn
  const go = i => { if (!states.length) return; i = Math.max(0, Math.min(states.length - 1, i)); sel = i === states.length - 1 && !g.end ? null : i; drawReplay(); };
  const cur = () => sel ?? states.length - 1;
  const stop = () => { clearInterval(timer); timer = null; drawReplay(); };
  const play = () => { if (timer) return stop(); if (cur() >= states.length - 1) go(0); timer = setInterval(() => { if (cur() >= states.length - 1) return stop(); go(cur() + 1); }, 1200); drawReplay(); };
  $('#replay').addEventListener('click', e => { const b = e.target.closest('button[data-go]'); if (!b) return; const v = b.dataset.go;
    if (v === 'play') return play(); if (timer) stop();
    if (v === 'log') { const d = $(`#turns details[data-turn="${states[cur()].turn}"]`); if (d) { d.open = true; d.scrollIntoView({ behavior: 'smooth', block: 'start' }); } return; }
    go(v === 'first' ? 0 : v === 'last' ? states.length - 1 : cur() + (+v)); });
  document.addEventListener('keydown', e => { if (e.target.closest?.('input, textarea, select, dialog') || e.altKey || e.ctrlKey || e.metaKey || !states.length || $('#replay-s').hidden) return;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); if (timer) stop(); go(cur() + (e.key === 'ArrowLeft' ? -1 : 1)); } });
  function drawReplay(){
    if (!states.length) { show('replay-s', false); return; } show('replay-s', true);
    const i = cur(), st = states[i], raw = st.players.map(p => p.name), names = raw.map(lab), decks = raw.map(deck);
    const ai = raw.indexOf(st.active), latest = i === states.length - 1;
    put('rp-now', `<b>Turn ${st.turn}</b> <span class="sw" style="background:var(--${ai === 1 ? 'b' : 'a'})"></span>${esc(lab(st.active))}'s turn <span class="muted">· ${i + 1} of ${states.length}${latest && !g.end ? ' · following live' : ''}</span>`);
    $('#rp-play').textContent = timer ? '❚❚' : '▶'; $('#rp-play').setAttribute('aria-label', timer ? 'Pause' : 'Play from here');
    $('#replay').querySelector('[data-go="-1"]').disabled = $('#replay').querySelector('[data-go="first"]').disabled = i === 0;
    $('#replay').querySelector('[data-go="1"]').disabled = $('#replay').querySelector('[data-go="last"]').disabled = latest;
    UI.chart($('#rp-tl'), 'life', { life: states.map(s => [s.turn, s.players[0].life, s.players[1].life]), active: states.map(s => s.active), na: lab('A'), nb: lab('B'), sel: st.turn, pick: j => { if (timer) stop(); go(j); } });
    const acts = st.acts.map(a => actChip(a, names, raw)).filter(Boolean);
    put('rp-board', sideHtml(st, 1, states[i - 1], names, decks, !g.end, ai === 1)
      + `<div class="mid"><ol class="acts">${acts.join('') || '<li class="act none"><span class="ai">·</span><span>Nothing cast, played or attacked.</span></li>'}</ol></div>`
      + sideHtml(st, 0, states[i - 1], names, decks, !g.end, ai === 0));
  }
  $('#hidephase').addEventListener('change', e => $('#turns').classList.toggle('nophase', e.target.checked));
  $('#turns').addEventListener('toggle', e => { const n = e.target.dataset.turn; if (n === undefined) return; touched = true; e.target.open ? open.add(n) : open.delete(n); }, true);
  function render(){
    if (!g.started && !g.turns.length) return;  // queued: the card stays face down
    show('c-back', false); show('c-wrap', true); show('note', false);
    const last = g.turns[g.turns.length - 1], end = g.end;
    const names = last ? last.players.map(p => p.name) : ['A', 'B'];
    const lives = end ? end.life : last ? last.players.map(p => p.life) : [20, 20];
    const next = last ? (names.find(n => n !== last.active) || names[0]) : names[0];
    const crashed = end && end.result === 'crash';
    put('h1', esc(!end ? `Turn ${last ? last.turn + 1 : 1}, ${lab(next)} to play` : crashed ? `Crashed after turn ${end.turns}`
      : end.result === 'A' || end.result === 'B' ? `${lab(end.result)} won on turn ${end.turns}` : `${resultText(end.result)[0].toUpperCase() + resultText(end.result).slice(1)} after ${end.turns} turns`));
    put('sub', `<span>seed <b>${esc(g.seed ?? '')}</b></span>` + (start ? `<span>${esc(start.deck_a)} vs ${esc(start.deck_b)}</span>` : '') + (end ? `<span>${(end.ms / 1000).toFixed(1)} s</span>` : ''));
    put('c-name', `Seed ${esc(g.seed ?? '')} · game ${idx}`);
    put('c-type', start ? `${esc(lab('A'))} vs ${esc(lab('B'))}` : 'Game');
    put('c-set', orb(!end ? 'on' : crashed ? 'bad' : 'good', !end ? '●' : crashed ? '✕' : '✓').replace('class="orb', 'class="orb sm'));
    put('c-text', (!end ? line('good', '▸', `Turn ${last ? last.turn + 1 : 1} in progress.`) : crashed ? line('bad', '✕', `Crashed after turn ${end.turns}, ${(end.ms / 1000).toFixed(1)} s in.`)
      + (end.error ? `<div class="errline" title="${esc(end.error)}">${esc(end.error)}</div>` : '') : line('good', '✓', `${esc(resultText(end.result, [lab('A'), lab('B')]))} on turn ${end.turns} in ${(end.ms / 1000).toFixed(1)} s.`))
      + `<div class="fl">${esc(file)} · game ${idx}</div>`);
    put('c-pt', `<span class="a">${lives[0]}</span><span class="s">/</span><span class="b">${lives[1]}</span>`);
    put('c-col', esc(id));
    put('logkey', start ? `in Forge's log lines, A is ${esc(start.deck_a)} and B is ${esc(start.deck_b)}` : '');
    $('#c-art').closest('.chart').querySelector('.key').innerHTML = start ? `<span><i style="background:var(--a)"></i>${esc(start.deck_a)}</span><span><i style="background:var(--b)"></i>${esc(start.deck_b)}</span>` : '';
    UI.chart($('#c-art'), 'life', { life: g.turns.map(e => [e.turn, e.players[0].life, e.players[1].life]), active: g.turns.map(e => e.active), na: lab('A'), nb: lab('B'), crash: crashed, live: !end });
    put('seats', names.map((n, i) => { const p = last ? last.players[i] : null;
      const tags = (end && end.result === n ? '<span class="tag win">winner</span>' : '') + (!end && next === n ? '<span class="tag">to play</span>' : '');
      return `<div class="seatrow" style="--pc:var(--${i ? 'b' : 'a'})"><div class="who"><b>${esc(deck(n) || lab(n))}</b>seat ${esc(n)}${tags}</div><div class="life">${lives[i] ?? '–'}<small>life</small></div>
        <div class="zones">${['hand', 'library', 'battlefield', 'graveyard'].map(z => `<div><b>${p ? p[z] : '–'}</b><span>${z}</span></div>`).join('')}</div></div>`; }).join(''));
    if (!touched && last) { open.clear(); open.add(String(crashed ? 'crash' : last.turn)); }
    const rows = g.turns.map((e, j) => { const prev = g.turns[j - 1], ai = names.indexOf(e.active);
      const lifeTxt = e.players.map((p, i) => { const d = prev ? p.life - prev.players[i].life : 0;
        return `<span><span class="sw" style="background:var(--${i ? 'b' : 'a'})"></span> ${esc(lab(p.name))} <b>${p.life}</b>${d ? ` <span class="${d < 0 ? 'dn' : 'up'}">${d > 0 ? '+' : '−'}${Math.abs(d)}</span>` : ''}</span>`; }).join('');
      return `<details data-turn="${e.turn}"${open.has(String(e.turn)) ? ' open' : ''}><summary><span class="tn">Turn ${e.turn}</span><span class="ta"><span class="sw" style="background:var(--${ai === 1 ? 'b' : 'a'})"></span>${esc(lab(e.active))}'s turn</span>
        <span class="tl">${lifeTxt}</span><span class="tc">${e.log.length} lines</span></summary><div class="log">${e.log.map(logRow).join('') || '<div class="ll"><span class="lk"></span><span class="tx">no log lines</span></div>'}</div></details>`; });
    if (crashed) rows.push(`<details data-turn="crash"${open.has('crash') ? ' open' : ''}><summary><span class="tn" style="color:var(--bad)">Crash</span><span class="ta">after turn ${end.turns}</span><span class="tl"></span><span class="tc"></span></summary>
      <div class="log"><div class="ll dmg"><span class="lk">error</span><span class="tx" style="word-break:break-word">${esc(end.error || 'crash')}</span></div></div></details>`);
    put('turns', rows.reverse().join('') || '<p class="empty">No completed turn yet.</p>');
    states = replay(g.turns, names); drawReplay();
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

# Extra styles for the live views on top of ui.CSS: rows of games per JVM sized to the file's game count.
EXTRA_CSS = """
.wrow .library { grid-template-columns:repeat(var(--cols), minmax(0,1fr)); max-width:calc(var(--cols) * 22px); }
@media (max-width:860px) { .wrow .library { grid-template-columns:repeat(var(--colsm), minmax(0,1fr)); max-width:calc(var(--colsm) * 22px); } }
.library .Q { aspect-ratio:5/7; border-radius:3px; box-shadow:inset 0 0 0 1px var(--neutral); }
.errline { display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
/* game replay: controls, a life timeline to click along, then the table: B across, the turn's actions, A near */
.replay { display:grid; gap:12px; }
.ctl { display:flex; align-items:center; gap:10px 16px; flex-wrap:wrap; }
.btns { display:flex; gap:4px; padding:3px; border-radius:999px; background:color-mix(in srgb, var(--ink) 7%, transparent); }
.btns button, .ctl .lg { font:600 14px system-ui, sans-serif; color:var(--ink); background:none; border:0; border-radius:999px; min-width:36px; height:32px; padding:0 10px; cursor:pointer; }
.btns button:hover:not(:disabled), .ctl .lg:hover { background:var(--raised); box-shadow:0 1px 3px #0002; }
.btns [data-go="-1"], .btns [data-go="1"] { font-size:20px; line-height:1; }
.btns button:disabled { color:var(--muted); opacity:.45; cursor:default; } .btns .pl { background:var(--raised); box-shadow:0 1px 3px #0002; min-width:44px; }
.btns button:focus-visible, .ctl .lg:focus-visible { outline:2px solid var(--a); outline-offset:1px; }
.ctl .now { font-size:15px; display:flex; align-items:center; gap:7px; flex-wrap:wrap; } .ctl .lg { margin-left:auto; color:var(--muted); font-size:13.5px; }
.plot.tl { height:96px; cursor:pointer; --surface:var(--bg); }
.board { display:grid; gap:0; border-radius:18px; padding:6px; background:var(--border); box-shadow:0 20px 40px -24px var(--glowA), 0 10px 24px -12px #0005; }
.board > * { background:var(--surface); } .board > :first-child { border-radius:13px 13px 0 0; } .board > :last-child { border-radius:0 0 13px 13px; }
.side { display:grid; grid-template-columns:220px minmax(0,1fr); gap:16px 22px; padding:16px 18px; box-shadow:inset 3px 0 0 var(--pc); }
.side.turn { background:linear-gradient(90deg, color-mix(in srgb, var(--pc) 9%, var(--surface)), var(--surface) 60%); }
.side .who { display:flex; align-items:center; gap:8px; flex-wrap:wrap; font-size:13.5px; color:var(--muted); } .side .who b { color:var(--ink); font-size:16px; }
.side .lf { display:flex; align-items:baseline; gap:8px; margin:4px 0 10px; } .side .lf .v { font-size:44px; font-weight:850; letter-spacing:-.04em; line-height:1; color:var(--pc); font-variant-numeric:tabular-nums; }
.side .lf .v.dead { color:var(--bad); } .side .lf small { font-size:13px; color:var(--muted); } .side .lf .dn, .side .lf .up { font-size:17px; }
.zns { display:flex; gap:16px; }
.zn { display:grid; justify-items:start; font-size:12.5px; color:var(--muted); } .zn b { color:var(--ink); font-size:15px; font-variant-numeric:tabular-nums; } .zn .zc { white-space:nowrap; }
.stk { display:flex; height:26px; align-items:flex-end; margin-bottom:3px; }
.cb { display:block; width:15px; height:21px; border-radius:2.5px; background:radial-gradient(ellipse at 50% 45%, #c79a52, #6a4220 70%); box-shadow:0 0 0 1px #2a170b, 0 1px 2px #0004; flex:none; }
.zh .cb + .cb { margin-left:-9px; } .zh .cb { transform:rotate(calc((var(--i, 0) - 3) * 4deg)); }
.zl .cb + .cb, .zg .cb + .cb { margin-left:-14px; margin-bottom:1px; } .zg .cb { background:var(--sunk); box-shadow:0 0 0 1px var(--line2); } .cb.none { background:none; box-shadow:inset 0 0 0 1px var(--neutral); }
.field { display:grid; gap:10px; align-content:start; }
.perms { display:flex; flex-wrap:wrap; gap:8px; min-height:92px; align-items:flex-start; }
.pc { position:relative; width:84px; height:92px; padding:6px 6px 22px; border-radius:7px; font-size:11.5px; line-height:1.2; font-weight:700; color:var(--ink);
  background:linear-gradient(165deg, color-mix(in srgb, var(--pc) 22%, var(--raised)), var(--raised) 70%); box-shadow:0 0 0 1.5px var(--border), 0 3px 8px -2px #0004;
  transition:transform .25s cubic-bezier(.2,.8,.2,1); }
.pc .pn { overflow-wrap:break-word; hyphens:manual; display:-webkit-box; -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden; } .pc .on { display:block; font-weight:500; color:var(--muted); font-size:10.5px; margin-top:2px; }
.pc .pp { position:absolute; right:5px; bottom:4px; padding:0 5px; border-radius:5px; background:var(--box); box-shadow:0 0 0 1px var(--line2); font-size:11.5px; font-variant-numeric:tabular-nums; }
.pc.new { box-shadow:0 0 0 2px var(--gold), 0 0 14px color-mix(in srgb, var(--gold) 55%, transparent); }
.sa .pc.att { transform:translateY(-8px) rotate(-6deg); } .sb .pc.att { transform:translateY(8px) rotate(6deg); }
.pc .bd { position:absolute; left:5px; bottom:4px; font-style:normal; font-size:11px; font-weight:850; padding:0 5px; border-radius:5px; color:var(--on); background:var(--pc); }
.pc .bd.dmg { left:auto; right:5px; top:-7px; bottom:auto; background:var(--bad); } .pc .bd.blk { background:var(--neutral); }
.pc.unk { display:grid; place-items:center; padding:6px; background:radial-gradient(ellipse at 50% 45%, #c79a52, #6a4220 70%); color:#2a170b; font-size:20px; }
.lands { display:flex; flex-wrap:wrap; gap:6px; }
.ld { display:inline-flex; align-items:center; gap:6px; padding:3px 10px 3px 6px; border-radius:999px; font-size:13px; background:color-mix(in srgb, var(--ink) 6%, transparent); }
.ld .pip { width:13px; height:13px; } .ld b { font-variant-numeric:tabular-nums; } .ld.new { box-shadow:inset 0 0 0 1.5px var(--gold); } .ld em { font-style:normal; font-size:11.5px; font-weight:800; color:color-mix(in srgb, var(--gold) 80%, var(--ink)); }
.pN { background:radial-gradient(circle at 35% 30%, #eee, #9b9283 60%); }
.nil { font-size:13px; color:var(--muted); align-self:center; } .gone { font-size:13px; color:var(--muted); } .gone .cn { text-decoration:line-through; color:var(--ink); }
.cn { font-weight:700; }
.mid { padding:10px 18px; border-top:1px dashed var(--line2); border-bottom:1px dashed var(--line2); background:var(--sunk) !important; }
.acts { list-style:none; margin:0; padding:0; display:flex; flex-wrap:wrap; gap:6px; }
.act { display:inline-flex; align-items:baseline; gap:7px; padding:4px 11px 4px 8px; border-radius:9px; font-size:13.5px; background:var(--raised); box-shadow:inset 3px 0 0 var(--sc, var(--neutral)), 0 1px 2px #0001; }
.act.sa { --sc:var(--a); } .act.sb { --sc:var(--b); } .act .ai { color:var(--sc, var(--muted)); font-weight:900; width:14px; text-align:center; } .act.none { color:var(--muted); box-shadow:none; background:none; }
.act.die .ai, .act.dmg .ai { color:var(--bad); }
@media (prefers-reduced-motion:reduce) { .pc { transition:none; } }
@media (max-width:700px) {
  .side { grid-template-columns:minmax(0,1fr); padding:12px; } .side .lf .v { font-size:36px; } .side .lf { margin-bottom:6px; }
  .pc { width:78px; height:84px; font-size:10.5px; padding:5px 5px 22px; } .perms { min-height:0; } .mid { padding:8px 12px; } .ctl .lg { margin-left:0; }
}
"""

RUNS_EMPTY = (
    '<section class="hero">'
    + ui.back("No runs yet", bid="runs-back")
    + '<div class="head"><h1>No runs yet</h1><p class="note">Runs appear here by themselves as soon as a batch or a determinism check '
    'starts writing events.</p><div class="cmd"><div>A batch with events<pre>java -jar engine-spike/target/engine-spike.jar … --events runs/&lt;name&gt;</pre></div>'
    '<div>The determinism check<pre>scripts/determinism-check.sh</pre></div></div></div><div class="rest"></div></section>'
)
WR_KEY = (
    '<span><i style="background:var(--ink);height:3px"></i>A share of decisive games</span>'
    '<span><i style="background:color-mix(in srgb, var(--ink) 14%, transparent)"></i>95% range</span>'
)


def view_page(title: str, view: str, body_html: str, **data: str) -> str:
    attrs = " ".join(f'data-{k}="{esc(v)}"' for k, v in {"view": view, **data}.items())
    return ui.page(title, body_html, JS, active="runs", attrs=attrs).replace("</style>", EXTRA_CSS + "</style>", 1)


def crumb(*parts: str) -> str:
    return '<div class="crumb"><a href="/">Runs</a>' + "".join(f" / {p}" for p in parts) + "</div>"


def runs_body() -> str:
    return (
        f'<div id="runs-empty" hidden>{RUNS_EMPTY}</div><div id="runs-list"><div class="pagehead"><h1>Runs</h1>'
        '<div class="sub" id="runsub">Loading…</div></div><div id="live"></div>'
        '<div class="sh" style="margin-top:40px"><h2>All runs</h2><span class="aside">newest first</span></div><ul class="runs" id="runs"></ul></div>'
    )


def batch_body(name: str) -> str:
    card = ui.card(cost=ui.SEATS, art_title="Win rate", art_key=WR_KEY, tog=ui.TOGGLE, hidden=True)
    return (
        '<section class="hero">'
        + ui.back("No events yet")
        + card
        + f'<div class="head">{crumb(f"<code>{esc(name)}</code>")}<h1 id="h1">Waiting for the first events</h1><div class="sub" id="sub"></div>'
        '<p class="note" id="note">The JVMs load Forge\'s card database first (about 12 s). The card turns over when the first game starts.</p>'
        '<div class="figs" id="figs"></div></div>'
        '<div class="rest"><div id="inplay"></div><div class="plates" id="plates" hidden>'
        + ui.plate("Game length", key="<span>turns</span>", pid="len")
        + ui.plate("Pace", key="<span>games/s</span>", pid="pace")
        + "</div></div></section>"
        '<section id="workers-s" hidden><div class="sh"><h2>Games by worker</h2><span class="key aside" id="libkey"></span></div><div class="workers" id="workers"></div></section>'
    )


def determinism_body(name: str) -> str:
    card = ui.card(
        "Determinism check",
        '<span class="cost"><i class="pip pU"></i><i class="pip pU"></i></span>',
        art_title="Event streams by seed",
        hidden=True,
    )
    return (
        '<section class="hero">'
        + ui.back("No events yet")
        + card
        + f'<div class="head">{crumb(f"<code>{esc(name)}</code>")}<h1 id="h1">Waiting for the first seed</h1>'
        '<div class="sub"><span>Each seed is played in two separate JVMs and their per-turn event streams are compared, timings excluded.</span></div>'
        '<p class="note" id="note">The first JVM is starting.</p></div><div class="rest"><div class="facts" id="facts"></div></div></section>'
        '<section><div class="sh"><h2>Seed pairs</h2><span class="aside">first JVM, second JVM</span></div><ul class="pairs" id="pairs"></ul></section>'
        '<details class="files"><summary>Script output <span class="aside" style="margin-left:8px;font-weight:500;color:var(--muted)">determinism.log</span></summary>'
        '<pre id="log">(no output yet)</pre></details>'
    )


def game_body(name: str, f: str, g: str) -> str:
    card = ui.card(cost=ui.SEATS, art_title="Life totals by turn", hidden=True)
    return (
        '<section class="hero">'
        + ui.back("The game has not started")
        + card
        + f'<div class="head">{crumb(f"<a href={chr(34)}/run/{esc(name)}{chr(34)}>{esc(name)}</a>", esc(f), f"game {esc(g)}")}'
        f'<h1 id="h1">Game {esc(g)}</h1><div class="sub" id="sub"></div><p class="note" id="note">Waiting for the game to start.</p></div>'
        '<div class="rest"><div class="seats" id="seats"></div></div></section>'
        '<section id="replay-s" hidden><div class="sh"><h2>Replay</h2><span class="aside">board after each turn, rebuilt from the log · ← → to step</span></div>'
        '<div class="replay" id="replay"><div class="ctl"><div class="btns" role="group" aria-label="Replay">'
        '<button data-go="first" aria-label="First turn">⏮</button><button data-go="-1" aria-label="Previous turn">‹</button>'
        '<button data-go="play" id="rp-play" class="pl" aria-label="Play from here">▶</button>'
        '<button data-go="1" aria-label="Next turn">›</button><button data-go="last" aria-label="Last turn">⏭</button></div>'
        '<div class="now" id="rp-now" aria-live="polite"></div><button class="lg" data-go="log">Log lines ↓</button></div>'
        '<div class="plot tl" id="rp-tl"></div><div class="board" id="rp-board"></div></div></section>'
        '<section><div class="sh"><h2>Turns</h2><span class="small muted" id="logkey"></span><label class="switch aside"><input type="checkbox" id="hidephase" checked> Hide phase lines</label></div>'
        '<div class="turnlist nophase" id="turns"></div></section>'
    )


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
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:",
        )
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
        self.html(
            ui.page(
                "not found",
                f'<div class="pagehead"><h1>Not found</h1><div class="sub"><span>{esc(what)}</span></div>'
                '<p class="note"><a href="/">← Runs</a></p></div>',
            ),
            404,
        )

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
        names = (
            sorted(p.name for p in base.iterdir() if self.mockup_file(p.name) and p.suffix == ".html")
            if base.is_dir()
            else []
        )
        items = "".join(f'<li><a href="/mockups/{esc(n)}">{esc(n)}</a></li>' for n in names)
        return self.html(
            ui.page(
                "brewbot mockups",
                '<div class="pagehead"><h1>Mockups</h1><div class="sub"><span>Static design mockups with sample data, from docs/mockups/.</span></div></div>'
                + (
                    f'<ul class="list mockups">{items}</ul>'
                    if items
                    else '<p class="empty">No mockups in docs/mockups/.</p>'
                ),
            )
        )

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
                self.html(
                    ui.page(
                        "error",
                        '<div class="pagehead"><h1>Internal error</h1><div class="sub"><span>See the server\'s output.</span></div></div>',
                    ),
                    500,
                )
            except OSError:
                pass

    def route(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        parts = [unquote(p) for p in u.path.split("/") if p]
        if not parts:
            return self.html(view_page("brewbot runs", "runs", runs_body()))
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
            return self.json(
                {
                    "kind": run_kind(d),
                    "files": [p.name for p in runevents.run_files(d)],
                    "has_log": (d / "determinism.log").is_file(),
                }
            )
        if parts == ["api", "tail"]:
            return self.tail(q)
        if len(parts) >= 2 and parts[0] == "run":
            d = self.run_dir(parts[1])
            if d is None:
                return self.not_found("no such run")
            if len(parts) == 2:
                if run_kind(d) == "determinism":
                    return self.html(
                        view_page(f"{d.name} · determinism", "determinism", determinism_body(d.name), run=d.name)
                    )
                return self.html(view_page(f"{d.name} · batch", "batch", batch_body(d.name), run=d.name))
            if len(parts) == 3 and parts[2] == "game":
                f, g = q.get("file", ""), q.get("game", "")
                if not NAME_RE.match(f) or not f.endswith(".jsonl") or not (d / f).is_file() or not g.isdigit():
                    return self.not_found("no such game")
                return self.html(
                    view_page(f"game {g} · {d.name}", "game", game_body(d.name, f, g), run=d.name, file=f, game=g)
                )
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
        self.send(
            200,
            data[:end],
            "text/plain; charset=utf-8",
            {"X-Next-Offset": str(offset + end), "X-More": "1" if more else "0"},
        )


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
