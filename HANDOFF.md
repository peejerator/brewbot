# Handoff

Last updated: 2026-12-10 by Claude Code (claude-opus-5-5)
Branch: engine-adapter
Task: standard
Environment: other (Raspberry Pi 5, aarch64 Linux)

## Status

in progress

## Completed

- AC-1: root `pom.xml` with `adapter-api`, `adapter-forge`, `players`, `runner`; `engine-spike/` unchanged.
- AC-2, AC-3: adapter API (`brewbot.adapter`), Forge adapter (`brewbot.adapter.forge`): game thread per game, 27 decision kinds plus `playChosenSpellAbility` (28 callbacks, as `randomMethods()` lists), other 83 callbacks counted (`FallbackCountingController`, generated), `--list-fallbacks`.
- AC-4: `PriorityListing.list` (exact pruning of the spike's pipeline) plus patch 0003 (listing memo, D-005); `runner --check-listing`.
- AC-7, AC-8: `runner --check-replay`, `--check-clone`; `scripts/determinism-check.sh --runner`; `clone()` replays; COPY is optional and approximate (D-006).
- AC-9: patch `patches/forge/0003-listing-memo.patch`; D-005 (patch), D-006 (clones by replay, measured costs), both `Status: Proposed`.
- AC-5, AC-6: listing 18.2% of steady-state game time; 1.430 games/s with 1 thread, 3.119 with 4 (last 1,000 of 2,000 games).
- AC-10: `docs/research/adapter.md`, `AGENTS.md`; runner events work with `runevents.py` and the run views.
- After commit 4adb452, from checks over 36 deck pairings (`decks/checks/`, `scripts/check-pairings.sh`): amounts divided among targets, spells on the stack as targets, listing independent of Forge's coin flip, replay as the default clone.
- AC-11: TestNG tests in the build; `jfr-breakdown.py` knows `game-*` threads and `PriorityListing.list`; `format.sh` checks the root modules.

## Current working area

- `pom.xml`, `adapter-api/`, `adapter-forge/`, `players/`, `runner/`
- `patches/forge/0003-listing-memo.patch`, `docs/DECISIONS.md` (D-005, D-006 appended)
- `scripts/determinism-check.sh`, `scripts/jfr-breakdown.py`, `scripts/format.sh`, `tests/test_jfr_breakdown.py`
- `decks/checks/`, `scripts/check-pairings.sh`
- `docs/research/adapter.md`, `AGENTS.md`

## Validation

All on the final build (Pi 5, 2026-12-10); outputs in `runs/adapter-checks-20261210-final/` unless named.

- PASS | `mvn -B package` | 4 modules, 12 TestNG tests (3 api, 2 players, 7 forge) | implementer
- PASS | `mvn -B dependency:tree -pl adapter-api,players` (2026-12-09, POMs unchanged since) | no Forge artifact; `git diff 89b95d9 -- engine-spike` empty; spike builds (AC-1) | implementer
- PASS | `runner --seed 1 --games 25 --check-listing` | 9,386 priority states, 0 differing (AC-4) | implementer
- PASS | `scripts/check-pairings.sh`, `--check-listing` | 36 pairings, 1,440 games, 682,534 states, 0 differing (AC-4) | `runs/pairs-listing-20261210/` | implementer
- PASS | `jfr-breakdown.py runs/profile-adapter-20261210-final/threads1.jfr --from 750` | listing 18.2% of 17,571 samples, limit 21.3% (AC-5) | `ovis-server` and `herdr` active | implementer
- PASS | `record-measurement.py runs/throughput-adapter-threads{1,4}-20261210-final --summary` | last 1,000 games: 1.430 games/s (1 thread, at least 1.16 needed), 3.119 (4 threads); all 2,000 `game_end` results agree (AC-6) | same conditions | implementer
- PASS | 100 games, `--threads 1` vs `--threads 4` twice; `determinism-check.sh --runner` | 0 of 100 lines differ, both times; 10 seeds SAME (AC-7) | implementer
- PASS | `runner --seed 1 --games 25 --check-replay`; the same check over 36 pairings | 2,160 and 119,166 states, 0 differing (AC-7) | `runs/pairs-replay-20261210/` | implementer
- PASS | 1 vs 4 threads over 36 pairings | 432 games, 0 differ (AC-7) | `runs/pairs-threads{1,4}-20261210/` | implementer
- PASS | `runner --seed 1 --games 40 --check-clone --samples 10` | 145 points, 31 copies, 4,207 steps, 0 differences, replay and copy (AC-8) | implementer
- PASS | `--check-clone` over 36 pairings, replay clones | 3,538 decisions, 0 differences (AC-8) | `runs/pairs-clone-20261210/` | implementer
- FAIL | the same run, copy clones | 38 differences among 717 copies, in 15 pairings; why `clone()` replays (AC-8, D-006) | implementer
- PASS | `scripts/determinism-check.sh` (spike) | 10 seeds SAME, same games as `runs/determinism-20261205-213204/` (AC-11) | `runs/determinism-20261210-095125/` | implementer
- PASS | `python3 -m unittest discover tests`; `scripts/format.sh --check` | 62 tests OK; clean (AC-11) | implementer
- PASS | `runevents.py compare` and the `serve.py` run views on runner directories | pages render in Chromium without errors (AC-10) | build of 2026-12-09; event code unchanged since | implementer

## Review

Outcome: none

## Exact next steps

1. The user decides on the fast exact clone (below); the staged work can be committed as a checkpoint before that.
2. Make AC-8 hold over all pairings (`scripts/check-pairings.sh ... --check-clone`: `differences=0 copy-differences=0`), then update D-006 and `docs/research/adapter.md`.
3. Independent review with the `review` skill in a different agent (required), then the user decides on D-005 and D-006 and accepts the task.

## Blockers / open questions

- AC-8 is not met: the user does not accept copies that differ from replay (2026-12-10). 38 differences among 717 copies over the check decks (`runs/pairs-clone-20261210/`).
- For the user: build a fast exact clone (a deep copy of the whole game instead of `GameCopier`) in this task? It departs from `TASK.md` Context decision 5, which names `GameCopier`. D-006 stays open until then.
- Replay alone is slow: about 390 ms on average in Burn against Stompy, about 3 s in the `layouts-turns` mirror (4 threads, short run).
- `TASK.md` asks for long runs with nothing else running; `ovis-server` and `herdr` (about 16% and 4% of a core) were active. The targets were met anyway.
- For the reviewer: that patch 0003's memo is exact is shown by checks on eight decks with random players, not proven for every card.
- `TASK.md` says 27 decision kinds; `randomMethods()` lists 28 callbacks. `playChosenSpellAbility` carries out the priority decision, so it is not a kind of its own (27 `DecisionKind` values).

## Relevant decisions

- D-001, D-002, D-003, D-004, D-005, D-006
