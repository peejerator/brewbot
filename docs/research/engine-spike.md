# Engine spike: headless random games on Java Forge

Date: 2026-12-02. Task: `TASK.md` (engine spike, AC-1 to AC-10). Decisions: D-001 (Java Forge), D-002 (submodule pin).

Question: can brewbot play complete headless games on a pinned Java Forge, reproducibly, without crashes, and at what cost per game and per copy of a game? What interface does each candidate engine offer, and when would a Rust backend be worth building?

## Setup

| Item | Value |
|---|---|
| Engine | upstream `Card-Forge/forge` at `f6a508a01a341f906ca986c2f4fdbcce11440533` (2026-12-02), Forge version `2.0.17-SNAPSHOT`, no local patches at the time (since 2026-12-05 brewbot applies two patches, D-003) |
| Hardware | Raspberry Pi 5 Model B Rev 1.1: 4 × Cortex-A76 at up to 2.4 GHz, 15 GB RAM, aarch64, Linux 6.18 |
| JDK | Eclipse Temurin 17.0.21+9 (OpenJDK 64-Bit Server VM), default G1 GC, default max heap (about 4 GB) |
| JVM flags | `-XX:+DisableExplicitGC` (Forge's `Match.startGame` calls `System.gc()` after every game) |
| Build | Maven 3.9.9; `scripts/setup-forge.sh` then `mvn -f engine-spike/pom.xml package` |
| Decks | `decks/modern/mono-red-burn.dck` (deck A), `decks/modern/mono-green-stompy.dck` (deck B), 60 cards each, no sideboard, both Modern-legal by the pinned Forge's own Modern format (`FModel.getFormats().getModern().isDeckLegal`) |
| Players | `RandomController` for both players (below) |
| Turn cap | 100: a game still running when turn 101 begins is a timeout |

Program: `engine-spike/` (`brewbot.spike.Main`). Game `i` of a batch uses seed `--seed + i`. Before each game the worker thread seeds Forge's `MyRandom` (thread-local in Forge) with the game seed; each player's RNG is seeded from the game seed through a fixed mix function (`Main.playerSeed`). Deck A is always player 0; the starting player is a random choice.

Startup (JVM plus Forge's card database, about 34,000 card scripts, and the two decks) takes about 12 s and is excluded from every throughput figure below.

## The random player

`RandomController` extends Forge's `PlayerControllerAi`. Each decision it overrides picks uniformly at random with the player's own seeded `java.util.Random`. Every decision it does not override is made by Forge's AI. Those are the fallbacks.

Random decisions:

- Priority (`chooseSpellAbilityToPlay`): the options are every non-mana spell, activated ability, and land play that passes Forge's own `canPlay`, restriction, condition, cost-payability, and targetability checks (alternative costs, such as Spectacle on Skewer the Critics or suspending Rift Bolt, count as separate options), plus "pass". One option is picked uniformly.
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

- Paying costs. Mana payment (which lands to tap) and non-mana costs (sacrifice, discard, or tap costs; the current decks have few) go through Forge's AI payment code (`ComputerUtilMana`, `AiCostDecision`) when a spell is cast via `ComputerUtil.handlePlayingSpellAbility`.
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
game=0 seed=1 result=B winner=Mono-Green Stompy turns=15 life=-4,7 ms=7252
```

A first game in a fresh JVM takes 2 to 9 s because the JIT has not compiled anything yet. With `--max-turns 5`, the same seeds end as `result=timeout`. That checks the cap: a cap of 100 behaves the same way at turn 101.

### Determinism (AC-5)

`scripts/determinism-check.sh 1` plays seeds 1 to 10, one game per JVM, twice each, and compares winner, turn count, and final life totals. All 10 seeds matched:

```
SAME  game=0 seed=1 result=B winner=Mono-Green Stompy turns=15 life=-4,7
SAME  game=0 seed=2 result=B winner=Mono-Green Stompy turns=22 life=0,5
SAME  game=0 seed=3 result=A winner=Mono-Red Burn turns=12 life=18,-1
SAME  game=0 seed=4 result=A winner=Mono-Red Burn turns=13 life=20,-1
SAME  game=0 seed=5 result=B winner=Mono-Green Stompy turns=11 life=-1,20
SAME  game=0 seed=6 result=A winner=Mono-Red Burn turns=16 life=18,-1
SAME  game=0 seed=7 result=B winner=Mono-Green Stompy turns=13 life=-1,10
SAME  game=0 seed=8 result=B winner=Mono-Green Stompy turns=11 life=0,14
SAME  game=0 seed=9 result=B winner=Mono-Green Stompy turns=17 life=-2,2
SAME  game=0 seed=10 result=B winner=Mono-Green Stompy turns=18 life=-4,8
determinism: PASS (10 seeds)
```

No patch to Forge was needed. Seeding `MyRandom` and the players' RNGs is enough for single-threaded games.

Since the observability task, the script also compares the full per-turn event streams of the two runs, and the runner can record events (`--events`). The event format, the comparison, and the measured overhead of recording events are in `observability.md`.

Further checks, beyond AC-5:

- **Single-threaded batches are reproducible.** A game's result does not depend on the games played before it in the same JVM. For example, seed 1010 gives the same result as game 10 of a batch starting at seed 1000 and as a single game in a fresh JVM. Four separate JVMs each playing 25 of the 100 seeds in parallel reproduced the single-threaded 100-game run exactly.
- **Multi-threaded batches were not reproducible on unpatched Forge** (fixed since: the cause was Forge's trigger-id counter, patched by D-003; `--threads 4` now reproduces `--threads 1`, evidence in `throughput.md`). With `--threads 4` in one JVM, games ended differently from the single-threaded run with the same seeds. Two runs on the current decks: in one, 10 of 100 games differed, all with the same winner but different turn counts or life totals (game 1042 lasted 13 turns single-threaded and 19 with 4 threads). In the other run the win split itself changed (22/78 against 21/79 single-threaded), so at least one game had a different winner. Runs with the earlier Burn list (with Fireblast) differed in 6 and 8 games. Separate JVMs under the same CPU load reproduced exactly, so the cause is not timing or load. It is state shared between concurrent games inside one JVM. At the time the shared state was not identified; the candidates named here (`Card.cp2card`, the non-atomic `Game.maxId`) turned out not to cause the differences. See `throughput.md`.

### Stability and throughput (AC-6, AC-7)

These are the spike's 100-game figures on unpatched Forge. Steady-state throughput over 2,000-game runs, and reproducible `--threads 4` runs on patched Forge, are in `throughput.md`, which supersedes the throughput and concurrency figures of this section.

100 games, seeds 1000 to 1099, same JVM flags:

| Run | Wins A (Burn) | Wins B (Stompy) | Timeouts | Crashes | Mean turns | Total | First 10 games | Remaining 90 games |
|---|---|---|---|---|---|---|---|---|
| 1 thread | 21 | 79 | 0 | 0 | 16.8 | 0.866 games/s (115.5 s) | 0.385 games/s (26.0 s) | 1.006 games/s (89.5 s) |
| 4 threads, one JVM | 22 | 78 | 0 | 0 | 17.0 | 1.050 games/s (95.3 s) | 0.416 games/s (24.0 s) | 1.263 games/s (71.3 s) |
| 4 JVMs × 25 games, 1 thread each | 21 | 79 | 0 | 0 | 16.8 | about 0.59 games/s combined (100 games in 170 s; each JVM 0.15 to 0.16 games/s) | n/a | n/a |

The 1- and 4-thread rows are the `--quiet` runs in Reproducing. A repeat of each without `--quiet` gave 0.995 and 1.242 games/s after the first 10 games, with the same 21/79 split single-threaded. Throughput varies by about 5 to 10% between runs.

All figures in this section and the next are for the current, Modern-legal decks. An earlier Burn list had 4 Fireblast instead of 4 Play with Fire. Fireblast is not legal in Modern, and the independent review caught it. That list gave similar figures: 20/80 wins and 0.96 and 1.16 games/s after the first 10 games. Those figures are superseded.

No run had an uncaught exception or JVM crash. The explicit fallback counters stayed at zero; inherited `PlayerController` callbacks and AI payment fallbacks are not counted. Each 100-game run logs four `AI failed to play` messages from Forge's AI mana payment (Blossoming Defense, Vines of Vastwood). The random player chose a spell that the payability check predicted it could pay for, the payment code then found no mana, and the spell was not cast. The game continues. These come from the unchanged Stompy list and appeared with the earlier Burn list too. "First 10" is the time until 10 games had completed, measured from the end of startup. The longest game took 38 turns.

**Why 4 threads barely beat 1** (in these 100-game runs; over 2,000 games, 4 threads reach 1.9 times one thread, `throughput.md`): a "single-threaded" run already uses about 2.2 cores. Per-thread CPU time over the first 75 s of a 1-thread run (60-game batch, earlier Burn list) was:

| Thread | CPU time |
|---|---|
| game worker | 50.8 s |
| C2 JIT compiler | 47.0 s |
| main (startup) | 9.7 s |
| C1 JIT compiler | 8.4 s |
| G1 GC (all threads) | about 5 s |

Forge is a large code base, and on this CPU the C2 compiler is still compiling heavily after a minute of play. Throughput is still rising at the end of a 100-game run: 0.39 games/s over the first 10 games, 1.0 over the next 90. With 4 game threads, the JIT competes with the games for the same 4 cores. With 4 JVMs, each JVM compiles the same code separately, which is why that configuration was slowest. The steady-state rate after JIT warm-up was measured later, over 2,000-game runs: see `throughput.md`, which supersedes the throughput and concurrency figures of this section.

### Cloning a game mid-way (AC-8)

`--clone-bench` plays random games (seeds from 2000) and, at about one priority decision in 15 from turn 3 on (at most 10 per game), copies the live `Game` with Forge's `GameCopier` (`new GameCopier(game).withStack(true).makeCopy()`, which includes the stack). It then plays the first 20 copies on to the end with fresh random players.

| Run | Samples | Failures | Source games | Mean | Median | p90 | Max | Copies played to the end |
|---|---|---|---|---|---|---|---|---|
| `--samples 200 --playouts 20` (seed 2000) | 200 | 0 | 20 | 30.2 ms | 20.7 ms | 54.1 ms | 284 ms | 20 of 20 finished, 0 crashes, 0 timeouts |
| `--samples 1000 --playouts 50` (seed 3000) | 1000 | 0 | 102 | 15.6 ms | 11.1 ms | 24.9 ms | 286 ms | 50 of 50 finished, 0 crashes, 0 timeouts |

So a mid-game `Game` can be copied, and the copies can be played to a finish. The cost is about 11 ms per copy once the JIT is warm, compared with about 1 s for a whole random game. Copying is cheap relative to playing a game out.

Limitation: `GameCopier` copies the game state, not the decision in progress. A copy has no priority holder. To play it on, `--clone-bench` gives priority to the player whose turn it is and calls `mainGameLoop`, so the copy's current step ends without anyone acting (Forge's loop advances to the next step). The playouts above measure that simpler continuation.

**Resuming a copy at an ordinary priority decision is possible with public methods.** An earlier version of this document said otherwise; that was wrong. `PhaseHandler.setPriority(p)` sets the priority holder, `PhaseHandler.onStackResolved()` sets the private `givePriorityToPlayer` flag, and `mainLoopStep()` then gives `p` priority in the copy's current turn and step before doing anything else. Probe (independent review of this spike, re-run by the implementer on the same pin): copy a game at a turn-3 priority decision, map the deciding player into the copy by id, call `setPriority`, `onStackResolved`, `mainLoopStep`. The first priority event in the copy names the same player, turn 3, and step (`UPKEEP`), and the copy then plays to the end. No Forge patch is needed for this case.

What this does not establish:

- `setPriority` also resets `pFirstPriority`, which Forge uses to detect that every player passed in succession. If the original decision came after another player had already passed, the copy's pass round restarts. An adapter has to set this correctly. It may need reflection or a small patch.
- Decisions other than priority (targets, attackers, blockers, modes, costs mid-payment) happen inside a call stack that `GameCopier` does not copy. Resuming a copy at one of those needs the copy to rebuild the point in that call stack, or a replay.
- The copy's RNG state: `GameCopier` copies no random state. Forge's `MyRandom` is per thread, not per game, and the copy's players get new controllers. So a copy and its original diverge at the next random event unless the adapter gives each game its own RNG and carries its state into the copy.

Forge's own simulation AI uses `devAdvanceToPhase` and its own stack resolution instead. Resuming at an arbitrary pending decision, with its RNG state, is the remaining gap between Forge and a "clone, then apply action" interface (next section).

## Interface question (AC-9)

brewbot's search players want four operations: get state, list legal actions, apply an action, clone.

| Operation | Forge (pinned commit) | Manabrew Rust engine (`8a41796`) |
|---|---|---|
| Get state | Yes: the live, mutable `Game` (and per-player `GameView`). No immutable snapshot type; `GameSnapshot` and `GameState` (a text dump used by dev mode and puzzles) exist. | Yes: `GameState`. |
| Legal actions | No API. Priority actions can be listed with AI helper code (`ComputerUtilAbility.getAvailableCards`, `getSpellAbilities`, then `canPlay` and `ComputerUtilCost.canPayCost`), as this spike does; cost payability is predicted, not exact. Every other decision (targets, attackers, blockers, modes, costs and so on) arrives as one of about 110 abstract `PlayerController` callbacks, each with its own option shape. | No API. Callback-driven: the `PlayerAgent` trait has about 90 decision methods. |
| Apply action | No. `PhaseHandler.mainGameLoop` drives the game and calls the controllers. An outside caller can only answer inside a callback. | No. `GameLoop` drives the game and calls the agents. |
| Clone | Yes: `GameCopier.makeCopy()` (about 11 ms warm, measured above) and `GameSnapshot`. Copies the state, not a paused decision; an ordinary priority decision can be resumed in the copy with public `PhaseHandler` methods (see the limitation above). | Partly: `GameState` is `Clone`, `GameLoop` is not, so a game paused inside the loop cannot be cloned together with its continuation. |

Neither engine has the step API. Both need control inverted, from "the engine calls the player" to "the caller asks for options and submits one".

**Manabrew's `forge-harness` (read only, AGPL, not a dependency).** `forge.harness.common.ActionSpace` (about 1,000 lines) provides **legal actions for priority decisions only**. `getPossibleActions(player, includeManaAbilities, ...)` lists playable spells, abilities, and land plays, much like this spike's `legalPlays`, with extra care over cost payability (`canPayCost`, `canPayManaCostFromCurrentSources`) and stable labels for actions. It does **not** apply actions. That is done by `host.ManaBrewInteractiveSession` and `host.ManaBrewInteractiveController` (about 3,800 and 3,000 lines). The session runs Forge's game loop on its own thread. At each decision the controller publishes a prompt and blocks on a `LinkedBlockingQueue` until `ManaBrewEngineAdapter.submitAction` delivers the answer. So the harness gets "apply action" by parking the game thread, decision type by decision type. Its rewind and undo use Forge's `GameSnapshot`, not `GameCopier`. It is a working proof that the inversion can be done over Forge, and a good reference for the action labels and the payability checks. It does not solve cloning a game together with its pending decision, because the continuation lives on a parked thread's stack.

### Adapter specification (language-neutral)

The adapter brewbot's players will program against. "Decision" means any point where the rules require a player choice: priority, targets, attackers, blockers, modes, numbers, card choices, ordering, payments the player controls, mulligans.

- `state(g) -> State`: a read-only view of game `g`. It includes the zones, life totals, the stack, the turn, phase and step, and the **pending decision**: which player decides, what kind of decision it is, and its parameters. A game that has ended reports its outcome (winner or draw, reason, turn count) and has no pending decision. Hidden information is present in full; a view for one player (for determinization) is a separate call.
- `legal_actions(g) -> [Action]`: the finite, non-empty list of legal answers to the pending decision, in a deterministic order. Each action is a value that can be compared, serialized, and logged, and is valid only for this decision. Choices with large or combinatorial spaces are split into a sequence of small decisions, so every list stays enumerable. For example, a subset becomes "add a card or stop", and a number becomes its digits or a bounded range. "Pass priority" is an action.
- `apply(g, a) -> ()`: applies the legal action `a` to the pending decision and advances the game until the next decision of any player, or the end of the game. It is deterministic given the state, `a`, and the game's RNG state, which belongs to the game. It is an error if `a` is not in `legal_actions(g)`.
- `clone(g) -> g'`: an independent copy that includes the pending decision and the RNG state. `legal_actions(g')` equals `legal_actions(g)`, and applying the same actions to both gives the same results. Changing `g'` never changes `g`.

Required properties: games are fully reproducible from a seed plus the action sequence. Games in one process are independent of each other, including when run concurrently. Every game ends, by a turn cap if necessary, with the cap reported as a timeout.

On Forge, the likely implementation is a game thread per game, parked at each decision as `forge-harness` does. `clone` is then the hard operation. Either (a) copy with `GameCopier` and re-enter the copy's loop at the pending decision, which public `PhaseHandler` methods already do for ordinary priority decisions, but which also needs the pass-round state (`pFirstPriority`), the players' RNG state, and a way to resume non-priority decisions (possibly a small Forge patch for these), or (b) record actions and replay from the start (exact, but cost grows with game length). Measuring (a) against (b) is the first adapter task.

## When to consider a Rust backend

**Games needed to evaluate one deck change.** The optimizer compares a deck with a one-change variant, playing both against the same opponents. To detect a win-rate difference Δ near 50% with a two-sided test at 5% significance and 80% power, each arm needs n ≈ (1.96 + 0.84)² × 2 × 0.25 / Δ² games:

| Smallest difference to detect | Games per arm | Games per evaluation (both arms) |
|---|---|---|
| 5 percentage points | about 1,570 | about 3,100 |
| 3 percentage points | about 4,360 | about 8,700 |
| 2 percentage points | about 9,800 | about 19,600 |

Paired seeds (common random numbers) can reduce this, but with random or sampling players the games diverge quickly, so the table is the planning figure. Take Δ = 5 points, a typical one-card change: **about 3,100 games per evaluation**.

**Required throughput.** Target: 100 candidate changes per overnight run (12 h = 43,200 s). That is about 310,000 games, or **about 7.2 games/s**, for random-vs-random games. Search players multiply the cost of each game. A player that copies the game and plays k random rollouts at each of its d decisions costs about d × k × (clone + rollout) per game. With the measured 11 ms copies and roughly 0.5 s rollouts (half of a 1 s game), d = 30 and k = 20 give about 300 s per game, which is about 300 times a random game.

**Measured throughput.** (Superseded: the steady-state figures are in `throughput.md`, 1.16 games/s single-threaded and 2.23 games/s with 4 threads over the last 1,000 of 2,000 games, about 3.2 times short of the target; the paragraph below is the spike's original estimate.) 1.0 games/s single-threaded and 1.26 games/s with 4 threads (after the first 10 games, not yet at JIT steady state) on a Raspberry Pi 5. For random-vs-random games, that is **about 6 to 7 times short** of the 7.2 games/s target on this machine. For Monte Carlo players, any engine is short by orders of magnitude at these settings. Search budgets, not engine speed alone, will decide feasibility there.

**When a Rust backend would be justified.** Only if all of these hold:

1. After JIT warm-up, on the hardware brewbot will actually run on, profiling shows most of the per-game time is in the rules engine itself (state changes, effect resolution, static abilities). Time in the AI helper code used for legal-action listing, in the game log, or in avoidable overhead such as Forge's per-priority `stashGameState` and `copyLastState` does not count.
2. In-process parallelism has been fixed (concurrent games reproducible), or replaced by one JVM per core, and the throughput still misses the target.
3. The shortfall is large: more than about 5 times after steps 1 and 2. A port costs far more than tuning, and has to cover the cards brewbot needs.

**Follow-up step.** Throughput falls short, so the next step is a measurement, not a port (done on the Pi 5 only, without the x86 comparison: `throughput.md` has the results and evaluates the three conditions above against them):

- Run 2,000 or more games on the target machine (and on a desktop x86 machine for comparison), long enough to reach JIT steady state.
- Profile with Java Flight Recorder.
- Split game time into engine, legal-action listing, AI-helper payment, and logging.
- Find and fix the state shared between concurrent games.

Reopen the Rust question with those numbers (a new decision entry superseding or extending D-001).

## Changes to Forge (AC-10)

None at the time of this spike; since 2026-12-05 brewbot applies two patches, to Forge's id counters and its AI cache (D-003, `patches/forge/`). At the time, `git -C vendor/forge status` and `git -C vendor/forge diff` were empty against `f6a508a01a341f906ca986c2f4fdbcce11440533`. The build writes `target/` and `.flattened-pom.xml` files inside `vendor/forge`, which Forge's own `.gitignore` ignores. Single-threaded determinism needed no patch.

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
