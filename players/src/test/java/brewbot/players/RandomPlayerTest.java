// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.players;

import static org.testng.Assert.assertEquals;
import static org.testng.Assert.assertNotEquals;
import static org.testng.Assert.assertTrue;

import brewbot.adapter.Action;
import brewbot.adapter.ActionKind;
import brewbot.adapter.CloneMethod;
import brewbot.adapter.Decision;
import brewbot.adapter.Game;
import brewbot.adapter.State;
import java.util.ArrayList;
import java.util.List;
import org.testng.annotations.Test;

public class RandomPlayerTest {
    /** A paused game that only lists actions: all a random player looks at. */
    private record Listing(List<Action> legalActions) implements Game {
        @Override
        public State state() {
            throw new UnsupportedOperationException();
        }

        @Override
        public Decision decision() {
            throw new UnsupportedOperationException();
        }

        @Override
        public boolean isOver() {
            return false;
        }

        @Override
        public void apply(Action action) {
            throw new UnsupportedOperationException();
        }

        @Override
        public Game clone() {
            return this;
        }

        @Override
        public Game clone(CloneMethod method) {
            return this;
        }

        @Override
        public List<Action> history() {
            return List.of();
        }

        @Override
        public long seed() {
            return 0;
        }

        @Override
        public void close() {}
    }

    private static List<Action> choices(long seed, Game g, int n) {
        RandomPlayer p = new RandomPlayer(seed);
        List<Action> out = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            out.add(p.choose(g));
        }
        return out;
    }

    @Test
    public void choosesLegalActionsReproduciblyFromItsSeed() {
        List<Action> legal = new ArrayList<>();
        legal.add(Action.PASS);
        for (int i = 1; i <= 5; i++) {
            legal.add(new Action(ActionKind.PLAY, i, "card " + i));
        }
        Game g = new Listing(legal);
        List<Action> a = choices(42, g, 200);
        assertEquals(choices(42, g, 200), a);
        assertNotEquals(choices(43, g, 200), a);
        assertTrue(legal.containsAll(a));
        assertTrue(a.containsAll(legal), "every action is chosen sometimes");
    }

    @Test
    public void playerSeedsDependOnGameSeedAndPlayer() {
        assertEquals(RandomPlayer.seedFor(7, 0), RandomPlayer.seedFor(7, 0));
        assertNotEquals(RandomPlayer.seedFor(7, 0), RandomPlayer.seedFor(7, 1));
        assertNotEquals(RandomPlayer.seedFor(7, 0), RandomPlayer.seedFor(8, 0));
    }
}
