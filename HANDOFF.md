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

- PASS | `/tmp/brewbot-review-clean-dc344751/scripts/setup-forge.sh` twice; `cmp /tmp/brewbot-review-clean-first.diff /tmp/brewbot-review-clean-second.diff`; `git submodule status` | clean application then already-applied skips, both installs succeed, identical diffs, original pin retained (AC-1) | Pi 5; logs in `runs/review-dc344751/setup1.log` and `setup2.log` | reviewer
- PASS | setup rejection probes and binary-diff comparison against a fresh application | invalid patch named; stray edit and untracked file refused; original checkout contains exactly the committed patches and no untracked files (AC-1) | isolated temporary checkout; original sources unchanged | reviewer
- PASS | `mvn -B -q -f engine-spike/pom.xml package` | exit 0, including after fresh patched Forge installation (AC-9) | Pi 5, JDK 17 / Maven | reviewer
- PASS | `python3 -m unittest discover tests` | 59 tests OK (AC-6, AC-7, AC-9) | Pi 5; Node replay test included | reviewer
- PASS | `scripts/determinism-check.sh` | all 10 seeds match, including full per-turn event streams (AC-4) | Pi 5; `runs/determinism-20261205-221912/` | reviewer
- PASS | `java -XX:+DisableExplicitGC -XX:-UsePerfData -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1000 --games 100 --threads 1`; repeat with `--threads 4` twice; compare game lines excluding ms | 0/100 differences in both comparisons; 21/79, mean 16.8 turns; fresh single-threaded results also identical to saved unpatched baseline (AC-3, AC-4) | Pi 5; `runs/review-dc344751/t1.txt`, `t4a.txt`, `t4b.txt`; quiet omitted to retain comparison data | reviewer
- PASS | independent JSONL reconciliation; `scripts/record-measurement.py runs/<run-id> --dry-run --note "Forge patches 0001-0002 (D-003)"` for each AC-5 directory | outcomes, seeds, means and all documented rates match raw events; 2000/2000 results identical across configurations; all 21 CSV rows match and prior rows unchanged (AC-5, AC-6) | Pi 5; three `throughput-*-20261205-1955` directories | reviewer
- PASS | `scripts/jfr-breakdown.py runs/profile-20261205-1955/threads1.jfr`; repeat with `--from 900` | both output blocks match throughput.md verbatim (AC-7) | Pi 5; outputs saved in `runs/review-dc344751/jfr-full.txt` and `jfr-steady.txt` | reviewer
- PASS | `uv run --no-project .agents/skills/resume/scripts/state.py check` | no violations | Pi 5 | reviewer

## Review

Outcome: PASS
Reviewer: Codex / GPT-6, 2026-12-05
Reviewed at: dc344751dd53f7f18d632e4ddf0fddf07f076607
Contract: aeb6901e91a956ec64146b9a98834001aaa25aa4
Working tree clean at review: no
Baseline: base-commit diff
Artifact coverage: complete
Validation provenance: reviewer-executed

- AC-1: VERIFIED | Both setup runs succeeded from a clean temporary Forge checkout, applying then skipping both patches; their binary diffs are identical and match this checkout. Invalid patch, stray tracked edit, and untracked-file probes were rejected. Forge pin remains f6a508a01a341f906ca986c2f4fdbcce11440533.
- AC-2: VERIFIED | D-003 explains both patches, the runner's cache clear, rationale, alternatives, and expected modified-content status. D-001 and D-002 are byte-for-byte unchanged from the base.
- AC-3: VERIFIED | Fresh seeds 1000-1099: 0/100 differences with 4 threads in each of two runs, comparing every game line without timing. Saved ablation outputs independently reproduce 7/8, 0/0, 11/9, and 0/0 differences; the reset, id equality, and id checks support the documented cause.
- AC-4: VERIFIED | Reviewer determinism check passes all 10 seeds and per-turn comparisons. Fresh single-threaded seeds 1000-1099 match the saved unpatched results exactly: 21/79, mean 16.8 turns, no timeouts or crashes.
- AC-5: VERIFIED | Independently reconciled game_end events with run_start/run_end in all three saved directories: exactly seeds 1000-2999, 409/1591, no timeouts, draws, or crashes, mean 16.9395 turns. Documented overall, per-250, and last-1000 rates match; all 2000 per-seed results agree across configurations.
- AC-6: VERIFIED | Unit tests cover last-1000 and combined rows. All 21 appended CSV rows match the three directories' dry-run output exactly; existing rows are unchanged.
- AC-7: VERIFIED | Standard-library implementation and complete synthetic fixture inspected; categorization tests pass. Both saved-profile replays reproduce the documented tables verbatim. Profile output confirms the separate 2000-game run; location and exact recording command are documented.
- AC-8: VERIFIED | All three Rust conditions are evaluated against the measured figures, with a recommendation and estimated optimization gains. Engine-spike and setup/reproducibility documentation agree with the patches and measured results; unmeasured scaling and collision-path explanations remain explicitly qualified.
- AC-9: VERIFIED | Maven package succeeds, including after the fresh patched Forge install; all 59 Python unit tests pass.

Findings:
- No blocking findings. Acceptance criteria were user-confirmed on 2026-12-05.
- The user explicitly allowed a task-specific exception to review step 3 for the expected ` m vendor/forge` status, conditional on matching the committed patches. That match was verified byte for byte against a fresh application; there is no other uncommitted implementation.
- This is an independent review session. The implementing model is not recorded, so cross-model independence cannot be established.
- TASK.md's comparison command includes `--quiet`, which suppresses game lines. Reviewer comparisons omitted that flag, as the reproducibility recipe in throughput.md does, to check all game lines rather than empty output.
- The AiCache patch and runner clear address the shared cache and the long-run memory failure within the task's scope; README's setup clarification is related documentation. No unrelated source changes or new dependencies were found.

## Exact next steps

1. User: commit the staged work (command printed in the session), then run an independent review (`review` skill) in a different agent, on this Pi (the review reruns need `runs/` and `~/.m2`).
2. User: decide whether to record a decision on the Rust question (`throughput.md` recommends against a port).

## Blockers / open questions

- Scope note for the user: the second patch (`AiCache`, 0002) and the `Main.playOne` change were not named in `TASK.md`. They were needed for AC-5 (2,000 games in one JVM ran out of memory) and fix state shared between concurrent games, so they were treated as part of the shared-state fix. Recorded in D-003.
- Unverified claims for the reviewer: that the collisions hit `TriggerHandler`'s id checks specifically (the ablation shows the counter is the cause, not which check); the cause of the sub-linear 4-core scaling (memory bandwidth or shared cache, stated as likely, not measured).
- The status page's throughput chart now also shows the four per-JVM rows of the 4-JVM run as "1 thread" points (about 0.46 games/s). This follows from the existing per-file rows; run views were out of scope.

## Relevant decisions

- D-001 (Forge as the engine), D-002 (Forge pinned as a submodule), D-003 (Forge patches; written in this task).
