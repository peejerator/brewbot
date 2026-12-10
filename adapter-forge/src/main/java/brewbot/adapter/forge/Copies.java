// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import com.google.common.collect.HashMultiset;
import com.google.common.collect.Multimap;
import forge.game.Game;
import forge.game.card.Card;
import forge.game.phase.Phase;
import forge.game.phase.PhaseHandler;
import forge.game.player.Player;
import forge.game.trigger.Trigger;
import forge.game.trigger.TriggerHandler;
import forge.game.zone.ZoneType;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * What {@link forge.ai.simulation.GameCopier} leaves out when the copy is to resume at a priority decision, and when
 * copying is not possible.
 *
 * <p>The copier copies the game state but not the paused main loop: who holds priority, who received it first in this
 * round of passes ({@code pFirstPriority}), and the step counters of {@link PhaseHandler} are private fields with no
 * setter. They are read and written here by reflection rather than through a Forge patch: the fields are checked when
 * this class loads, so a Forge pin that renames them fails at once instead of copying wrongly.
 */
final class Copies {
    private static final Field TRIGGER_MAX_ID = field(Trigger.class, "maxId");
    private static final Field SIMULATION_COPY = field(Game.class, "simulationCopy");
    private static final Field EXTRA_TURNS = field(PhaseHandler.class, "extraTurns");
    private static final Field EXTRA_PHASES = field(PhaseHandler.class, "extraPhases");
    /** Players held by the phase handler, mapped to the copy's players by index. */
    private static final List<Field> PLAYER_FIELDS = List.of(
            field(PhaseHandler.class, "pPlayerPriority"),
            field(PhaseHandler.class, "pFirstPriority"),
            field(PhaseHandler.class, "playerPreviousTurn"));
    /** Every other int and boolean field of the phase handler (turn, step counters, givePriorityToPlayer, ...). */
    private static final List<Field> SCALAR_FIELDS = scalarFields(PhaseHandler.class);
    /** The int, long and boolean fields of a player: per-turn counts and flags the copier does not all copy. */
    private static final List<Field> PLAYER_SCALARS = scalarFields(Player.class);
    /** Commands a phase runs later (at its start, until its end, ...): closures over the original game's objects. */
    private static final List<Field> PHASE_COMMANDS = List.of(
            field(Phase.class, "at"),
            field(Phase.class, "until"),
            field(Phase.class, "untilMap"),
            field(Phase.class, "untilEndMap"),
            field(Phase.class, "registerMap"));
    /** Commands a card runs when it leaves play, untaps, changes controller, ...: closures too. */
    private static final List<Field> CARD_COMMANDS = List.of(
            field(Card.class, "leavePlayCommandList"),
            field(Card.class, "untapCommandList"),
            field(Card.class, "changeControllerCommandList"),
            field(Card.class, "unattachCommandList"),
            field(Card.class, "faceupCommandList"),
            field(Card.class, "facedownCommandList"),
            field(Card.class, "phaseOutCommandList"));

    private static final List<Field> DELAYED_TRIGGERS = List.of(
            field(TriggerHandler.class, "delayedTriggers"),
            field(TriggerHandler.class, "thisTurnDelayedTriggers"),
            field(TriggerHandler.class, "playerDefinedDelayedTriggers"));

    private Copies() {}

    private static Field field(Class<?> c, String name) {
        try {
            Field f = c.getDeclaredField(name);
            f.setAccessible(true);
            return f;
        } catch (NoSuchFieldException e) {
            throw new ExceptionInInitializerError("Forge changed: no field " + c.getName() + "." + name);
        }
    }

    private static List<Field> scalarFields(Class<?> c) {
        List<Field> out = new ArrayList<>();
        for (Field f : c.getDeclaredFields()) {
            int m = f.getModifiers();
            if (!Modifier.isStatic(m)
                    && !Modifier.isFinal(m)
                    && (f.getType() == int.class || f.getType() == long.class || f.getType() == boolean.class)) {
                f.setAccessible(true);
                out.add(f);
            }
        }
        if (out.isEmpty()) {
            throw new ExceptionInInitializerError("Forge changed: no scalar fields in " + c.getName());
        }
        return out;
    }

    /**
     * The current thread's trigger id counter (patch 0001 makes it per thread): a one-element array, so that the thread
     * of a copy can continue the numbering of the game it copies.
     */
    static int[] triggerCounterOfThisThread() {
        try {
            return (int[]) ((ThreadLocal<?>) TRIGGER_MAX_ID.get(null)).get();
        } catch (IllegalAccessException | ClassCastException e) {
            throw new IllegalStateException("Forge's Trigger.maxId is not the per-thread counter of patch 0001", e);
        }
    }

    /**
     * Null if a paused priority decision of {@code g} can be copied and resumed, else why not. The copier leaves out what
     * is pending (commands, delayed triggers) and abilities on the stack, so a game holding any of these is not copied.
     * It leaves out more than that (per-turn history, links between cards, ...), which is not excluded here, because
     * hardly any decision would remain: so copies are approximate and never the default (D-006).
     */
    static String whyNotCopyable(Game g) {
        if (!g.getStack().isEmpty() || g.getStack().hasSimultaneousStackEntries()) {
            return "the stack is not empty";
        }
        try {
            PhaseHandler ph = g.getPhaseHandler();
            if (!((Collection<?>) EXTRA_TURNS.get(ph)).isEmpty() || !((Map<?, ?>) EXTRA_PHASES.get(ph)).isEmpty()) {
                return "extra turns or phases are pending";
            }
            for (Phase phase : List.of(
                    g.getUntap(),
                    g.getUpkeep(),
                    g.getBeginOfCombat(),
                    g.getEndOfCombat(),
                    g.getEndOfTurn(),
                    g.getCleanup())) {
                for (Field f : PHASE_COMMANDS) {
                    if (!isEmpty(f.get(phase))) {
                        return "a phase command is pending (" + f.getName() + ")";
                    }
                }
            }
            if (!g.sbaCheckedCommandList.isEmpty()) {
                return "a state-based-action command is pending";
            }
            for (Field f : DELAYED_TRIGGERS) {
                if (!isEmpty(f.get(g.getTriggerHandler()))) {
                    return "a delayed trigger is pending";
                }
            }
            for (Card c : g.getCardsInGame()) {
                for (Field f : CARD_COMMANDS) {
                    if (!isEmpty(f.get(c))) {
                        return "a card command is pending (" + f.getName() + ")";
                    }
                }
            }
        } catch (IllegalAccessException e) {
            throw new IllegalStateException(e);
        }
        return null;
    }

    private static boolean isEmpty(Object o) {
        if (o == null) {
            return true;
        }
        if (o instanceof Collection<?> c) {
            return c.isEmpty();
        }
        if (o instanceof Map<?, ?> m) {
            return m.isEmpty();
        }
        if (o instanceof Multimap<?, ?> m) {
            return m.isEmpty();
        }
        throw new IllegalStateException("Forge changed: unexpected command holder " + o.getClass());
    }

    /**
     * Makes {@code copy}, just made from {@code orig} by the copier, resume where {@code orig} is paused: the main loop's
     * priority state and step counters, and the game treated as a real game rather than an AI simulation.
     */
    static void prepareToResume(Game orig, Game copy) {
        try {
            SIMULATION_COPY.setBoolean(copy, false);
            PhaseHandler from = orig.getPhaseHandler();
            PhaseHandler to = copy.getPhaseHandler();
            for (Field f : SCALAR_FIELDS) {
                f.set(to, f.get(from));
            }
            for (Player p : orig.getRegisteredPlayers()) {
                Player q = copy.getRegisteredPlayers().get(ForgeGame.indexOf(orig, p));
                for (Field f : PLAYER_SCALARS) {
                    f.set(q, f.get(p));
                }
            }
            for (Field f : PLAYER_FIELDS) {
                Player p = (Player) f.get(from);
                f.set(to, p == null ? null : copy.getRegisteredPlayers().get(ForgeGame.indexOf(orig, p)));
            }
        } catch (IllegalAccessException e) {
            throw new IllegalStateException(e);
        }
        // The copier copies counters only for cards on the battlefield; a suspended card in exile keeps its time
        // counters.
        Map<Integer, Card> byId = new HashMap<>();
        for (Card c : copy.getCardsInGame()) {
            byId.put(c.getId(), c);
        }
        for (Card c : orig.getCardsInGame()) {
            if (!c.isInZone(ZoneType.Battlefield) && !c.getCounters().isEmpty()) {
                Card q = byId.get(c.getId());
                if (q != null) {
                    q.setCounters(HashMultiset.create(c.getCounters()));
                }
            }
        }
        copy.copyLastState();
    }
}
