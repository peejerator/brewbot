// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.runner;

import brewbot.adapter.Action;
import brewbot.adapter.Engine;
import brewbot.adapter.Game;
import brewbot.adapter.GameSpec;
import brewbot.adapter.State;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicLong;

/**
 * {@code --check-replay}: after each game, plays a new game from the same seed with the recorded actions
 * ({@link Game#history()}) and compares the state at every decision and at the end with the original's.
 */
final class ReplayCheck {
    private final Engine engine;
    private final AtomicLong games = new AtomicLong();
    private final AtomicLong states = new AtomicLong();
    private final AtomicLong differing = new AtomicLong();
    private final List<String> examples = Collections.synchronizedList(new ArrayList<>());

    ReplayCheck(Engine engine) {
        this.engine = engine;
    }

    /** {@code expected}: the original's state before each action of {@code actions}, then its final state. */
    void check(GameSpec spec, List<Action> actions, List<State> expected) {
        games.incrementAndGet();
        GameSpec replaySpec = new GameSpec(spec.deckA(), spec.deckB(), spec.seed(), spec.maxTurns());
        List<State> got = new ArrayList<>();
        try (Game g = engine.newGame(replaySpec)) {
            for (Action a : actions) {
                got.add(g.state());
                if (g.isOver()) {
                    break;
                }
                g.apply(a);
            }
            got.add(g.state());
        } catch (RuntimeException e) {
            got.add(null);
            note(spec, "replay failed: " + e);
        }
        states.addAndGet(expected.size());
        int n = Math.max(expected.size(), got.size());
        for (int i = 0; i < n; i++) {
            State e = i < expected.size() ? expected.get(i) : null;
            State r = i < got.size() ? got.get(i) : null;
            if (e == null || !e.equals(r)) {
                differing.incrementAndGet();
                note(spec, "state " + i + " differs");
                break;
            }
        }
    }

    private void note(GameSpec spec, String what) {
        if (examples.size() < 20) {
            examples.add("seed " + spec.seed() + ": " + what);
        }
    }

    int report() {
        System.out.printf(
                Locale.ROOT,
                "check-replay: games=%d states-compared=%d games-differing=%d%n",
                games.get(),
                states.get(),
                differing.get());
        examples.forEach(e -> System.out.println("  " + e));
        return differing.get() == 0 ? 0 : 3;
    }
}
