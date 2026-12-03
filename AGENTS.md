# brewbot

Project instructions for AI agents. Keep this file under about 150 lines; move reusable or conditional detail into `docs/` and cite it here.

## Project

Name: `brewbot`

A Magic: The Gathering deck optimizer that simulates games on the Java Forge rules engine with a Monte Carlo search AI.

License: AGPL-3.0-or-later (`LICENSE`). Forge (`vendor/forge`) is GPL-3.0-or-later, which the AGPL is compatible with.

Architecture (engine choice: D-001 in `docs/DECISIONS.md`):

- Engine adapter (Java): narrow interface over Forge: get state, legal actions, apply action, clone. Specified in `docs/research/engine-spike.md`; not built yet.
- AI players (Java): choose actions through the adapter, from random baselines to Monte Carlo search.
- Simulation runner (Java): seeded, reproducible headless game batches; writes results as Parquet.
- Evaluation (Python): DuckDB over the Parquet output; win rates, confidence intervals, matchups.
- Deck optimizer (Python): proposes decklist changes and keeps those the evaluation supports.

Stack: Java 17 and Maven for the adapter, players, and runner; Python with DuckDB over Parquet for analysis. A Rust backend is a possible later decision, only on measurements (see the research doc).

Layout: `vendor/forge` (Forge, git submodule pinned per D-002), `engine-spike/` (Maven module: headless random-player games and measurements), `decks/` (Forge `.dck` decklists), `scripts/` (shell and standard-library Python tools), `tests/` (Python `unittest`), `runs/` (event files, git-ignored), `docs/research/measurements.csv` (recorded measurements).

## Agent protocol

At the start of every session, read and follow `docs/AGENT_PROTOCOL.md`.

## Commands

Run from the repository root.

- Setup (once per clone, and after moving the Forge pin): `git submodule update --init --depth 1 vendor/forge` then `scripts/setup-forge.sh` (installs Forge's `forge-core`, `forge-game`, `forge-ai`, `forge-gui` into `~/.m2`; a few minutes).
- Build: `mvn -B -q -f engine-spike/pom.xml package` (produces `engine-spike/target/engine-spike.jar` with its dependencies in `engine-spike/target/lib/`).
- Run one game: `java -XX:+DisableExplicitGC -XX:-UsePerfData -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 1`. Add `--games N --threads N` for batches, `--clone-bench` for the clone measurement, `--list-fallbacks` for the decisions left to Forge's AI, `--help` for all options.
- Events: add `--events runs/<run-id>` (and optionally `--label NAME`) to write run, game, and per-turn events as JSON Lines, one new file per JVM (`<label>.jsonl`, else `seed<N>-pid<PID>.jsonl`). Off by default; stdout is the same either way. Format: `EventLog.java`; overhead: `docs/research/observability.md`.
- Serve the live run views and project status page: `scripts/serve.py`. It listens only on the Pi's Tailscale address (`tailscale ip -4`), port 8000; without `tailscale` it falls back to `127.0.0.1` and says so. `--host`/`--port` override; all interfaces only with `--host 0.0.0.0`. No login: tailnet ACLs are the access control. Never use `tailscale serve`.
- Record a finished run's throughput: `scripts/record-measurement.py runs/<run-id>` appends to `docs/research/measurements.csv` (refuses unfinished runs; `--dry-run` prints instead). Run it only when asked.
- Unit tests: `python3 -m unittest discover tests` (standard library only, a few seconds).
- Determinism test: `scripts/determinism-check.sh` (10 seeds, two JVMs each, about 6 minutes; compares `game=` lines and per-turn event streams, writes `runs/determinism-<time>/`).
- Lint and format: none configured.

## Environment

- JDK 17 (tested with Temurin 17.0.21) and Maven 3.9+ (tested with 3.9.9). Installing them needs the user (sudo); agents record checks that need a missing toolchain as `NOT RUN`.
- Forge is pinned by the `vendor/forge` submodule commit (D-002); Maven resolves Forge from `~/.m2`, filled by `scripts/setup-forge.sh` from that commit. Third-party versions are pinned by Forge's POMs; there is no lockfile.
- Network access is needed for the submodule clone and the first Maven build (Maven Central).
- Forge loads its card database at startup (about 12 s here) and creates `~/.forge/` and `~/.cache/forge/` on first run.
- Measured on a Raspberry Pi 5 (aarch64, 4 cores, 15 GB RAM); timings elsewhere differ.
- Reproducibility: single-threaded runs are reproducible from `--seed`; `--threads` > 1 in one JVM is not (shared state between concurrent games, see `docs/research/engine-spike.md`). For reproducible parallel runs, use one JVM per worker.
- No CI is configured. Remote agents without the JDK, Maven, or network access cannot build or run anything here.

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
