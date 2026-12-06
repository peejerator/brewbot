# Throughput, profile, and concurrent-game reproducibility on the Raspberry Pi 5

Date: 2026-12-05. Task: `TASK.md` (throughput profile, AC-1 to AC-9). Decisions: D-001 (Forge), D-002 (pin), D-003 (Forge patches). Follows the "Follow-up step" of `engine-spike.md`, whose throughput and concurrency figures this document supersedes.

Questions: what is Forge's steady-state game throughput on the Pi 5, after JIT warm-up? Where does game time go? Which state shared between concurrent games made `--threads 4` differ from `--threads 1`, and can it be fixed? Do the three conditions for a Rust backend in `engine-spike.md` hold?

## Summary

- **Shared state found and fixed.** `--threads 4` differed from `--threads 1` because `Trigger.resetIDs()`, called at every game start, rewound a global trigger-id counter under games already running on other threads. A second piece of shared state, Forge's static `AiCache`, also leaked every finished game (out of memory after about 600 games). Two small Forge patches (D-003) fix both; `--threads 4` now gives the same results as `--threads 1`, game for game (100 of 100 seeds twice, then 2,000 of 2,000).
- **Steady-state throughput on the Pi 5** (last 1,000 of 2,000 games): 1.16 games/s with one thread, 2.23 games/s with 4 threads in one JVM, 1.97 games/s with 4 JVMs. The rate levels off after about 250 games.
- **Where the time goes** (steady state, game thread): rules engine 43%, the random player's legal-action listing 43%, Forge's `copyLastState` copies 11%, AI payment 4%, logging 0.2%. JIT and GC are below 1% after warm-up.
- **Rust backend: not recommended.** Of the three conditions in `engine-spike.md`, only the second holds: the engine is not most of the time, and the shortfall against 7.2 games/s is 3.2 times, under the 5 times threshold.

## Setup

As in `engine-spike.md`, except where stated:

| Item | Value |
|---|---|
| Engine | Forge `f6a508a01a341f906ca986c2f4fdbcce11440533` (unchanged pin) with `patches/forge/0001-thread-safe-id-counters.patch` and `0002-per-thread-ai-cache.patch` (D-003) |
| Hardware | Raspberry Pi 5, 4 × Cortex-A76, 15 GB RAM, aarch64, Linux 6.18; nothing else running during the runs |
| JDK | Temurin 17.0.21, default G1 GC and default heap (about 4 GB), `-XX:+DisableExplicitGC -XX:-UsePerfData` |
| Decks | `decks/modern/mono-red-burn.dck` (A) vs `decks/modern/mono-green-stompy.dck` (B), random players, turn cap 100 |
| Seeds | 1000-2999 (2,000 games) for the long runs; 1000-1099 for the reproducibility checks |

## State shared between concurrent games (AC-3)

### Symptom

Seeds 1000-1099, one JVM per run, unpatched Forge (`runs/threads-compare-20261205/unpatched/`): `--threads 4` changed 7 of 100 games in one run and 8 in another, compared with `--threads 1`. The win split stayed 21/79 in both, but turn counts and final life totals changed (game 1012: 14 turns single-threaded, 17 with 4 threads; 1006, 1012, 1017, 1018, 1025, 1041, 1075, 1097 in the second run). The single-threaded results are those of `engine-spike.md`.

### Cause: `Trigger.resetIDs()`

Every Forge `Trigger` gets an id from a static counter (`Trigger.maxId`). `Match.prepareAllZones`, run at the start of every game, calls `Trigger.resetIDs()`, which sets that counter to 50000. With one game at a time, every game's triggers are numbered from 50001, so trigger ids are a function of the game alone. With games on concurrent threads, a game starting on one thread rewinds the counter of games already running on the others, so their next triggers get ids that existing triggers of the same game already hold. Forge compares triggers by id: `Trigger.equals` and `hashCode` use only the id, and `TriggerHandler` matches waiting and stacked triggers by `getId()` (`TriggerHandler.java` lines 391-431). Two triggers of one game with the same id are then equal to Forge, for example when it checks whether a trigger is already waiting or on the stack, so the game's course depends on when other games started. (Which trigger checks the collisions hit in these games was not traced; the ablation below shows the counter is the cause.)

Evidence, by ablation (`runs/threads-compare-20261205/`, seeds 1000-1099, `--threads 4` compared with the single-threaded run, `game=` lines by game number):

| Forge build | Run 1: games that differ | Run 2: games that differ |
|---|---|---|
| unpatched | 7 | 8 |
| only the `Trigger` change (per-thread counter) | 0 | 0 |
| all of patch 0001 except the `Trigger` change (atomic id counters, synchronized `cp2card`) | 11 | 9 |
| patches 0001 and 0002 (as used for every other result here) | 0 | 0 |

So the per-thread trigger counter alone removes the differences, and the other changes alone do not. The other changes are kept as hygiene: the plain `++maxId` counters of `Game`, `SpellAbility`, `SpellAbilityStackInstance`, `ReplacementEffect`, `StaticAbility` (and `CombatView`'s negative counter) can lose updates and repeat ids under concurrency, and `Card.cp2card` was an unsynchronized `HashMap` written from game threads. Whether such a collision changed any game was not tested; they are fixed because they are data races. The candidates `engine-spike.md` named (`Card.cp2card`, `Game.maxId`) were not the cause.

The fix keeps single-threaded behaviour: a single-threaded game gets exactly the same trigger ids as before (each thread's counter is reset to 50000 at its game's start), and the patched `--threads 1` run gives the same 100 `game=` lines as the unpatched one (21/79, mean 16.8 turns, no timeouts or crashes), which is also the table in `engine-spike.md` (AC-4). `scripts/determinism-check.sh` with the patched build passed: seeds 1 to 10, two JVMs each, same `game=` lines and per-turn event streams, and the same results as the table in `engine-spike.md` (`runs/determinism-20261205-213204/`).

### A second shared object: `AiCache`, and a leak

The first 2,000-game single-threaded run failed: game 595 (seed 1595) ended with `OutOfMemoryError: Java heap space` after 268 s, the main thread died, and the JVM hung with a full 4 GB heap (`runs/oom-threads1-20261205/`). A class histogram of the hung JVM showed 495 live `Game` objects, 990 players and 176,204 `Card` objects: every finished game stayed reachable. A JFR old-object sample with paths to GC roots (`path-to-gc-roots=true`, 40 games) traced 114 of the 173 sampled old objects to one static field, `forge.ai.AiCache.dataMap`, a global cache of AI computations whose entries keep their arguments (the game, its players). Forge's AI empties it with `AiCache.clear()` at each of its own priority decisions (`AiController.chooseSpellAbilityToPlayImpl`). brewbot's `RandomController` replaces that method, so nothing ever emptied it. Its lookups scan every entry under a key, so they get slower as it grows (not measured separately).

It is also state shared between concurrent games. It caused no differences in the 100-game comparisons only because nothing cleared it: its keys compare the game's own objects by identity. Clearing the global cache from the runner would have made one game's clear empty another game's cache mid-decision. So patch 0002 makes the cache per thread, and the runner clears the worker thread's cache at the start of each game (`Main.playOne`). Within a game the cache behaves as before: it is not cleared, so Forge's AI helpers that use it inside a game (`aiLifeInDanger`, `evaluateBoardPosition`, the combat-damage-prevention check) can still read values computed earlier in the game. That is unchanged behaviour of the random player, noted under "Open points".

After the fix, a class histogram taken at game 421 of the single-threaded long run showed 1 live `Game` and 335 `Card` objects, and all three 2,000-game runs below finished. (The histogram forced one full GC in block 2 of that run; its pause is included in that block's rate.)

### Result

With both patches, `--threads 4` over seeds 1000-1099 gave the same 100 `game=` lines as `--threads 1` in each of two runs (`runs/threads-compare-20261205/patches1-2/`). Over the 2,000-game runs below, the 4-thread run (c) and the 4-JVM run (b) gave the same result, turn count and final life totals as the single-threaded run (a) for each of the 2,000 seeds.

`--threads N` in one JVM is therefore reproducible with the patched Forge, and it is the configuration to use for parallel runs (it is also the fastest, below). One JVM per worker stays reproducible too.

## Long runs: steady-state throughput (AC-5)

Seeds 1000-2999 (2,000 games), current decks, events recorded (`--events`; its overhead is below the run-to-run noise, `observability.md`), nothing else running. Rates are completed games per second of wall-clock time after startup. Startup (card database and decks) is excluded: 11.8 s for (a) and 12.7 s for (c), but 36-39 s for each JVM of (b), which loaded the card database four times at once. "Per 250 games" is the rate of each successive block of 250 completions, the first block measured from the end of startup; "last 1,000" is 1,000 games over the time from the 1,000th-last completion to the end of the run, the steady-state figure. All figures come from the event files: `scripts/record-measurement.py runs/<run-id> --summary` prints them.

| Run | Run id | Wins A (Burn) | Wins B (Stompy) | Timeouts | Crashes | Mean turns | Overall | Last 1,000 games |
|---|---|---|---|---|---|---|---|---|
| (a) 1 thread, one JVM | `throughput-threads1-20261205-1955` | 409 | 1,591 | 0 | 0 | 16.9 | 1.124 games/s (1,779.9 s) | **1.157 games/s** |
| (b) 4 JVMs × 500 games, 1 thread each | `throughput-jvms4-20261205-1955` | 409 | 1,591 | 0 | 0 | 16.9 | 1.713 games/s combined (1,167.4 s) | **1.972 games/s** combined |
| (c) 4 threads, one JVM | `throughput-threads4-20261205-1955` | 409 | 1,591 | 0 | 0 | 16.9 | 2.085 games/s (959.1 s) | **2.231 games/s** |

Rates per block of 250 games (games/s):

| Run | 1-250 | 251-500 | 501-750 | 751-1,000 | 1,001-1,250 | 1,251-1,500 | 1,501-1,750 | 1,751-2,000 |
|---|---|---|---|---|---|---|---|---|
| (a) 1 thread | 0.998 | 1.131 | 1.134 | 1.117 | 1.107 | 1.192 | 1.157 | 1.177 |
| (b) 4 JVMs, combined | 1.002 | 1.790 | 1.813 | 1.876 | 1.886 | 2.032 | 2.012 | 1.967 |
| (c) 4 threads | 1.503 | 2.126 | 2.183 | 2.223 | 2.124 | 2.250 | 2.291 | 2.267 |

Run (b) per JVM (seeds 1000, 1500, 2000, 2500, 500 games each): wins A 100, 108, 90, 111; overall 0.433, 0.429, 0.429, 0.436 games/s; first 250 games 0.384, 0.380, 0.368, 0.388 and second 250 games 0.496, 0.493, 0.515, 0.499 games/s. Its combined figures treat the four files as one run, from the earliest start to the latest end; the JVMs ended within 19 s of each other, so the last block includes a few seconds with fewer than four JVMs running. A JVM with 500 games has no last-1,000 figure of its own.

Reading the runs:

- **Levelling off.** After the first block, (a) stays within 1.11-1.19 games/s, (c) within 2.12-2.29. Block-to-block variation is about ±4%. The first block is slower in every run because the JIT is still compiling Forge (in (a), the first 10 games ran at 0.40 games/s). By about game 250 the rate is flat. So the steady state is reached after a few hundred games, and the last-1,000 figure is it.
- **Single-threaded steady state: 1.16 games/s**, about 15% above the 1.0 games/s that `engine-spike.md` measured after 10 games of a 100-game run.
- **4 threads in one JVM: 2.23 games/s**, 1.9 times one thread. Four games on four cores do not run four times as fast, and the per-JVM rates of (b) show that this is not caused by sharing a JVM. Each JVM in (b) ran at about 0.50 games/s in its second block against 1.13 for a lone JVM in the same block, so four concurrent games slow each other down to under half their speed even in separate JVMs, without any shared Java state. The Pi 5's shared memory bandwidth and its 2 MB shared L3 cache are the likely limit; this was not measured further.
- **4 JVMs: 1.97 games/s**, 12% below 4 threads in one JVM, and much slower to warm up (each JVM compiles Forge separately: 1.0 games/s combined over the first 250 completions against 1.5). With the patches, one JVM with 4 threads is the faster parallel configuration.
- **Same results in all three.** The same 2,000 seeds gave the same result, turn count and final life totals in all three runs, compared game by game (seed by seed) from the `game_end` events: 0 of 2,000 games differ between (a) and (b), and 0 of 2,000 between (a) and (c). 409 Burn wins of 2,000 is 20.5%, close to the 21% of the 100-game sample.

The measurement rows of the three runs are in `measurements.csv` (`throughput_last1000_threads1` and `_threads4`, `throughput_combined_jvms4`, plus the per-file rows), recorded with `scripts/record-measurement.py runs/<run-id> --note "Forge patches 0001-0002 (D-003)"`; the same command with `--dry-run` prints them again.

## Where game time goes: JFR profile (AC-7)

A separate 2,000-game single-threaded run, seeds 1000-2999, without events, under Java Flight Recorder (exact command under Reproducing): the `profile` settings with execution samples every 20 ms, every compilation recorded (`jdk.Compilation#threshold=0ms`) and stacks up to 2,048 frames, so that none are truncated. It ran at 1.130 games/s overall (1,769.3 s), the same as the unprofiled run (a) (1.124), so the recording did not slow it measurably. The recording is `runs/profile-20261205-1955/threads1.jfr` (84 MB, on the Pi; `runs/` is not in Git), with the run's output beside it.

`scripts/jfr-breakdown.py` reads it through `jfr print --json` and assigns each execution sample of the game thread to one category by its stack. The rules, first match wins, are in the script's docstring; in short: Forge's state copies (`stashGameState`, `copyLastState`), then logging (`GameLog`, `EventLog`), then legal-action listing (anything under `RandomController.legalPlays`, which calls the `ComputerUtil*` helpers, `canPlay` and the payability prediction `ComputerUtilCost.canPayCost`), then AI payment (`ComputerUtilMana`, `ComputerUtilCost` elsewhere: paying for the random player's casts), then engine (the innermost non-library frame is Forge code outside `forge.ai`), else other. It takes about 90 s on this profile.

`scripts/jfr-breakdown.py runs/profile-20261205-1955/threads1.jfr` (the whole run):

```
window: 1782.6 s, from 0 s after the recording's start
execution samples on game threads (pool-*): 49724; no truncated stacks; deepest stack 77 frames

| Category | Samples | Share |
|---|---|---|
| engine (Forge rules code) | 21283 | 42.8% |
| legal-action listing | 21139 | 42.5% |
| AI payment | 1819 | 3.7% |
| logging | 91 | 0.2% |
| state stash and copy | 5340 | 10.7% |
| other | 52 | 0.1% |

JIT: 126.6 s compiling (14614 compilations, jdk.CompilerStatistics; compiler threads run beside the game threads)
  c1: 9366 compilations recorded, 11.2 s
  c2: 3917 compilations recorded, 114.1 s
GC: 756 collections, 6.0 s total (0.3% of the window), 4.7 s paused (0.3% of the window)
```

`scripts/jfr-breakdown.py runs/profile-20261205-1955/threads1.jfr --from 900` (the second half of the recording, about the last 1,000 games: the steady state):

```
window: 882.6 s, from 900 s after the recording's start
execution samples on game threads (pool-*): 24718; no truncated stacks; deepest stack 66 frames

| Category | Samples | Share |
|---|---|---|
| engine (Forge rules code) | 10513 | 42.5% |
| legal-action listing | 10540 | 42.6% |
| AI payment | 919 | 3.7% |
| logging | 46 | 0.2% |
| state stash and copy | 2682 | 10.9% |
| other | 18 | 0.1% |

JIT: 4.3 s compiling (254 compilations, jdk.CompilerStatistics; compiler threads run beside the game threads)
  c1: 125 compilations recorded, 0.1 s
  c2: 139 compilations recorded, 4.1 s
GC: 375 collections, 2.1 s total (0.2% of the window), 2.1 s paused (0.2% of the window)
```

Reading the profile:

- **The rules engine proper is 43% of game-thread time; listing the legal actions is another 43%.** The split is the same in the steady state as over the whole run. Within listing (one-off analysis of the same recording by the frame `legalPlays` calls, not part of the script): `ComputerUtilAbility.getSpellAbilities`, which builds every spell ability of every available card at every priority, is 21.5% of all game-thread samples, and the payability prediction `ComputerUtilCost.canPayCost` 19.1%. Both run at every priority decision of both players, whatever is chosen.
- **State copies are 11%,** all of it `Game.copyLastState` (Forge's last-known-information copy of the battlefield and graveyard), called from stack resolution (4.7%), the main loop (2.3%), combat damage (1.5%), land plays and state-based actions. `stashGameState` did not appear.
- **AI payment is 4%** (`ComputerUtilMana.payManaCost`), **logging 0.2%**, other 0.1%.
- **JIT and GC are not a steady-state cost.** The compilers spent 127 s (mostly C2) over the run, but only 4 s in its second half; they run on other cores. GC took 0.2-0.3% of wall-clock time, nearly all of it short young-generation pauses. The heap stays small with the leak fixed.
- Execution samples came at about 28 per second rather than the configured 50: JFR records a Java execution sample only when the thread is running Java code at that moment. With 24,718 samples in the steady-state window, the binomial 95% interval of each share is about ±0.6 percentage points; consecutive samples are correlated, so take that as a rough figure. The two windows agree within it.

## The Rust backend question (AC-8)

The conditions are those of "When to consider a Rust backend" in `engine-spike.md`; the target is about 7.2 games/s for random-vs-random games (100 deck changes overnight at about 3,100 games each).

1. **"After JIT warm-up, on the hardware brewbot will actually run on, profiling shows most of the per-game time is in the rules engine itself"**, not counting legal-action listing, the game log, or avoidable overhead such as `stashGameState` and `copyLastState`. Measured on the Pi 5, taken here as that hardware. **Not met.** In the steady state the engine is 42.5% of game-thread time. The rest is the random player's legal-action listing (42.6%), state copies (10.9%), AI payment (3.7%) and logging (0.2%). (The listing time is itself spent largely in Forge rules code, called once per priority for every card. A Rust engine would have to list legal actions too, so that cost would move, not vanish; how much of it is inherent was not measured.)
2. **"In-process parallelism has been fixed (concurrent games reproducible), or replaced by one JVM per core, and the throughput still misses the target."** **Met.** With D-003, 4 threads in one JVM reproduce single-threaded results (2,000 of 2,000 games), and the best steady-state rate on the Pi 5, 2.23 games/s with 4 threads, still misses 7.2 games/s.
3. **"The shortfall is large: more than about 5 times after steps 1 and 2."** **Not met.** 7.2 / 2.23 = **3.2 times**. It is smaller still if the listing and copying overheads are reduced (next section).

**Recommendation: do not start a Rust backend.** Only one of the three conditions holds. Half of the game time is outside the rules engine and can be reduced in Java (the candidates below), and the remaining shortfall, 3.2 times on a 4-core Raspberry Pi, is of the size that tuning, a larger machine, or both can close, at a small fraction of the cost of a port. As `engine-spike.md` notes, search players multiply the cost of each game by orders of magnitude, so search budgets, not engine speed, will decide what is feasible there. The question is worth reopening only if, after the listing and copy overheads are cut, the engine's own share is the majority and the shortfall on the actual target machine is still more than 5 times. Recording a decision about this is left to the user.

## Optimization candidates (measured shares, estimated gains)

Measured only; none of these is implemented. Gains are upper bounds from the steady-state shares (removing a share s of the time gives at most 1 / (1 − s)), single-threaded, assuming the other costs stay the same.

| Candidate | Steady-state share | Estimated gain | Notes |
|---|---|---|---|
| Faster legal-action listing (cache each card's spell abilities between priorities instead of rebuilding them with `getSpellAbilities`; a cheaper or incremental payability check than `ComputerUtilCost.canPayCost`) | 42.6% (21.5% and 19.1%) | up to 1.7× if eliminated; about 1.3× if halved | brewbot's own code (`RandomController.legalPlays`) decides how often these run, so most of this needs no Forge patch. The adapter (`engine-spike.md`) needs a listing anyway. |
| Fewer or cheaper `copyLastState` copies (copy on demand or copy-on-write for last-known information) | 10.9% | up to 1.12× | Forge patch; correctness-sensitive (last-known information is a rules concept). |
| AI payment (`ComputerUtilMana.payManaCost`) | 3.7% | up to 1.04× | Small. |
| Turning off Forge's game log | 0.2% | none measurable | The event recorder's turn snapshots read it; not worth changing. |
| GC tuning or another collector | 0.2-0.3% | none measurable | G1 defaults are fine for one game per thread. |
| Faster warm-up (AppCDS or an AOT cache for Forge's classes; a longer-lived JVM) | first 250 games about 14% slower; startup about 11 s per JVM | about 2% of a 2,000-game run; more for short runs | Matters for many short JVMs (the 4-JVM configuration lost most here), not for long runs. JDK 17 supports AppCDS; not measured. |
| Better scaling across cores (4 threads give 1.9 times one thread) | not a time share | up to about 2× at 4 threads if the per-game slowdown under load were removed | Separate JVMs slow down the same way, so the cause is outside the shared Java state; likely memory bandwidth and the shared L3 cache of the Pi 5. Not measured. Allocation reduction (see listing) may help. |
| JVM flags (`-XX:+UseParallelGC`, larger young generation, `-XX:TieredStopAtLevel`) | (GC and JIT are below 1% in the steady state) | none expected | |

Taking the two largest together: halving the listing time and the state copies would make each game about 1.4 times faster (to about 1.6 games/s single-threaded and, if scaling holds, about 3.1 games/s with 4 threads), leaving a shortfall of about 2.3 times on the Pi 5.

## Open points

- The random player never clears Forge's `AiCache` within a game (Forge's own AI clears it at each priority decision). Forge's AI helpers inside a game (`aiLifeInDanger`, `evaluateBoardPosition`, the combat-damage-prevention check) can therefore read values cached earlier in the game. This is unchanged from the spike; clearing it at each priority, as Forge's AI does, would change game results, and is a choice for the adapter or random-player work.
- Why four concurrent games each run at under half speed, in one JVM or four, was not investigated.
- No x86 comparison (out of scope for this task).


## Reproducing

From the repository root, on the Pi 5, nothing else running:

```sh
scripts/setup-forge.sh                       # applies patches/forge/*.patch, installs Forge into ~/.m2
mvn -B -q -f engine-spike/pom.xml package
J="java -XX:+DisableExplicitGC -XX:-UsePerfData -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck"

# AC-3: 1 thread vs 4 threads, seeds 1000-1099, compared by game number (timings removed)
$J --seed 1000 --games 100 --threads 1 > t1.txt
$J --seed 1000 --games 100 --threads 4 > t4a.txt
$J --seed 1000 --games 100 --threads 4 > t4b.txt
norm() { grep '^game=' "$1" | sed 's/ ms=[0-9]*//'; }
diff <(norm t1.txt) <(norm t4a.txt) && diff <(norm t1.txt) <(norm t4b.txt) && echo same

# AC-5: the long runs (about 30, 20 and 16 minutes), one after the other
$J --seed 1000 --games 2000 --threads 1 --quiet --events runs/throughput-threads1-<stamp> --label threads1
for i in 0 1 2 3; do s=$((1000 + 500 * i))
  $J --seed $s --games 500 --threads 1 --quiet --events runs/throughput-jvms4-<stamp> --label jvm$((i+1))-seed$s &
done; wait
$J --seed 1000 --games 2000 --threads 4 --quiet --events runs/throughput-threads4-<stamp> --label threads4
scripts/record-measurement.py runs/throughput-threads1-<stamp> --summary     # outcomes, blocks, last 1,000
scripts/record-measurement.py runs/throughput-threads1-<stamp> --dry-run --note "Forge patches 0001-0002 (D-003)"

# AC-7: the profile (no events), then the breakdown
mkdir -p runs/profile-<stamp>
java -XX:+DisableExplicitGC -XX:-UsePerfData -XX:FlightRecorderOptions:stackdepth=2048 \
  -XX:StartFlightRecording=settings=profile,jdk.ExecutionSample#period=20ms,jdk.Compilation#threshold=0ms,filename=runs/profile-<stamp>/threads1.jfr \
  -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck \
  --seed 1000 --games 2000 --threads 1 --quiet > runs/profile-<stamp>/stdout.txt 2> runs/profile-<stamp>/stderr.txt
scripts/jfr-breakdown.py runs/profile-<stamp>/threads1.jfr
scripts/jfr-breakdown.py runs/profile-<stamp>/threads1.jfr --from 900
```

The runs of this document used `<stamp>` = `20261205-1955`. The game-by-game comparison of the long runs reads the `game_end` events of each run directory and compares `result`, `turns`, `life` and `error` by `seed`:

```sh
python3 - runs/throughput-threads1-<stamp> runs/throughput-jvms4-<stamp> runs/throughput-threads4-<stamp> <<'PY'
import glob, json, sys
def games(d):
    return {e["seed"]: (e["result"], e["turns"], e["life"], e["error"])
            for f in glob.glob(d + "/*.jsonl") for e in map(json.loads, open(f)) if e.get("type") == "game_end"}
base = games(sys.argv[1])
for d in sys.argv[2:]:
    other = games(d)
    print(d, len(other), "games;", sum(other.get(k) != v for k, v in base.items()), "differ from", sys.argv[1])
PY
```

When the Forge pin moves (D-002), rerun all of this and record the new engine commit next to the new figures.

