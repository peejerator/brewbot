# Task

Status: active
Tier: standard
Task ID:
Base commit: ba103d884444cd59c122ef856fec1cf3cca58f06
Target branch: main
Issue:
PR:

## Goal

Engine spike: play complete headless games between two random-action players on a pinned Java Forge engine, with no UI, and measure determinism, stability, throughput, and the cost of cloning game state.

## Context

Task branch: `engine-spike`. Target branch: `main`.

Acceptance criteria confirmed by the user: 2026-12-02

User decisions (Round 1, 2026-12-02):

- Tier standard, branch `engine-spike`.
- Use Java Forge as the engine instead of Manabrew's Rust engine. A Rust backend stays an option for later, not part of this spike.
- Pin the engine to a specific commit and move the pin deliberately (to pick up fixes or new cards), recording the engine commit with results and re-running a baseline after each move. Do not track upstream automatically.
- Do not port Forge to Rust now. Measure first; the research doc states what measurements would justify a Rust backend, and any port or Rust-engine adoption is its own later decision.

User decisions (Round 2, 2026-12-02), all recommendations accepted:

1. Java 17 for the spike program.
2. Maven. A setup script runs `mvn install` for the needed Forge modules into `~/.m2`; the `engine-spike/` Maven module at the repo root depends on them. CLI: `--deck-a --deck-b --seed --games`. The user installs Maven (`sudo apt install maven`); agents cannot run sudo.
3. Pin upstream `Card-Forge/forge` at `f6a508a01a341f906ca986c2f4fdbcce11440533`, not Manabrew's fork.
4. Vendor Forge as a git submodule at `vendor/forge` with `shallow = true`; record the choice, the tradeoff against a fetch script, and the pin-move procedure as D-002.
5. Manabrew's `forge-harness` is a reference only, not a dependency.
6. Random player: a Forge `PlayerController` subclass choosing uniformly among offered options with a seeded RNG, mulligans included; Forge's automatic choice where uniform random is impractical (each such fallback listed); 100-turn cap, timeouts count as finished; uncaught exception or JVM crash counts as a crash.
7. Seed `MyRandom` and each player's RNG from `--seed`. Minimal patches to vendored Forge are allowed for determinism, each with a decisions entry and listed in the research doc. "Same result" means same winner, turn count, and final life totals across two separate JVM runs.
8. Decks: Mono-Red Burn and Mono-Green Stompy, typical Modern 60-card mains, no sideboard, Forge `.dck` format under `decks/modern/`.
9. Measurement as described in AC-7 and AC-8.
10. D-001 records the switch to Java Forge (adapter, players, runner in Java; analysis in Python with DuckDB; AGPL kept). `AGENTS.md` and `README.md` are updated to match; this changes instruction-file content, so an independent review is expected before acceptance.

Facts established during the interview (2026-12-02):

- Manabrew (`witchesofthehill/manabrew` at `8a4179651fd21e6aa298fc6edeae6dc4bc53cdeb`) retired its Rust engine from gameplay in commit `1b12fa00` (2026-11-25); the app now plays on Java Forge. The Rust engine is callback-driven (`PlayerAgent`, about 90 decision methods); `GameState` is `Clone`, `GameLoop` is not.
- Upstream Forge (`Card-Forge/forge`, GPL-3.0) is active; master was `f6a508a01a341f906ca986c2f4fdbcce11440533` on 2026-12-02. It targets Java release 17 and builds with Maven. Its `distributionManagement` points to a local file path, so it is not consumed from a public Maven repository.
- Forge includes `forge-gui-desktop/.../SimulateMatch.java` (headless AI-vs-AI matches, seed via `MyRandom.setRandom(new Random(seed))`) and `forge-ai/.../simulation/GameCopier.java` (copies a live `Game`; used by Forge's AI).
- Forge, like the Rust engine, asks per-player controllers for decisions; it has no step API for listing legal actions and applying one.
- Manabrew's `forge-harness` (48 Java files, AGPL) contains an `ActionSpace` and engine adapter over Forge.
- This machine: Raspberry Pi, aarch64, 4 cores, 15 GB RAM; Temurin JDK 17.0.21 installed; Maven and Rust not installed.

## Scope

In scope: vendoring Forge, the `engine-spike` Maven module and setup script, two decklists, a random-choice player, the measurements, `docs/research/engine-spike.md`, decisions D-001 and D-002 (and any determinism-patch entries), and updates to `AGENTS.md` and `README.md` for the new architecture and commands.

Out of scope: a step API (legal actions / apply action) implementation, Monte Carlo players, Parquet output, Python evaluation, the deck optimizer, any Rust code, and benchmarking Manabrew's Rust engine.

Session rules: the user makes every commit; stage work and print the commit and push commands. Installing system packages (Maven) is the user's step; a check that cannot run without it is recorded as `NOT RUN`.

## Acceptance criteria

- AC-1: `vendor/forge` is a git submodule of `Card-Forge/forge` pinned at `f6a508a01a341f906ca986c2f4fdbcce11440533`, declared with `shallow = true` in `.gitmodules`. `docs/DECISIONS.md` contains D-001 (switch from Manabrew's Rust engine to Java Forge, with the stack change and the reasons) and D-002 (submodule versus fetch script, with the tradeoff, and the procedure for moving the pin, including recording the engine commit and re-running a baseline).
- AC-2: Following the Build and Run commands in `AGENTS.md` from a fresh clone (with JDK 17 and Maven installed) builds the needed Forge modules and the `engine-spike` module, and runs the program. `AGENTS.md` Commands and Environment sections and `README.md` describe the Java Forge architecture, toolchain, and submodule clone step; no remaining text describes Manabrew's Rust engine as brewbot's engine.
- AC-3: `decks/modern/` holds a Mono-Red Burn and a Mono-Green Stompy decklist in Forge `.dck` format, each with exactly 60 main-deck cards and no sideboard. Given a decklist containing a card name Forge does not recognise, the program exits with a non-zero status and lists every unrecognised name.
- AC-4: Running the program with the two decklists, a seed, and `--games 1` plays one game with no UI, in which both players make every decision through the random-choice controller (or a listed fallback), and prints the winner or timeout and the turn count. Games stop at turn 100 as timeouts.
- AC-5: For each of 10 distinct seeds, two separate JVM runs of a single game produce the same winner, turn count, and final life totals.
- AC-6: A 100-game run completes with no uncaught exception or JVM crash; the output reports wins per deck, timeouts, and crashes (zero).
- AC-7: `docs/research/engine-spike.md` reports games per second over the 100-game run excluding JVM startup and card loading, single-threaded and with 4 threads, with the first 10 games reported separately, and records the hardware, JDK version, and Forge commit.
- AC-8: The research doc reports whether a mid-game `Game` can be cloned with `GameCopier`, the mean and median clone time over sampled mid-game decision points, the sample size, and whether a sample of copies each played on to the end without a crash.
- AC-9: The research doc answers the open interface question for Forge and for Manabrew's Rust engine (get state, legal actions, apply action, clone: which exist and what is missing), assesses whether Manabrew's `forge-harness` `ActionSpace` provides legal actions and apply action over Forge, gives a language-neutral specification of the adapter's four operations, lists every fallback the random player uses, and has a "when to consider a Rust backend" section that estimates the games one deck-change evaluation needs, derives the required throughput, compares it with the measured throughput, and names the follow-up step if it falls short.
- AC-10: Every change under `vendor/forge` relative to the pinned commit has a decisions entry and is listed in the research doc; if there are none, the research doc says so.

## Relevant areas

- `vendor/forge` (new submodule), `engine-spike/` (new Maven module), setup script, `decks/modern/`, `docs/research/engine-spike.md`, `docs/DECISIONS.md`, `AGENTS.md`, `README.md`, `.gitmodules`.
- Forge references: `forge-gui-desktop/src/main/java/forge/view/SimulateMatch.java`, `forge-ai/src/main/java/forge/ai/simulation/GameCopier.java`, `forge-game` `PlayerController`, `forge-core` `MyRandom`.
- Manabrew references (read only, not vendored): `forge-harness/`, `manabrew-rs/crates/manabrew-engine/src/agent/mod.rs`, `game.rs`, `game_loop.rs`, `game_rng.rs`.

## Validation

- Build: the Build commands added to `AGENTS.md`.
- AC-4: one game with a fixed seed.
- AC-5: a script or test running 10 seeds twice each in separate JVMs and comparing outputs.
- AC-6, AC-7: the 100-game run single-threaded and with 4 threads.
- AC-8: the clone measurement mode of the program.
- AC-3: a run with a decklist containing a bogus card name.
- AC-10: `git -C vendor/forge status` and `git -C vendor/forge diff`.

## Do not change

- Template-managed files listed in `AGENTS.md`.
- Existing entries in `docs/DECISIONS.md` (append only).
- `vendor/forge` beyond minimal determinism patches recorded per AC-10.

## Open questions
