# Task

Status: active
Tier: standard
Task ID:
Base commit: 73d165ef56bd121fd9a8b25c8b80234f4d5285f4
Target branch: main
Issue:
PR:

## Goal

Measure Forge's steady-state game throughput on the Raspberry Pi 5, profile where game time goes, and find and fix the state shared between concurrent games so that `--threads` > 1 in one JVM is reproducible. Then judge the "When to consider a Rust backend" conditions in `docs/research/engine-spike.md` against the new numbers.

## Context

Acceptance criteria confirmed by the user: 2026-12-05

Source: the "Follow-up step" in `docs/research/engine-spike.md` ("When to consider a Rust backend"), chosen by the user as the next work.

Decisions by the user (round 1, 2026-12-05):

- Task branch `throughput-profile`, target `main`. Tier: standard (spans sessions; long runs). Not formal-risk, but Forge (`vendor/forge`) is a protected area: changes need a decision entry (AGENTS.md).
- Hardware: Raspberry Pi 5 only. No x86 comparison.
- Shared state: identify and fix it. A Forge patch is allowed, recorded as a new decision entry D-003 and kept as a patch file under `patches/forge/` that `scripts/setup-forge.sh` applies after checking out the pinned commit; the submodule's pinned commit does not change. Success test: `--threads 4` reproduces the single-threaded results for seeds 1000-1099 exactly.
- Long runs: seeds 1000-2999 (2,000 games) as (a) 1 thread in one JVM and (b) 4 JVMs × 500 games; plus (c) `--threads 4` in one JVM once the fix works. Steady state = rate over the last 1,000 games, with per-250-game block rates reported to show levelling off. Current Burn vs Stompy decks.
- Profile: JFR on a separate 2,000-game single-threaded run (no events). A new standard-library script `scripts/jfr-breakdown.py` reads `jfr print --json` and assigns execution samples to categories by stack: engine (`forge.game`, excluding AI), legal-action listing (`RandomController`, `ComputerUtil*`, `canPlay`), AI payment (`ComputerUtilMana`, `ComputerUtilCost`), logging (`GameLog`, `EventLog`), Forge's `stashGameState`/`copyLastState`, other. JIT and GC time come from JFR thread and GC events.
- Measure only: no optimizations beyond the shared-state fix. Overheads found (logging, state stash, JVM flags, CDS) are listed as candidates with estimated gains.
- Results: new `docs/research/throughput.md`; update the throughput and concurrency claims in `engine-spike.md` to point to it; append figures to `docs/research/measurements.csv` with `scripts/record-measurement.py` (authorized for this task); update the `AGENTS.md` reproducibility line if it changes.
- Rust question: `throughput.md` evaluates the three conditions and recommends; the user decides afterwards whether to record a decision. The agent writes no decision entry about it.
- Long throughput runs record events (`--events runs/<run-id>`); the profiling run does not.
- Measurement rows: extend `scripts/record-measurement.py` with a `throughput_last1000_threadsN` row per event file for runs of 2,000 games or more, and a `throughput_combined_jvmsN` row (total games over earliest start to latest end) for a run directory with several event files; unit tests cover both (round 2).
- Patched submodule: `setup-forge.sh` applies `patches/forge/*.patch` in place with `git apply`, skipping a patch already applied (`git apply --reverse --check`). `vendor/forge` then shows as "modified content" in `git status`; this stays visible (no `ignore = dirty`), is documented in `AGENTS.md` and D-003, and `setup-forge.sh` checks that the submodule's changes are exactly the patches (round 2).
- Review: the reviewer reruns `jfr-breakdown.py` on the saved profile, the 100-seed 1-thread vs 4-thread comparison, `scripts/determinism-check.sh`, the unit tests, and a clean `scripts/setup-forge.sh` with the patch; long-run figures are checked against the event files under `runs/` (git-ignored, so the review runs on this Pi).

Facts (repository evidence):

- `jfr` and `jcmd` are installed with JDK 17.0.21.
- Suspect shared state is in Forge statics: `Game.maxId` (non-atomic, `Game.java:68`) and `Card.cp2card` (unsynchronized `HashMap`, `Card.java:7610`).
- `scripts/record-measurement.py` writes per-file rows for the whole run, the first 10 games, and the rest; it has no steady-state (last 1,000 games) metric and no combined row for a run with several event files.

## Scope

In scope: the Forge patch mechanism and the shared-state fix; the long runs and the JFR profile on the Pi 5; `scripts/jfr-breakdown.py`; the `record-measurement.py` extension; tests for both scripts; `docs/research/throughput.md`; the related updates to `engine-spike.md`, `AGENTS.md`, `docs/DECISIONS.md` (D-003 only) and `measurements.csv`.

Out of scope: performance optimizations (they are listed as candidates only), x86 measurements, the engine adapter, a decision entry on the Rust question, changes to the run views.

If the shared state cannot be fixed with a small patch, record the evidence under `## Blockers / open questions` in `HANDOFF.md` and ask the user; do not weaken AC-3.

The user makes every commit: stage the work and print the commit and push commands. The implementation is committed before review.

## Acceptance criteria

- AC-1: `patches/forge/` holds the Forge patch files. `scripts/setup-forge.sh` applies them to the pinned checkout, skips patches already applied, fails with a message naming the patch if one does not apply, and checks that the submodule's changes are exactly the patches. Run twice in a row on a clean submodule, it succeeds both times and leaves the same diff. The superproject's pinned Forge commit is still `f6a508a01a341f906ca986c2f4fdbcce11440533`.
- AC-2: `docs/DECISIONS.md` has a new entry D-003 recording the Forge patch (what it changes, why, alternatives considered, and that `vendor/forge` shows as modified content in `git status`). D-001 and D-002 are unchanged.
- AC-3: With the patched Forge, `--threads 4` over seeds 1000-1099 gives the same `game=` lines (compared by game number) as `--threads 1`, in each of two separate runs. `throughput.md` names the shared state that caused the differences, with the evidence.
- AC-4: `scripts/determinism-check.sh` passes with the patched Forge. The single-threaded results for seeds 1000-1099 match the table in `engine-spike.md` (21/79, mean 16.8 turns, no timeouts or crashes), or `throughput.md` explains every difference.
- AC-5: Finished event directories under `runs/` exist for seeds 1000-2999 played (a) with 1 thread in one JVM, (b) as 4 JVMs × 500 games, and (c) with `--threads 4` in one JVM. `throughput.md` gives each run's id, outcomes (wins, timeouts, crashes), overall rate, rates per block of 250 games, and the rate over the last 1,000 games, and these figures agree with the event files.
- AC-6: `scripts/record-measurement.py` writes a `throughput_last1000_threadsN` row per event file for runs of 2,000 games or more and a `throughput_combined_jvmsN` row for a run directory with several event files; unit tests in `tests/` cover both. `docs/research/measurements.csv` contains the rows for the three runs of AC-5, matching the script's `--dry-run` output for those directories.
- AC-7: `scripts/jfr-breakdown.py` (standard library only) reads a JFR recording through `jfr print --json` and prints the share of execution samples per category (engine, legal-action listing, AI payment, logging, state stash and copy, other) plus JIT and GC time; unit tests on a small synthetic fixture cover the categorization. `throughput.md` names the profile's location and the exact commands for the 2,000-game profiling run, and rerunning the script on that profile reproduces the table in the doc.
- AC-8: `docs/research/throughput.md` evaluates each of the three conditions in "When to consider a Rust backend" against the new numbers and gives a recommendation, and lists optimization candidates found with estimated gains. `engine-spike.md`'s throughput and concurrency claims point to `throughput.md` instead of contradicting it. `AGENTS.md` describes `--threads` reproducibility, the Forge patch, and the expected `git status` line correctly.
- AC-9: `mvn -B -q -f engine-spike/pom.xml package` succeeds and `python3 -m unittest discover tests` passes.

## Relevant areas

- `vendor/forge` (read; changes only through `patches/forge/`), `patches/forge/`, `scripts/setup-forge.sh`
- `engine-spike/src/main/java/brewbot/spike/` (runner, if the fix or measurement needs it)
- `scripts/record-measurement.py`, `scripts/runevents.py`, new `scripts/jfr-breakdown.py`, `tests/`
- `docs/research/throughput.md` (new), `docs/research/engine-spike.md`, `docs/research/measurements.csv`, `docs/DECISIONS.md`, `AGENTS.md`

## Validation

- `scripts/setup-forge.sh`, twice; `git -C vendor/forge diff` against the patches; `git submodule status`
- `mvn -B -q -f engine-spike/pom.xml package`
- `python3 -m unittest discover tests`
- `scripts/determinism-check.sh`
- `java -XX:+DisableExplicitGC -XX:-UsePerfData -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1000 --games 100 --threads 1 --quiet`, and the same with `--threads 4` twice; compare `game=` lines
- `scripts/record-measurement.py runs/<run-id> --dry-run` for each AC-5 run
- `scripts/jfr-breakdown.py` on the saved profile

## Do not change

- The superproject's pinned Forge commit, and Forge's source other than through `patches/forge/`.
- Accepted entries in `docs/DECISIONS.md` (D-001, D-002).
- Template-managed files (`docs/AGENT_PROTOCOL.md`, `docs/PROMPTS.md`, `.githooks/`, non-`project-*` skills).
- The decklists under `decks/`.
- Existing rows of `docs/research/measurements.csv`.

## Open questions
