#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Split a JFR recording's game time into engine, legal-action listing, AI payment, logging,
state stash and copy, and other; report JIT and GC time.

Usage: scripts/jfr-breakdown.py RECORDING.jfr [--from SECONDS] [--threads PREFIX] [--jfr PATH]
       scripts/jfr-breakdown.py --json PRINTED.json [...]

Reads the recording through `jfr print --json` (the JDK's jfr tool; --json reads a file
that tool already printed). The output is streamed, one event at a time, because a long
recording prints to many gigabytes. Standard library only.

Execution samples (jdk.ExecutionSample) of the game threads (thread name starting with one
of the comma-separated --threads prefixes, default "pool-,game-": the engine spike's worker
threads, and the adapter's game threads, one per game; the adapter runner's driver threads,
runner-*, are not game threads) are assigned to one category by the first rule that matches
their stack (all frames, leaf to root):

  1. stash      a frame of a method named stashGameState or copyLastState (Forge's
                per-priority game-state copies and the code they call)
  2. logging    a frame of forge.game.GameLog*, brewbot.spike.EventLog*,
                brewbot.runner.EventLog* or brewbot.adapter.forge.TurnRecorder*
  3. listing    a frame of brewbot.spike.RandomController.legalPlays (engine spike) or
                brewbot.adapter.forge.PriorityListing.list (adapter): listing the legal
                priority actions, including the ComputerUtil* helpers, canPlay and the
                ComputerUtilCost.canPayCost payability prediction they call
  4. payment    a frame of forge.ai.ComputerUtilMana* or forge.ai.ComputerUtilCost*
                (Forge's AI paying costs for the random player's casts, and AI checks
                outside the listing)
  5. engine     otherwise, when the leaf-most frame outside the JDK (java., javax., jdk.,
                sun., com.sun.) and libraries (com.google., org.apache., ...) is Forge
                code outside forge.ai (forge.game, forge.card, forge.util, ...)
  6. other      everything else: Forge AI fallback decisions (forge.ai), the random
                player's own choice code, the adapter's decision code, the runner, and
                stacks with no Forge frame

Samples whose stack was truncated by JFR's stack depth are counted and reported; record
with -XX:FlightRecorderOptions:stackdepth=2048 so that none are.

JIT: the last jdk.CompilerStatistics event's cumulative compile time, plus the sum of
jdk.Compilation durations per compiler (complete only when the recording sets
jdk.Compilation#threshold=0ms). GC: jdk.GarbageCollection count, total duration and pause
time. --from SECONDS ignores events that start earlier than that many seconds after the
recording's start (the Start: line of `jfr summary`, whole seconds; with --json, the
earliest event), for a steady-state window; the JIT total from
jdk.CompilerStatistics is then the difference between the last value and the last one
before the window.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from typing import IO, Iterator

CATEGORIES = ("engine", "listing", "payment", "logging", "stash", "other")
LABELS = {
    "engine": "engine (Forge rules code)",
    "listing": "legal-action listing",
    "payment": "AI payment",
    "logging": "logging",
    "stash": "state stash and copy",
    "other": "other",
}
EVENTS = ("jdk.ExecutionSample", "jdk.CompilerStatistics", "jdk.Compilation", "jdk.GarbageCollection")
LIBRARY_PREFIXES = (
    "java.",
    "javax.",
    "jdk.",
    "sun.",
    "com.sun.",
    "com.google.",
    "org.apache.",
    "org.tinylog.",
    "io.sentry.",
    "kotlin.",
)
STASH_METHODS = ("stashGameState", "copyLastState")
LOGGING_PREFIXES = (
    "forge.game.GameLog",
    "brewbot.spike.EventLog",
    "brewbot.runner.EventLog",
    "brewbot.adapter.forge.TurnRecorder",
)
LISTING_FRAMES = (
    ("brewbot.spike.RandomController", "legalPlays"),
    ("brewbot.adapter.forge.PriorityListing", "list"),
)
DEFAULT_THREADS = "pool-,game-"


# ---------------------------------------------------------------- reading


def stream_events(f: IO[str], chunk_size: int = 1 << 20) -> Iterator[dict]:
    """Yields the objects of `recording.events` in `jfr print --json` output, one at a time."""
    dec = json.JSONDecoder()
    buf = ""
    pos = 0
    started = False

    def more() -> bool:
        nonlocal buf, pos
        data = f.read(chunk_size)
        if not data:
            return False
        buf = buf[pos:] + data
        pos = 0
        return True

    while not started:
        i = buf.find('"events"', pos)
        if i >= 0:
            j = buf.find("[", i)
            if j >= 0:
                pos = j + 1
                started = True
                break
        if not more():
            return
    while True:
        while True:
            while pos < len(buf) and buf[pos] in " \t\r\n,":
                pos += 1
            if pos < len(buf):
                break
            if not more():
                return
        if buf[pos] == "]":
            return
        while True:
            try:
                obj, end = dec.raw_decode(buf, pos)
                break
            except json.JSONDecodeError:
                if not more():
                    raise
        pos = end
        yield obj


def class_name(frame: dict) -> str:
    return frame.get("method", {}).get("type", {}).get("name", "").replace("/", ".")


def method_name(frame: dict) -> str:
    return frame.get("method", {}).get("name", "")


def is_library(cls: str) -> bool:
    return cls.startswith(LIBRARY_PREFIXES) or cls == ""


def categorize(frames: list[dict]) -> str:
    """The category of one execution sample's stack (frames leaf first), by the rules in the module docstring."""
    names = [(class_name(fr), method_name(fr)) for fr in frames]
    if any(m in STASH_METHODS for _, m in names):
        return "stash"
    if any(c.startswith(LOGGING_PREFIXES) for c, _ in names):
        return "logging"
    if any((c, m) in LISTING_FRAMES for c, m in names):
        return "listing"
    if any(c.startswith(("forge.ai.ComputerUtilMana", "forge.ai.ComputerUtilCost")) for c, _ in names):
        return "payment"
    leaf = next((c for c, _ in names if not is_library(c)), "")
    if leaf.startswith("forge.") and not leaf.startswith("forge.ai."):
        return "engine"
    return "other"


_DUR = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(-?[\d.]+)S)?$")


def duration_s(text) -> float:
    """Seconds in an ISO-8601 duration as jfr prints it (PT1.5S, PT2M3.25S, PT1H)."""
    if isinstance(text, (int, float)):
        return float(text)
    m = _DUR.match(text or "")
    if not m:
        raise ValueError(f"unrecognized duration {text!r}")
    h, mi, s = m.groups()
    return int(h or 0) * 3600 + int(mi or 0) * 60 + float(s or 0)


_TS = re.compile(r"^(.*T\d\d:\d\d:\d\d)(?:\.(\d+))?(Z|[+-]\d\d:\d\d)$")


def timestamp_s(text: str) -> float:
    """POSIX seconds of a jfr timestamp (nanosecond fraction allowed)."""
    m = _TS.match(text)
    if not m:
        raise ValueError(f"unrecognized timestamp {text!r}")
    base, frac, zone = m.groups()
    dt = datetime.datetime.fromisoformat(base + ("+00:00" if zone == "Z" else zone))
    return dt.timestamp() + (float("0." + frac) if frac else 0.0)


def recording_start(summary: str) -> float:
    """POSIX seconds of the `Start:` line of `jfr summary` output (whole seconds, UTC)."""
    m = re.search(r"^\s*Start:\s*(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) \(UTC\)", summary, re.M)
    if not m:
        raise ValueError("no Start: line in jfr summary output")
    return datetime.datetime.fromisoformat(m.group(1) + "+00:00").timestamp()


# ---------------------------------------------------------------- analysis


def analyze(events, thread_prefix: str = DEFAULT_THREADS, from_s: float = 0.0, origin: float | None = None) -> dict:
    """Aggregates a stream of jfr events. See the module docstring for the rules.

    `origin` is the recording's start (POSIX seconds); the window starts `from_s` after it. Without
    an origin, `events` must be a list, and the earliest event start is the origin.
    """
    if origin is None:
        events = list(events)
        starts = [timestamp_s(e["values"]["startTime"]) for e in events if "startTime" in e.get("values", {})]
        origin = min(starts) if starts else 0.0
    window_start = origin + from_s
    prefixes = tuple(p for p in thread_prefix.split(",") if p)
    counts = {c: 0 for c in CATEGORIES}
    by_thread: dict[str, int] = {}
    truncated = 0
    max_depth = 0
    last = None
    jit_stats = []  # (time, cumulative seconds, cumulative count)
    compile_s: dict[str, float] = {}
    compile_n: dict[str, int] = {}
    gc_n = 0
    gc_s = 0.0
    gc_pause_s = 0.0
    for ev in events:
        typ = ev.get("type")
        v = ev.get("values", {})
        t = timestamp_s(v["startTime"]) if "startTime" in v else None
        if t is not None:
            last = t if last is None else max(last, t)
        in_window = t is None or t >= window_start
        if typ == "jdk.CompilerStatistics":
            jit_stats.append((t or 0.0, duration_s(v.get("totalTimeSpent", "PT0S")), v.get("compileCount", 0)))
            continue
        if not in_window:
            continue
        if typ == "jdk.ExecutionSample":
            thread = (v.get("sampledThread") or {}).get("javaName") or ""
            by_thread[thread] = by_thread.get(thread, 0) + 1
            if not thread.startswith(prefixes):
                continue
            st = v.get("stackTrace") or {}
            frames = st.get("frames") or []
            max_depth = max(max_depth, len(frames))
            if st.get("truncated"):
                truncated += 1
            counts[categorize(frames)] += 1
        elif typ == "jdk.Compilation":
            comp = v.get("compiler") or "?"
            compile_s[comp] = compile_s.get(comp, 0.0) + duration_s(v.get("duration", "PT0S"))
            compile_n[comp] = compile_n.get(comp, 0) + 1
        elif typ == "jdk.GarbageCollection":
            gc_n += 1
            gc_s += duration_s(v.get("duration", "PT0S"))
            gc_pause_s += duration_s(v.get("sumOfPauses", "PT0S"))
    span = max(0.0, last - window_start) if last is not None else 0.0
    jit_stats.sort()
    # Cumulative since JVM start: for a window, subtract the last value taken at or before its start.
    before = [s for s in jit_stats if s[0] <= window_start] if from_s > 0 else []
    inside = [s for s in jit_stats if s[0] > window_start] if from_s > 0 else jit_stats
    jit_s = jit_compiles = None
    if inside:
        b = before[-1] if before else (0.0, 0.0, 0)
        jit_s, jit_compiles = inside[-1][1] - b[1], inside[-1][2] - b[2]
    return {
        "samples": counts,
        "game_samples": sum(counts.values()),
        "samples_by_thread": by_thread,
        "truncated": truncated,
        "max_depth": max_depth,
        "span_s": span,
        "from_s": from_s,
        "jit_s": jit_s,
        "jit_compiles": jit_compiles,
        "compile_s": compile_s,
        "compile_n": compile_n,
        "gc_count": gc_n,
        "gc_s": gc_s,
        "gc_pause_s": gc_pause_s,
    }


def report(r: dict, thread_prefix: str) -> list[str]:
    n = r["game_samples"]
    out = [
        f"window: {r['span_s']:.1f} s, from {r['from_s']:g} s after the recording's start",
        f"execution samples on game threads ({', '.join(p + '*' for p in thread_prefix.split(',') if p)}): {n}"
        + (f"; {r['truncated']} truncated stacks" if r["truncated"] else "; no truncated stacks")
        + f"; deepest stack {r['max_depth']} frames",
        "",
        "| Category | Samples | Share |",
        "|---|---|---|",
    ]
    for c in CATEGORIES:
        k = r["samples"][c]
        out.append(f"| {LABELS[c]} | {k} | {100 * k / n if n else 0:.1f}% |")
    out.append("")
    if r["jit_s"] is not None:
        out.append(
            f"JIT: {r['jit_s']:.1f} s compiling ({r['jit_compiles']} compilations, jdk.CompilerStatistics; "
            f"compiler threads run beside the game threads)"
        )
    for comp in sorted(r["compile_s"]):
        out.append(f"  {comp}: {r['compile_n'][comp]} compilations recorded, {r['compile_s'][comp]:.1f} s")
    span = r["span_s"]
    pct = (lambda s: f" ({100 * s / span:.1f}% of the window)") if span > 0 else (lambda s: "")
    out.append(
        f"GC: {r['gc_count']} collections, {r['gc_s']:.1f} s total{pct(r['gc_s'])}, "
        f"{r['gc_pause_s']:.1f} s paused{pct(r['gc_pause_s'])}"
    )
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Break a JFR recording's game time down by category.")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("recording", nargs="?", help="a .jfr file (read with `jfr print --json`)")
    src.add_argument("--json", help="output of `jfr print --json` already written to a file")
    ap.add_argument(
        "--from",
        dest="from_s",
        type=float,
        default=0.0,
        help="ignore events before this many seconds after the recording's start",
    )
    ap.add_argument(
        "--threads",
        default=DEFAULT_THREADS,
        help=f"comma-separated name prefixes of the game threads (default {DEFAULT_THREADS})",
    )
    ap.add_argument("--jfr", default="jfr", help="the jfr tool (default: jfr on PATH)")
    args = ap.parse_args(argv)
    if args.json:
        with open(args.json, encoding="utf-8") as f:
            r = analyze(stream_events(f), args.threads, args.from_s)
    else:
        try:
            summ = subprocess.run([args.jfr, "summary", args.recording], capture_output=True, text=True, check=True)
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"error: {args.jfr} summary {args.recording} failed: {e}", file=sys.stderr)
            return 2
        origin = recording_start(summ.stdout)
        cmd = [args.jfr, "print", "--json", "--stack-depth", "2048", "--events", ",".join(EVENTS), args.recording]
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        except OSError as e:
            print(f"error: cannot run {args.jfr}: {e}", file=sys.stderr)
            return 2
        r = analyze(stream_events(proc.stdout), args.threads, args.from_s, origin)
        proc.stdout.close()
        if proc.wait() != 0:
            print(f"error: {' '.join(cmd)} exited with {proc.returncode}", file=sys.stderr)
            return 1
    print("\n".join(report(r, args.threads)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
