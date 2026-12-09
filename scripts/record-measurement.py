#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Append a finished run's throughput to docs/research/measurements.csv.

Usage: scripts/record-measurement.py RUN_DIR [--csv FILE] [--note TEXT] [--dry-run | --summary]

RUN_DIR is an events directory written by the runner's `--events` option. Every event
file in it must have ended (have a run_end event); otherwise nothing is written. For
each file, rows are appended for throughput over the whole run and, for runs of more
than 10 games, for the first 10 games and the rest (metrics throughput_threadsN,
throughput_first10_threadsN, throughput_after10_threadsN; event recording was on, so
the figures include its overhead). For runs of 2,000 games or more, a row for the last
1,000 games is added (throughput_last1000_threadsN: 1,000 games over the time from the
run's 1,000th-last game completion to its run_end; the steady-state rate). A run
directory with several event files (one per JVM) also gets one combined row
(throughput_combined_jvmsN, N the number of files: all games over the time from the
earliest run_start to the latest run_end). --summary prints outcomes and rates per
block of 250 games (per file, and for all files together) instead of recording
anything. The Forge commit is read from vendor/forge when the
row is recorded and the machine from this computer, so record runs on the machine and
Forge pin that produced them. Never run automatically. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import platform
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runevents  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
HEADER = ["date", "forge_commit", "machine", "metric", "value", "unit", "source"]


LAST_N = 1000
LAST_N_MIN_GAMES = 2000
BLOCK = 250


class RunNotFinished(Exception):
    pass


def completion_times(events: list[dict]) -> list[int]:
    """The wall-clock times (ms) of the run's game_end events, in order."""
    return sorted(e["t"] for e in events if e.get("type") == "game_end")


def last_n_rate(events: list[dict], n: int = LAST_N) -> float | None:
    """Games per second over the last `n` games: n over the time from the n-th last completion to run_end."""
    ends = completion_times(events)
    run_end = next((e for e in events if e.get("type") == "run_end"), None)
    if run_end is None or len(ends) <= n:
        return None
    seconds = (run_end["t"] - ends[-n - 1]) / 1000
    return n / seconds if seconds > 0 else None


def block_rates(events: list[dict], block: int = BLOCK) -> list[float]:
    """Games per second for each complete block of `block` completions, the first measured from run_start."""
    start = next(e for e in events if e.get("type") == "run_start")["t"]
    ends = completion_times(events)
    marks = [start] + [ends[i] for i in range(block - 1, len(ends), block)]
    return [block / ((b - a) / 1000) for a, b in zip(marks, marks[1:]) if b > a]


def machine_name() -> str:
    model = ""
    try:
        model = Path("/proc/device-tree/model").read_bytes().rstrip(b"\0").decode("utf-8", "replace").strip()
    except OSError:
        model = platform.node() or "unknown"
    return f"{model} {platform.machine()}".strip()


def forge_commit(root: Path = ROOT) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(root / "vendor" / "forge"), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def rows_for_run(run_dir: Path, commit: str, machine: str, note: str = "") -> list[dict]:
    """The rows to append for `run_dir`; raises RunNotFinished unless every event file has a run_end."""
    files = runevents.run_files(run_dir)
    if not files:
        raise RunNotFinished(f"{run_dir}: no event files (*.jsonl)")
    rows = []
    spans = []
    total_games = 0
    for f in files:
        events = runevents.read_events(f)
        start = next((e for e in events if e.get("type") == "run_start"), None)
        end = next((e for e in events if e.get("type") == "run_end"), None)
        if start is None or end is None:
            raise RunNotFinished(f"{f}: the run has not ended (no run_end event); nothing recorded")
        threads = start.get("threads", 1)
        date = datetime.datetime.fromtimestamp(start["t"] / 1000).date().isoformat()
        source = (
            f"{run_dir.name}/{f.name}: seed {start.get('seed')} games {start.get('games')} "
            f"{start.get('deck_a')} vs {start.get('deck_b')} events on"
        )
        if note:
            source += " " + note
        source = source.replace(",", ";")
        for metric, key in (
            ("throughput", "throughput"),
            ("throughput_first10", "throughput_first10"),
            ("throughput_after10", "throughput_after10"),
        ):
            value = end.get(key)
            if value is None:
                continue
            rows.append(
                {
                    "date": date,
                    "forge_commit": commit,
                    "machine": machine,
                    "metric": f"{metric}_threads{threads}",
                    "value": f"{value:.3f}",
                    "unit": "games/s",
                    "source": source,
                }
            )
        games = end.get("games", 0)
        if games >= LAST_N_MIN_GAMES:
            value = last_n_rate(events)
            if value is not None:
                rows.append(
                    {
                        "date": date,
                        "forge_commit": commit,
                        "machine": machine,
                        "metric": f"throughput_last{LAST_N}_threads{threads}",
                        "value": f"{value:.3f}",
                        "unit": "games/s",
                        "source": source,
                    }
                )
        spans.append((start["t"], end["t"], date))
        total_games += games
    if len(files) > 1:
        first, last = min(s[0] for s in spans), max(s[1] for s in spans)
        source = (
            f"{run_dir.name}: {len(files)} event files; {total_games} games from the earliest run_start "
            f"to the latest run_end; events on"
        )
        if note:
            source += " " + note
        source = source.replace(",", ";")
        rows.append(
            {
                "date": min(s[2] for s in spans),
                "forge_commit": commit,
                "machine": machine,
                "metric": f"throughput_combined_jvms{len(files)}",
                "value": f"{total_games / ((last - first) / 1000):.3f}",
                "unit": "games/s",
                "source": source,
            }
        )
    return rows


def summary(run_dir: Path) -> list[str]:
    """Human-readable outcomes and rates of each event file in `run_dir` (for docs; records nothing)."""
    out = []
    merged = []
    for f in runevents.run_files(run_dir):
        events = runevents.read_events(f)
        start = next((e for e in events if e.get("type") == "run_start"), None)
        end = next((e for e in events if e.get("type") == "run_end"), None)
        if start is None or end is None:
            raise RunNotFinished(f"{f}: the run has not ended (no run_end event)")
        last = last_n_rate(events)
        out.append(
            f"{f.name}: seed {start.get('seed')} games {end['games']} threads {start.get('threads')}: "
            f"wins_a {end['wins_a']} wins_b {end['wins_b']} timeouts {end['timeouts']} draws {end['draws']} "
            f"crashes {end['crashes']} mean_turns {end['mean_turns']:.2f}"
        )
        out.append(
            f"  overall {end['throughput']:.3f} games/s over {end['seconds']:.1f} s; "
            f"last {LAST_N}: {'-' if last is None else f'{last:.3f}'} games/s"
        )
        out.append(f"  per {BLOCK} games: " + " ".join(f"{r:.3f}" for r in block_rates(events)))
        merged.append(events)
    if len(merged) > 1:
        # All files as one run: every completion, from the earliest run_start to the latest run_end.
        start = min(next(e for e in ev if e.get("type") == "run_start")["t"] for ev in merged)
        end = max(next(e for e in ev if e.get("type") == "run_end")["t"] for ev in merged)
        combined = (
            [{"type": "run_start", "t": start}]
            + [e for ev in merged for e in ev if e.get("type") == "game_end"]
            + [{"type": "run_end", "t": end}]
        )
        games = sum(1 for e in combined if e["type"] == "game_end")
        last = last_n_rate(combined)
        out.append(
            f"combined ({len(merged)} files): {games} games, overall {games / ((end - start) / 1000):.3f} games/s "
            f"over {(end - start) / 1000:.1f} s; last {LAST_N}: {'-' if last is None else f'{last:.3f}'} games/s"
        )
        out.append(f"  per {BLOCK} games: " + " ".join(f"{r:.3f}" for r in block_rates(combined)))
    return out


def append_rows(csv_path: Path, rows: list[dict]) -> None:
    new = not csv_path.exists() or csv_path.stat().st_size == 0
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Append a finished run's throughput to measurements.csv.")
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--csv", type=Path, default=ROOT / "docs" / "research" / "measurements.csv")
    ap.add_argument("--note", default="", help="text added to each row's source")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="print the rows instead of appending them")
    mode.add_argument(
        "--summary",
        action="store_true",
        help=f"print outcomes and rates per {BLOCK} games of each file; record nothing",
    )
    args = ap.parse_args(argv)
    if not args.run_dir.is_dir():
        print(f"error: {args.run_dir} is not a directory", file=sys.stderr)
        return 2
    try:
        if args.summary:
            print("\n".join(summary(args.run_dir)))
            return 0
        rows = rows_for_run(args.run_dir, forge_commit(), machine_name(), args.note)
    except RunNotFinished as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if args.dry_run:
        w = csv.DictWriter(sys.stdout, fieldnames=HEADER, lineterminator="\n")
        w.writerows(rows)
        return 0
    append_rows(args.csv, rows)
    print(f"appended {len(rows)} rows to {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
