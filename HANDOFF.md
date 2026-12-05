# Handoff

Last updated: 2026-12-04 by Claude Code (Opus 5.5)
Branch: ui-polish
Task: standard

## Status

validating

## Completed

- AC-1: round-1 mockups in `docs/mockups/`: three directions (`r1-a-neutral-*`, `r1-b-magic-*`, `r1-c-console-*`), `/status` and live batch view each, theme switch (auto/light/dark) in a mockup banner. Generator: `docs/mockups/src/` (`python3 docs/mockups/src/build.py docs/mockups`).
- Round 1b (after the user's feedback on 2026-12-03: likes the charts of A and B and B's direction, but B's serif is hard to read and A and B feel generic; C rejected as hard to read): `r1b-d-playmat-*` (B on a game-table layout, sans) and `r1b-e-report-*` (broadcast scoreboard, momentum chart, results barcode, editorial sections).
- Round 1c (user, 2026-12-03: E is getting there but still generic; wants it polished): `r1c-e2-report-*`: white/night ground, fine rules, finding-first headings derived from the data, lead chart + results strip on one axis drawn at pixel size by inline JS (ResizeObserver), dumbbell and range rows on `/status`, criteria as a line of stations.
- Round 1d (user, 2026-12-03: E2 better but too much text, hard to parse): `r1d-e3-report-*` (`src/dir_g.py`, reuses E2's CSS and chart JS): labels instead of sentences, no paragraphs, details in tooltips and `<details>`; visible words about halved.
- Round 1e (user, 2026-12-03: a second viewer liked the Magic style best, easiest on the eyes; wants smaller charts that enlarge on click; user wants it to feel modern, not old): `r1e-f-modern-*` (`src/dir_h.py`): B's warm palette and mana colours, system sans, bento tiles, frosted sticky header, foil sheen on live game cards, chart tiles that open large in a `<dialog>` (JS charts redrawn at dialog size, HTML charts copied). Also fixed the chart tick helper (ticks now cover the maximum) in `dir_f.py`/`dir_h.py`, which corrects the pace chart top in E2/E3.
- Round 1f (user, 2026-12-04: F still "blocky and generic"; chose the card-frame concept, references Linear/Vercel, Apple, Stripe, Arc/Raycast): `r1f-g-card-*` (`src/dir_i.py`): no tile grid; one large Magic card per page (art box = lead chart or criteria grid, P/T box = score, rules text = progress and crash), tilting toward the pointer with a foil glare, on a glowing ground; running games as a fanned hand of mini cards named by seed (game numbers repeat across JVMs); small charts as hairline plates that open in the dialog.
- Round 1f revision (user, 2026-12-04: hero chart rendered poorly, life totals hidden by overlapping cards, tilt jarring; chart review): tilt and fan removed; in-play cards side by side. User chose: hero art box switches between win rate with 95% Wilson band (default) and the lead chart, both scaled to games played; keep running games, game length, every-game grid, pace and per-JVM worker progress; headline is the verdict ("Too close to call" while the band spans 50%); status page replaces Throughput/Clone time with a throughput-by-run trend from measurements.csv (synthetic history in the mockup; the real file has one date so far). Then (user, 2026-12-04): every-game grid and workers merged into "Games by worker", one row of 50 per JVM with its count and file size; screenshot fixes (phone card layout, label overflow, criteria box opening its table, enlarged chart labels).
- Direction chosen (user, 2026-12-04): G "Card frame" (`r1f-g-card-*`). Round 2 approved by the user on 2026-12-04 ("Looks good."): `r2-*.html` (`src/dir_r2.py`, real events in `src/fixture.json` from runs/determinism-20261202-230648): run list (list, empty), batch (live, finished, waiting), determinism (running, pass, fail), game (live, finished, crashed), status (active task, no task); each in light and dark via the banner. Presentation additions, all derived from existing data: win rate with 95% Wilson band and verdict headline, games by worker, card names in log lines, throughput-by-run chart from measurements.csv. Deck-colour pips dropped (events carry no deck colours); seat pips instead.
- AC-6: `/mockups/` (index) and `/mockups/<file>` in `scripts/serve.py`; only regular, non-hidden, non-symlink files directly inside `docs/mockups/` with an allowed extension; `MockupsTest` in `tests/test_serve.py`.
- AC-7: `RouteMatrixTest` renders every HTML route for neutral, active, and missing task files with populated, empty, and missing `runs/`.
- Implementation (after the round-2 approval): new `scripts/ui.py` (theme, page frame with Runs/Status switch and update clock, card frame, face-down card, plates, chart dialog, chart library `UI.chart`: win rate, lead, game length, pace, life, trend); `scripts/serve.py` views rewritten on it (run list, batch, determinism, game; same routes, APIs, polling); `scripts/statuspage.py` `render()` rewritten on it (parsers unchanged; old CSS/nav/page/pill helpers removed); `tests/test_statuspage.py` assertions moved to the new markup (same facts).
- AC-2: pages follow `r2-*`. Differences: the batch headline says "won the run" (mockup "won the sweep"; a batch is not always a sweep) and the type line says "Batch — N games"; the status card is named after the git branch (TASK.md has no title); the status trend groups measurements.csv rows into runs by date and source, uses `throughput_after10_threadsN` (else `throughput_threadsN`), and says so in place of a chart until there are two runs; the win-rate range widens past 15–85% when the line goes further (found with a real 85% matchup); "A ahead"/"B ahead" labels are left out where they would overlap the end label; at most 8 games in play are shown, with "and N more"; the games-by-worker rows size to each file's game count (mockup: always 50).
- AC-3: routes, query parameters and /api/* unchanged (no handler or API code changed besides page bodies); batch, determinism and game views poll every 1000 ms and the run list every 2000 ms through the same `Tailer` (only appended bytes).
- AC-5: contrast pairs of `ui.py` (light / dark): ink on bg 15.1 / 16.4; muted on bg 5.97 / 8.18; muted on art 6.85 / 7.74; A on bg 5.52 / 7.45; B on bg 5.92 / 7.82; A on art 6.34 / 7.04; B on art 6.80 / 7.40; good on bg 4.52 / 8.25; bad on bg 5.07 / 6.21; ink on raised 17.7 / 14.0; muted on box 6.45 / 7.45; bad on box 5.48 / 5.65; on-colour on good 5.27 / 8.25, on warn 5.00 / 9.88, on bad 5.91 / 6.21; muted on sunk 5.55 / 6.73; log cast label 5.75 / 11.0; collector on border 11.9 / 13.0.
- Additions requested by the user on 2026-12-04 after the implementation commit ("when looking at a game it would be nice to visually go through each turn rather than just reading the logs"; "use the mouse to trace the graphs"). Both are new presentation features beyond Context decision 6, derived only from existing event data (no new data sources, routes or API changes):
  - Pointer tracing (`scripts/ui.py`): every chart (win rate, lead, game length, pace, life, throughput trend) sets a hover descriptor; one shared layer draws a crosshair snapped to the nearest data position (a column highlight for the length bars), dots on each series, and one tooltip listing every series there (text via `textContent`). Works in the art box, plates and the enlarged dialog, and survives each poll's redraw. A chart may also take `pick(i)` so a click selects a position (used by the replay timeline).
  - Turn replay (`scripts/serve.py`, game page, a section between the hero and the turn log): first/previous/play/next/last controls, arrow keys, play at 1.2 s per turn, and a life timeline to trace and click; the table shows B across and A near, each with life and its change, hand/library/graveyard piles, permanents as small cards (new this turn in gold, attackers tilted toward the opponent, blockers and damage badged, auras with their host), lands grouped by name with basic-land pips, and what left play; between them the turn's actions as chips (land, cast, attack, block, damage, died). A live game follows the latest turn until the user steps back; "Log lines" opens that turn in the log below.
  - The board is rebuilt from the log lines (lands played, creature spells resolving, aura attachments, ids bound from combat and damage lines, "from Battlefield" zone changes), then reconciled with each turn's authoritative `battlefield` count: unnamed permanents show face down. Over the stored determinism runs: 9,171 of 9,203 permanents named, 32 face down (for example Undying returns, which the log does not show), none dropped.
- Seat names (user, 2026-12-04: "the charts and everything use A and B ... I don't have any way to know which is which"): pages now call the seats by their decks' short names (last word of the deck name from `run_start`, e.g. Burn and Stompy; the seat letter is added in a mirror match; "Seat A"/"Seat B" before `run_start` arrives). Covers chart labels, tooltips and legends (`d.na`/`d.nb` in `UI.chart`, `UI.keys`), batch headline, in-play caption, games-by-worker key and titles, determinism results, the game headline, seats ("Mono-Red Burn, seat A"), turn list, replay sides and action chips. Forge's raw log lines still say A and B, so the turn log header says which deck each letter is. The life chart's right margin now fits the longer end labels.
- Margin-of-error note (user, 2026-12-04: "What does the +-5 mean?" then "Add a hover note"): the batch headline's "± N" is an `abbr` whose hover text gives the 95% range for the leader and says it narrows with more games; the win-rate tooltip carries a footnote (`foot` in a chart's `at(i)`, rendered by `trace`) explaining the shaded band and the ±.
- Review FAIL findings (Codex/GPT-6 review of 60552b6) addressed, 2026-12-04:
  - F1: the batch "In play" caption is a template literal again (`scripts/serve.py`), so it shows the deck names ("life, Burn / Stompy"; mirror "life, Burn A / Burn B").
  - F2: retained round-1 mockups fit 390 px: `.duel > div { min-width:0 }` in `src/dir_a.py`; tighter header (brand margin, nav padding, clock ellipsis) under 640 px in `src/dir_e.py`; regenerated (`r1-a-neutral-*`, `r1b-e-report-*`).
  - F3: `src/dir_f.py` draws sparklines only for `.sp[data-s]`; regenerated `r1c-e2-report-batch.html` and `r1d-e3-report-batch.html`.
  - Contrast of the replay board (reviewer's remaining evidence), light / dark: muted on turn side (A/B 9%) 6.00 / 6.60 (B 6.55); ink on card top (22% tint) 12.62 / 9.33 (worst); on-colour on badge A 6.44 / 7.45, B 6.91 / 7.82; ink on land chip 15.40 / 13.06; ink on step buttons 15.08 / 12.71; ink on power box 16.36 / 14.88; ink on action chip 17.65 / 13.96; bad on action chip 5.91 / 5.30; bad on surface 5.81 / 5.71; muted on surface 6.85 / 7.53. Two pairs failed and were fixed: the land chip's "new" label (gold 4.40 light) now mixes gold 80% with ink (5.71 / 8.68); the face-down card's "?" (#f3e3c0, 2.03) is now #2a170b (6.67 at the centre, 3.78 at mid-radius; 20 px bold, large text).
- AC-8: `AGENTS.md` names `scripts/ui.py`, `docs/mockups/` and `/mockups/`; 77 lines.

## Current working area

- `scripts/ui.py`, `scripts/serve.py`, `scripts/statuspage.py`
- `tests/test_serve.py`, `tests/test_statuspage.py`
- `docs/mockups/`, `AGENTS.md`

## Validation

- PASS | Playwright (system Chromium) over all 31 mockups at 390 px, light and dark, after the F2/F3 fixes | no element past the viewport outside a scroll container, no page errors (62 of 62) (AC-5) | Pi 5 | implementer
- PASS | Playwright against scripts/serve.py on 127.0.0.1 with a scratch runs/ (real seed10 events cut mid-game; a copy relabelled as a mirror match) | "In play" caption reads "life, Burn / Stompy" and "life, Burn A / Burn B"; mini card labels named; no page errors (F1) | Pi 5 | implementer
- PASS | python3 -m unittest discover tests after the review fixes | 42 tests OK | Pi 5 | implementer
- PASS | standard-library contrast of the replay board pairs, light and dark | all text ≥ 4.5:1 and the large "?" ≥ 3:1 after the two fixes listed under Completed (AC-5) | Pi 5 | implementer
- PASS | python3 -m unittest discover tests after the replay and tracing additions | 42 tests OK, includes ReplayTest (page markers; board reconstruction run in Node v20.19.2) | Pi 5 | implementer
- PASS | Playwright after the seat-name change: batch (win rate, lead, length, workers key), game (hero chart, replay at 1280 and 390 px), determinism pairs show deck names; no page errors; 42 unit tests OK | Pi 5 | implementer
- PASS | Playwright after the margin-of-error note: headline `abbr` title and win-rate tooltip footnote present and wrapped at 1280 and 390 px; no page errors; 42 unit tests OK | Pi 5 | implementer
- PASS | Playwright (system Chromium) against a scratch serve.py on 127.0.0.1:8001: game page (seed3-run1 of determinism-20261202-230648) at 1280 px light and dark and 390 px: timeline tooltip, click-to-turn, step controls, board layout; hero life chart hover; a 30-game batch: hover on win rate, lead, game length, pace and the pace dialog; /status renders; no page errors; no horizontal scroll at 390 px | Pi 5 | implementer

- PASS | python3 -m unittest discover tests | 40 tests OK after the implementation, includes MockupsTest (AC-6), RouteMatrixTest (AC-7) and the pages' no-external-resource check (AC-4) | Pi 5 | implementer
- PASS | fetch /mockups/ and each mockup from scripts/serve.py, test_serve EXTERNAL regex | all 200, no external URLs (AC-4, all round-1 files through 1f) | Pi 5 | implementer
- PASS | contrast script over round-1 and 1b theme variables | text pairs >= 4.5:1 and indicator fills >= 3:1 in both themes after fixes (A link; A/B/D warning; D/E gold and grey; E crash banner; E2 dark status glyphs and timeout hatching; F checked on bg/surface/raised/sunk); final pairs to be recorded for the chosen direction (AC-5) | Pi 5 | implementer
- PASS | git diff ad6ee0e -- vendor/forge engine-spike scripts/determinism-check.sh scripts/runevents.py docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents .claude docs/DECISIONS.md | empty (AC-9) | Pi 5 | implementer
- PASS | visual check of `r1f-g-card-*` with Chromium 156 + Playwright (system Chromium, venv `~/.venvs/pw`, outside the repo): 1280 px and 390 px, light and dark, chart toggle, every enlarge dialog; no horizontal scroll at 390 px; only console error is the missing favicon (404) | Pi 5 | implementer
- PASS | visual check of all 13 `r2-*` mockups with Playwright (system Chromium): 1280 px and 390 px light, six pages dark; every enlarge dialog, chart toggle and phase-line toggle exercised; no page errors; no horizontal scroll at 390 px (AC-5 for mockups only) | Pi 5 | implementer
- PASS | contrast of round-2 text colours: all ≥ 4.5:1 after darkening the log's gold labels (#72581d, 5.75:1 light; #dcc080, 11.0:1 dark) | Pi 5 | implementer
- NOT RUN | visual check of round-1 to 1e mockups | superseded directions, not re-checked | implementer
- PASS | real pages with Playwright (system Chromium) against a live batch (two JVMs, 80 games of Burn vs Stompy written to a scratch runs/ served on port 8001) and the repository's runs/: run list, batch (live and finished), empty run, determinism, game (live and finished), /status; 1280 px light and dark, 390 px; Lead toggle, every enlarge dialog, phase-line toggle, open turn kept across polls; no page errors; no horizontal scroll at 390 px (AC-2, AC-5) | Pi 5 | implementer
- PASS | git diff ad6ee0e of the protected paths after the implementation | empty (AC-9) | Pi 5 | implementer

- PASS | python3 -m unittest discover tests | 42 tests OK; AC-6 traversal/symlink protection, AC-7 route matrix and Node replay test included; initial sandbox attempt blocked socket creation, rerun outside sandbox passed | Python 3.13, local loopback | reviewer
- PASS | /home/patrick/.venvs/pw/bin/python /tmp/brewbot-review-browser.py (production-route checks) | run list, live/finished batch, determinism, game, status and mockup index return 200; appended game_end updates without reload using offset=1769; chart toggle/zoom and replay first/next work; no production page errors or external requests | Chromium, synthetic JSONL, 1280/390 px, light/dark; AC-3 | reviewer
- FAIL | /home/patrick/.venvs/pw/bin/python /tmp/brewbot-review-browser.py; /home/patrick/.venvs/pw/bin/python /tmp/brewbot-review-followup.py | AC-5: retained mockups overflow at 390 px (neutral batch 431 px; report batch 393 px, report status 405 px); both themes. All 13 round-2 mockups and tested production routes fit. E2/E3 batch mockups also throw JSON parse errors | Chromium, all 31 static mockups, light/dark | reviewer
- PASS | independent standard-library contrast calculation over ui.CSS theme variables | light/dark: ink/bg 15.123/16.358, muted/bg 5.966/8.184, muted/art 6.847/7.742, good/bg 4.521/8.249, bad/bg 5.066/6.205, A/bg 5.520/7.447, B/bg 5.923/7.822, on/good 5.275/8.249, on/bad 5.911/6.205, on/warn 5.003/9.883; checked pairs only, not exhaustive gradient/composited-text coverage (AC-5) | standard-library WCAG relative luminance | reviewer
- PASS | AST import audit of scripts/*.py; EXTERNAL resource regex over docs/mockups/*.html; browser network audit | only standard-library/local imports; no external resource references or requests (AC-4); AGENTS.md 77 lines and documents both mockup path and route (AC-8) | Python 3.13, Chromium | reviewer
- PASS | git diff ad6ee0e...HEAD -- vendor/forge engine-spike scripts/determinism-check.sh scripts/runevents.py docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents .claude docs/DECISIONS.md | empty; AC-9 | committed review snapshot | reviewer
- NOT RUN | scripts/determinism-check.sh | skipped: engine, event parser and determinism script unchanged; review exercised synthetic event streaming instead | reviewer
- NOT RUN | start scripts/serve.py and curl every route during/after a new Forge run | skipped: equivalent HTTP/browser route checks used synthetic JSONL with an appended completion; no new Forge batch launched | reviewer
- NOT RUN | user visual check of live pages from the tailnet | requires the user's visual judgement; this review used local Chromium | reviewer

## Review

Outcome: FAIL
Reviewer: Codex/GPT-6, 2026-12-04
Reviewed at: 60552b6d285f9937e68cc1de5ea35c80e7c6ef18
Contract: 798d0ab30c9525bda583d7fb2dacedbc5af73815
Working tree clean at review: yes
Baseline: base-commit diff
Artifact coverage: partial (production source inspected; aggregate diff output was truncated and not every retained mockup/generator was read line by line; all 31 HTML mockups exercised in Chromium)
Validation provenance: reviewer-executed

- AC-1: VERIFIED | Six initial direction files and 13 round-2 page/state files exist and render; theme controls/media rules present. Completed records approval on 2026-12-04 for r2-*.html. Historical stop points and approval chronology cannot independently be established at HEAD.
- AC-2: INFERRED | Shared card frame, hierarchy, palettes and system typography match inspected round-2 structures; deviations and later user requests are documented. Full line-by-line mockup comparison remains incomplete; live in-play caption has a rendering defect (F1).
- AC-3: VERIFIED | Existing API handlers, parameters, tail offsets and response formats preserved in inspected diff; polling uses 1000 ms (run list 2000 ms). Browser appended-completion check requested only offset 1769 and updated the loaded page.
- AC-4: VERIFIED | AST audit found only standard-library/local imports; resource regex and browser requests found no external loads across production routes and 31 mockups.
- AC-5: UNSATISFIED | Light/dark production and round-2 pages fit tested 390 px viewport, and listed core contrast pairs pass; retained neutral/report mockups overflow outside chart/table scroll containers (F2). Full contrast coverage, including gradients and later replay components, remains incomplete.
- AC-6: VERIFIED | Filename/extension allowlist, symlink rejection and resolved-parent checks inspected; MockupsTest passes for direct files, encoded traversal, nested paths, hidden files, symlinks and missing files.
- AC-7: VERIFIED | Reviewer reran all 42 tests successfully; route matrix includes neutral/active/missing task files with populated/empty/missing runs, testing available HTML routes and API listing.
- AC-8: VERIFIED | AGENTS.md documents docs/mockups/, /mockups/ and ui.py; 77 lines.
- AC-9: VERIFIED | Protected paths and docs/DECISIONS.md have an empty committed diff from the recorded base.

Findings:
- F1 (P2): scripts/serve.py:308 builds the in-play caption with a single-quoted string, so every live batch displays `life, ${esc(sa)} / ${esc(sb)}` literally. Confirmed in Chromium with Burn/Stompy. Interpolate the deck labels and verify the visible caption, including a mirror match.
- F2 (P2, blocks AC-5): docs/mockups/src/dir_a.py:67-70 leaves the neutral batch duel wider than the phone viewport (431 px at 390 px); docs/mockups/src/dir_e.py:23-27 leaves report header clocks beyond the viewport (393 px batch, 405 px status). These are ordinary labels, not scroll-contained charts/tables. Fix responsive source styles, regenerate the retained HTML and rerun both themes at 390 px, or obtain an explicit contract change excluding superseded mockups.
- F3 (P3): r1c-e2-report-batch.html and r1d-e3-report-batch.html raise `"undefined" is not valid JSON` on load. docs/mockups/src/dir_f.py:238-239 treats every `.sp` (including the banner spacer without data-s) as a sparkline. Restrict selection to elements carrying sparkline data and regenerate both files; rerun a page-error check. No such error observed in production or round-2 pages.
- Remaining evidence: complete the unread mockup/generator diff coverage and exhaustive contrast audit (including composited replay labels), then rerun review after fixes. A fresh Forge-backed curl check and the user's live tailnet visual check remain unperformed by this reviewer.
- Acceptance criteria were user-confirmed on 2026-12-03. This is a new Codex/GPT-6 session reviewing work attributed to Claude Code/Opus 5.5; no same-session or same-model implementation review applies.

## Exact next steps

1. The user commits the review fixes (staged).
2. Re-review in a different agent, covering F1–F3 and the replay contrast pairs; then the user's visual check of the live pages from the tailnet and acceptance.

## Blockers / open questions


## Relevant decisions
