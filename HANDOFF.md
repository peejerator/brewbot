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
- PASS | `mvn -B -q -f engine-spike/pom.xml package` | build succeeds; AC-1, AC-2 | Pi 5, Temurin 17.0.21 | reviewer
- PASS | `python3 -m unittest discover tests` | all 33 tests pass; AC-5, AC-6, AC-8, AC-9, AC-10; rerun outside sandbox to allow temporary HTTP sockets | Pi 5, Python 3.13.5 | reviewer
- PASS | `scripts/determinism-check.sh` | exit 0, determinism: PASS (10 seeds), all 20 event files in runs/determinism-20261202-204528; AC-5 | Pi 5, seeds 1-10 | reviewer
- PASS | AC-3/AC-4: three interleaved 100-game pairs, events off/on, on/off, off/on; `python3 /tmp/brewbot-review/compare.py` and remaining batches via `python3 /tmp/brewbot-review/single.py pairN MODE` | all 300 paired outcomes identical apart from ms; medians off 0.937, on 0.952 games/s (+1.60%); saved stdout, events and review-comparison.json in runs/review-overhead-20261202-210741; initial long command terminated, remaining batches completed individually | Pi 5, seeds 1000-1099, threads 1 | reviewer
- PASS | AC-1: `python3 /tmp/brewbot-review/check-events.py` on the three comparison files and runs/review-browser-1796264576834/browser.jsonl | complete JSON objects and final newlines; required fields, turn sequences and turn-log ownership checked; threads 4: 1 run_start, 20 game_start, 321 turn, 20 game_end, 1 run_end | Pi 5 | reviewer
- FAIL | AC-2: events-off file-operation audit with `strace -f -e trace=openat,creat,mkdir,mkdirat,rename,renameat,renameat2,unlink,unlinkat` and the documented Java invocation, seed 1, games 1 | Java exits 0 and stdout formats match the base, but JVM startup creates /tmp/hsperfdata_patrick/1449298, outside the two permitted directories; trace: /tmp/brewbot-review/noevents.trace | Pi 5, Temurin 17.0.21 | reviewer
- PASS | AC-6: `scripts/serve.py`, `ss -ltnp`, `tailscale ip -4`; `python3 /tmp/brewbot-review/server-probes.py` | default listener only 100.112.206.5:8000; actual missing-tailscale PATH fallback prints and binds loopback; explicit IPv4, IPv6 and ephemeral-port bindings work; curl loads all view types | Pi 5, local sockets outside sandbox | reviewer
- PASS | AC-7/AC-8: `node /tmp/brewbot-review/browser.cjs` | Chromium renders live and finished 20-game/4-thread batch, queued/running/done tiles, life charts/logs, rate chart, counts, SAME and synthetic DIFF at turn 4, status page; synthetic timeout/crash counts pass; no page errors or external requests; 124 tail responses, 75 with appended data; screenshots inspected in /tmp/brewbot-review | Pi 5, cached Chromium 1234 and playwright-core; normal label browser | reviewer
- FAIL | AC-7: `--events runs/review-label --label -review`; `python3 /tmp/brewbot-review/label-probe.py` | real JVM accepts -review and writes its events; HTTP file listing accepts -review.jsonl, but tail and game-detail routes return 404; see Review | Pi 5 | reviewer
- PASS | `scripts/record-measurement.py runs/review-browser-1796264576834 --dry-run` and measurement unit tests | three throughput rows; temporary CSV appends and unfinished-run refusal pass; 18 repository backfill rows checked against engine-spike.md; AC-9 | Pi 5 | reviewer
- PASS | `git check-ignore runs/x`; `wc -l AGENTS.md`; complete base-to-HEAD diff inspection | runs ignored, AGENTS.md 76 lines with required commands; AC-11 | repository | reviewer
- PASS | `git diff 80e8e33c65b9e44648be409c1940ba79e9fa455f -- vendor/forge docs/AGENT_PROTOCOL.md docs/PROMPTS.md .githooks .agents/skills .claude/skills docs/DECISIONS.md`; `git -C vendor/forge status --short` | both empty; AC-12 | repository | reviewer
- PASS | AC-7 label fix: `python3 -m unittest discover tests` | 35 tests OK, including `-review.jsonl`, `.review.jsonl` and `..jsonl` served by `/api/tail` and the game route, and `.`/`..` rejected | Python 3.13.5 | implementer
- PASS | AC-7: `--events runs/ui-check --label -review --games 20 --threads 4`, pages in headless Chromium (playwright-core), light and dark | live and finished batch, game view of `-review.jsonl`, determinism view, run list and status page render with no page errors; screenshots inspected | Pi 5, Chromium 1234 | implementer
- PASS | AC-2: `strace -f -e trace=openat,creat,mkdir,mkdirat,rename,renameat,renameat2,unlink,unlinkat java -XX:+DisableExplicitGC -XX:-UsePerfData -jar ... --seed 1 --games 1` | exit 0, stdout formats unchanged; no hsperfdata file; no file created or opened for writing outside `~/.forge`/`~/.cache/forge` except `/proc/self/coredump_filter` | Pi 5, Temurin 17.0.21 | implementer
- PASS | `scripts/determinism-check.sh` with `-XX:-UsePerfData` | `determinism: PASS (10 seeds)` (exit code not captured), events in `runs/determinism-20261202-225318/`; AC-5 | Pi 5 | implementer

## Review

Outcome: FAIL
Reviewer: Codex/GPT-6, 2026-12-02
Reviewed at: 14f21024b1337e86bd638c72355021e41013a6d2
Contract: 656af787a2529980be1bf4af0ba1f1be0d377141
Working tree clean at review: yes
Baseline: base-commit diff
Artifact coverage: complete
Validation provenance: reviewer-executed

- AC-1: VERIFIED | Complete writer/integration code inspected; reviewer JSON/schema/turn-log checks on three 100-game single-threaded files and a 20-game, four-thread file pass.
- AC-2: UNSATISFIED | Stdout format strings are unchanged and reviewer runs retain them. The literal no-files-outside condition fails: a traced events-off run creates a JVM performance-data file under /tmp/hsperfdata_patrick/.
- AC-3: VERIFIED | All 300 paired game results match with events off/on, ignoring ms only.
- AC-4: VERIFIED | Linked observability.md records the required six runs. Reviewer reran three interleaved pairs: median throughput-after10 off 0.937, on 0.952 games/s (+1.60%, within the -10% limit).
- AC-5: VERIFIED | Reviewer determinism script exits 0 on seeds 1-10 with the required summary and paired events; synthetic first-divergence tests pass.
- AC-6: VERIFIED | Standard-library imports inspected; default Tailscale-only binding checked with ss; actual missing-command fallback and explicit IPv4/IPv6/port bindings exercised.
- AC-7: UNSATISFIED | Normal-label views pass real Chromium live/finished rendering and incremental-transfer checks, including synthetic crash/timeout/DIFF states. Valid runner labels beginning with '-' or '.' are rejected by the server, preventing their batch/game views from loading.
- AC-8: VERIFIED | Full status generator inspected; live HTTP/Chromium status page checked; neutral, active, missing-file and empty/missing-runs unit tests pass.
- AC-9: VERIFIED | CSV header and 18 backfilled figures checked against the research doc; reviewer dry-run prints three rows; temporary CSV append and unfinished-run tests pass.
- AC-10: VERIFIED | Reviewer ran all 33 unittest tests successfully and inspected their required coverage.
- AC-11: VERIFIED | runs/x is ignored; AGENTS.md has 76 lines and documents all required commands/defaults.
- AC-12: VERIFIED | Protected-path and accepted-decision diff against the pinned base is empty; Forge submodule working tree is clean.

Findings:
- [P2, AC-7] Align accepted event filenames across the runner and server. Main.java:93 accepts labels such as '-review' and '.review', but scripts/serve.py:44 requires the first character to be a letter, digit or underscore; that expression also guards the tail and game routes (lines 469 and 457). A real run with `--events runs/review-label --label -review` succeeds. The HTTP reproduction lists '-review.jsonl' in /api/files, then returns 404 from /api/tail and the game route; batch polling aborts with an update failure. Support these safe filenames consistently and add regression coverage for dot/hyphen-leading labels.
- [Contract mismatch, AC-2] The documented JVM invocation creates /tmp/hsperfdata_patrick/<pid> with events disabled (review trace: PID 1449298, successful O_RDWR|O_CREAT open). This is JVM startup behavior, not an event-writer regression; no additional application-created output was observed. The user must clarify whether JVM runtime files are excluded, or the documented launch configuration must be made to meet the literal condition and revalidated. Do not silently exempt it or edit TASK.md as the implementer.
- Acceptance criteria were user-confirmed on 2026-12-02. This is an independent session/model review of the Claude Code (claude-opus-5-5) implementation.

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
