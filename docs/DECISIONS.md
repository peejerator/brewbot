# Decisions

<!--
Append-only log of project decisions. Each entry has this format:

    ## D-001: Short title

    Date: YYYY-MM-DD
    Status: Accepted

    ### Decision

    ### Rationale

    ### Alternatives considered

    ### Supersedes

    None

IDs are monotonic and never reused. Status is one of:

- Proposed: under discussion, not yet in force;
- Accepted: in force;
- Superseded: replaced by a later entry.

Accepted entries are never silently rewritten. To change a decision, add a new
entry that names the one it replaces under ### Supersedes (for example D-001).
-->

## D-001: Use Java Forge as the game engine instead of Manabrew's Rust engine

Date: 2026-12-02
Status: Accepted

### Decision

brewbot simulates games on upstream Forge (`Card-Forge/forge`, Java, GPL-3.0-or-later) instead of Manabrew's Rust engine. The engine adapter, AI players, and simulation runner are written in Java 17 and built with Maven; evaluation and the deck optimizer stay in Python with DuckDB over Parquet. brewbot stays AGPL-3.0-or-later, which is compatible with Forge's GPL-3.0-or-later.

A Rust backend remains an option for later. Porting Forge to Rust, or adopting a Rust engine, is a separate decision to be taken only on measurements; `docs/research/engine-spike.md` states which measurements would justify it.

### Rationale

- Manabrew retired its Rust engine from gameplay in commit `1b12fa00` (2026-11-25) and now plays on Java Forge, so the Rust engine is no longer the maintained rules engine behind Manabrew.
- Forge has the broadest card coverage of the open engines and is actively maintained.
- Forge already plays complete headless games (its `SimulateMatch` mode) and can copy a live game (`GameCopier`), which a Monte Carlo search needs.
- Neither engine has a step API (list legal actions, apply one); both ask per-player controllers for decisions. Choosing Forge does not cost an API that the Rust engine had.

### Alternatives considered

- Manabrew's Rust engine: its `GameState` is `Clone`, but it is retired from Manabrew's gameplay, has narrower card coverage, and is callback-driven too (`PlayerAgent`, about 90 decision methods).
- Port Forge to Rust now: large and premature before measuring Forge's throughput.
- Manabrew's fork of Forge: tied to Manabrew's application changes; upstream is the source of card fixes.

### Supersedes

None

## D-002: Vendor Forge as a shallow git submodule pinned to a commit

Date: 2026-12-02
Status: Accepted

### Decision

Forge is vendored as a git submodule at `vendor/forge`, declared with `shallow = true` in `.gitmodules`, pinned to an exact upstream commit (initially `f6a508a01a341f906ca986c2f4fdbcce11440533`). `scripts/setup-forge.sh` initialises it at depth 1 and installs the needed Forge modules (`forge-core`, `forge-game`, `forge-ai`, `forge-gui`) into `~/.m2`, where the `engine-spike` Maven module finds them. Upstream is not tracked automatically.

Moving the pin, done deliberately (to pick up rules fixes or new cards):

1. In `vendor/forge`, fetch the new commit (`git fetch --depth 1 origin <sha>`) and check it out; review the upstream changes since the old pin. Then stage the new pointer in the superproject (`git add vendor/forge`): until it is staged and committed, a later `git submodule update` silently moves the submodule back to the old pin.
2. If brewbot carries patches to Forge, re-apply them and update their decisions entries.
3. Run `scripts/setup-forge.sh`, rebuild, and run the baseline: `scripts/determinism-check.sh` and the 100-game runs (1 and 4 threads) from `docs/research/engine-spike.md`.
4. Record the new Forge commit alongside the baseline results (in the research doc or the results that cite it), and compare with the previous baseline. Results from different engine commits are not pooled without saying so.
5. Commit the submodule pointer change on its own, with the old and new commits in the message.

### Rationale

- The superproject records the exact engine commit, so every result can name the engine it came from and a fresh clone reproduces it.
- A depth-1 fetch keeps the clone to one commit of a large repository (about 600 MB checked out) instead of its full history. `shallow = true` records that intent, but Git honours it only when the pinned commit is the tip of the remote branch: tested 2026-12-02, `git clone --recurse-submodules` of a non-tip pin fetched about 1.3 GB of history, while `git submodule update --init --depth 1 vendor/forge` fetched exactly the pinned commit. The setup script and the documented commands therefore use the explicit `--depth 1`.
- Patches, if ever needed, live in the submodule's working tree and show up in `git -C vendor/forge diff`, which keeps them auditable.

### Alternatives considered

- A fetch script that downloads a tarball or clones at a recorded commit: no submodule commands for contributors, but the pin lives in a script rather than in Git's own tree, `git status` cannot show drift or local patches, and the script must reimplement verification. Rejected for weaker traceability.
- Tracking upstream automatically: rules changes would silently move results between runs.
- Consuming Forge from a Maven repository: Forge publishes to no public repository (its `distributionManagement` points to a local path).

### Supersedes

None
