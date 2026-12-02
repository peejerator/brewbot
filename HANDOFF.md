# Handoff

Last updated: 2026-12-02 by Claude Code (claude-opus-5-5)
Branch: engine-spike
Task: standard
Environment: other (Raspberry Pi 5, Linux aarch64, Temurin JDK 17.0.21, Maven 3.9.9)

## Status

complete

## Completed

- AC-1: `vendor/forge` shallow submodule pinned at `f6a508a`; D-001 and D-002 in `docs/DECISIONS.md`.
- AC-2: `scripts/setup-forge.sh` plus `engine-spike/` Maven module; `AGENTS.md` (Project, Commands, Environment) and `README.md` describe Java Forge.
- AC-3: `decks/modern/mono-red-burn.dck` and `mono-green-stompy.dck` (60 cards, no sideboard); unknown card names are listed and the program exits 1.
- AC-4: headless games between two `RandomController` players; 100-turn cap reported as `timeout`.
- AC-5 to AC-9: measurements and analysis in `docs/research/engine-spike.md`.
- AC-10: no changes to `vendor/forge`; stated in the research doc.

## Current working area

- `vendor/forge`, `.gitmodules`, `engine-spike/`, `scripts/`, `decks/modern/`, `docs/research/engine-spike.md`, `docs/DECISIONS.md`, `AGENTS.md`, `README.md`

## Validation

- PASS | `rm -rf ~/.m2/repository/forge engine-spike/target; scripts/setup-forge.sh; mvn -B -q -f engine-spike/pom.xml package`, then the AGENTS.md run command | builds Forge at f6a508a and the spike; seed 1 game plays (AC-2, AC-4) | existing clone, not a fresh one | implementer
- PASS | fresh clone of a throwaway superproject with the same `.gitmodules` and gitlink, then `git submodule update --init --depth 1 vendor/forge` | checks out f6a508a with 1 commit of history (AC-1, AC-2) | scratchpad | implementer
- PASS | engine-spike `--deck-a <bogus.dck>` with two invented names | both names listed, exit 1 (AC-3) | implementer
- PASS | engine-spike `--seed 1 --games 3 --max-turns 5` | all three games reported `result=timeout turns=5` (AC-4) | implementer
- PASS | `scripts/determinism-check.sh 1` | seeds 1 to 10 identical across two JVMs each (AC-5) | final code | implementer
- PASS | engine-spike `--seed 1000 --games 100 --threads 1` and `--threads 4` | 0 crashes, 0 timeouts, 20/80 wins; 0.96 and 1.16 games/s after the first 10 games (AC-6, AC-7) | final code | implementer
- PASS | engine-spike `--seed 2000 --clone-bench --samples 200 --playouts 20` | 0 clone failures, mean 31.1 ms, median 18.8 ms; 20 of 20 copies played to the end (AC-8) | final code | implementer
- PASS | `git -C vendor/forge status --short` and `git -C vendor/forge diff` | empty (AC-10) | implementer
- NOT RUN | `git clone` of brewbot itself from a remote | skipped: nothing committed or pushed yet; the reviewer should do this after the commit (AC-2) | implementer

## Review

Outcome: none

## Exact next steps

1. User: commit the staged work (command printed in the session), then run an independent review with the `review` skill in a different agent. It is expected because `AGENTS.md` and `README.md` changed.
2. Reviewer: from a fresh clone, follow the `AGENTS.md` Setup, Build, and Run commands, then rerun `scripts/determinism-check.sh`.

## Blockers / open questions

- In-JVM multi-threading is not reproducible: with `--threads 4`, 6 to 8 of 100 games differ from single-threaded runs (same winners so far). The shared state is not identified; see the research doc. It does not affect AC-5 (single games in separate JVMs), but it matters for future parallel batch runs.
- Throughput figures are below JIT steady state (C2 compilation takes about as much CPU as the game during the first minute); see the research doc.
- Fallbacks to Forge's AI that live outside `PlayerController` (cost payment through `AiCostDecision`, `ComputerUtilMana`) and non-overridden callbacks are listed in the research doc but not counted at run time.

## Relevant decisions

- D-001, D-002
