# Handoff

Last updated: 2026-12-09 by Claude Code (claude-opus-5-5)
Branch: project-conventions
Task: standard

## Status

not started

## Completed

## Current working area

- `AGENTS.md`
- `engine-spike/pom.xml`, `engine-spike/src/`
- `ruff.toml`, `scripts/format.sh`, `.git-blame-ignore-revs` (new)
- `scripts/`, `tests/`, `docs/mockups/src/` (reformat)
- `docs/DECISIONS.md`, `.copier-answers.yml`

## Validation

## Review

Outcome: none

## Exact next steps

1. Check that `ruff --version` reports 0.17.6; if not, ask the user to run `uv tool install ruff==0.17.6`.
2. Before reformatting, record the base commit's 20-game `game=` lines (AC-7).
3. Stage commit 1 (tooling, docs, SPDX headers, `.copier-answers.yml`, D-004), print its commit command, and wait for the user (TASK.md Scope).
4. Stage commit 2 (the reformat alone), then commit 3 (`.git-blame-ignore-revs`, `HANDOFF.md`), waiting for the user after each.

## Blockers / open questions

None.

## Relevant decisions

- D-002, D-003 (Forge pin and patches: not touched)
