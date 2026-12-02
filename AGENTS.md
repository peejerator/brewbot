# brewbot

Project instructions for AI agents. Keep this file under about 150 lines; move reusable or conditional detail into `docs/` and cite it here.

## Project

Name: `brewbot`

A Magic: The Gathering deck optimizer that simulates games on the Manabrew engine with a Monte Carlo search AI.

License: AGPL-3.0-or-later (`LICENSE`), inherited from Manabrew (AGPL-3.0-or-later), which vendors Forge (GPL-3.0-or-later).

Architecture:

- Engine adapter (Rust): narrow interface over Manabrew: get state, legal actions, apply action, clone.
- AI players (Rust): choose actions through the adapter, from random baselines to Monte Carlo search.
- Simulation runner (Rust): seeded, reproducible headless game batches; writes results as Parquet.
- Evaluation (Python): DuckDB over the Parquet output; win rates, confidence intervals, matchups.
- Deck optimizer (Python): proposes decklist changes and keeps those the evaluation supports.

Stack: Rust for the adapter, players, and runner; Python with DuckDB over Parquet for analysis.

## Agent protocol

At the start of every session, read and follow `docs/AGENT_PROTOCOL.md`.

## Commands

- Build: TODO
- Test: TODO
- Run: TODO
- Lint and format: TODO (remove if not applicable)

## Environment

Fill in only when the project has non-obvious requirements, so an agent can tell a check it cannot run from a check that failed:

- runtime and toolchain versions, and the lockfiles that pin dependencies;
- OS or hardware requirements;
- required environment variables, by name only, never values;
- external services, and the fixtures or test doubles that stand in for them;
- what each environment (local machines, CI, remote agents) can and cannot run.

A check an environment cannot run is recorded as `NOT RUN` with the reason, never as `FAIL`.

## Conventions

- LF line endings everywhere (`.gitattributes`).
- Template-managed files (`docs/AGENT_PROTOCOL.md`, `docs/PROMPTS.md`, `.githooks/`, and the skills under `.agents/skills/` and `.claude/skills/` other than `project-*` skills) change only through template updates: never edit them by hand, and exclude them from formatters and linters.
- TODO: language and style conventions, commit conventions, module boundaries, files not to modify, platform constraints.

## Project-specific rules

- Never commit secrets or credentials.
- Never add Co-Authored-By trailers, "Generated with" footers, or other AI attribution to commits or pull requests.
- Do not rewrite accepted entries in `docs/DECISIONS.md`; supersede them with new entries.
- Do not modify the vendored engine without recording a decision in docs/DECISIONS.md.
- The user makes every commit (signed, passphrase-protected key): never commit; stage the work and print the commit and push commands.
- TODO: areas that always count as formal tier for this project, if any.

## Where to find more

- `TASK.md`: the current task, if any.
- `HANDOFF.md`: progress on it.
- `docs/AGENT_PROTOCOL.md`: the operating protocol.
- `docs/DECISIONS.md`: project decisions.
- `.agents/skills/`: the `resume`, `handoff`, `bootstrap`, `start-task`, `review`, and `accept` procedures, and any `project-*` skills.
