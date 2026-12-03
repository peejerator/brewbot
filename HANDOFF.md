# Handoff

Last updated: 2026-12-02 by Claude Code (claude-opus-5-5)
Branch: observability
Task: standard
Environment: other (Raspberry Pi 5, Linux aarch64)

## Status

complete

## Completed

- AC-1: `--events DIR` / `--label` in the runner; `EventLog.java` writes run, game, and per-turn events (life, zone sizes, turn log lines) as JSON Lines, one file per JVM, lines written whole under a lock.
- AC-2, AC-3: stdout unchanged; event recording does not change outcomes.
- AC-4: overhead measured, `docs/research/observability.md` (linked from `engine-spike.md`).
- AC-5: `scripts/determinism-check.sh` compares `game=` lines and event streams (`scripts/runevents.py compare`), writes `runs/determinism-<time>/`, reports the first diverging turn. Forge's `Match Duration` log line is excluded as a timing.
- AC-6, AC-7: `scripts/serve.py` (Tailscale address by default) with run list, batch, determinism, and game views; incremental `/api/tail`.
- AC-8: `/status` from `scripts/statuspage.py`.
- AC-9: `docs/research/measurements.csv` backfilled; `scripts/record-measurement.py`.
- AC-10, AC-11: 33 unit tests in `tests/`; `runs/` ignored; `AGENTS.md` updated (76 lines).

## Current working area

- `engine-spike/src/main/java/brewbot/spike/` (`Main.java`, `EventLog.java`)
- `scripts/determinism-check.sh`, `scripts/runevents.py`, `scripts/serve.py`, `scripts/statuspage.py`, `scripts/record-measurement.py`
- `docs/research/engine-spike.md`, `docs/research/observability.md`, `docs/research/measurements.csv`
- `tests/`, `.gitignore`, `AGENTS.md`

## Validation

- PASS | `mvn -B -q -f engine-spike/pom.xml package` | builds, no warnings printed | Pi 5, Temurin 17.0.21 | implementer
- PASS | `python3 -m unittest discover tests` | 33 tests OK; covers AC-10 (partial trailing line, stream comparison, status page neutral/active/missing, measurement recording), AC-5 synthetic DIFF, AC-6 address choice | Python 3.13.5 | implementer
- PASS | `scripts/determinism-check.sh 1` | `determinism: PASS (10 seeds)`, exit 0, events in `runs/determinism-20261202-201954/`; covers AC-5 | Pi 5 | implementer
- PASS | AC-1: `--games 1 --events` and `--games 20 --threads 4 --events` | every line parses as JSON, file ends in newline; 1 run_start, 20 game_start, 20 game_end, 332 turn, 1 run_end with 4 threads | Pi 5 | implementer
- PASS | AC-2/AC-3: 3 pairs of 100 games, seeds 1000-1099, events off and on | `game=` lines identical apart from `ms=` in all pairs; `summary:` and `fallback-uses:` identical; a run without `--events` wrote no files outside `~/.forge`/`~/.cache/forge` (files from unrelated apps ignored) | Pi 5 | implementer
- PASS | AC-4: medians of `throughput-after10`, 3 interleaved pairs | off 1.013, on 1.019 games/s (+0.6%, limit -10%); `docs/research/observability.md` | Pi 5 | implementer
- PASS | AC-6: `scripts/serve.py`, then `ss -ltnp` | listened on `100.112.206.5:8000` only; `127.0.0.1:8000` refused; loopback fallback and `--host` covered by unit tests (tailscale lookup stubbed) | Pi 5, tailscale up | implementer
- PASS | AC-7: `curl` of `/`, `/run/<id>`, game view, `/api/tail` during and after runs; page scripts run in node against the live server with a stub DOM | tiles, rate chart, counts, SAME/DIFF, life chart and turn logs rendered while games ran; no external URLs (unit test regex; CSP `default-src 'self'`) | Pi 5, node; no real browser available | implementer
- PASS | AC-8: `/status` on the live server and unit tests | task, ACs with validation, review, decisions, commits, tree state, measurement charts, jar/Forge presence, last determinism PASS; renders with neutral files and no `runs/` | Pi 5 | implementer
- PASS | AC-9: `scripts/record-measurement.py runs/overhead-20261202-202535-pair1 --dry-run` | 3 rows; unfinished run refused (unit test); repository CSV not modified | Pi 5 | implementer
- PASS | AC-11: `git check-ignore runs/x`; `wc -l AGENTS.md` | ignored; 76 lines | Pi 5 | implementer
- PASS | AC-12: `git diff 80e8e33 -- vendor/forge docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents/skills .claude/skills docs/DECISIONS.md` | empty; `git -C vendor/forge status` clean | Pi 5 | implementer

## Review

Outcome: none

## Exact next steps

1. User commits the staged work, then runs the `review` skill in a different agent.
2. Reviewer: open the views in a real browser on the tailnet (`scripts/serve.py`, then `http://100.112.206.5:8000/`) while a run is in progress.

## Blockers / open questions

- Not verified in a real browser (none installed on the Pi): the page scripts were run in node against the live server with a stub DOM, so layout and CSS were not seen.
- Not exercised for real: the fallback when `tailscale` is unavailable (unit test with a stubbed lookup only) and `--host ::` (IPv6 path untested).
- The `Match Duration` exclusion matches Forge's English log text; another Forge locale would need its prefix added (`docs/research/observability.md`).

## Relevant decisions

- D-001, D-002
