# Engine adapter over Forge: design, listing speed, clones

Date: 2026-12-10. Task: `TASK.md` (engine adapter, AC-1 to AC-11). Decisions: D-001 (Forge), D-002 (pin), D-003 (concurrency patches), D-005 (listing memo patch), D-006 (clone method). Builds on the adapter specification in `engine-spike.md` and the profile in `throughput.md`.

## Summary

- **The adapter exists**: four Maven modules (`adapter-api`, `adapter-forge`, `players`, `runner`) behind one root `pom.xml`. `adapter-api` is the specification's four operations (`state`, `legalActions`, `apply`, `clone`) as a Java interface with record value types; `players` (a random player) depends on it alone, so the compiler keeps players off Forge.
- **Each game runs on a thread of its own**, parked inside the Forge callback at each decision; the caller's thread and the game's thread take turns. That inverts Forge's control flow and keeps the per-thread Forge state (random generator, AI cache, trigger ids) of each game apart.
- **Listing is exact and much cheaper**: the adapter's priority listing returns exactly the spike's set of actions (0 differing states of 9,386 over 25 seeds, and of 682,534 in the wider checks) at 18.2% of steady-state game-thread time, against the spike's 42.6%.
- **Throughput**: 1.43 games/s single-threaded and 3.12 games/s with 4 threads over the last 1,000 of 2,000 games (spike: 1.16 and 2.23).
- **Reproducible and cloneable**: same results with 1 and 4 threads, across JVMs, and when a game is replayed from its seed and actions. Cloning by replay is exact and the default. Cloning by copy (Forge's `GameCopier`) is faster but only approximate: exact in every check of Burn against Stompy, wrong in some copies with other decks (D-006).
- **Checked beyond Burn against Stompy**: all 36 pairings of eight decks, six of them built from awkward mechanics ("Wider checks" below).

## Design

### Modules

| Module | Package | Depends on | Contents |
|---|---|---|---|
| `adapter-api` | `brewbot.adapter` | nothing (TestNG for tests) | `Engine`, `Game`, `GameSpec`, `Deck`; values `State`, `PlayerView`, `CardView`, `StackItem`, `Decision`, `DecisionKind`, `Action`, `ActionKind`, `Outcome`, `TurnSummary`, `CloneMethod` |
| `adapter-forge` | `brewbot.adapter.forge` | `adapter-api`, Forge (`forge-gui` and what it pulls in) | `ForgeEngine`, `ForgeGame`, `AdapterController`, `FallbackCountingController`, `PriorityListing`, `Copies`, `StateReader`, `TurnRecorder`, `ListingCheck` |
| `players` | `brewbot.players` | `adapter-api` only | `Player`, `RandomPlayer` |
| `runner` | `brewbot.runner` | `adapter-forge`, `players` | `Main` (batches, events, checks), `EventLog`, `ReplayCheck`, `CloneCheck` |

`mvn dependency:tree -pl adapter-api,players` shows no Forge artifact at any scope (only TestNG, at test scope). `engine-spike/` is untouched and still builds with its own command.

### The interface

- `Engine.newGame(GameSpec)` returns a `Game` paused at its first decision. `GameSpec` holds the two decks, the seed, the turn cap and an optional per-turn listener (used for events).
- `Game.state()` is a `State` record: turn, phase or step, active player, each player (life, counters, mana pool, lands played, and the cards of every zone in Forge's order, library from the top), the stack (top first, with targets), and either the pending `Decision` (deciding player, `DecisionKind`, source card, prompt, min and max, named options, the steps already taken in a stepwise choice) or the `Outcome` (winner or -1, Forge's reason or `TurnCap`, turns, timeout flag, error for a crash). Hidden information is present in full. States are records all the way down, so two states compare with `equals`.
- `Game.legalActions()` lists `Action` values: kind, an int (card id, player index, number or option index) and a label (for a play, the card's name and the ability's description). Actions are comparable, serializable (`toString`/`Action.parse`), and returned sorted, so the order is deterministic and independent of Forge's internal order. Card ids are Forge's, stable within a game and equal across its clones and replays.
- `Game.apply(Action)` rejects an action not in the list (`IllegalArgumentException`), then hands it to the game thread and returns at the next decision or the end.
- `Game.clone()` / `clone(CloneMethod)`: below. `Game.history()` lists every action applied since the start; `decision()` and `isOver()` give the pending decision and the end without building the whole state. `close()` releases the game's thread.

### Control flow

`ForgeGame` starts a daemon thread per game (`game-N`) that creates the Forge match and runs `Match.startGame`, which drives the game through its main loop. Each decision arrives as a callback of `AdapterController` (the player's controller), which builds the decision and its sorted legal actions, publishes them, and parks the game thread (a short spin, then `LockSupport.park`). `apply` writes the answer and unparks it. Every hand-over is a volatile write, so the paused game may be read from the caller's thread (`state()` is built there, lazily). A decision with a single legal action is not asked: the game continues without pausing (a replay decides it the same way, so it is not recorded in the history).

Before the game starts, its thread installs the game's own `java.util.Random` (seeded from the game seed) as Forge's `MyRandom` (thread-local, and inheritable, so it must be set), clears its AI cache, and remembers its trigger-id counter (per thread with patch 0001). Games therefore share no mutable Forge state, whatever thread drives them.

### Decisions

The adapter exposes the decisions the engine spike's random player made (`RandomController.randomMethods()` at the base commit lists 28 callbacks); `playChosenSpellAbility` carries out the priority decision (its targets and optional costs are decisions of their own), so there are 27 `DecisionKind`s:

| Kind | Forge callback | Asked as |
|---|---|---|
| `PRIORITY` | `chooseSpellAbilityToPlay` | `PASS` or `PLAY` (card id, label) |
| `TARGETS` | `chooseTargetsFor`, and the targets of a play | one target per step (`CARD`/`PLAYER`, or `OPTION` for a spell on the stack, counted from the top and named in the decision's options), `DONE` once the minimum is reached |
| `STARTING_PLAYER` | `chooseStartingPlayer` | `PLAYER` |
| `MULLIGAN` | `mulliganKeepHand` | `YES` keep, `NO` mulligan |
| `MULLIGAN_BOTTOM` | `tuckCardsViaMulligan` | one card per step |
| `ATTACKERS` | `declareAttackers` | per creature that can attack: a defender or `NO` |
| `BLOCKERS` | `declareBlockers` | per creature that can block: an attacker or `NO` |
| `CONFIRM_ACTION` | `confirmAction` | `YES`/`NO` |
| `BINARY` | `chooseBinary` (both) | `YES`/`NO` |
| `CONFIRM_TRIGGER` | `confirmTrigger` (optional triggers only) | `YES`/`NO` |
| `CARDS_FOR_EFFECT` | `chooseCardsForEffect` | one card per step, `DONE` once the minimum is reached |
| `ENTITY_FOR_EFFECT` | `chooseSingleEntityForEffect` | `CARD`/`PLAYER`, `DONE` (none) if optional |
| `ENTITIES_FOR_EFFECT` | `chooseEntitiesForEffect` | one per step, `DONE` once the minimum is reached |
| `SPELLS_FOR_EFFECT` | `chooseSpellAbilitiesForEffect` | `OPTION` per step, exactly the number asked |
| `SPELL_FOR_EFFECT` | `chooseSingleSpellForEffect` | `OPTION` |
| `MODES` | `chooseModeForAbility` | `OPTION` per step, `DONE` once the minimum is reached |
| `NUMBER` | `chooseNumber` (all three), and the division of an amount among targets (one number per target, at least 1 each, the last target gets the rest) | `NUMBER`; a range wider than 32 is first narrowed by `RANGE` steps of at most 32 sub-ranges |
| `COLOR` | `chooseColor` | `OPTION` (W, U, B, R, G as offered) |
| `SCRY`, `SURVEIL` | `arrangeForScry`, `arrangeForSurveil` | per card `YES` (top) or `NO`; then the order of each pile, one card per step |
| `PUT_ON_TOP` | `willPutCardOnTop` | `YES`/`NO` |
| `ORDER_CARDS` | `orderMoveToZoneList` | the next card, one per step |
| `DISCARD` | `chooseCardsToDiscardFrom` | one card per step, `DONE` once the minimum is reached |
| `DISCARD_TO_HAND_SIZE` | `chooseCardsToDiscardToMaximumHandSize` | one card per step |
| `REVEAL_FROM_HAND` | `chooseCardsToRevealFromHand` | one card per step, `DONE` once the minimum is reached |
| `ZONE_CHANGE_CARD` | `chooseSingleCardForZoneChange` | `CARD`, `DONE` (none) if optional |
| `OPTIONAL_COSTS` | `chooseOptionalCosts`, and the optional costs of a play | `OPTION` per step (only costs that keep the play payable), `DONE` |

Every other abstract `PlayerController` callback (83 at the pin) is left to Forge's AI through `FallbackCountingController`, which counts each call. The class is generated from `PlayerController`'s declarations (each override counts, then calls `super`); `FallbackCoverageTest` fails if a pin move adds a callback that is neither a decision nor counted. `runner --list-fallbacks` lists both sets; every run prints `fallback-uses:` and writes it into `run_end`. In a 2,000-game run of Burn against Stompy, the callbacks used were (calls in seeds 1000 to 2999): `payManaCost` 121,258, `autoPassCancel` 66,916, `playSpellAbilityNoStack` 20,476, `orderSimultaneousSa` and `orderAndPlaySimultaneousSa` 14,723 each, `assignCombatDamage` 7,683, `reveal` 5,541, `chooseCounterType` 4,465, `revealUnsupported` 4,000, `awaitNextInput` 2,000, `playTrigger` 1,983, `chooseSingleReplacementEffect` 1,567, `getAbilityToPlay` and `playSaFromPlayEffect` 668 each. Several of these are notifications or carry out a choice already made, not choices.

### Deviations from the specification

- **Mana payment is automatic** (task decision 4): Forge's AI pays every cost (`ComputerUtil.handlePlayingSpellAbility`, `payManaCost`); the player chooses only what to play, its targets and optional costs.
- **Callbacks outside the 27 kinds fall back to Forge's AI** (task decision 3), counted as above: among them combat damage assignment, ordering of simultaneous triggers, counter types, replacement-effect choices.
- **Payability is predicted, not exact**: a play is listed when `ComputerUtilCost.canPayCost` predicts it can be paid, as in the spike. Rarely the AI's payment then fails (seen with Vines of Vastwood and Blossoming Defense in Stompy: Forge prints "AI failed to play"); Forge returns the card where it was and the player has priority again.
- **Attackers and blockers are declared creature by creature.** A declaration that is illegal as a whole (an unmet attack requirement, for example) is replaced by Forge's AI declaration, counted as `declareAttackers: chosen attack not legal as a whole` (or blockers).
- **Decisions with one legal action are not asked**, mandatory triggers are put on the stack without asking, and a mulligan with nothing left to mulligan to is a keep (as in the spike).
- **Optional costs are chosen after the play** (`OPTIONAL_COSTS`), not while listing as the spike's player did; only costs that keep the play payable are offered.
- **No per-player view** (out of scope).
- **`clone()` replays; copies are approximate** (D-006). `clone(CloneMethod.COPY)` works only at some priority decisions and may differ from the original. The task planned copy as the default at priority decisions.
- **Some planeswalker abilities are missing from the list.** `ComputerUtilCost.canPayCost` refuses an ability that would use a planeswalker's last loyalty if the opponent has no creatures, as in the spike. Otherwise it flips a coin; during a listing the adapter fixes that coin to "allowed" and leaves the game's random state untouched, so listing never changes a game.
- **The AI cache is cleared at each priority decision** (task decision 8), as Forge's own AI does; the spike never cleared it within a game.

## Priority listing (AC-4, AC-5)

`PriorityListing.list` computes the same set as the spike's `RandomController.legalPlays`, which is kept unchanged as `PriorityListing.reference`. The spike's listing built every ability of every available card with `Card.getAllPossibleAbilities`, whose filter checks each ability with `canPlay(true)` and, failing that, `isPossible()`; then it checked every survivor again with `canPlay()`, then payability. The adapter's listing does less, each step exact:

1. **No double filter.** `canPlay()` implies `canPlay(true)`, so an ability the first filter drops fails `canPlay()` later anyway. The filter matters only for abilities with alternative costs (spectacle, suspend, "you may cast" effects such as Light Up the Stage's): there the spike kept the alternative-cost versions that pass it when the base ability does not, and those yield one more listed variant. The adapter applies the filter to exactly those abilities.
2. **No mana abilities.** The listing excludes them at the end; the spike paid for their checks first (tapping checks of every land, each scanning every card for replacement effects).
3. **No LKI copy for spells that cannot be cast from where they are.** For a spell of a card the player does not control (the opponent's top library card, for example), Forge's `canPlay()` first makes a last-known-information copy of the card, then fails the zone check. The adapter skips the ability when the zone check must fail: no "may play" option, no additional activation zone, no alternate host, the card outside its restriction zone.
4. **Alternative costs computed once** per ability, not twice.
5. **Targets before payability**: `isFullyTargetable` (cheap) before `canPayCost` (expensive); both are pure predicates.
6. **Listing memo (patch 0003, D-005)**: the grouping of the player's mana sources (recomputed by every payability check) and two scans of every static ability in the game (made by every alternative-cost check) are computed once per listing, within a memo the listing scopes and that is emptied whenever static abilities are applied again.

**Equivalence** (`runner --check-listing`: at every priority decision both listings run on the same state and are compared as multisets of (card id, label)): seeds 1 to 25, 25 games, **9,386 priority states, 1,748 plays listed by the reference, 0 differing states**. During development the check found 28 differing states, all with Light Up the Stage: the alternative-cost case of step 1, which is why step 1 keeps the filter there. The reference has side effects (it sets the activating player of every mana ability, and asks the controller for optional costs, answered with none), so checked games differ from unchecked ones; the comparison is within each state.

**Profile** (AC-5): 2,000 games, seed 1000, one thread, no events; the window starts 750 s into the 1,444.2 s recording, about the last 1,000 games. **Listing is 18.2%** (limit 21.3%, half the spike's 42.6%). `scripts/jfr-breakdown.py runs/profile-adapter-20261210-final/threads1.jfr --from 750`:

```
window: 694.2 s, from 750 s after the recording's start
execution samples on game threads (pool-*, game-*): 17571; no truncated stacks; deepest stack 68 frames

| Category | Samples | Share |
|---|---|---|
| engine (Forge rules code) | 10857 | 61.8% |
| legal-action listing | 3195 | 18.2% |
| AI payment | 913 | 5.2% |
| logging | 51 | 0.3% |
| state stash and copy | 2523 | 14.4% |
| other | 32 | 0.2% |
```

- The whole recording gives the same share (18.2% of 36,610 samples).
- The script was extended for the adapter: it counts `game-*` threads, and samples under `PriorityListing.list` as listing. Nothing of the listing hides elsewhere: over the whole recording of an earlier profile (`runs/profile-adapter-20261209-2340/`, listing 18.7%), one sample lies in the priority callback but outside `list` (labels, sorting), and the runner's own threads have 3 samples in the window.
- The other shares grew because the total shrank. The profiled run's rate (1.399 games/s overall) is close to the unprofiled one (1.405).

## Clones (AC-8, D-006)

`CloneMethod.REPLAY` starts a new game (new thread) from the seed with the history as a script, applied without pausing, each action checked to be legal. `CloneMethod.COPY` copies the paused game with Forge's `GameCopier` on a new game thread and resumes it at the priority decision (`Copies`): the copy gets the phase handler's priority state and scalar fields by reflection, the players' scalar fields, the counters of cards off the battlefield, the original's random state (`java.util.Random` is serializable) and its trigger-id counter, and is unmarked as an AI simulation. Copy is offered only where the copier leaves out nothing that is present: empty stack, no pending phase, state-based-action or card commands, no delayed triggers, no extra turns or phases. `AUTO` (the default, also `clone()`) always replays: a copy is approximate even where it is offered.

The copy-against-replay check on Burn against Stompy found the gaps this rule excludes: a copied prowess boost never wore off (the copier leaves out "until end of turn" commands), and a suspended Rift Bolt lost its time counters (the copier copies counters only on the battlefield; the adapter now copies them).

**Check** (`runner --check-clone`, seeds 1 to 40, at most 10 sampled decisions per game, priority decisions with probability 1/10 and others 1/4): at each sampled decision, a replay clone and, where allowed, a copy clone must show the original's state and legal actions; the replay clone plays to the end with random actions and the copy follows with the same actions, compared at every step; the original must then be unchanged; then the first 20 of those actions are applied to the original, compared with the replay clone step by step. Result: 145 decisions from 40 games (40 `PRIORITY`, 40 `STARTING_PLAYER`, 34 `ATTACKERS`, 14 `TARGETS`, 11 `BLOCKERS`, 6 of four other kinds), 145 replay clones, 31 copy clones, 4,207 steps compared, **0 differences**, 0 crashes (`runs/adapter-checks-20261210-final/clone.txt`). 31 of the 40 sampled priority decisions (78%) could be copied.

**Costs** (same run, wall-clock time of `clone()` until the clone is paused at the decision):

| Method | Clones | Mean | Median | 90th percentile | Max |
|---|---|---|---|---|---|
| Copy | 31 | 23.4 ms | 17.1 ms | 34.7 ms | 108.8 ms |
| Replay | 145 | 390.3 ms | 346.7 ms | 812.8 ms | 2,252.4 ms |

The two rows cover different decisions (replay was timed at all 145, including the 40 at the very start of a game), and 31 copies are a small sample. The replay figures include JIT warm-up.

## Wider checks: all pairings of eight decks

Burn against Stompy reaches few of Forge's mechanics. `decks/checks/` holds six decks that are not meant to win, each collecting mechanics likely to break listing, replay or copying: artifacts and named choices, blink and auras, clones and control changes, flashback and storm, card layouts with morph and extra turns, threaten effects with extra combats and cascade. `scripts/check-pairings.sh` runs a check on every pairing of these and the two Modern decks, mirrors included (36).

| Check (final build) | Games | Compared | Differences |
|---|---|---|---|
| Listing against the spike's (`runs/pairs-listing-20261210/`) | 1,440 | 682,534 priority states, 177,018 plays | **0** |
| Replay from seed and actions (`runs/pairs-replay-20261210/`) | 1,080 | 119,166 states | **0** |
| Replay clones (`runs/pairs-clone-20261210/`) | 720 | 3,538 decisions; 121,217 steps (replay clones and copies) | **0** |
| Copy clones (same run) | 720 | 717 copies | **38**, in 15 pairings |
| 1 thread against 4 (`runs/pairs-threads{1,4}-20261210/`) | 432 | `game=` lines | **0** |

No game crashed or reached the turn cap. An earlier survey that sampled only copyable decisions (`runs/pairs-clone-b/`, 877 copies) had 48 differences and 11 crashes of the check, in 14 pairings.

Earlier runs of these checks found three faults, since fixed, that Burn against Stompy never showed:

- An amount divided among targets (Electrolyze, Arc Lightning) was never divided, which crashed the game. It is now asked as `NUMBER` decisions.
- Spells that target a spell on the stack were listed, but the spell was never offered as a target. It is now an `OPTION`.
- Forge's coin flip for a planeswalker's last loyalty made 4 of 8,147 listings differ, and listing could change the game's random state. See the deviations above.

These checks show that replay, listing and threads agree on the states reached by random players with these decks. They do not prove it for every card. The listing check compares with the spike's listing, so an action both leave out goes unnoticed.

## Reproducibility (AC-7)

- `runner --seed 1000 --games 100`: `--threads 1` against `--threads 4`, twice: 0 of 100 `game=` lines differ in either run (`runs/adapter-checks-20261210-final/`; 29 Burn wins, 71 Stompy, mean 16.0 turns).
- `scripts/determinism-check.sh --runner` (seeds 1 to 10, two JVMs each, `game=` lines and per-turn event streams): PASS (`runs/determinism-runner-20261210-094549/`).
- `runner --seed 1 --games 25 --check-replay` (each finished game replayed from its seed and recorded actions, every state compared): 25 games, 2,160 states, 0 differing.
- The two 2,000-game runs below: all 2,000 `game_end` events agree between 1 and 4 threads (seed, result, turns, life totals), timings excluded.

## Throughput (AC-6)

2,000 games, seeds 1000 to 2999, events recorded, not profiled; rates as defined in `throughput.md`. The spike's rows are that document's runs (a) and (c).

| Run | Wins A (Burn) | Wins B (Stompy) | Timeouts | Crashes | Mean turns | Overall | Last 1,000 games |
|---|---|---|---|---|---|---|---|
| Adapter, 1 thread (`throughput-adapter-threads1-20261210-final`) | 402 | 1,598 | 0 | 0 | 16.7 | 1.405 games/s | **1.430 games/s** |
| Adapter, 4 threads (`throughput-adapter-threads4-20261210-final`) | 402 | 1,598 | 0 | 0 | 16.7 | 2.888 games/s | **3.119 games/s** |
| Spike, 1 thread | 409 | 1,591 | 0 | 0 | 16.9 | 1.124 games/s | 1.157 games/s |
| Spike, 4 threads | 409 | 1,591 | 0 | 0 | 16.9 | 2.085 games/s | 2.231 games/s |

| Games/s per block | 1-250 | 251-500 | 501-750 | 751-1,000 | 1,001-1,250 | 1,251-1,500 | 1,501-1,750 | 1,751-2,000 |
|---|---|---|---|---|---|---|---|---|
| 1 thread | 1.238 | 1.392 | 1.439 | 1.481 | 1.464 | 1.393 | 1.444 | 1.421 |
| 4 threads | 2.015 | 2.864 | 3.058 | 3.168 | 3.136 | 3.056 | 3.118 | 3.170 |

The steady state is 24% above the spike with one thread and 40% with four. The same runs on the previous evening's build (same games) gave 1.455 and 2.927 games/s, so differences of several percent between runs are noise. The adapter's games are not the spike's games: decisions are asked in other steps, so the same seed plays out differently. Win counts and game lengths are close, so the rates are comparable. These figures are not in `measurements.csv` (rows are added only when the user asks).

## Events (AC-10)

`--events DIR [--label NAME]` writes the engine spike's JSON Lines format (`run_start`, `game_start`, `turn`, `game_end`, `run_end`, same fields). Per-turn snapshots come from the adapter (`GameSpec.turnListener`, `TurnRecorder`: the spike's `GameRecorder` logic). Checked on the runs of 2026-12-09 (`*-20261209-2340`; the event code has not changed since): every event type has exactly the spike's fields; `runevents.py compare` works on runner files; and the run list, batch, game and determinism views of `scripts/serve.py` (unchanged) show the runner's directories in Chromium without page errors.

## Setup

As `throughput.md`, except: Forge `f6a508a01a341f906ca986c2f4fdbcce11440533` with patches 0001, 0002 (D-003) and 0003 (D-005); runner `runner/target/runner.jar`. The machine was **not entirely idle** during the long runs: two background services, `ovis-server` and `herdr`, used about 16% and 4% of a core between the runs (`runs/adapter-checks-20261210-final/load.txt`). The runs of `throughput.md` had nothing else running, so this handicaps the adapter, if anything. All figures are from the final build unless a run of 2026-12-09 is named.

## Reproducing

From the repository root, on the Pi 5:

```sh
scripts/setup-forge.sh && mvn -B -q package
J="java -XX:+DisableExplicitGC -XX:-UsePerfData -jar runner/target/runner.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck"
$J --list-fallbacks
$J --seed 1 --games 25 --check-listing --quiet          # AC-4
$J --seed 1 --games 25 --check-replay --quiet           # AC-7
$J --seed 1 --games 40 --check-clone --samples 10       # AC-8, clone costs
# Wider checks, all 36 pairings: about 1, 1.3, 2 and 2 x 0.5 hours. The clone check exits 1 because copies differ.
scripts/check-pairings.sh runs/pairs-listing-<stamp> --seed 101 --games 40 --check-listing --quiet
scripts/check-pairings.sh runs/pairs-replay-<stamp> --seed 201 --games 30 --check-replay --quiet
scripts/check-pairings.sh runs/pairs-clone-<stamp> --seed 301 --games 20 --samples 10 --check-clone --quiet
for t in 1 4; do THREADS=$t scripts/check-pairings.sh runs/pairs-threads$t-<stamp> --seed 401 --games 12; done
scripts/determinism-check.sh --runner                   # AC-7
norm() { grep '^game=' "$1" | sed 's/ ms=[0-9]*//'; }   # AC-7: 1 against 4 threads
$J --seed 1000 --games 100 --threads 1 > t1.txt; $J --seed 1000 --games 100 --threads 4 > t4a.txt
$J --seed 1000 --games 100 --threads 4 > t4b.txt
diff <(norm t1.txt) <(norm t4a.txt) && diff <(norm t1.txt) <(norm t4b.txt) && echo same
# AC-6: the long runs, one after the other, nothing else running
$J --seed 1000 --games 2000 --threads 1 --quiet --events runs/throughput-adapter-threads1-<stamp> --label threads1
$J --seed 1000 --games 2000 --threads 4 --quiet --events runs/throughput-adapter-threads4-<stamp> --label threads4
scripts/record-measurement.py runs/throughput-adapter-threads1-<stamp> --summary
# AC-5: the profile (no events), then the breakdown (game-* threads are counted by default)
mkdir -p runs/profile-adapter-<stamp>
java -XX:+DisableExplicitGC -XX:-UsePerfData -XX:FlightRecorderOptions:stackdepth=2048 \
  -XX:StartFlightRecording=settings=profile,jdk.ExecutionSample#period=20ms,jdk.Compilation#threshold=0ms,filename=runs/profile-adapter-<stamp>/threads1.jfr \
  -jar runner/target/runner.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck \
  --seed 1000 --games 2000 --threads 1 --quiet > runs/profile-adapter-<stamp>/stdout.txt
scripts/jfr-breakdown.py runs/profile-adapter-<stamp>/threads1.jfr --from 750
```

The runs of this document used `<stamp>` = `20261210-final` (the wider checks `20261210`). When the Forge pin moves (D-002), rerun all of this.
