# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared helpers for the tests: import the scripts and build synthetic event streams."""

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def load_script(filename: str, name: str):
    """Imports a script whose file name is not a module name (for example record-measurement.py)."""
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def player(name, life, lib=50, hand=7, bf=0, gy=0):
    return {"name": name, "life": life, "library": lib, "hand": hand, "battlefield": bf, "graveyard": gy}


def game_events(seed=1, turns=5, t=1000, lives=None, end=True, game=0):
    """A synthetic game: game_start, one turn snapshot per turn, game_end."""
    lives = lives or [(20, 20 - 3 * i) for i in range(1, turns + 1)]
    evs = [{"type": "game_start", "t": t, "game": game, "seed": seed}]
    for i in range(turns):
        la, lb = lives[i]
        evs.append(
            {
                "type": "turn",
                "t": t + 100 * (i + 1),
                "game": game,
                "seed": seed,
                "turn": i + 1,
                "active": "AB"[i % 2],
                "players": [player("A", la), player("B", lb)],
                "log": [f"Turn: Turn {i + 1} ({'AB'[i % 2]})", f"Phase: step {i}"],
            }
        )
    if end:
        evs[-1]["log"] = evs[-1]["log"] + ["Game Outcome: Match Duration 0m : 0%ds" % (t % 10)]
        evs.append(
            {
                "type": "game_end",
                "t": t + 1000,
                "game": game,
                "seed": seed,
                "result": "A",
                "winner": "Burn",
                "turns": turns,
                "life": list(lives[-1]),
                "ms": 123.4 + t,
                "error": None,
            }
        )
    return evs


def run_events(seed=1000, games=1, threads=1, t=1000, end=True, throughput=1.0):
    evs = [
        {
            "type": "run_start",
            "t": t,
            "label": None,
            "pid": 1,
            "deck_a": "Burn",
            "deck_b": "Stompy",
            "seed": seed,
            "games": games,
            "threads": threads,
            "max_turns": 100,
            "init_s": 12.0,
        }
    ]
    for g in range(games):
        evs += game_events(seed=seed + g, t=t + g * 2000, game=g)
    if end:
        evs.append(
            {
                "type": "run_end",
                "t": t + games * 2000,
                "games": games,
                "wins_a": games,
                "wins_b": 0,
                "timeouts": 0,
                "draws": 0,
                "crashes": 0,
                "mean_turns": 5.0,
                "seconds": 2.0 * games,
                "throughput": throughput,
                "throughput_first10": 0.5 if games > 10 else None,
                "throughput_after10": 1.25 if games > 10 else None,
                "fallback_uses": {},
            }
        )
    return evs


def write_jsonl(path: Path, events, partial: str = ""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e) + "\n" for e in events) + partial, encoding="utf-8")
