# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reading and comparing the runner's event files (JSON Lines written by `--events DIR`).

Standard library only. Used by scripts/serve.py, scripts/record-measurement.py and
scripts/determinism-check.sh. Command line:

    python3 scripts/runevents.py compare RUN1.jsonl RUN2.jsonl

prints `same` and exits 0 when the two per-turn event streams match with timings
excluded; otherwise prints the first diverging turn and exits 1.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Fields that hold wall-clock timings; they are ignored when streams are compared.
TIMING_FIELDS = ("t", "ms")
# Game-log lines that hold wall-clock timings (Forge logs "Match Duration 0m : 06s" at game end); ignored when
# streams are compared.
TIMING_LOG_PREFIXES = ("Game Outcome: Match Duration",)
# Event types that make up a game's stream. run_start/run_end hold the pid, startup time and throughput.
STREAM_TYPES = ("game_start", "turn", "game_end")


def parse_lines(data: bytes) -> tuple[list[dict], int]:
    """Parses the complete lines of `data`.

    Returns the events and the number of bytes consumed. A trailing partial line (no
    newline yet, because the writer is mid-line) is not consumed. A complete line that
    is not valid JSON is skipped.
    """
    end = data.rfind(b"\n") + 1
    events = []
    for raw in data[:end].split(b"\n"):
        if not raw.strip():
            continue
        try:
            ev = json.loads(raw)
        except ValueError:
            continue
        if isinstance(ev, dict):
            events.append(ev)
    return events, end


def read_from(path: Path | str, offset: int = 0) -> tuple[list[dict], int]:
    """Reads the complete events appended to `path` at or after byte `offset`; returns them and the next offset."""
    with open(path, "rb") as f:
        f.seek(offset)
        data = f.read()
    events, used = parse_lines(data)
    return events, offset + used


def read_events(path: Path | str) -> list[dict]:
    return read_from(path, 0)[0]


def stream(events: list[dict]) -> list[dict]:
    """The comparable stream: game and turn events in file order, timings (fields and log lines) removed."""
    out = []
    for ev in events:
        if ev.get("type") in STREAM_TYPES:
            e = {k: v for k, v in ev.items() if k not in TIMING_FIELDS}
            if isinstance(e.get("log"), list):
                e["log"] = [ln for ln in e["log"] if not str(ln).startswith(TIMING_LOG_PREFIXES)]
            out.append(e)
    return out


def first_divergence(a: list[dict], b: list[dict]) -> dict | None:
    """Compares two event lists (timings excluded).

    Returns None when they match, otherwise a dict with `turn` (the first diverging
    turn: the turn of the first differing turn event; for a difference outside turn
    events, the turn after the last matching turn), `index` (position in the stream),
    and `a` and `b` (the differing events, or None where a stream ended).
    """
    sa, sb = stream(a), stream(b)
    last_turn = 0
    for i in range(max(len(sa), len(sb))):
        ea = sa[i] if i < len(sa) else None
        eb = sb[i] if i < len(sb) else None
        if ea == eb:
            if ea is not None and ea.get("type") == "turn":
                last_turn = ea.get("turn", last_turn)
            continue
        turn = None
        for e in (ea, eb):
            if e is not None and e.get("type") == "turn":
                turn = e.get("turn") if turn is None else min(turn, e.get("turn"))
        if turn is None:
            turn = last_turn + 1
        return {"turn": turn, "index": i, "a": ea, "b": eb}
    return None


def is_finished(events: list[dict]) -> bool:
    return any(ev.get("type") == "run_end" for ev in events)


def run_files(run_dir: Path | str) -> list[Path]:
    """The event files of a run directory, sorted by name."""
    d = Path(run_dir)
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.suffix == ".jsonl" and p.is_file())


def last_modified(run_dir: Path | str) -> float:
    files = run_files(run_dir)
    times = [p.stat().st_mtime for p in files]
    return max(times) if times else Path(run_dir).stat().st_mtime


def _main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[1] != "compare":
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        a, b = read_events(argv[2]), read_events(argv[3])
    except OSError as e:
        print(f"missing: {e.filename}")
        return 1
    if not stream(a) or not stream(b):
        print("missing: no game events in " + (argv[2] if not stream(a) else argv[3]))
        return 1
    d = first_divergence(a, b)
    if d is None:
        print("same")
        return 0
    kind = lambda e: "end of stream" if e is None else e.get("type")  # noqa: E731
    print(f"first diverging turn {d['turn']} (event {d['index']}: {kind(d['a'])} vs {kind(d['b'])})")
    return 1


if __name__ == "__main__":
    sys.exit(_main(sys.argv))
