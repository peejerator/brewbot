// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.spike;

import forge.ai.AiCache;
import forge.ai.simulation.GameCopier;
import forge.deck.Deck;
import forge.game.Game;
import forge.game.GameOutcome;
import forge.game.GameRules;
import forge.game.GameType;
import forge.game.Match;
import forge.game.player.Player;
import forge.game.player.RegisteredPlayer;
import forge.gui.GuiBase;
import forge.model.FModel;
import forge.util.MyRandom;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.function.BiConsumer;

/**
 * Engine spike runner: plays headless games between two random-choice players on Forge, and measures the cost of
 * copying a game mid-way. See {@code docs/research/engine-spike.md}.
 */
public final class Main {
    private static final String USAGE = String.join(
            "\n",
            "usage: engine-spike --deck-a FILE --deck-b FILE --seed N [--games N] [options]",
            "       engine-spike --deck-a FILE --deck-b FILE --seed N --clone-bench [--samples N] [--playouts N]",
            "       engine-spike --list-fallbacks",
            "",
            "options:",
            "  --games N        games to play (default 1); game i uses seed N+i",
            "  --threads N      worker threads (default 1)",
            "  --max-turns N    turn cap; a game still running after turn N is a timeout (default 100)",
            "  --forge-gui DIR  Forge's forge-gui directory, holding res/ (default vendor/forge/forge-gui)",
            "  --quiet          print only the summary, not one line per game",
            "  --events DIR     also write run, game and per-turn events as JSON Lines to a new file in DIR",
            "                   (DIR/LABEL.jsonl, or DIR/seed<N>-pid<PID>.jsonl without --label)",
            "  --label TEXT     name of this run in its events (letters, digits, '.', '_', '-')",
            "  --samples N      clone benchmark: mid-game copies to time (default 200)",
            "  --playouts N     clone benchmark: copies to play on to the end (default 20)");

    private Main() {}

    public static void main(String[] args) {
        try {
            System.exit(run(args));
        } catch (UsageException e) {
            System.err.println("error: " + e.getMessage());
            System.err.println(USAGE);
            System.exit(2);
        }
    }

    static final class UsageException extends Exception {
        UsageException(String m) {
            super(m);
        }
    }

    private static int run(String[] args) throws UsageException {
        Map<String, String> opt = parse(args);
        if (opt.containsKey("help")) {
            System.out.println(USAGE);
            return 0;
        }
        if (opt.containsKey("list-fallbacks")) {
            System.out.println("Decisions made uniformly at random (overridden in RandomController):");
            RandomController.randomMethods().forEach(m -> System.out.println("  " + m));
            System.out.println("Decisions left to Forge's AI (PlayerController methods not overridden):");
            RandomController.fallbackMethods().forEach(m -> System.out.println("  " + m));
            return 0;
        }
        String deckA = require(opt, "deck-a");
        String deckB = require(opt, "deck-b");
        long seed = parseLong(require(opt, "seed"), "seed");
        int games = (int) parseLong(opt.getOrDefault("games", "1"), "games");
        int threads = (int) parseLong(opt.getOrDefault("threads", "1"), "threads");
        int maxTurns = (int) parseLong(opt.getOrDefault("max-turns", "100"), "max-turns");
        boolean quiet = opt.containsKey("quiet");
        String label = opt.get("label");
        if (label != null && !label.matches("[A-Za-z0-9._-]{1,100}")) {
            throw new UsageException("--label may contain only letters, digits, '.', '_' and '-'");
        }
        if (opt.containsKey("events") && opt.containsKey("clone-bench")) {
            throw new UsageException("--events is not supported with --clone-bench");
        }
        if (games < 1 || threads < 1 || maxTurns < 1) {
            throw new UsageException("--games, --threads and --max-turns must be positive");
        }

        Path forgeGui = Path.of(opt.getOrDefault("forge-gui", "vendor/forge/forge-gui"));
        if (!Files.isDirectory(forgeGui.resolve("res").resolve("cardsfolder"))) {
            System.err.println(
                    "error: " + forgeGui + " has no res/cardsfolder; run scripts/setup-forge.sh or pass --forge-gui");
            return 2;
        }

        long t0 = System.nanoTime();
        GuiBase.setInterface(new HeadlessGui(forgeGui));
        FModel.initialize(null, null);
        Deck a;
        Deck b;
        try {
            a = DeckLoader.load(new File(deckA));
            b = DeckLoader.load(new File(deckB));
        } catch (DeckLoader.DeckException e) {
            System.err.println("error: " + e.getMessage());
            return 1;
        }
        double initSeconds = (System.nanoTime() - t0) / 1e9;
        System.out.printf(
                Locale.ROOT, "init: %.1f s (JVM start excluded; card database and decks loaded)%n", initSeconds);
        System.out.printf(
                Locale.ROOT,
                "decks: A=%s B=%s seed=%d games=%d threads=%d max-turns=%d%n",
                a.getName(),
                b.getName(),
                seed,
                games,
                threads,
                maxTurns);

        if (opt.containsKey("clone-bench")) {
            int samples = (int) parseLong(opt.getOrDefault("samples", "200"), "samples");
            int playouts = (int) parseLong(opt.getOrDefault("playouts", "20"), "playouts");
            return CloneBench.run(a, b, seed, maxTurns, samples, playouts);
        }
        EventLog events = null;
        if (opt.containsKey("events")) {
            String name = label != null
                    ? label
                    : "seed" + seed + "-pid" + ProcessHandle.current().pid();
            try {
                events = EventLog.create(Path.of(opt.get("events")), name);
            } catch (IOException e) {
                System.err.println(
                        "error: cannot create events file " + name + ".jsonl in " + opt.get("events") + ": " + e);
                return 2;
            }
            System.err.println("events: " + events.file());
            events.emit(
                    "run_start",
                    EventLog.fields(
                            "label",
                            label,
                            "pid",
                            ProcessHandle.current().pid(),
                            "deck_a",
                            a.getName(),
                            "deck_b",
                            b.getName(),
                            "deck_a_file",
                            deckA,
                            "deck_b_file",
                            deckB,
                            "seed",
                            seed,
                            "games",
                            games,
                            "threads",
                            threads,
                            "max_turns",
                            maxTurns,
                            "init_s",
                            initSeconds));
        }
        try {
            return playBatch(a, b, seed, games, threads, maxTurns, quiet, events);
        } finally {
            if (events != null) {
                try {
                    events.close();
                } catch (IOException e) {
                    System.err.println("error: closing events file: " + e);
                }
            }
        }
    }

    // ---------------------------------------------------------------- batch play

    record GameResult(
            int index,
            long seed,
            String result,
            String winner,
            int turns,
            int lifeA,
            int lifeB,
            double millis,
            long endNanos,
            String error) {}

    private static int playBatch(
            Deck a, Deck b, long seed, int games, int threads, int maxTurns, boolean quiet, EventLog events) {
        ExecutorService pool = Executors.newFixedThreadPool(threads);
        long start = System.nanoTime();
        List<Future<GameResult>> futures = new ArrayList<>();
        for (int i = 0; i < games; i++) {
            final int idx = i;
            futures.add(pool.submit(() -> playOne(a, b, idx, seed + idx, maxTurns, null, events)));
        }
        List<GameResult> results = new ArrayList<>();
        for (Future<GameResult> f : futures) {
            try {
                GameResult r = f.get();
                results.add(r);
                if (!quiet) {
                    System.out.println(format(r));
                }
            } catch (Exception e) {
                throw new IllegalStateException("worker failed outside a game", e);
            }
        }
        pool.shutdown();
        long end = System.nanoTime();

        int winsA = 0;
        int winsB = 0;
        int timeouts = 0;
        int draws = 0;
        int crashes = 0;
        long turnSum = 0;
        for (GameResult r : results) {
            switch (r.result()) {
                case "A" -> winsA++;
                case "B" -> winsB++;
                case "timeout" -> timeouts++;
                case "draw" -> draws++;
                default -> crashes++;
            }
            turnSum += r.turns();
        }
        System.out.printf(
                Locale.ROOT,
                "summary: games=%d winsA=%d (%s) winsB=%d (%s) timeouts=%d draws=%d crashes=%d mean-turns=%.1f%n",
                games,
                winsA,
                a.getName(),
                winsB,
                b.getName(),
                timeouts,
                draws,
                crashes,
                (double) turnSum / games);

        double total = (end - start) / 1e9;
        System.out.printf(
                Locale.ROOT,
                "throughput: %.3f games/s over %d games in %.1f s (threads=%d)%n",
                games / total,
                games,
                total,
                threads);
        Double first10Rate = null;
        Double after10Rate = null;
        if (games > 10) {
            long[] ends =
                    results.stream().mapToLong(GameResult::endNanos).sorted().toArray();
            double first10 = (ends[9] - start) / 1e9;
            double rest = (end - ends[9]) / 1e9;
            first10Rate = 10 / first10;
            after10Rate = (games - 10) / rest;
            System.out.printf(
                    Locale.ROOT,
                    "throughput-first10: %.3f games/s (first 10 completions in %.1f s)%n",
                    10 / first10,
                    first10);
            System.out.printf(
                    Locale.ROOT,
                    "throughput-after10: %.3f games/s (remaining %d games in %.1f s)%n",
                    (games - 10) / rest,
                    games - 10,
                    rest);
        }
        Map<String, Long> fb = RandomController.fallbackUses();
        System.out.println("fallback-uses: " + (fb.isEmpty() ? "none" : fb));
        if (events != null) {
            events.emit(
                    "run_end",
                    EventLog.fields(
                            "games",
                            games,
                            "wins_a",
                            winsA,
                            "wins_b",
                            winsB,
                            "timeouts",
                            timeouts,
                            "draws",
                            draws,
                            "crashes",
                            crashes,
                            "mean_turns",
                            (double) turnSum / games,
                            "seconds",
                            total,
                            "throughput",
                            games / total,
                            "throughput_first10",
                            first10Rate,
                            "throughput_after10",
                            after10Rate,
                            "fallback_uses",
                            new java.util.TreeMap<>(fb)));
        }
        return crashes == 0 ? 0 : 3;
    }

    static String format(GameResult r) {
        String s = String.format(
                Locale.ROOT,
                "game=%d seed=%d result=%s winner=%s turns=%d life=%d,%d ms=%.0f",
                r.index(),
                r.seed(),
                r.result(),
                r.winner(),
                r.turns(),
                r.lifeA(),
                r.lifeB(),
                r.millis());
        return r.error() == null ? s : s + " error=" + r.error();
    }

    /** Derives a player's RNG seed from the game seed (A = 1, B = 2), so both depend only on --seed. */
    static long playerSeed(long gameSeed, int player) {
        long z = gameSeed * 0x9E3779B97F4A7C15L + player;
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }

    /** Creates a match with two random-choice players; deck A is always player 0. */
    static Match newMatch(Deck a, Deck b, long gameSeed, int maxTurns, BiConsumer<Game, Player> hook) {
        GameRules rules = new GameRules(GameType.Constructed);
        rules.setAppliedVariants(EnumSet.of(GameType.Constructed));
        rules.setGamesPerMatch(1);
        RegisteredPlayer ra = new RegisteredPlayer(a);
        ra.setPlayer(new RandomLobbyPlayer("A", playerSeed(gameSeed, 1), maxTurns, hook));
        RegisteredPlayer rb = new RegisteredPlayer(b);
        rb.setPlayer(new RandomLobbyPlayer("B", playerSeed(gameSeed, 2), maxTurns, hook));
        return new Match(rules, List.of(ra, rb), "brewbot-spike");
    }

    static GameResult playOne(
            Deck a, Deck b, int index, long gameSeed, int maxTurns, BiConsumer<Game, Player> hook, EventLog events) {
        if (events != null) {
            events.emit("game_start", EventLog.fields("game", index, "seed", gameSeed));
        }
        // MyRandom is thread-local in Forge, so each worker thread seeds its own stream per game.
        MyRandom.setRandom(new Random(gameSeed));
        // Forge's AI clears its AiCache at each of its own priority decisions, which RandomController replaces, so
        // nothing else clears it: without this, it keeps every finished game reachable (OutOfMemoryError after about
        // 600 games with the default heap) and its lookups slow down. Per thread with the D-003 patch, so this
        // clears only this worker's cache. Within a game the cache behaves as before (not cleared).
        AiCache.clear();
        long t = System.nanoTime();
        Game game = null;
        EventLog.GameRecorder recorder = null;
        GameResult r;
        try {
            Match match = newMatch(a, b, gameSeed, maxTurns, hook);
            game = match.createGame();
            game.setNoGUIUser();
            if (events != null) {
                recorder = new EventLog.GameRecorder(events, index, gameSeed, game);
                game.subscribeToEvents(recorder);
            }
            match.startGame(game);
            r = result(game, index, gameSeed, maxTurns, t, null);
        } catch (Throwable e) {
            System.err.println("crash in game " + index + " (seed " + gameSeed + "):");
            e.printStackTrace();
            r = result(game, index, gameSeed, maxTurns, t, e.getClass().getSimpleName());
        }
        if (events != null) {
            if (recorder != null) {
                try {
                    recorder.finish();
                } catch (RuntimeException e) {
                    System.err.println("events: last-turn snapshot of game " + index + " failed: " + e);
                }
            }
            events.emit(
                    "game_end",
                    EventLog.fields(
                            "game",
                            index,
                            "seed",
                            gameSeed,
                            "result",
                            r.result(),
                            "winner",
                            r.winner(),
                            "turns",
                            r.turns(),
                            "life",
                            List.of(r.lifeA(), r.lifeB()),
                            "ms",
                            r.millis(),
                            "error",
                            r.error()));
        }
        return r;
    }

    static GameResult result(Game game, int index, long gameSeed, int maxTurns, long startNanos, String error) {
        long end = System.nanoTime();
        double ms = (end - startNanos) / 1e6;
        if (error != null || game == null || game.getOutcome() == null) {
            return new GameResult(
                    index,
                    gameSeed,
                    "crash",
                    "-",
                    game == null ? 0 : game.getPhaseHandler().getTurn(),
                    0,
                    0,
                    ms,
                    end,
                    error == null ? "no outcome" : error);
        }
        GameOutcome o = game.getOutcome();
        List<Player> ps = new ArrayList<>(game.getRegisteredPlayers());
        int lifeA = ps.get(0).getLife();
        int lifeB = ps.get(1).getLife();
        int turns = o.getLastTurnNumber();
        String result;
        String winner;
        if (o.isDraw()) {
            boolean timeout = turns > maxTurns;
            result = timeout ? "timeout" : "draw";
            winner = "-";
            turns = Math.min(turns, maxTurns);
        } else {
            String name = o.getWinningLobbyPlayer().getName();
            result = name;
            winner = (name.equals("A")
                            ? game.getMatch().getPlayers().get(0)
                            : game.getMatch().getPlayers().get(1))
                    .getDeck()
                    .getName();
        }
        return new GameResult(index, gameSeed, result, winner, turns, lifeA, lifeB, ms, end, null);
    }

    // ---------------------------------------------------------------- clone benchmark

    static final class CloneBench {
        private CloneBench() {}

        static int run(Deck a, Deck b, long seed, int maxTurns, int samples, int playouts) {
            List<Double> cloneMs = new ArrayList<>();
            List<Game> kept = new ArrayList<>();
            int[] failures = {0};
            List<String> failureTypes = new ArrayList<>();
            Random sampler = new Random(seed ^ 0x5DEECE66DL);
            int gamesPlayed = 0;
            // Sample about one priority decision in 15 from turn 3 on, at most 10 per game.
            while (cloneMs.size() + failures[0] < samples && gamesPlayed < 10_000) {
                int[] perGame = {0};
                BiConsumer<Game, Player> hook = (game, p) -> {
                    if (game.getPhaseHandler().getTurn() < 3
                            || perGame[0] >= 10
                            || cloneMs.size() + failures[0] >= samples
                            || sampler.nextInt(15) != 0) {
                        return;
                    }
                    perGame[0]++;
                    long t = System.nanoTime();
                    try {
                        Game copy = new GameCopier(game).withStack(true).makeCopy();
                        cloneMs.add((System.nanoTime() - t) / 1e6);
                        if (kept.size() < playouts) {
                            kept.add(copy);
                        }
                    } catch (Throwable e) {
                        failures[0]++;
                        failureTypes.add(e.getClass().getSimpleName() + ": " + e.getMessage());
                    }
                };
                GameResult r = playOne(a, b, gamesPlayed, seed + gamesPlayed, maxTurns, hook, null);
                if (r.error() != null) {
                    System.out.println("source game crashed: " + format(r));
                }
                gamesPlayed++;
            }

            List<Double> sorted = new ArrayList<>(cloneMs);
            sorted.sort(Double::compare);
            double mean =
                    sorted.stream().mapToDouble(Double::doubleValue).average().orElse(Double.NaN);
            double median = sorted.isEmpty()
                    ? Double.NaN
                    : sorted.size() % 2 == 1
                            ? sorted.get(sorted.size() / 2)
                            : (sorted.get(sorted.size() / 2 - 1) + sorted.get(sorted.size() / 2)) / 2;
            double p90 = sorted.isEmpty()
                    ? Double.NaN
                    : sorted.get((int) Math.min(sorted.size() - 1, Math.floor(sorted.size() * 0.9)));
            System.out.printf(
                    Locale.ROOT,
                    "clone: samples=%d failures=%d source-games=%d mean=%.2f ms median=%.2f ms p90=%.2f ms max=%.2f ms%n",
                    cloneMs.size(),
                    failures[0],
                    gamesPlayed,
                    mean,
                    median,
                    p90,
                    sorted.isEmpty() ? Double.NaN : sorted.get(sorted.size() - 1));
            if (!failureTypes.isEmpty()) {
                System.out.println("clone-failures: " + failureTypes);
            }

            // Play each kept copy on to the end. The copy has no priority holder, so priority is given to the player
            // whose turn it is; the rest of the current step passes without actions, then play continues normally.
            int finished = 0;
            int crashed = 0;
            int timedOut = 0;
            for (Game copy : kept) {
                try {
                    copy.getPhaseHandler().setPriority(copy.getPhaseHandler().getPlayerTurn());
                    copy.getPhaseHandler().mainGameLoop();
                    if (!copy.isGameOver()) {
                        crashed++;
                        System.out.println("playout: loop returned without game over");
                    } else if (copy.getOutcome() != null
                            && copy.getOutcome().isDraw()
                            && copy.getPhaseHandler().getTurn() > maxTurns) {
                        timedOut++;
                    } else {
                        finished++;
                    }
                } catch (Throwable e) {
                    crashed++;
                    System.out.println("playout crash: " + e);
                    e.printStackTrace();
                }
            }
            System.out.printf(
                    Locale.ROOT,
                    "playouts: copies=%d finished=%d timeouts=%d crashes=%d%n",
                    kept.size(),
                    finished,
                    timedOut,
                    crashed);
            return failures[0] == 0 && crashed == 0 ? 0 : 3;
        }
    }

    // ---------------------------------------------------------------- argument parsing

    private static Map<String, String> parse(String[] args) throws UsageException {
        List<String> flags = Arrays.asList("quiet", "clone-bench", "list-fallbacks", "help");
        List<String> valued = Arrays.asList(
                "deck-a",
                "deck-b",
                "seed",
                "games",
                "threads",
                "max-turns",
                "forge-gui",
                "samples",
                "playouts",
                "events",
                "label");
        Map<String, String> out = new HashMap<>();
        for (int i = 0; i < args.length; i++) {
            String arg = args[i];
            if (!arg.startsWith("--")) {
                throw new UsageException("unexpected argument " + arg);
            }
            String key = arg.substring(2);
            if (flags.contains(key)) {
                out.put(key, "true");
            } else if (valued.contains(key)) {
                if (i + 1 >= args.length) {
                    throw new UsageException(arg + " needs a value");
                }
                out.put(key, args[++i]);
            } else {
                throw new UsageException("unknown option " + arg);
            }
        }
        return out;
    }

    private static String require(Map<String, String> opt, String key) throws UsageException {
        String v = opt.get(key);
        if (v == null) {
            throw new UsageException("--" + key + " is required");
        }
        return v;
    }

    private static long parseLong(String s, String name) throws UsageException {
        try {
            return Long.parseLong(s);
        } catch (NumberFormatException e) {
            throw new UsageException("--" + name + " must be an integer, got " + s);
        }
    }
}
