// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import static org.testng.Assert.assertEquals;
import static org.testng.Assert.assertFalse;
import static org.testng.Assert.assertNotNull;
import static org.testng.Assert.assertNull;
import static org.testng.Assert.assertThrows;
import static org.testng.Assert.assertTrue;

import brewbot.adapter.Action;
import brewbot.adapter.ActionKind;
import brewbot.adapter.CloneMethod;
import brewbot.adapter.DecisionKind;
import brewbot.adapter.Deck;
import brewbot.adapter.Game;
import brewbot.adapter.GameSpec;
import brewbot.adapter.State;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

/**
 * One short game through the adapter (loads Forge's card database: about 12 s). The full checks are the runner's
 * {@code --check-listing}, {@code --check-replay} and {@code --check-clone}.
 */
public class ForgeGameTest {
    private ForgeEngine engine;
    private Deck burn;
    private Deck stompy;

    @BeforeClass
    public void startEngine() {
        Path root = Path.of("..").toAbsolutePath().normalize();
        engine = ForgeEngine.start(root.resolve("vendor/forge/forge-gui"));
        burn = engine.loadDeck(root.resolve("decks/modern/mono-red-burn.dck"));
        stompy = engine.loadDeck(root.resolve("decks/modern/mono-green-stompy.dck"));
    }

    @Test
    public void aGamePlaysToItsEndAndReplaysExactly() {
        GameSpec spec = new GameSpec(burn, stompy, 5, 100);
        Random rng = new Random(1);
        List<State> states = new ArrayList<>();
        boolean sawPriority = false;
        try (Game g = engine.newGame(spec)) {
            assertThrows(IllegalArgumentException.class, () -> g.apply(new Action(ActionKind.NUMBER, 99, "99")));
            while (!g.isOver()) {
                State s = g.state();
                states.add(s);
                List<Action> legal = g.legalActions();
                assertTrue(legal.size() > 1, "single-option decisions are not asked");
                assertEquals(s.decision(), g.decision());
                sawPriority |= s.decision().kind() == DecisionKind.PRIORITY;
                if (s.decision().kind() == DecisionKind.PRIORITY) {
                    assertEquals(legal.get(0), Action.PASS);
                }
                g.apply(legal.get(rng.nextInt(legal.size())));
            }
            State end = g.state();
            assertNull(end.decision());
            assertNotNull(end.outcome());
            assertNull(end.outcome().error());
            assertTrue(g.legalActions().isEmpty());
            assertThrows(IllegalStateException.class, () -> g.apply(Action.PASS));
            states.add(end);
            assertEquals(g.history().size(), states.size() - 1);

            try (Game r = engine.newGame(new GameSpec(burn, stompy, 5, 100))) {
                for (int i = 0; i < g.history().size(); i++) {
                    assertEquals(r.state(), states.get(i), "state " + i);
                    r.apply(g.history().get(i));
                }
                assertEquals(r.state(), end);
            }
        }
        assertTrue(sawPriority);
    }

    @Test
    public void clonesAreIndependentAndAgree() {
        try (Game g = engine.newGame(new GameSpec(burn, stompy, 11, 100))) {
            Random rng = new Random(2);
            // play to a priority decision in turn 3 or later that can be copied
            while (!g.isOver()
                    && !(g.decision().kind() == DecisionKind.PRIORITY
                            && g.state().turn() >= 3
                            && ((ForgeGame) g).whyNotCopyable() == null)) {
                g.apply(g.legalActions().get(rng.nextInt(g.legalActions().size())));
            }
            assertFalse(g.isOver());
            State s0 = g.state();
            try (Game c = g.clone(CloneMethod.COPY);
                    Game r = g.clone(CloneMethod.REPLAY)) {
                assertEquals(c.state(), s0);
                assertEquals(r.state(), s0);
                assertEquals(c.legalActions(), g.legalActions());
                for (int i = 0; i < 30 && !r.isOver(); i++) {
                    Action a = r.legalActions().get(rng.nextInt(r.legalActions().size()));
                    r.apply(a);
                    c.apply(a);
                    assertEquals(c.state(), r.state(), "after " + (i + 1) + " actions");
                }
                assertEquals(g.state(), s0, "the original is unchanged");
            }
        }
    }
}
