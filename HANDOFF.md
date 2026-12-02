# Handoff

Last updated: 2026-12-02 by Codex/GPT-6.1-Sol
Branch: engine-spike
Task: standard
Environment: other (Raspberry Pi 5, Linux aarch64, Temurin JDK 17.0.21, Maven 3.9.9)

## Status

complete

## Completed

- AC-1: `vendor/forge` shallow submodule pinned at `f6a508a`; D-001 and D-002 in `docs/DECISIONS.md`.
- AC-2: `scripts/setup-forge.sh` plus `engine-spike/` Maven module; `AGENTS.md` (Project, Commands, Environment) and `README.md` describe Java Forge.
- AC-3: decklists 60 cards, no sideboard, both Modern-legal per pinned Forge (review finding 1: 4 Fireblast replaced by 4 Play with Fire); unknown card names are listed and the program exits 1.
- AC-4: headless games between two `RandomController` players; 100-turn cap reported as `timeout`.
- AC-5 to AC-8: all measurements re-run on the Modern-legal decks; `docs/research/engine-spike.md` updated, earlier-list figures marked superseded.
- AC-9: research doc corrected (review finding 2): ordinary priority re-entry into a `GameCopier` copy works with public `PhaseHandler` methods; remaining gaps (`pFirstPriority`, RNG state, non-priority decisions) stated; adapter option (a) reassessed.
- AC-9 (P3 follow-up): zero-use claim narrowed to the explicit fallback counters; inherited `PlayerController` callbacks and AI payment fallbacks explicitly remain uncounted.
- AC-10: no changes to `vendor/forge`; stated in the research doc.

## Current working area

- `docs/research/engine-spike.md`, `HANDOFF.md`

## Validation

- PASS | wording compared with `RandomController.FALLBACK_USES`, its four increment sites, and the research fallback inventory; `git diff --check`; `state.py check` | counter scope matches the corrected claim; no whitespace errors or mechanical violations (AC-9, P3 follow-up) | documentation-only correction after review; runtime code and measurements unchanged | implementer
- PASS | `scripts/setup-forge.sh; mvn -B -q -f engine-spike/pom.xml package`, then the AGENTS.md run command | builds and plays; seed 1: B wins, 15 turns, life -4,7 (AC-2, AC-4) | jar built at 1081f4e; no Java changed since | implementer
- PASS | reviewer probe `BrewbotReviewProbe` compiled against the spike jar, run on both decklists | both decks count=60 modern=true; priority re-entry: turn 3 UPKEEP player 1 first-priority-matches=true, copy finishes (AC-3, AC-9) | implementer
- PASS | engine-spike `--deck-a <bogus.dck>` with two invented names | both names listed, exit 1 (AC-3) | before the deck change; loader code unchanged | implementer
- PASS | `scripts/determinism-check.sh 1` | seeds 1 to 10 identical across two JVMs each (AC-5) | Modern-legal decks | implementer
- PASS | engine-spike `--seed 1000 --games 100 --threads 1 --quiet` and `--threads 4 --quiet` | 0 crashes, 0 timeouts; 21/79 and 22/78 wins; 1.006 and 1.263 games/s after the first 10 games (AC-6, AC-7) | implementer
- PASS | 4 JVMs × 25 games (seeds 1000 to 1099) and seed 1010 alone, compared per game with a non-quiet 1-thread run | identical to the single-threaded run; 4-thread in one JVM differs in 10 of 100 games (supports research claims) | implementer
- PASS | engine-spike `--seed 2000 --clone-bench --samples 200 --playouts 20` and `--seed 3000 --samples 1000 --playouts 50` | 0 failures; mean 30.2 / 15.6 ms, median 20.7 / 11.1 ms; 20/20 and 50/50 copies finished (AC-8) | implementer
- PASS | `git -C vendor/forge status --short` and `git -C vendor/forge diff`; `git diff --check`; `state.py check` | empty; no whitespace errors; no violations (AC-10) | implementer

- PASS | `git cat-file -t ba103d884444cd59c122ef856fec1cf3cca58f06`; complete base-to-HEAD diff and changed-file inspection | commit baseline; scope and instruction changes inspected; D-001/D-002 append only (AC-1, AC-2) | reviewer
- PASS | `git clone --no-hardlinks /home/patrick/projects/brewbot /tmp/brewbot-review-1081f4e`; `git submodule update --init --depth 1 vendor/forge`; `scripts/setup-forge.sh`; `mvn -B -q -f engine-spike/pom.xml package` | fresh clone at reviewed HEAD builds; Forge pin f6a508a01a341f906ca986c2f4fdbcce11440533 with one commit of history (AC-1, AC-2) | Raspberry Pi 5, Temurin 17.0.21, Maven 3.9.9; existing third-party Maven cache; setup also passed in original clone | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 1` | fresh-clone game: A wins, 10 turns, life 12,0; zero crashes (AC-2, AC-4) | /tmp/brewbot-review-1081f4e | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a /tmp/brewbot-review-bogus.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 1` | exit 1 lists both Brewbot Review Missing Alpha and Brewbot Review Missing Beta (AC-3) | fixture: 58 Mountain and one of each unknown name | reviewer
- FAIL | Forge Modern format legality via `/tmp/BrewbotReviewProbe.java` and independent deck counts | both decks have 60 cards and no sideboard; Burn modern=false, illegal card Fireblast; Stompy modern=true (AC-3; TASK.md Context decision 8) | pinned Forge FModel.getFormats().getModern(), isDeckLegal and getFilterRules | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a /tmp/brewbot-review-mountain.dck --deck-b /tmp/brewbot-review-forest.dck --seed 1 --games 1` | result=timeout turns=100 life=20,20; zero crashes (AC-4) | fixtures: 60 Mountain versus 60 Forest; default turn cap | reviewer
- PASS | `scripts/determinism-check.sh 1` | all 10 seeds match winner, turns, and life totals across two separate JVMs each (AC-5) | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1000 --games 100 --threads 1 --quiet` | 20/80 wins, zero timeouts/crashes; total 0.777, first 10 0.349, remaining 90 0.900 games/s (AC-6, AC-7) | 128.7 s excluding startup; log /tmp/brewbot-review-batch1.log | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1000 --games 100 --threads 4 --quiet` | 20/80 wins, zero timeouts/crashes; total 0.916, first 10 0.369, remaining 90 1.097 games/s (AC-6, AC-7) | 109.2 s excluding startup; log /tmp/brewbot-review-batch4.log | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 2000 --clone-bench --samples 200 --playouts 20` | 200 copies from 21 games, zero failures; mean 37.60 ms, median 24.60 ms; 20/20 playouts finished, zero timeouts/crashes (AC-8) | log /tmp/brewbot-review-clone.log | reviewer
- PASS | `java -jar engine-spike/target/engine-spike.jar --list-fallbacks` and comparison with research inventory | all 83 abstract-method fallback signatures match; explicit and AI-payment fallbacks inspected (AC-4, AC-9) | reviewer
- PASS | public priority-resumption probe in `/tmp/BrewbotReviewProbe.java` | setPriority(mapped original player), onStackResolved(), mainLoopStep() emits first priority for original turn-3 UPKEEP/player; copied game then finishes; contradicts research claim of no public entry (AC-9) | log /tmp/brewbot-review-probe.log; ordinary priority only, not proof of complete continuation/RNG fidelity | reviewer
- PASS | `git -C vendor/forge status --short`; `git -C vendor/forge diff`; `git diff --check ba103d8...HEAD` | vendor clean and unchanged against pin; no whitespace errors (AC-10) | reviewer

- PASS | `UV_CACHE_DIR=/tmp/brewbot-review-uv-cache uv run --no-project .agents/skills/resume/scripts/state.py check`; `git diff --check` | no mechanical violations or whitespace errors | reviewer

- PASS | `git cat-file -t ba103d884444cd59c122ef856fec1cf3cca58f06`; complete base-to-HEAD diff and changed-file inspection | commit baseline; all 16 changed artifacts inspected; D-001/D-002 append only; protected template files untouched (AC-1, AC-2, AC-9) | re-review at f0a813e5af39e7282159c96ebb376f11165cb805 | reviewer
- PASS | `git clone --no-hardlinks /home/patrick/projects/brewbot /tmp/brewbot-review-f0a813e`; `scripts/setup-forge.sh` | fresh clone fetched and installed exact Forge pin f6a508a01a341f906ca986c2f4fdbcce11440533; one commit of submodule history (AC-1, AC-2) | /tmp/brewbot-review-f0a813e; Raspberry Pi 5, Temurin 17.0.21, Maven 3.9.9; existing third-party Maven cache | reviewer
- PASS | `mvn -B -q -f engine-spike/pom.xml package` | build succeeds in original repository and fresh clone (AC-2) | re-review at f0a813e | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 1` | original and fresh-clone games: B wins, 15 turns, life -4,7; zero crashes (AC-2, AC-4) | fresh-clone log /tmp/brewbot-review-f0a813e-fresh-game.log | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a /tmp/brewbot-review-f0a813e-bogus.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1 --games 1` | exit 1 lists both Brewbot Review Missing Alpha and Brewbot Review Missing Beta (AC-3) | 58 Mountain plus one of each unknown name; re-review at f0a813e | reviewer
- PASS | independent deck counts and recompiled `BrewbotReviewProbe` against reviewed jar | both decks count=60, no sideboard, modern=true using pinned Forge; ordinary priority re-entry matches original turn-3 UPKEEP/player and copied game finishes (AC-3, AC-9) | inspected probe source /tmp/claude-1000/-home-patrick-projects-brewbot/d58fa75c-c0d8-44ad-ad02-be3a09453a83/scratchpad/probe/BrewbotReviewProbe.java; log /tmp/brewbot-review-f0a813e-probe.log | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a /tmp/brewbot-review-f0a813e-mountain.dck --deck-b /tmp/brewbot-review-f0a813e-forest.dck --seed 1 --games 1` | result=timeout turns=100 life=20,20; zero crashes (AC-4) | 60-land fixtures; default turn cap; re-review at f0a813e | reviewer
- PASS | `scripts/determinism-check.sh 1` | all 10 seeds match winner, turns, and life totals across two separate JVMs each (AC-5) | current Modern-legal decks; log /tmp/brewbot-review-f0a813e-determinism.log | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1000 --games 100 --threads 1 --quiet` | 21/79 wins, zero timeouts/crashes; total 0.803, first 10 0.360, remaining 90 0.930 games/s (AC-6, AC-7) | 124.5 s excluding startup; log /tmp/brewbot-review-f0a813e-batch1.log | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 1000 --games 100 --threads 4 --quiet` | 21/79 wins, zero timeouts/crashes; total 0.982, first 10 0.407, remaining 90 1.165 games/s (AC-6, AC-7) | 101.9 s excluding startup; log /tmp/brewbot-review-f0a813e-batch4.log | reviewer
- PASS | `java -XX:+DisableExplicitGC -jar engine-spike/target/engine-spike.jar --deck-a decks/modern/mono-red-burn.dck --deck-b decks/modern/mono-green-stompy.dck --seed 2000 --clone-bench --samples 200 --playouts 20` | 200 copies from 20 games, zero failures; mean 35.68 ms, median 19.92 ms; 20/20 playouts finished without timeouts/crashes (AC-8) | log /tmp/brewbot-review-f0a813e-clone.log | reviewer
- PASS | `java -jar engine-spike/target/engine-spike.jar --list-fallbacks`; exact inventory comparison and payment/trigger source inspection | all 83 abstract-method fallback signatures match; explicit and AI-payment fallbacks documented; counter scope checked (AC-4, AC-9) | re-review at f0a813e; wording finding below | reviewer
- PASS | pinned Forge and Manabrew reference source inspection | interface comparison, priority re-entry and remaining pass-round/RNG/continuation gaps supported; harness action enumeration, queue-based submission, and snapshots checked; adapter specification and throughput arithmetic checked (AC-9) | local Manabrew checkout verified at 8a4179651fd21e6aa298fc6edeae6dc4bc53cdeb | reviewer
- PASS | `git -C vendor/forge status --short`; `git -C vendor/forge diff`; `git diff --check ba103d884444cd59c122ef856fec1cf3cca58f06...HEAD` | vendor remains at contracted pin with no changes; no whitespace errors (AC-10) | original repository and fresh clone clean after build | reviewer
- PASS | `UV_CACHE_DIR=/tmp/brewbot-review-f0a813e-uv-cache uv run --no-project .agents/skills/resume/scripts/state.py check`; `git diff --check` | no mechanical violations or whitespace errors | re-review at f0a813e | reviewer

## Review

Outcome: PASS
Reviewer: Codex/GPT-6.1-Sol, 2026-12-02
Reviewed at: f0a813e5af39e7282159c96ebb376f11165cb805
Contract: c11dfced5457c536957d306a3fe325a37abe364e
Working tree clean at review: yes
Baseline: base-commit diff
Artifact coverage: complete
Validation provenance: reviewer-executed

- AC-1: VERIFIED | Exact upstream gitlink and shallow declaration checked; fresh fetch has one commit; D-001/D-002 cover engine/stack, tradeoffs, pin movement, and baseline reruns.
- AC-2: VERIFIED | Fresh clone of reviewed HEAD fetched the pinned submodule, ran documented setup/build, and reproduced the documented game; architecture/toolchain/clone instructions checked.
- AC-3: VERIFIED | Both decks have 60 main cards, no sideboard, and pass pinned Forge's Modern filter; unknown-name fixture exits 1 listing both invented names. Prior Fireblast finding resolved.
- AC-4: VERIFIED | Complete controller and fallback paths inspected; headless games print winner/turns; land-only fixtures stop as timeout at the default turn cap of 100 without a crash.
- AC-5: VERIFIED | Reviewer ran seeds 1-10 twice in separate JVMs; winner, turn count, and final life totals match for every seed.
- AC-6: VERIFIED | Both reviewer 100-game batches finish with 21/79 wins, zero timeouts, and zero crashes.
- AC-7: VERIFIED | Research reports hardware/JDK/pin and startup-excluded total/first-ten throughput for 1/4 threads; reviewer reproduces comparable after-ten throughput of 0.930/1.165 games/s on current decks.
- AC-8: VERIFIED | Research reports mean/median/sample size and copy completion; reviewer copies 200 sampled states without failure and finishes all 20 playouts without crashes. Simpler continuation and RNG limitations are explicit.
- AC-9: VERIFIED | Reference sources, four-operation specification, fallback inventory, and throughput estimates checked; corrected ordinary priority re-entry succeeds in reviewer probe; remaining pass-round, RNG, and non-priority continuation gaps stated. Prior priority-entry finding resolved.
- AC-10: VERIFIED | Submodule HEAD is the contracted pin; status and diff are empty; research correctly records no Forge patches.

Findings:
- [P3, non-blocking] `docs/research/engine-spike.md:195`: narrow "no ... PlayerController fallback use" to "no counted explicit fallback use". `RandomController.FALLBACK_USES` counts only four explicit fallback branches. Inherited callbacks such as `orderAndPlaySimultaneousSa` and `orderSimultaneousSa` dispatch to Forge's AI without incrementing it (`MagicStack.java:939`, `PlayerControllerAi.java:1561`). The document already lists these uncounted paths; the zero-use wording exceeds the instrumentation. This does not affect the permitted fallback behavior or the complete inventory required by AC-4/AC-9.
- Acceptance criteria were user-confirmed on 2026-12-02. Separate session/model from implementation (Claude Code, claude-opus-5-5); reviewer model supplied by the user as GPT-6.1-Sol, the same model recorded for the earlier review.
- Existing limitations remain documented: games concurrent in one JVM are not reproducible; copying an arbitrary pending decision with its RNG state is future adapter work. Neither is required by this spike's acceptance criteria.

## Exact next steps

1. User: commit the staged P3 wording correction and handoff (command printed in the session).
2. The review above remains the historical PASS for its recorded commit; the subsequent change only clarifies the scope of fallback counters. Acceptance remains the user's step through the `accept` skill.

## Blockers / open questions

- In-JVM multi-threading is not reproducible: with `--threads 4`, about 10 of 100 games differ from single-threaded runs, sometimes including the winner. The shared state is not identified; see the research doc. It does not affect AC-5 (single games in separate JVMs), but it matters for future parallel batch runs.
- Throughput figures are below JIT steady state (C2 compilation takes about as much CPU as the game during the first minute); see the research doc.
- Fallbacks to Forge's AI that live outside `PlayerController` (cost payment through `AiCostDecision`, `ComputerUtilMana`) and non-overridden callbacks are listed in the research doc but not counted at run time.

## Relevant decisions

- D-001, D-002
