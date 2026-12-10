// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.players;

import brewbot.adapter.Action;
import brewbot.adapter.Game;
import java.util.List;
import java.util.Random;

/**
 * Chooses uniformly at random among the legal actions of each decision, with its own seeded generator. A choice made
 * in steps (a subset, targets, attackers) is uniform at each step, not over the whole choice.
 */
public final class RandomPlayer implements Player {
    private final Random rng;

    public RandomPlayer(long seed) {
        this.rng = new Random(seed);
    }

    @Override
    public Action choose(Game game) {
        List<Action> legal = game.legalActions();
        return legal.get(rng.nextInt(legal.size()));
    }

    /** Derives a player's seed from a game seed (player 0 is deck A), so that both depend only on the game seed. */
    public static long seedFor(long gameSeed, int player) {
        // SplitMix64 finalizer over the game seed: as the engine spike's Main.playerSeed, with players numbered 1 and 2
        long z = gameSeed * 0x9E3779B97F4A7C15L + (player + 1);
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }
}
