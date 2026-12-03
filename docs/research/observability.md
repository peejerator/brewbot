# Observability: run events, live views, and the status page

Date: 2026-12-02. Task: `TASK.md` (observability, AC-1 to AC-12). Engine: Forge `f6a508a01a341f906ca986c2f4fdbcce11440533` (D-002). Machine: Raspberry Pi 5, as in `engine-spike.md`.

## Event files

`--events DIR` makes the runner write JSON Lines to a new file in `DIR`: `<label>.jsonl` with `--label`, else `seed<N>-pid<PID>.jsonl`. One file per JVM, so separate JVMs never share a file; an existing file is never appended to. With `--threads` > 1 several games write to the same file. Each line is built in full, then written and flushed under a lock, so lines never interleave and a reader sees at most one partial line, at the end of the file. Without `--events` nothing is written and stdout is unchanged.

Every event has `type` and `t` (wall-clock epoch milliseconds):

| Type | Fields |
|---|---|
| `run_start` | `label`, `pid`, `deck_a`, `deck_b`, `deck_a_file`, `deck_b_file`, `seed`, `games`, `threads`, `max_turns`, `init_s` |
| `game_start` | `game` (index in the batch), `seed` |
| `turn` | `game`, `seed`, `turn`, `active` (player name), `players` (per player: `name`, `life`, `library`, `hand`, `battlefield`, `graveyard`), `log` (that turn's game-log lines, `"<type caption>: <message>"`) |
| `game_end` | `game`, `seed`, `result` (`A`, `B`, `timeout`, `draw`, `crash`), `winner`, `turns`, `life` (`[A, B]`), `ms`, `error` |
| `run_end` | `games`, `wins_a`, `wins_b`, `timeouts`, `draws`, `crashes`, `mean_turns`, `seconds`, `throughput`, `throughput_first10`, `throughput_after10` (null for 10 games or fewer), `fallback_uses` |

How turns are captured, without changing Forge: `EventLog.GameRecorder` subscribes to the game's event bus (`Game.subscribeToEvents`). On `GameEventTurnBegan` for turn N+1 it writes the snapshot of turn N: zone sizes and life at that moment, and the `GameLog` entries added since the previous snapshot. The new turn's own `Turn: Turn N+1` line, if already logged, is kept for the next snapshot. Lines from before turn 1 (mulligans) go with turn 1. The last turn's snapshot is written when the game ends or crashes. A game that hits the turn cap gets a snapshot for the turn that started past the cap (turn 101 by default). The recorder only reads game state.

Forge logs every phase step, so most log lines are `Phase: ...`. The game view hides them by default.

Files outside Forge's directories (AC-2): by default HotSpot writes a performance-data file, `/tmp/hsperfdata_<user>/<pid>`, for `jps` and `jstat`. The documented commands (`AGENTS.md`, `README.md`, `scripts/determinism-check.sh`) pass `-XX:-UsePerfData` so that a run without `--events` writes nothing outside `~/.forge/` and `~/.cache/forge/`. An `strace -f` of `--seed 1 --games 1` with that flag shows no file created or opened for writing elsewhere, apart from the kernel's `/proc/self/coredump_filter`, which is not a file on disk. The flag only turns off those monitoring counters (`jps` and `jstat` no longer see the process). Its effect on throughput was not measured; the overhead runs above were made without it.

## Determinism comparison

`scripts/determinism-check.sh` writes both runs of each seed to `runs/determinism-<time>/seed<N>-run<K>.jsonl` and its own output to `determinism.log` there. A seed is SAME only if the `game=` lines match (as before) and `python3 scripts/runevents.py compare` finds the event streams equal. Streams are the `game_start`, `turn`, and `game_end` events, with the timing fields `t` and `ms` removed. Forge also writes a wall-clock timing into the game log at game end (`Game Outcome: Match Duration 0m : 06s`, from `GameLogFormatter`); that line is excluded too. The first version of the check did not exclude it and reported DIFF on seeds whose games crossed a second boundary differently. On a DIFF the script prints the first diverging turn: the turn of the first differing snapshot, or the turn after the last matching one when the difference is outside turn events. The line's prefix is English: a Forge locale other than English would need the localized prefix added to `runevents.TIMING_LOG_PREFIXES` and to the determinism view's script in `serve.py`.

## Overhead of recording events (AC-4)

Three interleaved pairs of 100-game single-threaded runs, seeds 1000 to 1099, same JVM flags as `engine-spike.md`, nothing else running. Order: off then on, on then off, off then on. Events were written to `runs/overhead-20261202-202535-pair<N>/events-on.jsonl` (about 2.0 MB per 100 games, 1,678 turn snapshots).

| Pair | Order | `throughput-after10` off | `throughput-after10` on | `throughput` off | `throughput` on |
|---|---|---|---|---|---|
| 1 | off, on | 1.013 | 1.019 | 0.888 | 0.891 |
| 2 | on, off | 1.010 | 1.005 | 0.886 | 0.871 |
| 3 | off, on | 1.017 | 1.019 | 0.887 | 0.890 |
| Median | | **1.013** | **1.019** | 0.887 | 0.890 |

The median `throughput-after10` with events on is 0.6% above the median with events off, so there is no measurable overhead at this resolution: the difference is inside the run-to-run noise, which these runs put at about 1.5%, less than the 5 to 10% seen earlier. The AC-4 limit is a slowdown of at most 10%. A turn snapshot costs a copy of the game log and one JSON line per turn, against about 60 ms of game per turn.

All six runs gave 21/79 wins and mean 16.8 turns. The `game=` lines of each pair are identical apart from `ms=` (AC-3), and the `summary:` and `fallback-uses:` lines match too.

## Serving

`scripts/serve.py` (standard library only) serves the run list, batch, determinism, and game views and `/status`. It binds to the address printed by `tailscale ip -4` (port 8000) unless `--host` is given, and falls back to `127.0.0.1` when `tailscale` is unavailable. Pages are self-contained: inline CSS, inline script, inline SVG charts, and a `Content-Security-Policy` of `default-src 'self'`. The browser polls about once a second; `/api/tail?run=&file=&offset=` returns only the complete lines after `offset` and the next offset in `X-Next-Offset`, so each poll transfers only what was appended. The determinism view recomputes SAME or DIFF in the browser with the same rule as `runevents.py`.

`/status` is rebuilt from the repository on every request (`scripts/statuspage.py`).

`scripts/record-measurement.py runs/<id>` appends a finished run's throughput rows to `measurements.csv`. The Forge commit and machine name are taken when the rows are recorded, so record a run on the machine and pin that produced it. The figures include the event overhead.
