# Task

Status: active
Tier: standard
Task ID:
Base commit: 89b95d91f5362a1be19f562fb29e61228eea213d
Target branch: main
Issue:
PR:

## Goal

Build the engine adapter over Forge specified in `docs/research/engine-spike.md` ("Adapter specification": `state`, `legal_actions`, `apply`, `clone`), with a random player and a runner built on it, and make priority legal-action listing substantially faster than the spike's `RandomController.legalPlays`.

## Context

Acceptance criteria confirmed by the user: 2026-12-09

- Agreed task branch: `engine-adapter`; target branch: `main`.
- Formal-risk work (user go-ahead given 2026-12-09): likely Forge patches that can change game results or reproducibility (always formal per `AGENTS.md`), and the interface every later player depends on. Runs as a standard task: the user confirms the acceptance criteria before implementation, and a different agent reviews before acceptance.
- User decisions (Round 1, 2026-12-09):
  1. Branch `engine-adapter`, formal-risk tier as above.
  2. Root aggregator `pom.xml` with modules `adapter-api` (interface and value types, no Forge dependency), `adapter-forge` (the only new code using Forge), `players` (random player, depends on `adapter-api` only, so the compiler enforces the boundary), and `runner` (CLI, seeded batches). `engine-spike/` stays unchanged as the comparison baseline.
  3. Adapter actions cover the 27 decision kinds the spike's `RandomController` randomizes (`randomMethods()`); all other `PlayerController` callbacks fall back to Forge's AI, listed and counted by the runner. A per-player (hidden-information) view is out of scope.
  4. Mana payment is automatic through Forge's AI, not an adapter decision; this deviation from the spec is documented.
  5. Clone: both copy (`GameCopier`, resumed at priority decisions) and replay (record actions, replay from the start; any decision kind). Copy at priority decisions, replay otherwise; replay is the reference that checks copy. Costs measured; the default recorded in a new decision entry.
  6. Forge patches allowed only where the adapter needs them, each as a `patches/forge/` file with a decision entry.
  7. Listing speedup success: identical actions to `legalPlays` on sampled states; listing share of game time at least halved versus 42.6%; adapter random-vs-random throughput at least the spike's.
  8. Clear Forge's `AiCache` at each priority decision, as Forge's AI does.
  9. Adapter results need not match the spike's; reproducibility and clone properties as in the criteria.
  10. Runner writes the existing JSON Lines event format; `scripts/serve.py` unchanged; findings in `docs/research/adapter.md`; `AGENTS.md` commands updated; measurement rows only when the user asks.
- Baselines (facts, `docs/research/throughput.md`, Forge `f6a508a` plus patches 0001-0002, Raspberry Pi 5): spike 1.16 games/s single-threaded over the last 1,000 of 2,000 games (seeds from 1000, Burn vs Stompy); legal-action listing 42.6% of steady-state game-thread time.

## Scope

In scope: the four modules above; the adapter's decision coverage, listing, clone (copy and replay); the random player; the runner with seeded batches, threads, turn cap, events and fallback counts; tests; any needed Forge patches with decision entries; `docs/research/adapter.md`; `AGENTS.md` command and layout updates; a determinism check for the runner.

Out of scope: Monte Carlo or other search players; per-player hidden-information views; player-controlled mana payment; callbacks beyond the 27 decision kinds; changes to `engine-spike/`, `scripts/serve.py`, the Python evaluation side; a Rust backend.

Session rules: the user makes every commit (stage and print commands). Long runs and profiles happen on the Raspberry Pi 5 with nothing else running.

## Acceptance criteria

- AC-1: A root `pom.xml` builds `adapter-api`, `adapter-forge`, `players`, and `runner` with one `mvn -B -q package`; `adapter-api` and `players` have no Forge dependency, direct or transitive, at compile scope (shown by `mvn dependency:tree`). `engine-spike/` is unchanged from the base commit and still builds with its existing command.
- AC-2: `adapter-api` defines `state`, `legal_actions`, `apply`, and `clone` as specified in `docs/research/engine-spike.md`: the state includes the pending decision (deciding player, kind, parameters) or the outcome (winner or draw, reason, turns, timeout by turn cap); actions are comparable, serializable values in a deterministic order; `apply` rejects an action not in `legal_actions`. Deviations from the spec (automatic mana payment, Forge-AI fallbacks, any other) are listed in `docs/research/adapter.md`.
- AC-3: Each of the 27 decision kinds in `RandomController.randomMethods()` at the base commit is exposed as an adapter decision; large choices are split into enumerable steps. All other callbacks fall back to Forge's AI, and the runner can list them and count their uses per run (as the spike's `--list-fallbacks` does).
- AC-4: Priority listing returns exactly the same set of actions as the spike's `legalPlays` (same candidate and payability semantics) on at least 1,000 priority states sampled from adapter games across at least 20 seeds; a test or runner mode performs this comparison and reports zero differences.
- AC-5: On the Pi 5, a JFR profile of a single-threaded 2,000-game adapter random-vs-random run (seed 1000, Burn vs Stompy), steady-state window as in `throughput.md`, shows legal-action listing at most 21.3% of game-thread time, broken down with `scripts/jfr-breakdown.py` or a documented extension of it.
- AC-6: On the Pi 5, the same 2,000-game run without profiling has a single-threaded rate over its last 1,000 games of at least 1.16 games/s; the 4-thread rate is also reported.
- AC-7: Runner games are reproducible from the seed: a 100-game batch gives identical per-game results with `--threads 1` and `--threads 4` (twice), and a runner determinism check (10 seeds, two JVMs each) compares results and per-turn event streams with zero differences. Replaying a recorded action sequence from the same seed reproduces the game exactly.
- AC-8: Clone holds the spec's properties at decision points sampled from at least 20 games, covering priority and non-priority decisions: `legal_actions` of the clone equals the original's; applying the same actions to both gives identical states and outcomes; actions applied to the clone leave the original unchanged. Copy-based clones are checked against replay at the same points with zero differences.
- AC-9: The `AiCache` is cleared at each priority decision. Every Forge patch added is a file in `patches/forge/` applied by `scripts/setup-forge.sh` and has its own new entry in `docs/DECISIONS.md`; a new entry records the default clone method with the measured costs of copy and replay. No accepted decision entry is rewritten.
- AC-10: `docs/research/adapter.md` records the design, spec deviations, the listing equivalence result, clone costs, throughput and profile figures with the Forge commit and patches, and reproduction commands; `AGENTS.md` documents the new build, run, and test commands and layout, and stays under about 150 lines. With `--events`, the runner writes the existing JSON Lines format (shown by `scripts/runevents.py` and the run views working on a runner run directory).
- AC-11: Python unit tests pass; `scripts/format.sh --check` passes over the new Java modules (Spotless with the pinned Palantir version) and existing scope; `scripts/determinism-check.sh` for `engine-spike` still passes.

## Relevant areas

- `docs/research/engine-spike.md` (Interface question, Adapter specification), `docs/research/throughput.md` (profile, candidates, open points).
- `engine-spike/src/main/java/brewbot/spike/` (`RandomController`, `Main`, `EventLog`, `HeadlessGui`, `DeckLoader`).
- `patches/forge/`, `scripts/setup-forge.sh`, `scripts/determinism-check.sh`, `scripts/jfr-breakdown.py`, `scripts/runevents.py`, `scripts/format.sh`.
- Forge: `PlayerController`, `PlayerControllerAi`, `PhaseHandler`, `GameCopier`, `ComputerUtilAbility`, `ComputerUtilCost`, `AiCache`, `MyRandom`.
- Decisions D-001 to D-004.

## Validation

- `scripts/setup-forge.sh`, then `mvn -B -q package` at the root and `mvn -B -q -f engine-spike/pom.xml package`.
- `python3 -m unittest discover tests`; `scripts/format.sh --check`; Java tests run by Maven.
- `scripts/determinism-check.sh` and the runner's determinism check.
- Listing equivalence (AC-4) and clone property checks (AC-8).
- Throughput and JFR runs on the Pi 5 (AC-5, AC-6); a reviewer without the Pi records these as `NOT RUN` and checks the recorded evidence and commands instead.

## Do not change

- `engine-spike/` (baseline), `scripts/serve.py`, `vendor/forge` except through `patches/forge/`.
- Accepted entries in `docs/DECISIONS.md`, `docs/research/measurements.csv` except through `scripts/record-measurement.py` when asked, `LICENSE`, `.copier-answers.yml`, template-managed files.

## Open questions
