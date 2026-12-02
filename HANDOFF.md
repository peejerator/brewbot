# Handoff

Last updated: 2026-12-02
Branch: engine-spike
Task: standard

## Status

not started

## Completed

- Task contract written and acceptance criteria AC-1 to AC-10 confirmed by the user on 2026-12-02.

## Current working area

## Validation

## Review

Outcome: none

## Exact next steps

1. Ask the user to install Maven (`sudo apt install maven`) if `mvn` is still missing; JDK 17 is installed.
2. Add `vendor/forge` as a shallow submodule pinned at `f6a508a01a341f906ca986c2f4fdbcce11440533` (AC-1).
3. Write D-001 and D-002 in `docs/DECISIONS.md` (AC-1).
4. Build the needed Forge modules and the `engine-spike` module, then implement the random player, the deck loader, and the measurements (AC-2 to AC-8).
5. Write `docs/research/engine-spike.md` and update `AGENTS.md` and `README.md` (AC-2, AC-7 to AC-10).

## Blockers / open questions

- Maven is not installed on this machine; installing it needs the user (sudo).

## Relevant decisions

- D-001 and D-002 are to be written by this task.
