# Handoff

Last updated: 2026-12-10 by Claude Code (claude-opus-5-5)
Branch: engine-adapter
Task: standard
Environment: other (Raspberry Pi 5, aarch64 Linux)

## Status

complete

## Completed

- AC-1: root `pom.xml` with `adapter-api`, `adapter-forge`, `players`, `runner`; `engine-spike/` unchanged.
- AC-2, AC-3: adapter API (`brewbot.adapter`), Forge adapter (`brewbot.adapter.forge`): game thread per game, 27 decision kinds plus `playChosenSpellAbility` (28 callbacks, as `randomMethods()` lists), other 83 callbacks counted (`FallbackCountingController`, generated), `--list-fallbacks`.
- AC-4: `PriorityListing.list` (exact pruning of the spike's pipeline) plus patch 0003 (listing memo, D-005); `runner --check-listing`.
- AC-7, AC-8: `runner --check-replay`, `--check-clone`; `scripts/determinism-check.sh --runner`; COPY eligibility rule in `Copies` (D-006).
- AC-9: patch `patches/forge/0003-listing-memo.patch`; D-005 (patch), D-006 (clone default), both `Status: Proposed`.
- AC-5, AC-6: listing 18.7% of steady-state game time; 1.455 games/s with 1 thread, 2.927 with 4 (last 1,000 of 2,000 games).
- AC-10: `docs/research/adapter.md`, `AGENTS.md`; runner events work with `runevents.py` and the run views.
- AC-11: TestNG tests in the build; `jfr-breakdown.py` knows `game-*` threads and `PriorityListing.list`; `format.sh` checks the root modules.

## Current working area

- `pom.xml`, `adapter-api/`, `adapter-forge/`, `players/`, `runner/`
- `patches/forge/0003-listing-memo.patch`, `docs/DECISIONS.md` (D-005, D-006 appended)
- `scripts/determinism-check.sh`, `scripts/jfr-breakdown.py`, `scripts/format.sh`, `tests/test_jfr_breakdown.py`
- `docs/research/adapter.md`, `AGENTS.md`

## Validation

- PASS | `mvn -B -q package` | 4 modules, TestNG 9 tests (3 api, 2 players, 4 forge incl. one game + replay + copy/replay clone) | Pi 5 | implementer
- PASS | `mvn -B dependency:tree -pl adapter-api,players` | no Forge artifact; only TestNG at test scope; `git diff 89b95d9 -- engine-spike` empty; spike builds (AC-1) | Pi 5 | implementer
- PASS | `runner --seed 1 --games 25 --check-listing` | 9,386 priority states, 25 seeds, 0 differing (AC-4) | final build | implementer
- PASS | `runner --seed 1000 --games 100`, `--threads 1` vs `--threads 4` twice | 0 of 100 `game=` lines differ, both runs (AC-7) | final build, `runs/adapter-final-checks-20261210/` | implementer
- PASS | `scripts/determinism-check.sh --runner` | 10 seeds SAME (AC-7) | final build, `runs/determinism-runner-20261210-010138/` | implementer
- PASS | `runner --seed 1 --games 25 --check-replay` | 2,160 states, 0 differing (AC-7) | final build | implementer
- PASS | `runner --seed 1 --games 40 --check-clone --samples 10` | 145 points (40 priority, 105 other), 31 copies, 4,207 steps, 0 differences (AC-8) | final build, `runs/adapter-final-checks-20261210/`; clone costs from the quieter `runs/check-clone-quiet-20261209-2340/` | implementer
- PASS | `scripts/determinism-check.sh` (spike) | PASS, 10 games identical to `runs/determinism-20261205-213204/` (AC-11; patch 0003 inert for the spike) | `runs/determinism-20261209-233301/` | implementer
- PASS | `python3 -m unittest discover tests` | 62 tests OK (AC-11) | implementer
- PASS | `scripts/format.sh --check` | ruff and Spotless (spike and root modules) clean (AC-11) | implementer
- PASS | `scripts/jfr-breakdown.py runs/profile-adapter-20261209-2340/threads1.jfr --from 750` | listing 18.7% of 16,914 game-thread samples, limit 21.3% (AC-5) | Pi 5, `herdr` and `ovis-server` active, build before the last two `ForgeGame` edits | implementer
- PASS | `scripts/record-measurement.py runs/throughput-adapter-threads{1,4}-20261209-2340 --summary` | last 1,000 games: 1.455 games/s (1 thread, at least 1.16 needed), 2.927 (4 threads); all 2,000 `game_end` events agree (AC-6) | same conditions and build | implementer
- PASS | `runevents.py compare` and the `serve.py` run views on runner directories | `same`; run list, batch, game and determinism pages render in Chromium, no page errors (AC-10) | temporary server on 127.0.0.1 | implementer

## Review

Outcome: none

## Exact next steps

1. The user commits the staged work (`vendor/forge` stays unstaged: its patched working tree is expected).
2. Independent review with the `review` skill in a different agent (required: formal-risk task, and patch 0003 changes Forge).
3. The user decides on D-005 and D-006 (`Status: Proposed`), then accepts the task.

## Blockers / open questions

- `TASK.md` asks for long runs with nothing else running; `herdr` and `ovis-server` (about 7% and 6% of a core) were active. Both targets were met anyway. Whether to rerun on an idle machine is the user's call.
- The long runs and profile used the build before two small `ForgeGame` edits (stack trace on a crash; a copy drops its reference to the original). All correctness checks were rerun after them, the long runs were not.
- For the reviewer: that patch 0003's memo and the copy eligibility rule are exact is shown only by the checks, on Burn against Stompy; other decks may reach cards and effects they did not cover.
- `TASK.md` says 27 decision kinds; `randomMethods()` lists 28 callbacks. `playChosenSpellAbility` carries out the priority decision, so it is not a kind of its own (27 `DecisionKind` values).

## Relevant decisions

- D-001, D-002, D-003, D-004, D-005, D-006
