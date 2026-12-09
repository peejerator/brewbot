# Handoff

Last updated: 2026-12-09 by Codex (GPT-6)
Branch: project-conventions
Task: standard

## Status

complete

## Completed

- AC-1/AC-2: conventions and commands documented in AGENTS.md (104 lines, no TODO).
- AC-3/AC-4/AC-5: pinned Spotless/Palantir and ruff configured; executable format/check wrapper added.
- AC-6: own Java/Python formatted; protected files, generated HTML, and existing Forge patch contents preserved.
- AC-9/AC-10/AC-11: D-004 appended, requested Copier keys corrected, shell SPDX headers added.
- Commit 1: `6417341` (tooling, documentation, manual lint fixes). Commit 2: `f1577bcec5160c7b3212f9d15b4624824f4ff0c1` (formatter/automatic lint output only, 30 files).
- AC-8: `.git-blame-ignore-revs` lists the full reformat hash; final bookkeeping and this handoff are ready for the user’s third commit.
- Implementation verification is complete. New dependencies are development formatters only; no runtime dependencies or behavior changes. Independent review remains separate.

## Current working area

- `AGENTS.md`
- `engine-spike/pom.xml`, `engine-spike/src/`
- `ruff.toml`, `scripts/format.sh`, `.git-blame-ignore-revs` (new)
- `scripts/`, `tests/`, `docs/mockups/src/` (reformat)
- `docs/DECISIONS.md`, `.copier-answers.yml`

## Validation

- PASS | AGENTS.md inspection and line count | AC-1/AC-2: all specified conventions and commands present, no TODO, 104 lines | implementer
- PASS | scripts/format.sh --check | AC-3/AC-4/AC-5/AC-6: committed implementation sources pass (identical to the tested working tree); ruff 0.17.6, Spotless 3.12.0, Palantir 2.103.0 | Pi 5, JDK 17.0.21, Python 3.13.5 | implementer
- PASS | mvn -B -q -f engine-spike/pom.xml package | AC-3: formatted implementation builds; committed source bytes match the tested working tree; deliberate Java misformat makes package fail at validate | implementer
- PASS | deliberate Java/Python misformat, F821 lint finding, missing ruff, invalid arguments | AC-5: non-zero exits, actionable missing-ruff message, no source writes in --check; all probes restored | logs in runs/project-conventions-validation/ | implementer
- PASS | python3 -m unittest discover tests | AC-7: 59 tests pass before and after reformat; loopback sockets require unsandboxed execution | implementer
- PASS | compare base-generator and current-generator output | AC-7 (user-authorized adjustment): all 31 mockups byte-identical with the same base measurements; tracked HTML unchanged | implementer
- PASS | compare base.games formatted.games | AC-7: all 20 seed-1 game outcomes identical after removing ms= timings; base Java sources/POM verified unchanged when baseline was built | runs/project-conventions-validation/ | implementer
- PASS | reproduce commit 1 sources through scripts/format.sh in a temporary tree | AC-8: all 31 Java/Python files equal exact formatter/ruff --fix output; the reformat commit contains no manual fixes | implementer
- PASS | protected-path diff, original decision prefix, Copier byte comparison, shell-script byte comparison | AC-6/AC-9/AC-10/AC-11: only authorized changes; Forge's pre-existing patch state unchanged | implementer
- PASS | git show --stat f1577bc; compare committed source bytes with reproduced tool output; git blame --ignore-revs-file .git-blame-ignore-revs | AC-8: 30 changed files, formatter/automatic lint output only; blame file contains full existing commit hash and Git accepts it; file awaits commit 3 | implementer
- PASS | python3 .agents/skills/resume/scripts/state.py check; git diff --check | handoff protocol and whitespace checks pass | implementer
- PASS | scripts/format.sh --check | AC-3/AC-4/AC-5/AC-6: exits 0 at the reviewed HEAD | Pi 5 aarch64, JDK 17.0.21, Maven 3.9.9, ruff 0.17.6 | reviewer
- PASS | mvn -B -q -f engine-spike/pom.xml package | AC-3: reviewed HEAD builds with the formatting check bound to validate | reviewer
- PASS | python3 /tmp/brewbot-review/probe_checks.py | AC-3/AC-5: Java/Python misformat and F821 lint rejected without source writes; package rejects misformatted Java; spotless:apply and format.sh repair formatting; missing ruff and invalid arguments rejected | disposable HEAD copy; original repository sources untouched | reviewer
- PASS | python3 -m unittest discover tests | AC-7: all 59 tests pass, including the Node replay check | Python 3.13.5, Node installed | reviewer
- PASS | base/HEAD mockup regeneration and byte comparison | AC-7, adjusted check reconfirmed by the user during review: all 31 freshly generated HTML files byte-identical; tracked HTML unchanged | isolated git archives, identical measurements.csv | reviewer
- PASS | java -XX:+DisableExplicitGC -XX:-UsePerfData -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 20 | AC-7: rebuilt base and HEAD produce identical 20 game= lines after removing ms=; each has 5 A wins, 15 B wins, no crashes | base JAR built from git archive; same patched Forge dependencies/assets for both | reviewer
- PASS | reproduce 6417341 through scripts/format.sh; compare with f1577bc and HEAD | AC-8: all 31 scoped source files match exact pinned-tool output; the reformat commit changes only 30 scoped source files and its full hash is in .git-blame-ignore-revs | disposable git archive | reviewer
- PASS | full diff, Python AST differences, and javap -c -p comparison | AC-7: Python changes limited to formatting and reviewed lint fixes; all 12 compiled Java classes have identical instruction listings | rebuilt base and HEAD | reviewer
- PASS | protected-path diff, AGENTS.md inspection, decision-prefix and exact Copier/SPDX byte comparisons | AC-1/AC-2/AC-6/AC-9/AC-10/AC-11: 104 lines, no TODO; requested content present; protected paths and earlier decisions unchanged; only authorized Copier keys and shell headers differ | reviewer
- NOT RUN | scripts/determinism-check.sh | skipped: TASK.md Context Q17 explicitly makes the six-minute determinism check unnecessary; the required base/HEAD 20-game comparison passed | reviewer
- PASS | uv run --no-project .agents/skills/resume/scripts/state.py check; git diff --check | review record satisfies the mechanical rules and whitespace checks | uv cache access requires the existing approved escalation | reviewer

## Review

Outcome: PASS
Reviewer: Codex/GPT-6, 2026-12-09
Reviewed at: cf43d09686807a2907f971154944985b090214bd
Contract: 6480c065ed3f67875aa437fe05507592f0c32f1f
Working tree clean at review: no
Baseline: base-commit diff
Artifact coverage: complete
Validation provenance: reviewer-executed

- AC-1: VERIFIED | AGENTS.md has 104 lines, no TODO, and all requested language, commit, boundary, protected-file, platform, and formal-tier conventions.
- AC-2: VERIFIED | The Lint and format command documents both wrapper modes, the pinned ruff install, blame configuration, and NOT RUN for unavailable ruff.
- AC-3: VERIFIED | POM pins Spotless 3.12.0 and Palantir 2.103.0; package passes at HEAD, rejects deliberate Java misformatting, and spotless:apply restores the original bytes in a disposable copy.
- AC-4: VERIFIED | ruff.toml pins ruff 0.17.6, sets 120 columns, 4-space indentation and py311, selects only default E4/E7/E9/F rules, and force-excludes vendor and template-managed paths.
- AC-5: VERIFIED | Executable bash/SPDX wrapper invokes all required tools; reviewer probes verify both formatting modes, read-only checks, non-zero failures for Java/Python format and lint errors, and the missing-ruff message.
- AC-6: VERIFIED | HEAD format check passes; committed vendor, template-managed files, and generated HTML are unchanged from the base. The documented pre-existing patched Forge worktree is expected.
- AC-7: VERIFIED | 59 tests pass; 31 fresh base/HEAD mockups are byte-identical under the user-confirmed adjusted check; both rebuilt 20-game seed-1 runs have identical game= lines without timings. All 12 Java instruction listings also match.
- AC-8: VERIFIED | f1577bcec5160c7b3212f9d15b4624824f4ff0c1 changes only formatter/automatic lint output; rerunning the pinned tools on its parent reproduces every scoped source byte; the committed blame file lists its full hash.
- AC-9: VERIFIED | D-004 records the tools, versions, execution modes, and both requested alternatives; the complete earlier decision content is an unchanged byte prefix.
- AC-10: VERIFIED | Exact byte comparison permits only the requested description and rust-to-java language change; all other Copier keys are unchanged.
- AC-11: VERIFIED | Exact byte comparisons show only the SPDX line inserted immediately after each shell script's shebang.

Findings:
- No blocking findings or behavior regressions found.
- Acceptance criteria were user-confirmed on 2026-12-09. During this review the user reconfirmed the AC-7 adjustment: compare freshly generated base/HEAD HTML and leave committed HTML unchanged. The two pre-existing stale status mockups differ from regeneration at both revisions; the adjusted check passes.
- This is a separate reviewer agent/session using the same model designation, GPT-6, as the implementer; this is weaker evidence than a review using a different model family.
- Git reports only the expected pre-existing modified content in vendor/forge at review start. Its pin and patch files are unchanged; all task implementation is committed. The working-tree field records this expected exception without requiring a submodule commit.
- The untouched Completed, Exact next steps, and Blockers sections still call commit 3 pending. Git shows it already exists as cf43d09686807a2907f971154944985b090214bd. After committing this review record, proceed to user acceptance; do not repeat the third implementation commit.

## Exact next steps

1. User commits only `.git-blame-ignore-revs` and `HANDOFF.md`: `git commit -S -m "Record formatting blame exclusion and verification"`.
2. Run the review skill in a different agent against the committed implementation; independent review has not run. Do not accept or clear TASK.md automatically.
3. Push when ready: `git push -u origin project-conventions`. Optional local blame setup: `git config blame.ignoreRevsFile .git-blame-ignore-revs`.

## Blockers / open questions

- User authorized AC-7 verification adjustment on 2026-12-09: compare generated base/current output and keep committed HTML unchanged. The base generator already differs from r2-status.html and r2-status-none.html because they embed older measurements. TASK.md is unchanged.
- No unresolved implementation blockers. The third user-made commit is pending; it adds the verified blame file and this handoff. All program sources are committed and byte-identical to the tested implementation.

## Relevant decisions

- D-002, D-003 (Forge pin and patches: unchanged)
- D-004 (pinned Java/Python formatting and default Python lint)
