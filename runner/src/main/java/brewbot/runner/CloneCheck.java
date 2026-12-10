// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.runner;

import brewbot.adapter.Action;
import brewbot.adapter.CardView;
import brewbot.adapter.CloneMethod;
import brewbot.adapter.DecisionKind;
import brewbot.adapter.Deck;
import brewbot.adapter.Engine;
import brewbot.adapter.Game;
import brewbot.adapter.GameSpec;
import brewbot.adapter.PlayerView;
import brewbot.adapter.State;
import brewbot.players.Player;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;

/**
 * {@code --check-clone}: the clone properties of the adapter specification, checked at decisions sampled from each game.
 *
 * <p>At each sampled decision of a game {@code g}: a replay clone {@code r} and, where the decision can be copied, a
 * copy clone {@code c} are made. Each must show the same state and legal actions as {@code g}. Then {@code r} is played
 * to the end with random actions, and the same actions are applied to {@code c}: the two must agree at every step
 * (copy against replay). {@code g} must be unchanged by all that. Finally the first {@link #STEPS_ON_ORIGINAL} of those
 * actions are applied to {@code g} itself, which must agree with {@code r} step by step, and {@code g} plays on with its
 * own players. Decisions are sampled with probability 1/10 at priority and 1/4 elsewhere, at most {@code --samples} per
 * game, the sampling seeded from the game seed.
 */
final class CloneCheck {
    static final int STEPS_ON_ORIGINAL = 20;

    private CloneCheck() {}

    private static final class Tally {
        int points;
        int copies;
        int replays;
        long stepsCompared;
        int differences;
        final Map<String, Integer> byKind = new TreeMap<>();
        final List<Double> copyMs = new ArrayList<>();
        final List<Double> replayMs = new ArrayList<>();
        final List<String> examples = new ArrayList<>();

        void diff(long seed, String what) {
            differences++;
            if (examples.size() < 30) {
                examples.add("seed " + seed + ": " + what);
            }
        }
    }

    static int run(Engine engine, Deck a, Deck b, Main.Options o) {
        Tally t = new Tally();
        int crashes = 0;
        for (int i = 0; i < o.games(); i++) {
            long seed = o.seed() + i;
            try {
                checkGame(engine, new GameSpec(a, b, seed, o.maxTurns()), o.samples(), t);
            } catch (RuntimeException e) {
                crashes++;
                System.err.println("crash in clone check of seed " + seed + ":");
                e.printStackTrace();
            }
        }
        System.out.printf(
                Locale.ROOT,
                "check-clone: games=%d points=%d %s copies=%d replays=%d steps-compared=%d differences=%d crashes=%d%n",
                o.games(),
                t.points,
                t.byKind,
                t.copies,
                t.replays,
                t.stepsCompared,
                t.differences,
                crashes);
        int priority = t.byKind.getOrDefault("PRIORITY", 0);
        System.out.printf(
                Locale.ROOT,
                "copyable: %d of %d sampled priority decisions (%.0f%%)%n",
                t.copies,
                priority,
                priority == 0 ? 0.0 : 100.0 * t.copies / priority);
        System.out.println("clone-copy-ms: " + stats(t.copyMs));
        System.out.println("clone-replay-ms: " + stats(t.replayMs));
        t.examples.forEach(e -> System.out.println("  " + e));
        return t.differences == 0 && crashes == 0 ? 0 : 3;
    }

    private static void checkGame(Engine engine, GameSpec spec, int samples, Tally t) {
        Random sampler = new Random(spec.seed() ^ 0x5DEECE66DL);
        Player[] players = Main.players(spec.seed());
        int taken = 0;
        try (Game g = engine.newGame(spec)) {
            while (!g.isOver()) {
                boolean priority = g.decision().kind() == DecisionKind.PRIORITY;
                if (taken < samples && sampler.nextInt(priority ? 10 : 4) == 0) {
                    taken++;
                    checkPoint(g, new Random(sampler.nextLong()), t);
                    if (g.isOver()) {
                        break;
                    }
                }
                g.apply(players[g.decision().player()].choose(g));
            }
        }
    }

    private static void checkPoint(Game g, Random rng, Tally t) {
        long seed = g.seed();
        State s0 = g.state();
        List<Action> l0 = g.legalActions();
        t.points++;
        t.byKind.merge(s0.decision().kind().toString(), 1, Integer::sum);

        long t0 = System.nanoTime();
        Game r = g.clone(CloneMethod.REPLAY);
        t.replayMs.add((System.nanoTime() - t0) / 1e6);
        t.replays++;
        Game c = null;
        try {
            t0 = System.nanoTime();
            c = g.clone(CloneMethod.COPY);
            t.copyMs.add((System.nanoTime() - t0) / 1e6);
            t.copies++;
        } catch (UnsupportedOperationException e) {
            // not copyable here: AUTO replays
        }
        try {
            compare(seed, "replay clone at its start", s0, l0, r, t);
            if (c != null) {
                compare(seed, "copy clone at its start", s0, l0, c, t);
            }
            // Play the replay clone to the end; the copy follows with the same actions.
            List<Action> actions = new ArrayList<>();
            List<State> states = new ArrayList<>();
            List<List<Action>> legals = new ArrayList<>();
            boolean copyAgrees = c != null;
            while (!r.isOver()) {
                List<Action> legal = r.legalActions();
                Action a = legal.get(rng.nextInt(legal.size()));
                actions.add(a);
                r.apply(a);
                states.add(r.state());
                legals.add(r.legalActions());
                if (copyAgrees) {
                    c.apply(a);
                    copyAgrees = compare(seed, "copy vs replay after " + actions.size() + " actions", r, c, t);
                }
            }
            // The original is unchanged by what was done to its clones.
            compare(seed, "original after its clones played on", s0, l0, g, t);
            // The same actions on the original give the same states as on the clone.
            for (int i = 0; i < actions.size() && i < STEPS_ON_ORIGINAL && !g.isOver(); i++) {
                g.apply(actions.get(i));
                if (!compare(
                        seed, "original vs replay after " + (i + 1) + " actions", states.get(i), legals.get(i), g, t)) {
                    break;
                }
            }
        } finally {
            r.close();
            if (c != null) {
                c.close();
            }
        }
    }

    private static boolean compare(long seed, String where, State s, List<Action> l, Game g, Tally t) {
        t.stepsCompared++;
        State gs = g.state();
        if (!s.equals(gs)) {
            t.diff(seed, where + ": states differ: " + firstDifference(s, gs));
            return false;
        }
        if (!l.equals(g.legalActions())) {
            t.diff(seed, where + ": legal actions differ: " + l + " vs " + g.legalActions());
            return false;
        }
        return true;
    }

    private static boolean compare(long seed, String where, Game a, Game b, Tally t) {
        return compare(seed, where, a.state(), a.legalActions(), b, t);
    }

    /** A short description of where two states first differ: the first differing field, card by card in zones. */
    static String firstDifference(State a, State b) {
        if (a.turn() != b.turn() || !a.phase().equals(b.phase())) {
            return "turn/phase " + a.turn() + " " + a.phase() + " vs " + b.turn() + " " + b.phase();
        }
        if (!a.stack().equals(b.stack())) {
            return "stack " + a.stack() + " vs " + b.stack();
        }
        for (int i = 0; i < Math.min(a.players().size(), b.players().size()); i++) {
            PlayerView pa = a.players().get(i);
            PlayerView pb = b.players().get(i);
            if (pa.equals(pb)) {
                continue;
            }
            String[] zones = {"library", "hand", "battlefield", "graveyard", "exile", "command"};
            List<List<CardView>> za =
                    List.of(pa.library(), pa.hand(), pa.battlefield(), pa.graveyard(), pa.exile(), pa.command());
            List<List<CardView>> zb =
                    List.of(pb.library(), pb.hand(), pb.battlefield(), pb.graveyard(), pb.exile(), pb.command());
            for (int z = 0; z < zones.length; z++) {
                List<CardView> ca = za.get(z);
                List<CardView> cb = zb.get(z);
                for (int k = 0; k < Math.max(ca.size(), cb.size()); k++) {
                    CardView x = k < ca.size() ? ca.get(k) : null;
                    CardView y = k < cb.size() ? cb.get(k) : null;
                    if (x == null || !x.equals(y)) {
                        return "player " + i + " " + zones[z] + "[" + k + "]: " + x + " vs " + y;
                    }
                }
            }
            return "player " + i + ": life " + pa.life() + " vs " + pb.life() + ", counters " + pa.counters() + " vs "
                    + pb.counters() + ", pool '" + pa.manaPool() + "' vs '" + pb.manaPool() + "', lands played "
                    + pa.landsPlayedThisTurn() + " vs " + pb.landsPlayedThisTurn() + ", lost " + pa.lost() + " vs "
                    + pb.lost();
        }
        if (a.decision() != null && !a.decision().equals(b.decision())) {
            return "decision " + a.decision() + " vs " + b.decision();
        }
        return "outcome " + a.outcome() + " vs " + b.outcome();
    }

    static String stats(List<Double> ms) {
        if (ms.isEmpty()) {
            return "none";
        }
        List<Double> s = new ArrayList<>(ms);
        s.sort(Double::compare);
        double mean = s.stream().mapToDouble(Double::doubleValue).average().orElse(Double.NaN);
        double median = s.size() % 2 == 1 ? s.get(s.size() / 2) : (s.get(s.size() / 2 - 1) + s.get(s.size() / 2)) / 2;
        double p90 = s.get((int) Math.min(s.size() - 1, Math.floor(s.size() * 0.9)));
        return String.format(
                Locale.ROOT,
                "n=%d mean=%.2f median=%.2f p90=%.2f max=%.2f",
                s.size(),
                mean,
                median,
                p90,
                s.get(s.size() - 1));
    }
}
