# Handoff

Last updated: 2026-12-05
Branch: throughput-profile
Task: standard

## Status

complete

## Completed

- AC-1: `patches/forge/0001-thread-safe-id-counters.patch` (forge-game: per-thread `Trigger` id counter, atomic `maxId` counters, synchronized `Card.cp2card`) and `patches/forge/0002-per-thread-ai-cache.patch` (forge-ai: per-thread `AiCache`). `scripts/setup-forge.sh` checks the pin, applies patches in name order, skips applied ones, fails naming a patch that does not apply, and checks the submodule differs from the pin by exactly the patches (scratch index) before `mvn install`.
- AC-2: D-003 in `docs/DECISIONS.md` (both patches, mechanism, `git status` line, alternatives). D-001 and D-002 unchanged (diff is additions only).
- AC-3: cause is `Trigger.resetIDs()` (called at every game start) rewinding one global trigger-id counter under running games; ablation in `runs/threads-compare-20261205/`; written up in `docs/research/throughput.md`.
- AC-4: patched `--threads 1` identical to unpatched and to the `engine-spike.md` table (21/79, 16.8, no timeouts or crashes); determinism check passed.
- AC-5: `runs/throughput-threads1-20261205-1955`, `runs/throughput-jvms4-20261205-1955`, `runs/throughput-threads4-20261205-1955`, all 2,000 games, 409/1591, 0 timeouts, 0 crashes; figures in `throughput.md` from `record-measurement.py --summary`. Last 1,000: 1.157, 1.972 (combined), 2.231 games/s.
- AC-6: `throughput_last1000_threadsN` (runs of 2,000+ games) and `throughput_combined_jvmsN` rows, `--summary`; tests; 21 rows appended to `measurements.csv` with `--note "Forge patches 0001-0002 (D-003)"`.
- AC-7: `scripts/jfr-breakdown.py` (streams `jfr print --json`), fixture `tests/fixtures/jfr-print-sample.json`, `tests/test_jfr_breakdown.py`; profile `runs/profile-20261205-1955/threads1.jfr`; tables in `throughput.md` are the script's output verbatim.
- AC-8: `throughput.md` evaluates the three Rust conditions (1 not met: engine 42.5%; 2 met; 3 not met: 3.2× short) and recommends against a Rust backend; optimization candidates with estimated gains. `engine-spike.md` throughput/concurrency claims point to `throughput.md`. `AGENTS.md` (setup, `git status` line, reproducibility, new commands) and `README.md` updated.
- Also: `Main.playOne` clears the worker thread's `AiCache` at each game start (fixes the leak: OOM at game 595 before, `runs/oom-threads1-20261205/`).

## Current working area

Done; awaiting the user's commit and an independent review.

## Validation

- PASS | `scripts/setup-forge.sh` twice on a clean submodule (`git -C vendor/forge checkout -- .` first); `git -C vendor/forge diff \| sha256sum`; `git submodule status` | applied both patches, then skipped both; same diff both times (sha256 74b499ef…); pin f6a508a01a341f906ca986c2f4fdbcce11440533 unchanged; failure paths (non-applying patch, stray edit, untracked file) exit 1 naming the cause (AC-1) | Pi 5 | implementer
- PASS | `git diff docs/DECISIONS.md` | additions only after D-002; D-003 present (AC-2) | Pi 5 | implementer
- PASS | seeds 1000-1099 `--threads 1` vs `--threads 4` twice, `game=` lines without `ms=` compared | patches 1-2: 0/100 and 0/100 differ; unpatched 7 and 8; trigger-only 0 and 0; patch 1 without trigger change 11 and 9 (AC-3) | Pi 5, `runs/threads-compare-20261205/` | implementer
- PASS | `scripts/determinism-check.sh` | PASS (10 seeds), same results as the `engine-spike.md` table; patched `--threads 1` seeds 1000-1099 identical to unpatched (21/79, mean 16.8) (AC-4) | Pi 5, `runs/determinism-20261205-213204/` | implementer
- PASS | `scripts/record-measurement.py runs/throughput-{threads1,jvms4,threads4}-20261205-1955 --summary`; cross-run comparison by seed (command in `throughput.md`) | figures match `throughput.md`; 0 of 2,000 games differ (a) vs (b) and (a) vs (c) (AC-5) | Pi 5 | implementer
- PASS | `scripts/record-measurement.py <each AC-5 run> --dry-run --note "Forge patches 0001-0002 (D-003)"` vs last 21 rows of `measurements.csv` | identical; no existing row changed (AC-6) | Pi 5 | implementer
- PASS | `scripts/jfr-breakdown.py runs/profile-20261205-1955/threads1.jfr` and `--from 900` | output identical to the two blocks in `throughput.md`; about 90 s each (AC-7) | Pi 5 | implementer
- PASS | `mvn -B -q -f engine-spike/pom.xml package` | exit 0 (AC-9) | Pi 5 | implementer
- PASS | `python3 -m unittest discover tests` | 59 tests OK (AC-9) | Pi 5 | implementer

## Review

Outcome: none

## Exact next steps

1. User: commit the staged work (command printed in the session), then run an independent review (`review` skill) in a different agent, on this Pi (the review reruns need `runs/` and `~/.m2`).
2. User: decide whether to record a decision on the Rust question (`throughput.md` recommends against a port).

## Blockers / open questions

- Scope note for the user: the second patch (`AiCache`, 0002) and the `Main.playOne` change were not named in `TASK.md`. They were needed for AC-5 (2,000 games in one JVM ran out of memory) and fix state shared between concurrent games, so they were treated as part of the shared-state fix. Recorded in D-003.
- Unverified claims for the reviewer: that the collisions hit `TriggerHandler`'s id checks specifically (the ablation shows the counter is the cause, not which check); the cause of the sub-linear 4-core scaling (memory bandwidth or shared cache, stated as likely, not measured).
- The status page's throughput chart now also shows the four per-JVM rows of the 4-JVM run as "1 thread" points (about 0.46 games/s). This follows from the existing per-file rows; run views were out of scope.

## Relevant decisions

- D-001 (Forge as the engine), D-002 (Forge pinned as a submodule), D-003 (Forge patches; written in this task).
