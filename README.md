# brewbot

A Magic: The Gathering deck optimizer that simulates games on the Manabrew engine with a Monte Carlo search AI.

## Architecture

- **Engine adapter** (Rust): a narrow interface over the [Manabrew](https://github.com/witchesofthehill/manabrew) rules engine to get game state, list legal actions, apply an action, and clone state.
- **AI players** (Rust): agents that choose actions through the adapter, from random-legal-action baselines to Monte Carlo search.
- **Simulation runner** (Rust): plays seeded, reproducible batches of headless games between decklists and writes the results as Parquet.
- **Evaluation** (Python, DuckDB over Parquet): win rates, confidence intervals, and matchup analysis from the simulation output.
- **Deck optimizer** (Python): proposes decklist changes, schedules simulations to test them, and keeps the changes that the evaluation supports.

## Stack

- Rust for the engine adapter, AI players, and simulation runner.
- Python with DuckDB over Parquet for evaluation and analysis.

## License

brewbot is licensed under the GNU Affero General Public License, version 3 or later (AGPL-3.0-or-later). The full text is in [`LICENSE`](LICENSE). Manabrew is AGPL-3.0-or-later and vendors Forge under GPL-3.0-or-later, so this project uses the AGPL.

## Contributing

Instructions for people and AI agents working on this project are in [`AGENTS.md`](AGENTS.md).
