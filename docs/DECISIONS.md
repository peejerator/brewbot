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

## D-003: Patch Forge's shared static state for concurrent games, as patch files applied by the setup script

Date: 2026-12-05
Status: Accepted

### Decision

brewbot carries two patches to Forge so that games running on concurrent threads in one JVM are independent and `--threads N` reproduces single-threaded results.

`patches/forge/0001-thread-safe-id-counters.patch` (`forge-game`):

- `Trigger`: the id counter becomes per thread (`ThreadLocal`). `Trigger.resetIDs()`, which `Match.prepareAllZones` calls at every game start, now resets only the calling thread's counter. Before, it reset one global counter to 50000, so a game starting on one thread rewound the trigger ids of games running on other threads.
- `Game`, `SpellAbility`, `SpellAbilityStackInstance`, `ReplacementEffect`, `StaticAbility`: the static `maxId` counters become `AtomicInteger` (they were incremented with a plain `++maxId`, which loses updates and repeats ids under concurrency). `CombatView`'s negative id counter likewise.
- `Card.cp2card` (the cache behind `Card.getCardForUi`) becomes a synchronized map (it was a plain `HashMap` written from game threads).

`patches/forge/0002-per-thread-ai-cache.patch` (`forge-ai`): `AiCache`, a static memo cache of AI computations whose entries hold the game's players and the game itself, becomes per thread (`ThreadLocal`), and `AiCache.clear()` clears only the calling thread's cache. Forge's AI clears it at each of its own priority decisions; brewbot's random player replaces that method, so nothing cleared it: it kept every finished game reachable (an `OutOfMemoryError` after about 600 games in one JVM with the default heap) and was shared by concurrent games. The runner (`Main.playOne`) now clears the worker thread's cache at the start of each game, which is safe only because the cache is per thread.

The evidence (which change makes `--threads 4` match `--threads 1`, and the leak) is in `docs/research/throughput.md`. A single-threaded game gets the same ids as before, and the cache gives it the same values (an entry from an earlier game could match only on the deck objects shared by all games, whose statistics are recomputed to the same value), so single-threaded results do not change (checked against unpatched Forge over seeds 1000-1099).

Mechanism: each patch is a plain `git diff` of the submodule's working tree. `scripts/setup-forge.sh`, after checking out the pinned commit (D-002, unchanged at `f6a508a01a341f906ca986c2f4fdbcce11440533`), applies every `patches/forge/*.patch` in name order with `git apply` in place, skips a patch that is already applied (`git apply --reverse --check`), fails naming the patch when one does not apply, and then checks that the submodule's changes are exactly the patches (pinned commit plus the patches, built in a scratch index, against the working tree; untracked files not ignored by Forge also fail) before installing Forge into `~/.m2`. The patches are not committed inside the submodule, so `git status` in the superproject shows `modified:   vendor/forge (modified content)` (short form ` m vendor/forge`). That line is expected and stays visible: no `ignore = dirty` in `.gitmodules`. `git submodule status` still shows the pinned commit.

When the pin moves (D-002, step 2), each patch is regenerated against the new commit (`git -C vendor/forge diff -- <its files> > patches/forge/<name>.patch` after resolving it) or dropped if upstream has fixed the problem, and the 1- and 4-thread comparison in `throughput.md` is rerun.

### Rationale

- Concurrent games in one JVM are the cheapest parallelism (one card database, one JIT warm-up), and the optimizer needs reproducible results. Without the patches, 7 and 8 of 100 games differed between `--threads 4` and `--threads 1`.
- Runs of thousands of games in one JVM, which the optimizer needs, were impossible with the cache leak.
- The changes are small (nine files, about 35 lines), mechanical, and keep single-threaded behaviour identical, so the patch is easy to review and to carry forward when the pin moves.
- A patch file in the superproject keeps brewbot's changes reviewable in brewbot's own history, keeps the pin an upstream commit, and needs no fork to host.

### Alternatives considered

- One JVM per worker (the earlier workaround): reproducible without a patch, but every JVM loads the card database and compiles Forge separately; it is measured against the patched `--threads 4` in `throughput.md`.
- Commit the change inside the submodule (a brewbot commit on top of the pin): the pin would name a commit that exists in no public repository, so a fresh clone could not fetch it without a hosted fork.
- A hosted fork of Forge with the change: another repository to maintain and keep in step with upstream, for a 35-line change.
- For the cache only, no Forge patch: clearing the global `AiCache` from the runner. With concurrent games, one game's clear would empty the cache of the others in the middle of their decisions, which makes results depend on timing.
- Per-game id counters (held by `Game`): the cleanest model, but the constructors of these objects do not always have a game, so the change would be far larger.
- Running each game in its own class loader: isolates all statics, but loads Forge (and its card database) once per worker, which is the cost one JVM per worker already has.
- Submitting the fix upstream: worth doing, but brewbot cannot wait on it, and the pin would still need moving.

### Supersedes

None. D-002 stays in force; its step 2 (re-apply patches when moving the pin) now applies.

## D-004: Enforce Java and Python style with pinned formatters and default Python lint

Date: 2026-12-09
Status: Accepted

### Decision

Format brewbot's Java with Palantir Java Format 2.103.0 through the Spotless Maven plugin 3.12.0, and Python with ruff 0.17.6 (`ruff format` and `ruff check` with only its default E4, E7, E9, and F rules). Use 4-space indents and a 120-column target; formatters may retain longer strings and comments. Python targets 3.11 or later. The formatter versions are written out in `engine-spike/pom.xml` and `ruff.toml`; upgrades are deliberate and get a separate reformat commit.

Install ruff with `uv tool install ruff==0.17.6`. From the repository root, `scripts/format.sh` applies automatic lint fixes and formatting; `scripts/format.sh --check` checks without changing sources and fails on formatting differences or lint findings. Spotless's check runs in Maven's validate phase, so `mvn -B -q -f engine-spike/pom.xml package` also enforces Java formatting. `mvn -f engine-spike/pom.xml spotless:apply` applies Java formatting alone. An agent without ruff records its check as `NOT RUN`.

Scope is Java under `engine-spike/src/` and Python under `scripts/`, `tests/`, and `docs/mockups/src/`. Exclude `vendor/forge`, template-managed files, and generated HTML. Shell scripts are not formatted. Reformat commits contain only formatter and automatic lint output; manual lint fixes are separate. Record reformat commits in `.git-blame-ignore-revs` and enable it locally with `git config blame.ignoreRevsFile .git-blame-ignore-revs`.

### Rationale

Real formatters make the documented style repeatable, including continuation indentation, without maintaining a custom checker. Pinning versions gives the same output on each machine, including the aarch64 Linux target with JDK 17. Default lint rules catch basic Python errors without introducing a broader style policy. A separate reformat commit preserves useful blame history and makes behavior-preservation checks easier to assess.

### Alternatives considered

- Guidelines only: no tooling to install, but inconsistent output and recurring manual style review.
- A standard-library style check: no dependency, but maintaining a partial formatter or checker would duplicate established tools and handle continuation indentation poorly.

### Supersedes

None.
