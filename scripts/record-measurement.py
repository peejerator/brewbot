#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Append a finished run's throughput to docs/research/measurements.csv.

Usage: scripts/record-measurement.py RUN_DIR [--csv FILE] [--note TEXT] [--dry-run]

RUN_DIR is an events directory written by the runner's `--events` option. Every event
file in it must have ended (have a run_end event); otherwise nothing is written. For
each file, rows are appended for throughput over the whole run and, for runs of more
than 10 games, for the first 10 games and the rest (metrics throughput_threadsN,
throughput_first10_threadsN, throughput_after10_threadsN; event recording was on, so
the figures include its overhead). The Forge commit is read from vendor/forge when the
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


class RunNotFinished(Exception):
    pass


def machine_name() -> str:
    model = ""
    try:
        model = Path("/proc/device-tree/model").read_bytes().rstrip(b"\0").decode("utf-8", "replace").strip()
    except OSError:
        model = platform.node() or "unknown"
    return f"{model} {platform.machine()}".strip()


def forge_commit(root: Path = ROOT) -> str:
    try:
        return subprocess.run(["git", "-C", str(root / "vendor" / "forge"), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def rows_for_run(run_dir: Path, commit: str, machine: str, note: str = "") -> list[dict]:
    """The rows to append for `run_dir`; raises RunNotFinished unless every event file has a run_end."""
    files = runevents.run_files(run_dir)
    if not files:
        raise RunNotFinished(f"{run_dir}: no event files (*.jsonl)")
    rows = []
    for f in files:
        events = runevents.read_events(f)
        start = next((e for e in events if e.get("type") == "run_start"), None)
        end = next((e for e in events if e.get("type") == "run_end"), None)
        if start is None or end is None:
            raise RunNotFinished(f"{f}: the run has not ended (no run_end event); nothing recorded")
        threads = start.get("threads", 1)
        date = datetime.datetime.fromtimestamp(start["t"] / 1000).date().isoformat()
        source = (f"{run_dir.name}/{f.name}: seed {start.get('seed')} games {start.get('games')} "
                  f"{start.get('deck_a')} vs {start.get('deck_b')} events on")
        if note:
            source += " " + note
        source = source.replace(",", ";")
        for metric, key in (("throughput", "throughput"), ("throughput_first10", "throughput_first10"),
                            ("throughput_after10", "throughput_after10")):
            value = end.get(key)
            if value is None:
                continue
            rows.append({"date": date, "forge_commit": commit, "machine": machine,
                         "metric": f"{metric}_threads{threads}", "value": f"{value:.3f}",
                         "unit": "games/s", "source": source})
    return rows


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
    ap.add_argument("--dry-run", action="store_true", help="print the rows instead of appending them")
    args = ap.parse_args(argv)
    if not args.run_dir.is_dir():
        print(f"error: {args.run_dir} is not a directory", file=sys.stderr)
        return 2
    try:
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
