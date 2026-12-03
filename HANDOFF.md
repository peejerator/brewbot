# Handoff

Last updated: 2026-12-03 by Claude Code (Opus 5.5)
Branch: ui-polish
Task: standard

## Status

in progress

## Completed

- AC-1 (partial): round-1 mockups in `docs/mockups/`: three directions (`r1-a-neutral-*`, `r1-b-magic-*`, `r1-c-console-*`), `/status` and live batch view each, theme switch (auto/light/dark) in a mockup banner. Generator: `docs/mockups/src/` (`python3 docs/mockups/src/build.py docs/mockups`).
- Round 1b (after the user's feedback on 2026-12-03: likes the charts of A and B and B's direction, but B's serif is hard to read and A and B feel generic; C rejected as hard to read): `r1b-d-playmat-*` (B on a game-table layout, sans) and `r1b-e-report-*` (broadcast scoreboard, momentum chart, results barcode, editorial sections).
- Round 1c (user, 2026-12-03: E is getting there but still generic; wants it polished): `r1c-e2-report-*`: white/night ground, fine rules, finding-first headings derived from the data, lead chart + results strip on one axis drawn at pixel size by inline JS (ResizeObserver), dumbbell and range rows on `/status`, criteria as a line of stations.
- AC-6: `/mockups/` (index) and `/mockups/<file>` in `scripts/serve.py`; only regular, non-hidden, non-symlink files directly inside `docs/mockups/` with an allowed extension; `MockupsTest` in `tests/test_serve.py`.
- AC-7 (partial): `RouteMatrixTest` renders every HTML route for neutral, active, and missing task files with populated, empty, and missing `runs/`. Existing pages unchanged so far.

## Current working area

- `docs/mockups/`
- `scripts/serve.py` (`/mockups/` route)
- `tests/test_serve.py`
- after round 2: `scripts/serve.py`, `scripts/statuspage.py`, optional `scripts/ui.py`, `AGENTS.md`

## Validation

- PASS | python3 -m unittest discover tests | 40 tests OK, includes MockupsTest (AC-6) and RouteMatrixTest (AC-7) | Pi 5 | implementer
- PASS | fetch /mockups/ and each mockup from scripts/serve.py, test_serve EXTERNAL regex | all 200, no external URLs (AC-4, round-1, 1b and 1c files) | Pi 5 | implementer
- PASS | contrast script over round-1 and 1b theme variables | text pairs >= 4.5:1 and indicator fills >= 3:1 in both themes after fixes (A link; A/B/D warning; D/E gold and grey; E crash banner; E2 dark status glyphs and timeout hatching); final pairs to be recorded for the chosen direction (AC-5) | Pi 5 | implementer
- PASS | git diff ad6ee0e -- vendor/forge engine-spike scripts/determinism-check.sh scripts/runevents.py docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents .claude docs/DECISIONS.md | empty (AC-9) | Pi 5 | implementer
- NOT RUN | visual check of the mockups at 390 px and in both themes | environment: no headless browser on the Pi; the user's visual check | implementer

## Review

Outcome: none

## Exact next steps

1. Wait for the user's choice of direction from round 1 / 1b at `/mockups/` (C rejected; E2 is the current candidate).
2. Then build round 2 in that direction with the generator in `docs/mockups/src/`: all five pages (run list, batch, determinism, game, `/status`), light and dark, empty, live, and crashed states; stop for the user's approval and record its date and files here.
3. Only after approval: implement in `scripts/serve.py` / `scripts/statuspage.py` (optionally `scripts/ui.py`), add the `AGENTS.md` line (AC-8).

## Blockers / open questions

- Waiting for the user: whether E2 is the direction for round 2, or what to change.

## Relevant decisions
