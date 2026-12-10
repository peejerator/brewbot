# Handoff

Last updated: 2026-12-09 by Claude Code (claude-opus-5-5)
Branch: engine-adapter
Task: standard
Environment: other (Raspberry Pi 5, aarch64 Linux)

## Status

not started

## Completed

## Current working area

- `pom.xml` (new root aggregator)
- `adapter-api/`, `adapter-forge/`, `players/`, `runner/` (new modules)
- `patches/forge/`, `docs/DECISIONS.md` (new entries only)
- `scripts/` (runner determinism check, `jfr-breakdown.py` extension, `format.sh` scope), `tests/`
- `docs/research/adapter.md`, `AGENTS.md`

## Validation

## Review

Outcome: none

## Exact next steps

1. Read `TASK.md`, then `docs/research/engine-spike.md` (Interface question, Adapter specification) and `docs/research/throughput.md`.
2. Set `## Status` to `in progress`, then create the root `pom.xml` and the four modules (AC-1).

## Blockers / open questions

None.

## Relevant decisions

- D-001, D-002, D-003, D-004
