# Handoff

Last updated: 2026-12-02 by Claude Code (claude-opus-5-5)
Branch: observability
Task: standard
Environment: other (Raspberry Pi 5, Linux aarch64)

## Status

complete

## Completed

- AC-1: `--events DIR` / `--label` in the runner; `EventLog.java` writes run, game, and per-turn events (life, zone sizes, turn log lines) as JSON Lines, one file per JVM, lines written whole under a lock.
- AC-2, AC-3: stdout unchanged; event recording does not change outcomes.
- AC-4: overhead measured, `docs/research/observability.md` (linked from `engine-spike.md`).
- AC-5: `scripts/determinism-check.sh` compares `game=` lines and event streams (`scripts/runevents.py compare`), writes `runs/determinism-<time>/`, reports the first diverging turn. Forge's `Match Duration` log line is excluded as a timing.
- AC-6, AC-7: `scripts/serve.py` (Tailscale address by default) with run list, batch, determinism, and game views; incremental `/api/tail`.
- AC-8: `/status` from `scripts/statuspage.py`.
- AC-9: `docs/research/measurements.csv` backfilled; `scripts/record-measurement.py`.
- AC-10, AC-11: 33 unit tests in `tests/`; `runs/` ignored; `AGENTS.md` updated (76 lines).
- Review FAIL follow-up (P2, AC-7): `scripts/serve.py` `NAME_RE` now accepts every name the runner's `--label` accepts (`[A-Za-z0-9._-]`), excluding `.` and `..`; regression tests for `-review`, `.review` and `.` labels and for dot-name rejection (35 tests).
- Review FAIL follow-up (AC-2 contract mismatch): the documented launch commands (`AGENTS.md`, `README.md`, `scripts/determinism-check.sh`) add `-XX:-UsePerfData`, so the JVM no longer creates `/tmp/hsperfdata_<user>/<pid>`; recorded in `docs/research/observability.md`. TASK.md not changed.
- UI redesign at the user's request (2026-12-02, "the UI looks horrible"): shared stylesheet in `scripts/statuspage.py` (top bar with active tab, cards, stat tiles, icon+label status badges, selected light and dark themes); batch view with stat tiles, outcome progress bar, game tiles with life bars; game view with player panels, life chart with crosshair tooltip, turn list with life deltas and typed log lines; determinism view with stat tiles; status page with headline tiles, per-criterion verdict chips (validation and review), review findings, measurement bars per unit.

## Current working area

- `engine-spike/src/main/java/brewbot/spike/` (`Main.java`, `EventLog.java`)
- `scripts/determinism-check.sh`, `scripts/runevents.py`, `scripts/serve.py`, `scripts/statuspage.py`, `scripts/record-measurement.py`
- `docs/research/engine-spike.md`, `docs/research/observability.md`, `docs/research/measurements.csv`
- `tests/`, `.gitignore`, `AGENTS.md`

## Validation

- PASS | `mvn -B -q -f engine-spike/pom.xml package` | builds, no warnings printed | Pi 5, Temurin 17.0.21 | implementer
- PASS | `python3 -m unittest discover tests` | 33 tests OK; covers AC-10 (partial trailing line, stream comparison, status page neutral/active/missing, measurement recording), AC-5 synthetic DIFF, AC-6 address choice | Python 3.13.5 | implementer
- PASS | `scripts/determinism-check.sh 1` | `determinism: PASS (10 seeds)`, exit 0, events in `runs/determinism-20261202-201954/`; covers AC-5 | Pi 5 | implementer
- PASS | AC-1: `--games 1 --events` and `--games 20 --threads 4 --events` | every line parses as JSON, file ends in newline; 1 run_start, 20 game_start, 20 game_end, 332 turn, 1 run_end with 4 threads | Pi 5 | implementer
- PASS | AC-2/AC-3: 3 pairs of 100 games, seeds 1000-1099, events off and on | `game=` lines identical apart from `ms=` in all pairs; `summary:` and `fallback-uses:` identical; a run without `--events` wrote no files outside `~/.forge`/`~/.cache/forge` (files from unrelated apps ignored) | Pi 5 | implementer
- PASS | AC-4: medians of `throughput-after10`, 3 interleaved pairs | off 1.013, on 1.019 games/s (+0.6%, limit -10%); `docs/research/observability.md` | Pi 5 | implementer
- PASS | AC-6: `scripts/serve.py`, then `ss -ltnp` | listened on `100.112.206.5:8000` only; `127.0.0.1:8000` refused; loopback fallback and `--host` covered by unit tests (tailscale lookup stubbed) | Pi 5, tailscale up | implementer
- PASS | AC-7: `curl` of `/`, `/run/<id>`, game view, `/api/tail` during and after runs; page scripts run in node against the live server with a stub DOM | tiles, rate chart, counts, SAME/DIFF, life chart and turn logs rendered while games ran; no external URLs (unit test regex; CSP `default-src 'self'`) | Pi 5, node; no real browser available | implementer
- PASS | AC-8: `/status` on the live server and unit tests | task, ACs with validation, review, decisions, commits, tree state, measurement charts, jar/Forge presence, last determinism PASS; renders with neutral files and no `runs/` | Pi 5 | implementer
- PASS | AC-9: `scripts/record-measurement.py runs/overhead-20261202-202535-pair1 --dry-run` | 3 rows; unfinished run refused (unit test); repository CSV not modified | Pi 5 | implementer
- PASS | AC-11: `git check-ignore runs/x`; `wc -l AGENTS.md` | ignored; 76 lines | Pi 5 | implementer
- PASS | AC-12: `git diff 80e8e33 -- vendor/forge docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents/skills .claude/skills docs/DECISIONS.md` | empty; `git -C vendor/forge status` clean | Pi 5 | implementer
- PASS | AC-7 label fix: `python3 -m unittest discover tests` | 35 tests OK, including `-review.jsonl`, `.review.jsonl` and `..jsonl` served by `/api/tail` and the game route, and `.`/`..` rejected | Python 3.13.5 | implementer
- PASS | AC-7: `--events runs/ui-check --label -review --games 20 --threads 4`, pages in headless Chromium (playwright-core), light and dark | live and finished batch, game view of `-review.jsonl`, determinism view, run list and status page render with no page errors; screenshots inspected | Pi 5, Chromium 1234 | implementer
- PASS | AC-2: `strace -f -e trace=openat,creat,mkdir,mkdirat,rename,renameat,renameat2,unlink,unlinkat java -XX:+DisableExplicitGC -XX:-UsePerfData -jar ... --seed 1 --games 1` | exit 0, stdout formats unchanged; no hsperfdata file; no file created or opened for writing outside `~/.forge`/`~/.cache/forge` except `/proc/self/coredump_filter` | Pi 5, Temurin 17.0.21 | implementer
- PASS | `scripts/determinism-check.sh` with `-XX:-UsePerfData` | `determinism: PASS (10 seeds)` (exit code not captured), events in `runs/determinism-20261202-225318/`; AC-5 | Pi 5 | implementer
- PASS | `mvn -B -q -f engine-spike/pom.xml package` | exit 0; AC-1, AC-2 | Pi 5, Temurin 17.0.21 | reviewer
- PASS | `python3 -m unittest discover tests` | all 35 tests pass, including label regressions; AC-5, AC-6, AC-8, AC-9, AC-10; rerun outside sandbox for local HTTP sockets | Pi 5, Python 3.13.5 | reviewer
- PASS | `scripts/determinism-check.sh` | exit 0, determinism: PASS (10 seeds); all 20 files also pass event-schema and turn-log checks; AC-5 | Pi 5, seeds 1-10, runs/determinism-20261202-230648; log /tmp/brewbot-rereview/determinism.log | reviewer
- PASS | `python3 /tmp/brewbot-rereview/compare.py` | six interleaved 100-game batches exit 0; all 300 paired outcomes identical apart from ms; median throughput-after10 off 0.889, on 0.901 games/s (+1.35%); AC-3, AC-4 | Pi 5, seeds 1000-1099, threads 1, documented JVM flags; runs/rereview-overhead-20261202-231320 | reviewer
- PASS | `python3 /tmp/brewbot-review/check-events.py` on the three comparison files, all 20 determinism files and runs/review-browser-1796270523403/-review.jsonl | complete JSON objects and final newlines, required fields, consecutive turns and turn-log ownership; four-thread run: 20 game_start, 310 turn, 20 game_end, one run_start/run_end; AC-1 | Pi 5 | reviewer
- PASS | `strace -f -o /tmp/brewbot-rereview/noevents.trace -e trace=openat,creat,mkdir,mkdirat,rename,renameat,renameat2,unlink,unlinkat java -XX:+DisableExplicitGC -XX:-UsePerfData -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 1` | exit 0; stdout formats match base; no disk output or hsperfdata; only two write-capable opens of the kernel control /proc/self/coredump_filter; AC-2 | Pi 5, Temurin 17.0.21 | reviewer
- PASS | `python3 /tmp/brewbot-review/server-probes.py`; `ss -ltnp`; `tailscale ip -4` | default only 100.112.206.5:8000; actual missing-tailscale PATH fallback binds loopback and prints why; explicit IPv4, IPv6 and ephemeral ports pass; curl loads all views; AC-6 | Pi 5, sockets outside sandbox | reviewer
- PASS | `node /tmp/brewbot-rereview/browser.cjs` (live-run portion), `node /tmp/brewbot-rereview/finished-browser.cjs`, `node /tmp/brewbot-rereview/incremental.cjs` | Chromium live/finished tiles, life chart and logs, light/dark rendering, SAME and synthetic DIFF at turn 4, timeout/crash counts and status page pass; no page errors or external requests; controlled real-event append advances 3 to 11 turns with two nonempty incremental responses, byte offsets match lengths, tooltip passes; initial harness phase-text assertion adapted to redesigned markup; AC-7, AC-8 | Pi 5 via Tailscale IPv4, Chromium 1234, playwright-core; screenshots inspected in /tmp/brewbot-rereview | reviewer
- PASS | `scripts/record-measurement.py runs/review-browser-1796270523403 --dry-run` and measurement unit tests | three throughput rows, temporary CSV append and unfinished-run refusal; all 18 backfill values checked against engine-spike.md; repository CSV unchanged; AC-9 | Pi 5 | reviewer
- PASS | `git check-ignore runs/x`; `wc -l AGENTS.md`; complete base-to-HEAD artifact inspection; `git diff --check 80e8e33c65b9e44648be409c1940ba79e9fa455f...HEAD` | runs ignored; AGENTS.md 76 lines and required commands; no whitespace errors; AC-11 | repository | reviewer
- PASS | `git diff 80e8e33c65b9e44648be409c1940ba79e9fa455f -- vendor/forge docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents/skills .claude/skills docs/DECISIONS.md`; `git -C vendor/forge status --short` | both empty; AC-12 | repository | reviewer

- PASS | `uv run --no-project .agents/skills/resume/scripts/state.py check` | No violations found; rerun outside sandbox for uv cache access | repository | reviewer

## Review

Outcome: PASS
Reviewer: Codex/GPT-6, 2026-12-02
Reviewed at: 9d29b35f44a28b946b46b62f70ab471e8860490b
Contract: 656af787a2529980be1bf4af0ba1f1be0d377141
Working tree clean at review: yes
Baseline: base-commit diff
Artifact coverage: complete
Validation provenance: reviewer-executed

- AC-1: VERIFIED | Writer and integration inspected completely; reviewer validates three 100-game files, all 20 determinism files, and a 20-game/four-thread file for JSON/schema, turn sequences and log ownership.
- AC-2: VERIFIED | Stdout format strings match the base. The documented -XX:-UsePerfData invocation exits 0 under strace with no disk output outside Forge directories and no hsperfdata file; kernel coredump_filter control opens are recorded in Validation.
- AC-3: VERIFIED | All 300 paired game results match with events off/on, ignoring ms only, on the reviewed implementation.
- AC-4: VERIFIED | Linked observability.md records the required three interleaved pairs. Reviewer rerun medians: off 0.889, on 0.901 games/s (+1.35%), meeting the -10% limit.
- AC-5: VERIFIED | Reviewer script exits 0 with determinism: PASS (10 seeds), paired files in one run directory; comparison code and synthetic first-divergence unit tests checked.
- AC-6: VERIFIED | Standard-library-only server inspected; actual Tailscale-only default, missing-command fallback, IPv4/IPv6 and port overrides exercised.
- AC-7: VERIFIED | Chromium checks live and finished views, charts, turn logs, counts, SAME/DIFF and appended-byte polling; safe dot/hyphen-leading labels work and have regression coverage; no external resources or page errors.
- AC-8: VERIFIED | Complete generator inspected; live status page and neutral/active/missing-file/empty-runs unit checks pass, including repository, build, decisions, review, validation, measurements and determinism sections.
- AC-9: VERIFIED | Header and all 18 backfilled values match the research doc; reviewer dry-run, temporary CSV append and unfinished-run refusal pass.
- AC-10: VERIFIED | All 35 tests pass in reviewer execution; required parsing, partial-line, comparison, status and recording coverage inspected.
- AC-11: VERIFIED | runs/x is ignored; AGENTS.md has 76 lines and all required commands and binding defaults.
- AC-12: VERIFIED | Protected paths and accepted decisions have no base-to-HEAD changes; Forge submodule working tree is clean.

Findings:
- No blocking findings. Both previous findings are resolved: safe dot/hyphen-leading labels are served, and the documented JVM flag prevents performance-data output. The UI redesign passes browser checks.
- Acceptance criteria were user-confirmed on 2026-12-02. This is an independent session/model review of the Claude Code (claude-opus-5-5) implementation.
- Browser checks used the Pi's Tailscale IPv4 address on the Pi; a separate tailnet client's browser was not exercised.

## Exact next steps

1. User commits the staged work, then runs the `review` skill in a different agent for a re-review of the two findings and the UI redesign.
2. Reviewer: open the views in a real browser on the tailnet (`scripts/serve.py`, then `http://100.112.206.5:8000/`) while a run is in progress.

## Blockers / open questions

- AC-2 was met by changing the documented launch command (`-XX:-UsePerfData`), one of the two options the review named; the other, treating JVM runtime files as outside AC-2, is the user's call and was not taken.
- The redesign was checked in headless Chromium only, not on a tailnet client's browser.
- Not exercised for real: the fallback when `tailscale` is unavailable (unit test with a stubbed lookup only) and `--host ::` (IPv6 path untested).
- The `Match Duration` exclusion matches Forge's English log text; another Forge locale would need its prefix added (`docs/research/observability.md`).

## Relevant decisions

- D-001, D-002
