// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import static org.testng.Assert.assertEquals;
import static org.testng.Assert.assertFalse;
import static org.testng.Assert.assertNotNull;
import static org.testng.Assert.assertNull;
import static org.testng.Assert.assertThrows;
import static org.testng.Assert.assertTrue;
import static org.testng.Assert.fail;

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
import java.util.function.BiPredicate;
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

    /** A random action, but plays {@code card} whenever possible, with two targets if it can have more. */
    private static Action steer(Game g, String card, Random rng) {
        List<Action> legal = g.legalActions();
        if (g.decision().source().equals(card) && g.decision().chosen().size() == 2 && legal.contains(Action.DONE)) {
            return Action.DONE; // with three targets, three damage can be divided in one way only: not a decision
        }
        for (Action a : legal) {
            if (a.kind() == ActionKind.PLAY && a.label().startsWith(card + ":")) {
                return a;
            }
        }
        return legal.get(rng.nextInt(legal.size()));
    }

    /** Plays a game with {@link #steer}, checks its replay state by state, and returns it ended. */
    private Game playAndReplay(GameSpec spec, String card, BiPredicate<State, State> seen) {
        Random rng = new Random(spec.seed());
        List<State> states = new ArrayList<>();
        boolean found = false;
        Game g = engine.newGame(spec);
        while (!g.isOver()) {
            State before = g.state();
            g.apply(steer(g, card, rng));
            states.add(g.state());
            found |= seen.test(before, g.state());
        }
        assertNull(g.state().outcome().error());
        try (Game r = engine.newGame(spec)) {
            for (int i = 0; i < states.size(); i++) {
                r.apply(g.history().get(i));
                assertEquals(r.state(), states.get(i), "state " + i);
            }
        }
        return found ? g : null;
    }

    private Deck check(String name) {
        return engine.loadDeck(Path.of("..").toAbsolutePath().normalize().resolve("decks/checks/" + name + ".dck"));
    }

    private void someGameAsks(Deck a, String card, BiPredicate<State, State> seen) {
        Deck b = check("layouts-turns");
        for (long seed = 1; seed <= 12; seed++) {
            Game g = playAndReplay(new GameSpec(a, b, seed, 100), card, seen);
            if (g != null) {
                g.close();
                return;
            }
        }
        fail("not seen in any game with " + card);
    }

    /** Arc Lightning, Electrolyze, Fire // Ice: without the division the game crashed when the spell resolved. */
    @Test
    public void anAmountIsDividedAmongTargets() {
        someGameAsks(
                check("flashback-storm"),
                "Arc Lightning",
                (s, next) -> s.decision().kind() == DecisionKind.NUMBER
                        && s.decision().prompt().startsWith("how much to "));
    }

    /** A counterspell targets the spell, not its card: a creature spell goes from the stack to the graveyard. */
    @Test
    public void spellsOnTheStackCanBeTargeted() {
        someGameAsks(
                burn,
                "Circular Logic",
                (s, next) -> s.stack().stream()
                        .filter(i -> i.description().contains(" - Creature "))
                        .anyMatch(i -> next.players().get(i.controller()).graveyard().stream()
                                .anyMatch(c -> c.id() == i.source())));
    }

    @Test
    public void theDefaultCloneIsAReplay() {
        try (Game g = engine.newGame(new GameSpec(burn, stompy, 3, 100))) {
            for (int i = 0; i < 25; i++) {
                g.apply(g.legalActions().get(0));
            }
            try (Game c = g.clone()) {
                assertEquals(c.state(), g.state());
                assertEquals(c.legalActions(), g.legalActions());
                assertEquals(c.history(), g.history());
            }
        }
    }
}
