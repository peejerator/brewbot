# Handoff

Last updated: 2026-12-04 by Claude Code (Opus 5.5)
Branch: ui-polish
Task: standard

## Status

in progress

## Completed

- AC-1 (partial): round-1 mockups in `docs/mockups/`: three directions (`r1-a-neutral-*`, `r1-b-magic-*`, `r1-c-console-*`), `/status` and live batch view each, theme switch (auto/light/dark) in a mockup banner. Generator: `docs/mockups/src/` (`python3 docs/mockups/src/build.py docs/mockups`).
- Round 1b (after the user's feedback on 2026-12-03: likes the charts of A and B and B's direction, but B's serif is hard to read and A and B feel generic; C rejected as hard to read): `r1b-d-playmat-*` (B on a game-table layout, sans) and `r1b-e-report-*` (broadcast scoreboard, momentum chart, results barcode, editorial sections).
- Round 1c (user, 2026-12-03: E is getting there but still generic; wants it polished): `r1c-e2-report-*`: white/night ground, fine rules, finding-first headings derived from the data, lead chart + results strip on one axis drawn at pixel size by inline JS (ResizeObserver), dumbbell and range rows on `/status`, criteria as a line of stations.
- Round 1d (user, 2026-12-03: E2 better but too much text, hard to parse): `r1d-e3-report-*` (`src/dir_g.py`, reuses E2's CSS and chart JS): labels instead of sentences, no paragraphs, details in tooltips and `<details>`; visible words about halved.
- Round 1e (user, 2026-12-03: a second viewer liked the Magic style best, easiest on the eyes; wants smaller charts that enlarge on click; user wants it to feel modern, not old): `r1e-f-modern-*` (`src/dir_h.py`): B's warm palette and mana colours, system sans, bento tiles, frosted sticky header, foil sheen on live game cards, chart tiles that open large in a `<dialog>` (JS charts redrawn at dialog size, HTML charts copied). Also fixed the chart tick helper (ticks now cover the maximum) in `dir_f.py`/`dir_h.py`, which corrects the pace chart top in E2/E3.
- Round 1f (user, 2026-12-04: F still "blocky and generic"; chose the card-frame concept, references Linear/Vercel, Apple, Stripe, Arc/Raycast): `r1f-g-card-*` (`src/dir_i.py`): no tile grid; one large Magic card per page (art box = lead chart or criteria grid, P/T box = score, rules text = progress and crash), tilting toward the pointer with a foil glare, on a glowing ground; running games as a fanned hand of mini cards named by seed (game numbers repeat across JVMs); small charts as hairline plates that open in the dialog.
- Round 1f revision (user, 2026-12-04: hero chart rendered poorly, life totals hidden by overlapping cards, tilt jarring; chart review): tilt and fan removed; in-play cards side by side. User chose: hero art box switches between win rate with 95% Wilson band (default) and the lead chart, both scaled to games played; keep running games, game length, every-game grid, pace and per-JVM worker progress; headline is the verdict ("Too close to call" while the band spans 50%); status page replaces Throughput/Clone time with a throughput-by-run trend from measurements.csv (synthetic history in the mockup; the real file has one date so far). Then (user, 2026-12-04): every-game grid and workers merged into "Games by worker", one row of 50 per JVM with its count and file size; screenshot fixes (phone card layout, label overflow, criteria box opening its table, enlarged chart labels).
- Direction chosen (user, 2026-12-04): G "Card frame" (`r1f-g-card-*`). Round 2 built, awaiting approval: `r2-*.html` (`src/dir_r2.py`, real events in `src/fixture.json` from runs/determinism-20261202-230648): run list (list, empty), batch (live, finished, waiting), determinism (running, pass, fail), game (live, finished, crashed), status (active task, no task); each in light and dark via the banner. Presentation additions, all derived from existing data: win rate with 95% Wilson band and verdict headline, games by worker, card names in log lines, throughput-by-run chart from measurements.csv. Deck-colour pips dropped (events carry no deck colours); seat pips instead.
- AC-6: `/mockups/` (index) and `/mockups/<file>` in `scripts/serve.py`; only regular, non-hidden, non-symlink files directly inside `docs/mockups/` with an allowed extension; `MockupsTest` in `tests/test_serve.py`.
- AC-7 (partial): `RouteMatrixTest` renders every HTML route for neutral, active, and missing task files with populated, empty, and missing `runs/`. Existing pages unchanged so far.

## Current working area

- `docs/mockups/`
- `scripts/serve.py` (`/mockups/` route)
- `tests/test_serve.py`
- after round 2: `scripts/serve.py`, `scripts/statuspage.py`, optional `scripts/ui.py`, `AGENTS.md`

## Validation

- PASS | python3 -m unittest discover tests | 40 tests OK, includes MockupsTest (AC-6) and RouteMatrixTest (AC-7) | Pi 5 | implementer
- PASS | fetch /mockups/ and each mockup from scripts/serve.py, test_serve EXTERNAL regex | all 200, no external URLs (AC-4, all round-1 files through 1f) | Pi 5 | implementer
- PASS | contrast script over round-1 and 1b theme variables | text pairs >= 4.5:1 and indicator fills >= 3:1 in both themes after fixes (A link; A/B/D warning; D/E gold and grey; E crash banner; E2 dark status glyphs and timeout hatching; F checked on bg/surface/raised/sunk); final pairs to be recorded for the chosen direction (AC-5) | Pi 5 | implementer
- PASS | git diff ad6ee0e -- vendor/forge engine-spike scripts/determinism-check.sh scripts/runevents.py docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents .claude docs/DECISIONS.md | empty (AC-9) | Pi 5 | implementer
- PASS | visual check of `r1f-g-card-*` with Chromium 156 + Playwright (system Chromium, venv `~/.venvs/pw`, outside the repo): 1280 px and 390 px, light and dark, chart toggle, every enlarge dialog; no horizontal scroll at 390 px; only console error is the missing favicon (404) | Pi 5 | implementer
- PASS | visual check of all 13 `r2-*` mockups with Playwright (system Chromium): 1280 px and 390 px light, six pages dark; every enlarge dialog, chart toggle and phase-line toggle exercised; no page errors; no horizontal scroll at 390 px (AC-5 for mockups only) | Pi 5 | implementer
- PASS | contrast of round-2 text colours: all ≥ 4.5:1 after darkening the log's gold labels (#72581d, 5.75:1 light; #dcc080, 11.0:1 dark) | Pi 5 | implementer
- NOT RUN | visual check of round-1 to 1e mockups | superseded directions, not re-checked | implementer

## Review

Outcome: none

## Exact next steps

1. Wait for the user's approval of round 2 (`docs/mockups/r2-*.html`, at `/mockups/`), or changes to it; record the approval date and files here (AC-1).
2. Only after approval: implement in `scripts/serve.py` / `scripts/statuspage.py` (optionally `scripts/ui.py`), keeping routes, APIs and polling unchanged (AC-3); list differences from the mockups (AC-2); record contrast pairs (AC-5); add the `AGENTS.md` line (AC-8).

## Blockers / open questions

- Waiting for the user: approval of the round-2 mockups (`r2-*`), or what to change.

## Relevant decisions
