# Handoff

Last updated: 2026-12-03 by Claude Code (Opus 5.5)
Branch: ui-polish
Task: standard

## Status

in progress

## Completed

- AC-1 (partial): round-1 mockups in `docs/mockups/`: three directions (`r1-a-neutral-*`, `r1-b-magic-*`, `r1-c-console-*`), `/status` and live batch view each, theme switch (auto/light/dark) in a mockup banner. Generator: `docs/mockups/src/` (`python3 docs/mockups/src/build.py docs/mockups`).
- AC-6: `/mockups/` (index) and `/mockups/<file>` in `scripts/serve.py`; only regular, non-hidden, non-symlink files directly inside `docs/mockups/` with an allowed extension; `MockupsTest` in `tests/test_serve.py`.
- AC-7 (partial): `RouteMatrixTest` renders every HTML route for neutral, active, and missing task files with populated, empty, and missing `runs/`. Existing pages unchanged so far.

## Current working area

- `docs/mockups/`
- `scripts/serve.py` (`/mockups/` route)
- `tests/test_serve.py`
- after round 2: `scripts/serve.py`, `scripts/statuspage.py`, optional `scripts/ui.py`, `AGENTS.md`

## Validation

- PASS | python3 -m unittest discover tests | 40 tests OK, includes MockupsTest (AC-6) and RouteMatrixTest (AC-7) | Pi 5 | implementer
- PASS | fetch /mockups/ and each mockup from scripts/serve.py, test_serve EXTERNAL regex | all 200, no external URLs (AC-4, round-1 files) | Pi 5 | implementer
- PASS | contrast script over round-1 theme variables | text pairs >= 4.5:1 and indicator fills >= 3:1 in both themes after fixing A link and A/B light warning colours; final pairs to be recorded for the chosen direction (AC-5) | Pi 5 | implementer
- PASS | git diff ad6ee0e -- vendor/forge engine-spike scripts/determinism-check.sh scripts/runevents.py docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents .claude docs/DECISIONS.md | empty (AC-9) | Pi 5 | implementer
- NOT RUN | visual check of the mockups at 390 px and in both themes | environment: no headless browser on the Pi; the user's visual check | implementer

## Review

Outcome: none

## Exact next steps

1. Wait for the user's choice of direction (A, B, C, or a mix) from the round-1 mockups at `/mockups/`.
2. Then build round 2 in that direction with the generator in `docs/mockups/src/`: all five pages (run list, batch, determinism, game, `/status`), light and dark, empty, live, and crashed states; stop for the user's approval and record its date and files here.
3. Only after approval: implement in `scripts/serve.py` / `scripts/statuspage.py` (optionally `scripts/ui.py`), add the `AGENTS.md` line (AC-8).

## Blockers / open questions

- Waiting for the user: which round-1 direction (or mix) to take into round 2.

## Relevant decisions
