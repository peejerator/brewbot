# Task

Status: active
Tier: standard
Task ID:
Base commit: 2982db0fd589fe4eff1359bc811aea202c65744a
Target branch: main
Issue:
PR:

## Goal

Fill in the project conventions in `AGENTS.md`: replace its two TODO lines (language and style, commits, module boundaries, files not to modify, platform constraints; areas that are always formal tier) with the conventions the project follows.

## Context

Acceptance criteria confirmed by the user: 2026-12-09

Task branch: `project-conventions`. Target branch: `main`. Tier: standard (changes instruction-file content, so an independent review is expected).

Decisions by the user (Round 1, 2026-12-09):

- Q2: the conventions go directly into `AGENTS.md` (about 25 to 35 lines), not a separate document.
- Q3 and Q4/Q5 (Round 2): style is enforced by real formatters (option B): Palantir Java Format for Java and `ruff format` for Python, both at 120 columns and 4-space indents. This supersedes the Round 1 answer to Q3 (no tools).
- Q6 commits: imperative mood, sentence case, no trailing period, no `type:` prefixes; task lifecycle subjects `Start <goal>`, `Record <task> review: <OUTCOME>`, `Accept <goal>`; the user makes every signed commit; no AI attribution.
- Q7 module boundaries: only the engine adapter (and `engine-spike` until replaced) uses Forge classes; AI players use only the adapter interface; Java and Python exchange data only through files (JSON Lines events, Parquet); the Maven module layout is left to the adapter task.
- Q8 files not to modify: `vendor/forge` (only via `patches/forge/` and a decision), template-managed files, generated HTML in `docs/mockups/` (edit `docs/mockups/src/` and regenerate), `docs/research/measurements.csv` (rows only via `scripts/record-measurement.py`), accepted `docs/DECISIONS.md` entries, `.copier-answers.yml` (except in this task, below), `LICENSE`.
- Q9 platform: target Raspberry Pi 5 (aarch64 Linux, 4 cores, 15 GB), headless; no x86-only native dependencies; shell scripts in bash; network services bind to the Tailscale address by default; runs reproducible from the seed, including with threads.
- Q10 always formal: (a) changes to what `scripts/serve.py` exposes or the address it binds to; (b) changes to the Forge pin or patches that can change game results or reproducibility. Add the missing SPDX headers to `scripts/setup-forge.sh` and `scripts/determinism-check.sh`.
- Round 3 (2026-12-09): Q14: also run `ruff check` with ruff's default rules only, fixing what it finds. Q15: `scripts/format.sh` formats everything (`ruff format`, `ruff check --fix`, `spotless:apply`); `scripts/format.sh --check` only checks and exits non-zero on any difference; `AGENTS.md` lists both under "Lint and format"; shell scripts are not formatted. Q16: the reformat is its own commit containing only formatter output; a later commit lists its hash in `.git-blame-ignore-revs`; the implementer stages in two steps and prints a commit command for each. Q17: equivalence is shown by passing unit tests, byte-identical regenerated mockup HTML, a passing build, and identical `game=` lines (timings removed) from a fixed-seed 20-game run before and after; the 6-minute determinism check is not required. Q18: record the formatter choice as D-004 in `docs/DECISIONS.md` (choice, pinned versions, alternatives considered). Q19: format brewbot's own Java (`engine-spike/`) and Python (`scripts/`, `tests/`, `docs/mockups/src/`); exclude `vendor/forge`, template-managed files, and generated HTML.
- Round 3 (2026-12-09), Q12: Spotless Maven plugin in `engine-spike/pom.xml` with Palantir Java Format, versions pinned (Spotless 3.12.0, Palantir 2.103.0, the newest releases on 2026-12-09), check bound into `mvn package`; `spotless:apply` reformats. Q13: ruff pinned at 0.17.6 (newest on 2026-12-09), installed by the user with `uv tool install ruff==0.17.6`; root `ruff.toml` (120 columns, 4-space indent, Python 3.11 target, excludes `vendor/` and template-managed files); agents without ruff record `NOT RUN`. Versions are pinned so formatter output is the same everywhere; upgrades are deliberate, with their own reformat commit.
- The user permits editing `.copier-answers.yml` in this task. Q11 (Round 2): set `description` to say "on the Java Forge rules engine" (matching `AGENTS.md`), set `languages` to `[python, js-ts, java]` (drop `rust`), and leave `license`, `_commit`, and `_src_path` unchanged; `.gitignore` is left for the next template update.

Facts (repository evidence, 2026-12-09): `.editorconfig` sets UTF-8, LF, 4-space indents (2 for JSON, YAML, JS, TS). Java uses Java 17 features (records, switch expressions). Python scripts and tests are standard library only, with type hints, `from __future__ import annotations`, module docstrings, and `unittest`; tested with Python 3.13.5. Lines over 120 characters: 25 of 1,439 in Java, 481 of 2,572 in `scripts/*.py` (mostly HTML and CSS strings in `scripts/ui.py`), 8 of 894 in `tests/*.py`, 1,141 of 3,391 in `docs/mockups/src/*.py`. 1,076 Java and Python lines have an indent that is not a multiple of 4 (continuation alignment and embedded HTML/CSS). No tabs in Java, Python, or shell files. No formatter or linter is installed. Formatter facts (2026-12-09): `spotless-maven-plugin` 3.12.0 (bytecode Java 17) and `palantir-java-format` 2.103.0 (bytecode Java 11) are the current releases on Maven Central and run on JDK 17; `ruff` 0.17.6 is the current PyPI release and has an aarch64 manylinux wheel; `uv` is installed at `~/.local/bin/uv`; `ruff`, `pipx`, `shfmt`, and `shellcheck` are not installed. The template (`~/projects/newproj/copier.yml`) offers `java` as a language and no AGPL license choice, and never overwrites `LICENSE` on update.

## Scope

In scope:

- Replace the two TODO lines in `AGENTS.md` (Conventions; Project-specific rules) with the conventions decided under Context, and update its "Lint and format" command line.
- Add the formatters and their configuration: Spotless with Palantir Java Format in `engine-spike/pom.xml`, `ruff.toml`, `scripts/format.sh`.
- Reformat brewbot's own Java and Python (Q19) and fix what `ruff check` reports.
- Add `.git-blame-ignore-revs`, the D-004 entry in `docs/DECISIONS.md`, the `.copier-answers.yml` changes (Q11), and SPDX headers on the two shell scripts.
- Update other documentation that states "Lint and format: none configured" or contradicts the new conventions, if any.

Out of scope: formatting shell scripts; CI; editing `.gitignore`; the engine adapter and the Maven module layout; any behaviour change.

Session instructions: the user makes every commit. Stage the work in three commits and print the commit command for each, waiting for the user to commit before staging the next: (1) everything except the reformat and `.git-blame-ignore-revs`; (2) the reformat alone: formatter output and `ruff check --fix` output only, with manual lint fixes in commit 1 or 3; (3) `.git-blame-ignore-revs` listing commit 2's full hash, and `HANDOFF.md`. If ruff is not installed, ask the user to run `uv tool install ruff==0.17.6`.

## Acceptance criteria

- AC-1: `AGENTS.md` contains no `TODO` line. Its Conventions section states the Java style (Java 17 features allowed, 4-space indent, 120 columns, SPDX header, `brewbot.<module>` packages, comments explain why), the Python style (standard library only for scripts and tests, other packages only in evaluation and optimizer code with pinned versions, Python 3.11 or later, type hints with `from __future__ import annotations`, module docstrings, `unittest`, SPDX header, 120 columns), the commit conventions (Q6), the module boundaries (Q7), the files not to modify (Q8), and the platform constraints (Q9). Its Project-specific rules section names the two always-formal areas (Q10). `AGENTS.md` is at most 150 lines.
- AC-2: `AGENTS.md`'s "Lint and format" line names `scripts/format.sh` and `scripts/format.sh --check`, the install command `uv tool install ruff==0.17.6`, the blame setup `git config blame.ignoreRevsFile .git-blame-ignore-revs`, and that an agent without ruff records the check as `NOT RUN`.
- AC-3: `engine-spike/pom.xml` configures `spotless-maven-plugin` 3.12.0 with Palantir Java Format 2.103.0, both versions written out. `mvn -B -q -f engine-spike/pom.xml package` fails when a Java file under `engine-spike/` is not formatted and succeeds at `HEAD`; `mvn -f engine-spike/pom.xml spotless:apply` formats it.
- AC-4: A root `ruff.toml` sets line length 120, indent width 4, target Python 3.11, uses ruff's default lint rules only, and excludes `vendor/` and the template-managed files.
- AC-5: `scripts/format.sh` (bash, SPDX header, executable) formats the Java and Python in scope (`ruff format`, `ruff check --fix`, `spotless:apply`). With `--check` it modifies no file, exits 0 when everything is formatted and lint-clean, and exits non-zero when a Java or Python file is unformatted or has a lint finding. When `ruff` is missing it says so and exits non-zero.
- AC-6: At `HEAD`, `scripts/format.sh --check` exits 0. The excluded files (`vendor/forge` contents, template-managed files, generated HTML in `docs/mockups/`) are unchanged from the base commit.
- AC-7: The reformat changes no behaviour: `python3 -m unittest discover tests` passes; regenerating the mockups with `python3 docs/mockups/src/build.py docs/mockups` gives HTML byte-identical to the committed files; a 20-game run (`--seed 1 --games 20`, the two decks in `decks/modern/`) gives identical `game=` lines, with `ms=` timings removed, at the base commit and at `HEAD`.
- AC-8: The reformat is one commit containing only formatter and `ruff check --fix` output, and `.git-blame-ignore-revs` at `HEAD` lists that commit's full hash.
- AC-9: `docs/DECISIONS.md` has a new D-004 entry recording the formatter choice (Palantir Java Format through Spotless, ruff format and default ruff lint), the pinned versions, how they run, and the alternatives considered (guidelines only; a standard-library style check). Earlier entries are unchanged.
- AC-10: `.copier-answers.yml` has `description` naming the Java Forge rules engine instead of Manabrew and `languages` `[python, js-ts, java]`; all other keys are unchanged.
- AC-11: `scripts/setup-forge.sh` and `scripts/determinism-check.sh` start with an SPDX header (`AGPL-3.0-or-later`) after the shebang, and nothing else in them changes.

## Relevant areas

- `AGENTS.md` (Commands, Conventions, Project-specific rules)
- `engine-spike/pom.xml`, `engine-spike/src/`
- `ruff.toml`, `scripts/format.sh`, `.git-blame-ignore-revs` (new)
- `scripts/`, `tests/`, `docs/mockups/src/` (reformat)
- `docs/DECISIONS.md` (D-004), `.copier-answers.yml`
- `scripts/setup-forge.sh`, `scripts/determinism-check.sh` (SPDX headers)

## Validation

- `scripts/format.sh --check` (AC-5, AC-6); the same after deliberately misformatting one Java and one Python file, then reverting (AC-3, AC-5).
- `mvn -B -q -f engine-spike/pom.xml package` (AC-3).
- `python3 -m unittest discover tests` (AC-7).
- `python3 docs/mockups/src/build.py docs/mockups` then `git diff --exit-code docs/mockups` (AC-7).
- The 20-game comparison between the base commit and `HEAD` (AC-7).
- `git show --stat` of the reformat commit and `cat .git-blame-ignore-revs` (AC-8).
- `git diff <base> -- vendor .agents .claude .githooks docs/AGENT_PROTOCOL.md docs/PROMPTS.md LICENSE` is empty (AC-6).
- `wc -l AGENTS.md`; `grep -n TODO AGENTS.md` finds nothing (AC-1).

## Do not change

- `vendor/forge` and `patches/forge/`.
- Template-managed files: `docs/AGENT_PROTOCOL.md`, `docs/PROMPTS.md`, `.githooks/`, `.agents/skills/`, `.claude/skills/`.
- Accepted entries D-001 to D-003 in `docs/DECISIONS.md`; `LICENSE`; `.gitignore`; `docs/research/measurements.csv`.
- Generated HTML in `docs/mockups/` (it must regenerate identically, AC-7).
- Program behaviour of any script, test, or Java class.

## Open questions
