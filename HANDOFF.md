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

## Review

Outcome: none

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
