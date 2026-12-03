# Handoff

Last updated: 2026-12-02 by Claude Code (claude-opus-5-5)
Branch: observability
Task: standard
Environment: other (Raspberry Pi 5, Linux aarch64)

## Status

not started

## Completed

## Current working area

- `engine-spike/src/main/java/brewbot/spike/`
- `scripts/determinism-check.sh`, `scripts/serve.py`, `scripts/record-measurement.py`
- `docs/research/engine-spike.md`, `docs/research/measurements.csv`
- `tests/`, `.gitignore`, `AGENTS.md`

## Validation

## Review

Outcome: none

## Exact next steps

1. Set `## Status` to `in progress`, then implement AC-1 to AC-3 (event writer and `--events` in the runner).
2. Then AC-5 (determinism script), AC-9 (measurements), AC-6 to AC-8 (`serve.py` and pages), AC-10 and AC-11 (tests and docs), AC-4 (overhead runs), AC-12 (protected-area diff).

## Blockers / open questions

- None.

## Relevant decisions

- D-001, D-002
