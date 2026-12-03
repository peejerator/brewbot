# Task

Status: active
Tier: standard
Task ID:
Base commit: 80e8e33c65b9e44648be409c1940ba79e9fa455f
Target branch: main
Issue:
PR:

## Goal

Make the work going on in brewbot visible: live views of game runs and test runs (what each game is doing, not just a count), and a project status page (task, validation, decisions, measurements), served from the Pi to machines on the user's Tailscale network.

## Context

- Task branch: `observability`. Target branch: `main`.
- Agreed in the start-task interview on 2026-12-02 (Round 1, all recommendations accepted; question 6 revised for Tailscale):
  1. Standard tier. Not formal-risk: local tooling, no data migration, no security-sensitive code beyond the network binding in decision 6.
  2. Events are opt-in through a new runner option `--events <dir>`. Each JVM process writes its own JSON Lines file in that directory (for example `runs/<run-id>/seed3-run1.jsonl`), so separate JVMs never share a file. `runs/` is git-ignored; old runs are kept until the user deletes them. Without the option, behavior and stdout are unchanged.
  3. Event content: run start and end (decks, seed, threads, label, final summary and throughput); game start and end (result, turns, life totals, time, error); one snapshot per turn (turn, active player, each player's life and zone sizes for library, hand, battlefield, graveyard, and that turn's game-log lines). Per-decision detail is out of scope (it belongs to the adapter task).
  4. Event overhead is measured and recorded in the research doc; the slowdown with events on must be at most 10%.
  5. `scripts/determinism-check.sh` writes events for both runs of each seed into one run directory and compares the full per-turn event streams (timings excluded), reporting the first diverging turn on a DIFF. Its PASS/FAIL summary line and exit code are kept.
  6. `scripts/serve.py` (Python standard library only) serves the live run views and the project status page. By default it binds only to the Pi's Tailscale IPv4 address, found with `tailscale ip -4` (currently `100.112.206.5`), port 8000, so it is reachable from the tailnet but not from the home LAN (`wlan0`). If `tailscale` is unavailable it falls back to `127.0.0.1` and says so. `--host <addr>` overrides; it never binds to all interfaces unless explicitly asked. No login; tailnet ACLs are the access control. `tailscale serve` is not used (it changes the device's Tailscale configuration).
  7. Run views: run list (live and past); batch view (tile per game with state, current turn and life totals; games/s over time; running counts of wins, timeouts, crashes); determinism view (seed pairs, SAME or DIFF, first diverging turn); game detail (life totals by turn and each turn's log lines, working while the game runs). The browser polls about every second and fetches only bytes appended since its last request. Charts are inline SVG; no external JS, CSS, or CDN.
  8. Project status page at `/status`, rebuilt from the repository on each request: task status, goal, acceptance criteria and their validation entries (`TASK.md`, `HANDOFF.md`), review outcome, decision titles (`docs/DECISIONS.md`), last 20 commits and working-tree state, measurement charts from `docs/research/measurements.csv`, whether the Java build and Forge setup are present, and the result of the last determinism run.
  9. `docs/research/measurements.csv` with columns `date,forge_commit,machine,metric,value,unit,source`, backfilled from `docs/research/engine-spike.md`. `scripts/record-measurement.py <run-dir>` appends a finished run's throughput rows; it is never run automatically.
  10. Standard-library `unittest` tests under `tests/`, run with `python3 -m unittest discover tests`. `AGENTS.md` documents that command and the new `--events` and `serve.py` commands.
- Facts from the repository (2026-12-02): Forge's `Game.subscribeToEvents` and `GameLog` provide turn and log events without changing Forge; `Main.newMatch` already takes a per-game hook (`BiConsumer<Game, Player>`). With `--threads` > 1, several games write to one process's event file, so writes must be serialized per line. Python 3.13.5 is installed with no third-party packages. Run-to-run throughput on the Pi varies by about 5 to 10% (`docs/research/engine-spike.md`), which is why AC-4 compares medians of interleaved runs.

Acceptance criteria confirmed by the user: 2026-12-02

## Scope

In scope: the `--events` option and event writer in `engine-spike/`, the determinism script changes, `scripts/serve.py` with its pages, `scripts/record-measurement.py`, `docs/research/measurements.csv`, tests under `tests/`, `.gitignore`, and documentation updates in `AGENTS.md` and `docs/research/`.

Out of scope: the engine adapter, per-decision events, a replay viewer for finished games beyond the game detail view, Parquet output, fixing the shared state between concurrent games, changes to Tailscale configuration.

Session rules: the user makes every commit; stage work and print commit and push commands. Do not push or commit.

## Acceptance criteria

- AC-1: Running the engine-spike jar with `--events <dir>` writes one JSON Lines file per JVM process in `<dir>`, containing run start and end, game start and end, and one snapshot per turn with the fields listed in Context decision 3, including that turn's game-log lines. Every line is a complete JSON object, including with `--threads 4`.
- AC-2: Without `--events`, the runner's stdout lines (`game=…`, `summary:`, `throughput:`, `throughput-first10:`, `throughput-after10:`, `fallback-uses:`) keep their existing format, and no files are written outside `~/.forge/` and `~/.cache/forge/`.
- AC-3: With `--events`, the game results for a given seed match those without it (same `game=` lines apart from `ms=`), so recording events does not change game outcomes.
- AC-4: Event overhead is recorded in `docs/research/engine-spike.md` (or a new research doc it links): three interleaved pairs of 100-game single-threaded runs (seeds 1000 to 1099, events off and on), with the median `throughput-after10` with events on no more than 10% below the median with events off.
- AC-5: `scripts/determinism-check.sh` passes on seeds 1 to 10, keeps its `determinism: PASS`/`FAIL` summary line and exit code, writes both runs' events into one run directory, and compares the per-turn event streams with timings excluded. When streams differ, it reports the seed and the first turn at which they diverge (shown by a unit test on synthetic streams).
- AC-6: `scripts/serve.py` uses only the Python standard library. By default it listens only on the address printed by `tailscale ip -4`, port 8000; if `tailscale` is unavailable it listens on `127.0.0.1` and prints that it did so; `--host` and `--port` override. It never listens on all interfaces unless `--host 0.0.0.0` (or `::`) is given.
- AC-7: The served pages load no resources from outside the server and provide: a run list of live and past runs; a batch view with a tile per game (queued, running, done, crashed; current turn; life totals), games/s over time, and running counts of wins, timeouts, and crashes; a determinism view of seed pairs with SAME or DIFF and the first diverging turn; and a game detail view with life totals by turn and each turn's log lines. Views of a run in progress update without a manual reload, fetching only data appended since the previous request.
- AC-8: `/status` is generated from the repository on each request and shows: `TASK.md` status, goal, and acceptance criteria; `HANDOFF.md` status, validation entries, and review outcome; decision IDs and titles from `docs/DECISIONS.md`; the last 20 commits and working-tree state; charts of `docs/research/measurements.csv`; whether `engine-spike/target/engine-spike.jar` and the Forge artifacts in `~/.m2` are present; and the result of the most recent determinism run in `runs/`. It renders without error when `TASK.md` and `HANDOFF.md` are in the neutral state and when `runs/` is empty or missing.
- AC-9: `docs/research/measurements.csv` exists with the header `date,forge_commit,machine,metric,value,unit,source` and rows for the throughput, init, and clone figures in `docs/research/engine-spike.md`. `scripts/record-measurement.py <run-dir>` appends rows for a finished run's throughput and refuses a run that has not ended.
- AC-10: `python3 -m unittest discover tests` passes and covers event-file parsing (including a partial trailing line), determinism stream comparison, status-page generation from neutral and active task files, and measurement recording.
- AC-11: `runs/` is git-ignored. `AGENTS.md` documents the unit test command, the `--events` option, `scripts/serve.py` (including the Tailscale default), and `scripts/record-measurement.py`, and stays under about 150 lines.
- AC-12: `vendor/forge`, template-managed files, and accepted entries in `docs/DECISIONS.md` are unchanged relative to the base commit.

## Relevant areas

- `engine-spike/src/main/java/brewbot/spike/` (`Main.java`, new event writer)
- `scripts/determinism-check.sh`, new `scripts/serve.py`, `scripts/record-measurement.py`
- `docs/research/engine-spike.md`, new `docs/research/measurements.csv`
- `tests/`, `.gitignore`, `AGENTS.md`

## Validation

- `mvn -B -q -f engine-spike/pom.xml package`
- `python3 -m unittest discover tests`
- `scripts/determinism-check.sh` (about 6 minutes)
- AC-3 and AC-4 comparison runs as described there
- Start `scripts/serve.py`, check its bound address with `ss -ltnp`, load each view with `curl` during and after a run, and check the page source for external URLs
- `git diff <base> -- vendor/forge docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents/skills .claude/skills` is empty apart from `project-*` skills

## Do not change

- `vendor/forge` (any change needs a decision entry; none is planned)
- Template-managed files: `docs/AGENT_PROTOCOL.md`, `docs/PROMPTS.md`, `.githooks/`, skills under `.agents/skills/` and `.claude/skills/` other than `project-*`
- Accepted entries in `docs/DECISIONS.md`
- The existing stdout line formats listed in AC-2

## Open questions
