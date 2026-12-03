# Task

Status: active
Tier: standard
Task ID:
Base commit: ad6ee0e2a924a90490c98e5881fbd68aae0840a1
Target branch: main
Issue:
PR:

## Goal

Make brewbot's web UI (the run list, batch view, determinism view, game detail view, and `/status` page served by `scripts/serve.py`) look better and easier to read at a glance, designing it through mockups the user approves before implementation.

## Context

- Task branch: `ui-polish`. Target branch: `main`.
- Agreed in the start-task interview on 2026-12-03 (Round 1):
  1. Standard tier: mockup review by the user spans sessions. Not formal-risk: presentation only.
  2. What the user wants fixed: the pages look generic with no identity; the charts are weak; the hierarchy is unclear (what matters is not visible at a glance); and the pages are very text-dense and hard to parse. The redesign should favour visual summaries (charts, meters, status indicators, tiles) over prose and tables, and push detail (log lines, long lists) behind progressive disclosure.
  3. Mockup round 1: three distinct visual directions, each applied to the same two pages (`/status` and a live batch view): (i) polished neutral dashboard, (ii) Magic-flavoured (mana-colour accents, card-like game tiles, serif display face from system fonts), (iii) dense terminal/ops-console. The user picks one or a mix.
  4. Mockup round 2: all five pages in the chosen direction, light and dark, including empty, live, and crashed states. The agent then stops for the user's approval; implementation starts only after it, and the approval (date and chosen mockup files) is recorded in `HANDOFF.md`.
  5. Mockups are self-contained static HTML files with synthetic data in `docs/mockups/`, kept afterwards as a design reference. `scripts/serve.py` gains a `/mockups/` route serving only files from that directory (no path traversal), on the same bound address, so the user can view them from the tailnet.
  6. Visual and layout change only: same routes, same data, same polling behaviour (about every second, fetching only appended bytes), inline-SVG charts. Small presentation additions are allowed (for example card-name highlighting in log lines, summary strips, better empty states); new data sources or features are not.
  7. Constraints kept: Python standard library only; no CDN, web fonts, or external JS/CSS; light and dark themes following `prefers-color-scheme`; text and status colours meet WCAG AA contrast; pages usable at 390 px width.
  8. The implementer may move shared CSS and the page shell from `scripts/statuspage.py` and `scripts/serve.py` into one module (for example `scripts/ui.py`).
  9. Verification: the user's mockup approval is recorded; the reviewer checks each page structurally against its approved mockup and checks the constraints; tests cover every route rendering; the user looks at the live pages before acceptance.
  10. Out of scope: engine, runner, event format, determinism script, Tailscale configuration.
- Facts (2026-12-03): pages are rendered by `scripts/serve.py` (routes `/`, `/run/<name>`, `/run/<name>/game`, `/status`, `/api/runs`, `/api/files`, `/api/tail`) and `scripts/statuspage.py`, which holds the shared CSS. They were last redesigned in `9d29b35`. No headless browser is installed on the Pi, so agents cannot screenshot pages; visual judgement is the user's.

Acceptance criteria confirmed by the user: 2026-12-03

## Scope

In scope: `docs/mockups/` (new), the `/mockups/` route in `scripts/serve.py`, the HTML, CSS, and client-side JS of all pages in `scripts/serve.py` and `scripts/statuspage.py`, an optional shared `scripts/ui.py`, tests under `tests/`, and `AGENTS.md` (one line on `/mockups/` and `docs/mockups/`).

Out of scope: see Context decision 10; new data sources or features.

Session rules:
- Stop after mockup round 1 for the user's choice of direction, and after mockup round 2 for the user's approval. Do not change the existing pages before that approval is given.
- The user makes every commit; stage work and print commit and push commands. Do not commit or push.

## Acceptance criteria

- AC-1: `docs/mockups/` contains the round-1 direction mockups (three directions, `/status` and batch view each) and the approved round-2 mockups of the run list, batch view, determinism view, game detail view, and `/status`, each showing light and dark themes and the empty, live, and crashed states where the page has them. `HANDOFF.md` records the user's approval with its date and the approved files.
- AC-2: Each served page follows its approved mockup in layout, components, colours, and typography; differences are listed and justified in `HANDOFF.md`.
- AC-3: Routes, query parameters, and `/api/*` response formats are unchanged; views of a run in progress still update about every second without reload, fetching only data appended since the previous request.
- AC-4: Pages and mockups load no resources from outside the server (no external URLs, web fonts, or CDN), and `scripts/` uses only the Python standard library.
- AC-5: Every page renders in light and dark themes via `prefers-color-scheme`; body text and status colours meet WCAG AA contrast (4.5:1 for text, 3:1 for large text and UI indicators) in both, with the checked colour pairs and ratios recorded in `HANDOFF.md`; no page scrolls horizontally at 390 px width apart from wide charts or tables inside their own scroll container.
- AC-6: `/mockups/<file>` serves only files directly inside `docs/mockups/`, returns 404 for anything else (including `..` and encoded traversal), and is covered by a unit test.
- AC-7: `python3 -m unittest discover tests` passes and includes tests that every HTML route (`/`, a batch run, a determinism run, a game, `/status`, `/mockups/`) renders with status 200 for both neutral and active `TASK.md`/`HANDOFF.md`, and with empty or missing `runs/`.
- AC-8: `AGENTS.md` mentions `docs/mockups/` and the `/mockups/` route and stays under about 150 lines.
- AC-9: `vendor/forge`, `engine-spike/`, `scripts/determinism-check.sh`, `scripts/runevents.py`, template-managed files, and accepted entries in `docs/DECISIONS.md` are unchanged relative to the base commit.

## Relevant areas

- `scripts/serve.py`, `scripts/statuspage.py`, optional new `scripts/ui.py`
- New `docs/mockups/`
- `tests/test_serve.py`, `tests/test_statuspage.py`, `tests/helpers.py`
- `AGENTS.md`

## Validation

- `python3 -m unittest discover tests`
- Start `scripts/serve.py`, load every route with `curl` during and after a run (for example a short `--events` batch), and check the HTML for external URLs
- Contrast ratios computed for the theme's colour pairs (a small standard-library script)
- `git diff <base> -- vendor/forge engine-spike scripts/determinism-check.sh scripts/runevents.py docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents/skills .claude/skills` is empty apart from `project-*` skills
- The user's visual check of the live pages from the tailnet

## Do not change

- `vendor/forge`, `engine-spike/`, the event format, `scripts/determinism-check.sh`, `scripts/runevents.py`
- Template-managed files: `docs/AGENT_PROTOCOL.md`, `docs/PROMPTS.md`, `.githooks/`, skills under `.agents/skills/` and `.claude/skills/` other than `project-*`
- Accepted entries in `docs/DECISIONS.md`
- Routes and `/api/*` response formats

## Open questions
