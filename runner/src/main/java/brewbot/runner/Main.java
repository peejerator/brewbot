// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.runner;

import brewbot.adapter.Deck;
import brewbot.adapter.Engine;
import brewbot.adapter.Game;
import brewbot.adapter.GameSpec;
import brewbot.adapter.Outcome;
import brewbot.adapter.PlayerView;
import brewbot.adapter.State;
import brewbot.adapter.TurnSummary;
import brewbot.adapter.forge.ForgeEngine;
import brewbot.adapter.forge.ListingCheck;
import brewbot.players.Player;
import brewbot.players.RandomPlayer;
import java.io.IOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Consumer;

/**
 * Runner: plays seeded batches of games between two random players through the engine adapter, and runs the adapter's
 * checks. Output and events follow the engine spike's runner. See {@code docs/research/adapter.md}.
 */
public final class Main {
    private static final String USAGE = String.join(
            "\n",
            "usage: runner --deck-a FILE --deck-b FILE --seed N [--games N] [options]",
            "       runner --deck-a FILE --deck-b FILE --seed N --games N --check-listing|--check-replay [options]",
            "       runner --deck-a FILE --deck-b FILE --seed N --games N --check-clone [--samples N] [--copies-only] [options]",
            "       runner --list-fallbacks",
            "",
            "options:",
            "  --games N        games to play (default 1); game i uses seed N+i",
            "  --threads N      worker threads (default 1); each game also runs on a thread of its own",
            "  --max-turns N    turn cap; a game still running after turn N is a timeout (default 100)",
            "  --forge-gui DIR  Forge's forge-gui directory, holding res/ (default vendor/forge/forge-gui)",
            "  --quiet          print only the summary, not one line per game",
            "  --events DIR     also write run, game and per-turn events as JSON Lines to a new file in DIR",
            "                   (DIR/LABEL.jsonl, or DIR/seed<N>-pid<PID>.jsonl without --label)",
            "  --label TEXT     name of this run in its events (letters, digits, '.', '_', '-')",
            "",
            "checks (each plays the games as a batch would and exits 3 on any difference):",
            "  --check-listing  compare every priority listing with the engine spike's legalPlays",
            "  --check-replay   replay each finished game from its seed and actions; compare every state",
            "  --check-clone    clone at sampled decisions and check the clone properties, copy against replay",
            "  --samples N      check-clone: decisions sampled per game (default 4)",
            "  --copies-only    check-clone: sample only decisions that can be copied");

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

    record Options(
            Path deckA,
            Path deckB,
            long seed,
            int games,
            int threads,
            int maxTurns,
            boolean quiet,
            String events,
            String label,
            int samples,
            boolean copiesOnly) {}

    private static int run(String[] args) throws UsageException {
        Map<String, String> opt = parse(args);
        if (opt.containsKey("help")) {
            System.out.println(USAGE);
            return 0;
        }
        Path forgeGui = Path.of(opt.getOrDefault("forge-gui", "vendor/forge/forge-gui"));
        if (opt.containsKey("list-fallbacks")) {
            ForgeEngine engine = startEngine(forgeGui);
            if (engine == null) {
                return 2;
            }
            System.out.println("Decisions asked through the adapter (PlayerController callbacks overridden):");
            engine.decisionCallbacks().forEach(m -> System.out.println("  " + m));
            System.out.println("Decisions left to Forge's AI (counted per run as fallback-uses):");
            engine.fallbackDecisions().forEach(m -> System.out.println("  " + m));
            return 0;
        }
        Options o = new Options(
                Path.of(require(opt, "deck-a")),
                Path.of(require(opt, "deck-b")),
                parseLong(require(opt, "seed"), "seed"),
                (int) parseLong(opt.getOrDefault("games", "1"), "games"),
                (int) parseLong(opt.getOrDefault("threads", "1"), "threads"),
                (int) parseLong(opt.getOrDefault("max-turns", "100"), "max-turns"),
                opt.containsKey("quiet"),
                opt.get("events"),
                opt.get("label"),
                (int) parseLong(opt.getOrDefault("samples", "4"), "samples"),
                opt.containsKey("copies-only"));
        if (o.label() != null && !o.label().matches("[A-Za-z0-9._-]{1,100}")) {
            throw new UsageException("--label may contain only letters, digits, '.', '_' and '-'");
        }
        if (o.games() < 1 || o.threads() < 1 || o.maxTurns() < 1 || o.samples() < 1) {
            throw new UsageException("--games, --threads, --max-turns and --samples must be positive");
        }
        long checks = Arrays.asList("check-listing", "check-replay", "check-clone").stream()
                .filter(opt::containsKey)
                .count();
        if (checks > 1) {
            throw new UsageException("give at most one of --check-listing, --check-replay, --check-clone");
        }

        long t0 = System.nanoTime();
        ForgeEngine engine = startEngine(forgeGui);
        if (engine == null) {
            return 2;
        }
        Deck a;
        Deck b;
        try {
            a = engine.loadDeck(o.deckA());
            b = engine.loadDeck(o.deckB());
        } catch (IllegalArgumentException e) {
            System.err.println("error: " + e.getMessage());
            return 1;
        }
        double initSeconds = (System.nanoTime() - t0) / 1e9;
        System.out.printf(
                Locale.ROOT, "init: %.1f s (JVM start excluded; card database and decks loaded)%n", initSeconds);
        System.out.printf(
                Locale.ROOT,
                "decks: A=%s B=%s seed=%d games=%d threads=%d max-turns=%d%n",
                a.name(),
                b.name(),
                o.seed(),
                o.games(),
                o.threads(),
                o.maxTurns());

        if (opt.containsKey("check-clone")) {
            return CloneCheck.run(engine, a, b, o);
        }
        ListingCheck listing = opt.containsKey("check-listing") ? engine.enableListingCheck() : null;
        boolean checkReplay = opt.containsKey("check-replay");

        EventLog events = null;
        if (o.events() != null) {
            String name = o.label() != null
                    ? o.label()
                    : "seed" + o.seed() + "-pid" + ProcessHandle.current().pid();
            try {
                events = EventLog.create(Path.of(o.events()), name);
            } catch (IOException e) {
                System.err.println("error: cannot create events file " + name + ".jsonl in " + o.events() + ": " + e);
                return 2;
            }
            System.err.println("events: " + events.file());
            events.emit(
                    "run_start",
                    EventLog.fields(
                            "label",
                            o.label(),
                            "pid",
                            ProcessHandle.current().pid(),
                            "deck_a",
                            a.name(),
                            "deck_b",
                            b.name(),
                            "deck_a_file",
                            o.deckA().toString(),
                            "deck_b_file",
                            o.deckB().toString(),
                            "seed",
                            o.seed(),
                            "games",
                            o.games(),
                            "threads",
                            o.threads(),
                            "max_turns",
                            o.maxTurns(),
                            "init_s",
                            initSeconds));
        }
        int status;
        try {
            ReplayCheck replay = checkReplay ? new ReplayCheck(engine) : null;
            status = playBatch(engine, a, b, o, events, replay);
            if (listing != null) {
                status = Math.max(status, reportListing(listing));
            }
            if (replay != null) {
                status = Math.max(status, replay.report());
            }
        } finally {
            if (events != null) {
                try {
                    events.close();
                } catch (IOException e) {
                    System.err.println("error: closing events file: " + e);
                }
            }
        }
        return status;
    }

    static ForgeEngine startEngine(Path forgeGui) {
        try {
            return ForgeEngine.start(forgeGui);
        } catch (IllegalArgumentException e) {
            System.err.println("error: " + e.getMessage());
            return null;
        }
    }

    private static int reportListing(ListingCheck c) {
        System.out.printf(
                Locale.ROOT,
                "check-listing: priority-states=%d plays-listed=%d differing-states=%d%n",
                c.states(),
                c.actions(),
                c.differing());
        c.examples().forEach(e -> System.out.println("  " + e));
        return c.differing() == 0 ? 0 : 3;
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

    static ExecutorService pool(int threads) {
        AtomicInteger n = new AtomicInteger();
        ThreadFactory f = r -> new Thread(r, "runner-" + n.incrementAndGet());
        return Executors.newFixedThreadPool(threads, f);
    }

    private static int playBatch(Engine engine, Deck a, Deck b, Options o, EventLog events, ReplayCheck replay) {
        ExecutorService pool = pool(o.threads());
        long start = System.nanoTime();
        List<Future<GameResult>> futures = new ArrayList<>();
        for (int i = 0; i < o.games(); i++) {
            final int idx = i;
            futures.add(pool.submit(() -> playOne(engine, a, b, idx, o.seed() + idx, o.maxTurns(), events, replay)));
        }
        List<GameResult> results = new ArrayList<>();
        for (Future<GameResult> f : futures) {
            try {
                GameResult r = f.get();
                results.add(r);
                if (!o.quiet()) {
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
        int games = o.games();
        System.out.printf(
                Locale.ROOT,
                "summary: games=%d winsA=%d (%s) winsB=%d (%s) timeouts=%d draws=%d crashes=%d mean-turns=%.1f%n",
                games,
                winsA,
                a.name(),
                winsB,
                b.name(),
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
                o.threads());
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
                    first10Rate,
                    first10);
            System.out.printf(
                    Locale.ROOT,
                    "throughput-after10: %.3f games/s (remaining %d games in %.1f s)%n",
                    after10Rate,
                    games - 10,
                    rest);
        }
        Map<String, Long> fb = engine.fallbackUses();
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
                            new TreeMap<>(fb)));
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

    /** The two random players of game {@code gameSeed}: player 0 plays deck A. */
    static Player[] players(long gameSeed) {
        return new Player[] {
            new RandomPlayer(RandomPlayer.seedFor(gameSeed, 0)), new RandomPlayer(RandomPlayer.seedFor(gameSeed, 1))
        };
    }

    static GameResult playOne(
            Engine engine,
            Deck a,
            Deck b,
            int index,
            long gameSeed,
            int maxTurns,
            EventLog events,
            ReplayCheck replay) {
        if (events != null) {
            events.emit("game_start", EventLog.fields("game", index, "seed", gameSeed));
        }
        long t = System.nanoTime();
        Consumer<TurnSummary> turns = events == null ? null : s -> events.emit("turn", turnFields(index, gameSeed, s));
        GameResult r;
        GameSpec spec = new GameSpec(a, b, gameSeed, maxTurns, turns);
        try (Game game = engine.newGame(spec)) {
            Player[] players = players(gameSeed);
            List<State> states = replay == null ? null : new ArrayList<>();
            while (!game.isOver()) {
                if (states != null) {
                    states.add(game.state());
                }
                game.apply(players[game.decision().player()].choose(game));
            }
            State end = game.state();
            if (replay != null) {
                states.add(end);
                replay.check(spec, game.history(), states);
            }
            r = result(end, index, gameSeed, a, b, t);
        } catch (RuntimeException e) {
            System.err.println("crash in game " + index + " (seed " + gameSeed + "):");
            e.printStackTrace();
            long now = System.nanoTime();
            r = new GameResult(
                    index,
                    gameSeed,
                    "crash",
                    "-",
                    0,
                    0,
                    0,
                    (now - t) / 1e6,
                    now,
                    e.getClass().getSimpleName());
        }
        if (events != null) {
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

    private static Map<String, Object> turnFields(int index, long seed, TurnSummary s) {
        List<Object> players = new ArrayList<>();
        for (TurnSummary.Player p : s.players()) {
            players.add(EventLog.fields(
                    "name", p.name(),
                    "life", p.life(),
                    "library", p.library(),
                    "hand", p.hand(),
                    "battlefield", p.battlefield(),
                    "graveyard", p.graveyard()));
        }
        return EventLog.fields(
                "game",
                index,
                "seed",
                seed,
                "turn",
                s.turn(),
                "active",
                s.active(),
                "players",
                players,
                "log",
                s.log());
    }

    static GameResult result(State end, int index, long gameSeed, Deck a, Deck b, long startNanos) {
        long now = System.nanoTime();
        double ms = (now - startNanos) / 1e6;
        Outcome o = end.outcome();
        List<PlayerView> ps = end.players();
        int lifeA = ps.isEmpty() ? 0 : ps.get(0).life();
        int lifeB = ps.size() < 2 ? 0 : ps.get(1).life();
        if (o.error() != null) {
            return new GameResult(index, gameSeed, "crash", "-", o.turns(), 0, 0, ms, now, o.error());
        }
        if (o.winner() < 0) {
            return new GameResult(
                    index, gameSeed, o.timeout() ? "timeout" : "draw", "-", o.turns(), lifeA, lifeB, ms, now, null);
        }
        String result = o.winner() == 0 ? "A" : "B";
        String winner = o.winner() == 0 ? a.name() : b.name();
        return new GameResult(index, gameSeed, result, winner, o.turns(), lifeA, lifeB, ms, now, null);
    }

    // ---------------------------------------------------------------- argument parsing

    private static Map<String, String> parse(String[] args) throws UsageException {
        List<String> flags = Arrays.asList(
                "quiet", "list-fallbacks", "help", "check-listing", "check-replay", "check-clone", "copies-only");
        List<String> valued = Arrays.asList(
                "deck-a", "deck-b", "seed", "games", "threads", "max-turns", "forge-gui", "events", "label", "samples");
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
