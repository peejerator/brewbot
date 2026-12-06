# brewbot

A Magic: The Gathering deck optimizer that simulates games on the [Forge](https://github.com/Card-Forge/forge) rules engine with a Monte Carlo search AI.

## Architecture

- **Engine adapter** (Java): a narrow interface over the Forge rules engine to get game state, list legal actions, apply an action, and clone state.
- **AI players** (Java): agents that choose actions through the adapter, from random-legal-action baselines to Monte Carlo search.
- **Simulation runner** (Java): plays seeded, reproducible batches of headless games between decklists and writes the results as Parquet.
- **Evaluation** (Python, DuckDB over Parquet): win rates, confidence intervals, and matchup analysis from the simulation output.
- **Deck optimizer** (Python): proposes decklist changes, schedules simulations to test them, and keeps the changes that the evaluation supports.

## Stack

- Java 17 and Maven for the engine adapter, AI players, and simulation runner, on Forge vendored as a git submodule at `vendor/forge` and pinned to a specific commit.
- Python with DuckDB over Parquet for evaluation and analysis.

The project moved from Manabrew's Rust engine to Java Forge after Manabrew itself did; the reasons are in [`docs/DECISIONS.md`](docs/DECISIONS.md) (D-001). The engine spike's measurements are in [`docs/research/engine-spike.md`](docs/research/engine-spike.md).

## Getting started

Requires JDK 17, Maven 3.9+, and network access for the first build. Fetch the submodule with `git submodule update --init --depth 1 vendor/forge` (the setup script does this) rather than `git clone --recurse-submodules`: when the pin is not the tip of Forge's branch, the latter downloads about 1.3 GB of history. The setup script applies brewbot's Forge patches (`patches/forge/`, D-003) to the submodule's working tree, so `git status` then shows `vendor/forge (modified content)`; that is expected.

```sh
git clone <repository-url> brewbot && cd brewbot
scripts/setup-forge.sh                       # fetches vendor/forge at the pinned commit (depth 1), applies patches/forge/, installs it into ~/.m2
mvn -B -q -f engine-spike/pom.xml package    # builds engine-spike/target/engine-spike.jar
java -XX:+DisableExplicitGC -XX:-UsePerfData -jar engine-spike/target/engine-spike.jar \
  --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 1
```

## License

brewbot is licensed under the GNU Affero General Public License, version 3 or later (AGPL-3.0-or-later). The full text is in [`LICENSE`](LICENSE). Forge, vendored at `vendor/forge`, is GPL-3.0-or-later, which the AGPL is compatible with.

## Contributing

Instructions for people and AI agents working on this project are in [`AGENTS.md`](AGENTS.md).
