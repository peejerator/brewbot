# Engine spike: headless random games on Java Forge

Date: 2026-12-02. Task: `TASK.md` (engine spike, AC-1 to AC-10). Decisions: D-001 (Java Forge), D-002 (submodule pin).

Question: can brewbot play complete headless games on a pinned Java Forge, reproducibly, without crashes, and at what cost per game and per copy of a game? What interface does each candidate engine offer, and when would a Rust backend be worth building?

## Setup

| Item | Value |
|---|---|
| Engine | upstream `Card-Forge/forge` at `f6a508a01a341f906ca986c2f4fdbcce11440533` (2026-12-02), Forge version `2.0.17-SNAPSHOT`, no local patches |
| Hardware | Raspberry Pi 5 Model B Rev 1.1: 4 × Cortex-A76 at up to 2.4 GHz, 15 GB RAM, aarch64, Linux 6.18 |
| JDK | Eclipse Temurin 17.0.21+9 (OpenJDK 64-Bit Server VM), default G1 GC, default max heap (about 4 GB) |
| JVM flags | `-XX:+DisableExplicitGC` (Forge's `Match.startGame` calls `System.gc()` after every game) |
| Build | Maven 3.9.9; `scripts/setup-forge.sh` then `mvn -f engine-spike/pom.xml package` |
| Decks | `decks/modern/mono-red-burn.dck` (deck A), `decks/modern/mono-green-stompy.dck` (deck B), 60 cards each, no sideboard |
| Players | `RandomController` for both players (below) |
| Turn cap | 100: a game still running when turn 101 begins is a timeout |

Program: `engine-spike/` (`brewbot.spike.Main`). Game `i` of a batch uses seed `--seed + i`. Before each game the worker thread seeds Forge's `MyRandom` (thread-local in Forge) with the game seed; each player's RNG is seeded from the game seed through a fixed mix function (`Main.playerSeed`). Deck A is always player 0; the starting player is a random choice.

Startup (JVM plus Forge's card database, about 34,000 card scripts, and the two decks) takes about 12 s and is excluded from every throughput figure below.

## The random player

`RandomController` extends Forge's `PlayerControllerAi`. Each decision it overrides picks uniformly at random with the player's own seeded `java.util.Random`. Every decision it does not override is made by Forge's AI. Those are the fallbacks.

Random decisions:

- Priority (`chooseSpellAbilityToPlay`): the options are every non-mana spell, activated ability, and land play that passes Forge's own `canPlay`, restriction, condition, cost-payability, and targetability checks (alternative costs such as Fireblast's count as separate options), plus "pass". One option is picked uniformly.
- Targets: after the spell moves to the stack, for each targeting part, a target count uniform between the minimum and maximum, then uniformly chosen legal targets (`playChosenSpellAbility`, `chooseTargetsFor`).
- Mulligans: keep or mulligan with probability 1/2 each, keeping without a choice once the whole hand would go. The cards put on the bottom are a uniform subset of the required size.
- Starting player: uniform.
- Attacks: each creature that can attack independently picks "no attack" or one of its legal defenders, uniformly. The whole declaration is redrawn if Forge rejects it, up to 10 times.
- Blocks: each creature that can block picks "no block" or one attacker it can legally block, uniformly. Redrawn if Forge rejects it, up to 10 times.
- Effect choices: yes/no and optional-trigger confirmations (1/2 each); single choices (uniform, with "none" when optional); subsets (size uniform in the allowed range, then a uniform subset); modes; numbers (uniform when the range is 20 wide or less); colours; scry and surveil (each card independently top or bottom/graveyard, piles in random order); library and graveyard ordering (uniform permutation); discards; cards to reveal; zone-change choices; optional costs (uniform subset).

`java -jar engine-spike/target/engine-spike.jar --list-fallbacks` prints both lists. The program builds them by reflection, so they cannot drift from the code.

### Fallbacks: decisions made by Forge's AI

Fallbacks inside overridden methods (counted at run time and printed as `fallback-uses`; **zero uses** in every run reported here):

- `declareAttackers`: no legal random attack in 10 draws.
- `declareBlockers`: no legal random block in 10 draws.
- `chooseNumber`: the range is wider than 20 values.
- `chooseColor`: no colour offered.

Fallbacks outside the `PlayerController` interface:

- Paying costs. Mana payment (which lands to tap) and non-mana costs (Fireblast's sacrifice of two Mountains, for example) go through Forge's AI payment code (`ComputerUtilMana`, `AiCostDecision`) when a spell is cast via `ComputerUtil.handlePlayingSpellAbility`.
- Deciding whether a cost can be paid when building the priority options. This is a check, not a choice, but it uses Forge's AI predictor `ComputerUtilCost.canPayCost`. It sometimes says yes when payment then fails: four times in the single-threaded 100-game run, Vines of Vastwood and Blossoming Defense were offered, chosen, and the cast abandoned because no green source could pay (Forge logs `AI failed to play ...`). The cast is rolled back and the game continues. In effect, a few "pass" decisions are counted as plays.

`PlayerController` methods not overridden (Forge's AI decides). Most never arise with these two decks:

```
announceRequirements(SpellAbility, int, int, String)
applyManaToCost(ManaCostBeingPaid, SpellAbility, String, ManaConversionMatrix, boolean)
assignCombatDamage(Card, CardCollectionView, CardCollectionView, int, GameEntity, boolean)
autoPassCancel()
awaitNextInput()
cancelAwaitNextInput()
chooseCardName(SpellAbility, List, String)
chooseCardName(SpellAbility, Predicate, String, String)
chooseCardToKeepStickers(CardCollectionView)
chooseCardsForConvokeOrImprovise(SpellAbility, ManaCost, CardCollectionView, boolean, boolean, Integer)
chooseCardsForCost(CardCollectionView, SpellAbility, CostPartWithList, int, boolean, String)
chooseCardsForEffectMultiple(Map, SpellAbility, String, boolean)
chooseCardsForSplice(SpellAbility, List)
chooseCardsForZoneChange(ZoneType, List, SpellAbility, CardCollection, int, int, DelayedReveal, String, Player)
chooseCardsPile(SpellAbility, CardCollectionView, CardCollectionView, String)
chooseCardsToDelve(int, CardCollection)
chooseCardsToDiscardUnlessType(int, CardCollectionView, String[], SpellAbility)
chooseCardsYouWonToAddToDeck(List)
chooseColorAllowColorless(String, Card, ColorSet)
chooseColors(String, SpellAbility, int, int, ColorSet)
chooseContraptionsToCrank(List)
chooseCounterType(List, SpellAbility, String, Map)
chooseDiceToReroll(List)
chooseFlipResult(SpellAbility, Player, boolean)
chooseKeywordForPump(List, SpellAbility, String, Card)
chooseManaFromPool(List)
chooseNewTargetsFor(SpellAbility, Predicate, boolean)
chooseNumberForCostReduction(SpellAbility, int, int)
chooseNumberForKeywordCost(SpellAbility, Cost, KeywordInterface, String, int)
choosePDRollToIgnore(List)
choosePermanentsToDestroy(SpellAbility, int, int, CardCollectionView, String)
choosePermanentsToSacrifice(SpellAbility, int, int, CardCollectionView, String)
choosePlayerToAssistPayment(FCollectionView, SpellAbility, String, int)
chooseProtectionType(SpellAbility, List)
chooseRollSwapValue(List, Integer, int, int)
chooseRollToIgnore(List)
chooseRollToModify(List)
chooseRollToSwap(List)
chooseSaToActivateFromOpeningHand(List)
chooseSector(Card, String, List)
chooseSingleCardFace(SpellAbility, List, String)
chooseSingleCardFace(SpellAbility, String, Predicate, String)
chooseSingleCardState(SpellAbility, List, String, Map)
chooseSingleReplacementEffect(List)
chooseSingleStaticAbility(List)
chooseSomeType(String, SpellAbility, Collection, boolean)
chooseSprocket(Card, List)
chooseStartingHand(List)
chooseSticker(List, Card, SpellAbility, boolean)
chooseStickerNamePosition(Sticker, Card)
chooseTarget(SpellAbility, List)
confirmBidAction(SpellAbility, PlayerActionConfirmMode, String, int, Player)
confirmPayment(CostPart, String, SpellAbility)
confirmReplacementEffect(ReplacementEffect, SpellAbility, GameEntity, String)
confirmStaticApplication(Card, PlayerActionConfirmMode, String, String)
divideShield(Card, Map, int)
enlistAttackers(List)
exertAttackers(List)
getAbilityToPlay(Card, List, ITriggerEvent)
getCostDecisionMaker(Player, SpellAbility, boolean, String)
helpPayForAssistSpell(ManaCostBeingPaid, SpellAbility, int, int)
notifyOfValue(SpellAbility, GameObject, String)
orderAndPlaySimultaneousSa(List)
orderAttackers(Card, CardCollection)
orderBlocker(Card, Card, CardCollection)
orderBlockers(Card, CardCollection)
orderCosts(List)
orderSimultaneousSa(List)
payCombatCost(Card, Cost, SpellAbility, String)
payCostDuringRoll(Cost, SpellAbility)
payCostToPreventEffect(Cost, SpellAbility, boolean, FCollectionView)
payManaCost(ManaCost, CostPartMana, SpellAbility, String, ManaConversionMatrix, boolean)
playSaFromPlayEffect(SpellAbility)
playSpellAbilityNoStack(SpellAbility, boolean)
playTrigger(Card, WrappedAbility, boolean)
reveal(CardCollectionView, ZoneType, Player, String, boolean)
reveal(List, ZoneType, PlayerView, String, boolean)
revealAISkipCards(String, Map)
revealAnte(String, Multimap)
revealUnsupported(Map)
sideboard(Deck, GameType, String)
specifyManaCombo(SpellAbility, ColorSet, int, boolean)
vote(SpellAbility, String, List, ListMultimap, Player, boolean)
```

Calls to these are not counted. The ones these decks can reach, judged from the cards and not measured: `payManaCost` (all mana payment), `getCostDecisionMaker` (non-mana costs), `assignCombatDamage` and `orderBlockers` (damage among multiple blockers), `playTrigger` and `orderAndPlaySimultaneousSa` (putting triggered abilities on the stack, including their targets; these decks have few targeted triggers), `playSaFromPlayEffect` (casting Rift Bolt when it comes off suspend), and `announceRequirements` (X values; neither deck has X spells). The rest are notifications (`reveal`, `notifyOfValue`, `autoPassCancel`) or mechanics absent from these decks.

## Results

### One game (AC-4)

```
$ java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar \
    --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 1
game=0 seed=1 result=A winner=Mono-Red Burn turns=10 life=12,0 ms=5244
```

A first game in a fresh JVM takes 2 to 9 s because the JIT has not compiled anything yet. With `--max-turns 5`, the same seeds end as `result=timeout`. That checks the cap: a cap of 100 behaves the same way at turn 101.

### Determinism (AC-5)

`scripts/determinism-check.sh 1` plays seeds 1 to 10, one game per JVM, twice each, and compares winner, turn count, and final life totals. All 10 seeds matched:

```
SAME  game=0 seed=1 result=A winner=Mono-Red Burn turns=10 life=12,0
SAME  game=0 seed=2 result=B winner=Mono-Green Stompy turns=16 life=-6,18
SAME  game=0 seed=3 result=A winner=Mono-Red Burn turns=18 life=11,0
SAME  game=0 seed=4 result=B winner=Mono-Green Stompy turns=12 life=-2,13
SAME  game=0 seed=5 result=B winner=Mono-Green Stompy turns=13 life=-2,20
SAME  game=0 seed=6 result=A winner=Mono-Red Burn turns=17 life=14,-4
SAME  game=0 seed=7 result=A winner=Mono-Red Burn turns=10 life=1,-1
SAME  game=0 seed=8 result=B winner=Mono-Green Stompy turns=11 life=-3,11
SAME  game=0 seed=9 result=A winner=Mono-Red Burn turns=12 life=9,-4
SAME  game=0 seed=10 result=B winner=Mono-Green Stompy turns=14 life=0,20
determinism: PASS (10 seeds)
```

No patch to Forge was needed. Seeding `MyRandom` and the players' RNGs is enough for single-threaded games.

Further checks, beyond AC-5:

- **Single-threaded batches are reproducible.** A game's result does not depend on the games played before it in the same JVM. For example, seed 1010 gives the same result as game 10 of a batch starting at seed 1000 and as a single game in a fresh JVM. Four separate JVMs each playing 25 of the 100 seeds in parallel reproduced the single-threaded 100-game run exactly.
- **Multi-threaded batches are not reproducible.** With `--threads 4` in one JVM, 8 of 100 games in one run and 6 in another ended differently from the single-threaded run with the same seeds: different turn counts or life totals (game 1093 lasted 24 turns single-threaded and 33 with 4 threads), the same winner in every case so far. Separate JVMs under the same CPU load reproduced exactly, so the cause is not timing or load. It is state shared between concurrent games inside one JVM. The shared state is not identified yet. Candidates seen in Forge: unsynchronized static caches such as `Card.cp2card`, and the non-atomic static `Game.maxId` counter, whose ids key AI bookkeeping (`AITimeoutTracker`, `SimAudit`). Until that is fixed, reproducible parallel runs need one JVM per worker.

### Stability and throughput (AC-6, AC-7)

100 games, seeds 1000 to 1099, same JVM flags:

| Run | Wins A (Burn) | Wins B (Stompy) | Timeouts | Crashes | Mean turns | Total | First 10 games | Remaining 90 games |
|---|---|---|---|---|---|---|---|---|
| 1 thread | 20 | 80 | 0 | 0 | 17.2 | 0.836 games/s (119.7 s) | 0.388 games/s (25.8 s) | 0.958 games/s (93.9 s) |
| 4 threads, one JVM | 20 | 80 | 0 | 0 | 17.4 | 0.974 games/s (102.7 s) | 0.397 games/s (25.2 s) | 1.162 games/s (77.5 s) |
| 4 JVMs × 25 games, 1 thread each (earlier build, same game code) | 20 | 80 | 0 | 0 | 17.2 | about 0.55 games/s combined (each 0.14 games/s) | n/a | n/a |

The 1- and 4-thread rows are the final runs on the final code. An earlier run of each, before the turn-cap fix (which only affects games that reach the cap; none did), gave identical single-threaded game results and 0.930 and 1.066 games/s after the first 10 games. Throughput varies by about 5 to 10% between runs.

No run had an uncaught exception, JVM crash, or fallback use. "First 10" is the time until 10 games had completed, measured from the end of startup. The longest game took 33 turns.

**Why 4 threads barely beat 1:** a "single-threaded" run already uses about 2.2 cores. Per-thread CPU time over the first 75 s of a 1-thread run (60-game batch) was:

| Thread | CPU time |
|---|---|
| game worker | 50.8 s |
| C2 JIT compiler | 47.0 s |
| main (startup) | 9.7 s |
| C1 JIT compiler | 8.4 s |
| G1 GC (all threads) | about 5 s |

Forge is a large code base, and on this CPU the C2 compiler is still compiling heavily after a minute of play. Throughput is still rising at the end of a 100-game run: 0.39 games/s over the first 10 games, 0.96 over the next 90. With 4 game threads, the JIT competes with the games for the same 4 cores. With 4 JVMs, each JVM compiles the same code separately, which is why that configuration was slowest. The steady-state rate after JIT warm-up has not been measured. A longer run (thousands of games) is needed for that.

### Cloning a game mid-way (AC-8)

`--clone-bench` plays random games (seeds from 2000) and, at about one priority decision in 15 from turn 3 on (at most 10 per game), copies the live `Game` with Forge's `GameCopier` (`new GameCopier(game).withStack(true).makeCopy()`, which includes the stack). It then plays the first 20 copies on to the end with fresh random players.

| Run | Samples | Failures | Source games | Mean | Median | p90 | Max | Copies played to the end |
|---|---|---|---|---|---|---|---|---|
| `--samples 200 --playouts 20` (seed 2000, final code) | 200 | 0 | 21 | 31.1 ms | 18.8 ms | 66.4 ms | 283 ms | 20 of 20 finished, 0 crashes, 0 timeouts |
| `--samples 1000 --playouts 50` (seed 3000, earlier build) | 1000 | 0 | 101 | 15.6 ms | 11.3 ms | 25.6 ms | 243 ms | 50 of 50 finished, 0 crashes, 0 timeouts |

So a mid-game `Game` can be copied, and the copies can be played to a finish. The cost is about 11 ms per copy once the JIT is warm, compared with about 1 s for a whole random game. Copying is cheap relative to playing a game out.

Limitation: `GameCopier` copies the game state, not the decision in progress. A copy has no priority holder. To play it on, the program gives priority to the player whose turn it is, and the copy's current step then ends without anyone acting (Forge's loop advances to the next step). A search player needs a copy that resumes at exactly the decision being searched. Forge's `PhaseHandler` has no public way to re-enter the loop with priority already given. Forge's own simulation AI works around this with `devAdvanceToPhase` and its own stack resolution. This is the main gap between Forge and a "clone, then apply action" interface (next section).

## Interface question (AC-9)

brewbot's search players want four operations: get state, list legal actions, apply an action, clone.

| Operation | Forge (pinned commit) | Manabrew Rust engine (`8a41796`) |
|---|---|---|
| Get state | Yes: the live, mutable `Game` (and per-player `GameView`). No immutable snapshot type; `GameSnapshot` and `GameState` (a text dump used by dev mode and puzzles) exist. | Yes: `GameState`. |
| Legal actions | No API. Priority actions can be listed with AI helper code (`ComputerUtilAbility.getAvailableCards`, `getSpellAbilities`, then `canPlay` and `ComputerUtilCost.canPayCost`), as this spike does; cost payability is predicted, not exact. Every other decision (targets, attackers, blockers, modes, costs and so on) arrives as one of about 110 abstract `PlayerController` callbacks, each with its own option shape. | No API. Callback-driven: the `PlayerAgent` trait has about 90 decision methods. |
| Apply action | No. `PhaseHandler.mainGameLoop` drives the game and calls the controllers. An outside caller can only answer inside a callback. | No. `GameLoop` drives the game and calls the agents. |
| Clone | Yes: `GameCopier.makeCopy()` (about 11 ms warm, measured above) and `GameSnapshot`. Copies the state, not a paused decision. | Partly: `GameState` is `Clone`, `GameLoop` is not, so a game paused inside the loop cannot be cloned together with its continuation. |

Neither engine has the step API. Both need control inverted, from "the engine calls the player" to "the caller asks for options and submits one".

**Manabrew's `forge-harness` (read only, AGPL, not a dependency).** `forge.harness.common.ActionSpace` (about 1,000 lines) provides **legal actions for priority decisions only**. `getPossibleActions(player, includeManaAbilities, ...)` lists playable spells, abilities, and land plays, much like this spike's `legalPlays`, with extra care over cost payability (`canPayCost`, `canPayManaCostFromCurrentSources`) and stable labels for actions. It does **not** apply actions. That is done by `host.ManaBrewInteractiveSession` and `host.ManaBrewInteractiveController` (about 3,800 and 3,000 lines). The session runs Forge's game loop on its own thread. At each decision the controller publishes a prompt and blocks on a `LinkedBlockingQueue` until `ManaBrewEngineAdapter.submitAction` delivers the answer. So the harness gets "apply action" by parking the game thread, decision type by decision type. Its rewind and undo use Forge's `GameSnapshot`, not `GameCopier`. It is a working proof that the inversion can be done over Forge, and a good reference for the action labels and the payability checks. It does not solve cloning a game together with its pending decision, because the continuation lives on a parked thread's stack.

### Adapter specification (language-neutral)

The adapter brewbot's players will program against. "Decision" means any point where the rules require a player choice: priority, targets, attackers, blockers, modes, numbers, card choices, ordering, payments the player controls, mulligans.

- `state(g) -> State`: a read-only view of game `g`. It includes the zones, life totals, the stack, the turn, phase and step, and the **pending decision**: which player decides, what kind of decision it is, and its parameters. A game that has ended reports its outcome (winner or draw, reason, turn count) and has no pending decision. Hidden information is present in full; a view for one player (for determinization) is a separate call.
- `legal_actions(g) -> [Action]`: the finite, non-empty list of legal answers to the pending decision, in a deterministic order. Each action is a value that can be compared, serialized, and logged, and is valid only for this decision. Choices with large or combinatorial spaces are split into a sequence of small decisions, so every list stays enumerable. For example, a subset becomes "add a card or stop", and a number becomes its digits or a bounded range. "Pass priority" is an action.
- `apply(g, a) -> ()`: applies the legal action `a` to the pending decision and advances the game until the next decision of any player, or the end of the game. It is deterministic given the state, `a`, and the game's RNG state, which belongs to the game. It is an error if `a` is not in `legal_actions(g)`.
- `clone(g) -> g'`: an independent copy that includes the pending decision and the RNG state. `legal_actions(g')` equals `legal_actions(g)`, and applying the same actions to both gives the same results. Changing `g'` never changes `g`.

Required properties: games are fully reproducible from a seed plus the action sequence. Games in one process are independent of each other, including when run concurrently. Every game ends, by a turn cap if necessary, with the cap reported as a timeout.

On Forge, the likely implementation is a game thread per game, parked at each decision as `forge-harness` does. `clone` is then the hard operation. Either (a) copy with `GameCopier` and re-enter the copy's loop at the pending decision, which needs a way to start the loop with priority already given (a small Forge patch or a re-entry helper), or (b) record actions and replay from the start (exact, but cost grows with game length). Measuring (a) against (b) is the first adapter task.

## When to consider a Rust backend

**Games needed to evaluate one deck change.** The optimizer compares a deck with a one-change variant, playing both against the same opponents. To detect a win-rate difference Δ near 50% with a two-sided test at 5% significance and 80% power, each arm needs n ≈ (1.96 + 0.84)² × 2 × 0.25 / Δ² games:

| Smallest difference to detect | Games per arm | Games per evaluation (both arms) |
|---|---|---|
| 5 percentage points | about 1,570 | about 3,100 |
| 3 percentage points | about 4,360 | about 8,700 |
| 2 percentage points | about 9,800 | about 19,600 |

Paired seeds (common random numbers) can reduce this, but with random or sampling players the games diverge quickly, so the table is the planning figure. Take Δ = 5 points, a typical one-card change: **about 3,100 games per evaluation**.

**Required throughput.** Target: 100 candidate changes per overnight run (12 h = 43,200 s). That is about 310,000 games, or **about 7.2 games/s**, for random-vs-random games. Search players multiply the cost of each game. A player that copies the game and plays k random rollouts at each of its d decisions costs about d × k × (clone + rollout) per game. With the measured 11 ms copies and roughly 0.5 s rollouts (half of a 1 s game), d = 30 and k = 20 give about 300 s per game, which is about 300 times a random game.

**Measured throughput.** 0.96 games/s single-threaded and 1.16 games/s with 4 threads (after the first 10 games, not yet at JIT steady state) on a Raspberry Pi 5. For random-vs-random games, that is **about 6 to 8 times short** of the 7.2 games/s target on this machine. For Monte Carlo players, any engine is short by orders of magnitude at these settings. Search budgets, not engine speed alone, will decide feasibility there.

**When a Rust backend would be justified.** Only if all of these hold:

1. After JIT warm-up, on the hardware brewbot will actually run on, profiling shows most of the per-game time is in the rules engine itself (state changes, effect resolution, static abilities). Time in the AI helper code used for legal-action listing, in the game log, or in avoidable overhead such as Forge's per-priority `stashGameState` and `copyLastState` does not count.
2. In-process parallelism has been fixed (concurrent games reproducible), or replaced by one JVM per core, and the throughput still misses the target.
3. The shortfall is large: more than about 5 times after steps 1 and 2. A port costs far more than tuning, and has to cover the cards brewbot needs.

**Follow-up step.** Throughput falls short, so the next step is a measurement, not a port:

- Run 2,000 or more games on the target machine (and on a desktop x86 machine for comparison), long enough to reach JIT steady state.
- Profile with Java Flight Recorder.
- Split game time into engine, legal-action listing, AI-helper payment, and logging.
- Find and fix the state shared between concurrent games.

Reopen the Rust question with those numbers (a new decision entry superseding or extending D-001).

## Changes to Forge (AC-10)

None. `git -C vendor/forge status` and `git -C vendor/forge diff` are empty against `f6a508a01a341f906ca986c2f4fdbcce11440533`. The build writes `target/` and `.flattened-pom.xml` files inside `vendor/forge`, which Forge's own `.gitignore` ignores. Determinism needed no patch, so there are no decisions entries for patches.

## Reproducing

```sh
scripts/setup-forge.sh
mvn -B -q -f engine-spike/pom.xml package
scripts/determinism-check.sh 1                                   # AC-5
J="java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck"
$J --seed 1000 --games 100 --threads 1 --quiet                   # AC-6, AC-7
$J --seed 1000 --games 100 --threads 4 --quiet                   # AC-7
$J --seed 2000 --clone-bench --samples 200 --playouts 20         # AC-8
```

When the Forge pin moves (D-002), rerun these and record the new engine commit next to the new figures.
