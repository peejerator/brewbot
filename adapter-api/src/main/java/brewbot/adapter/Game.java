// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.util.List;

/**
 * One game, paused at a decision of one of its players or ended. The four operations of the adapter specification
 * ({@code docs/research/engine-spike.md}): {@link #state()}, {@link #legalActions()}, {@link #apply(Action)} and
 * {@link #clone()}.
 *
 * <p>A game is fully reproducible from its seed and the actions applied to it ({@link #history()}). Games are
 * independent of each other, including when used from different threads; one game must not be used from two threads
 * at once. Every game ends, at the turn cap if necessary, which is reported as a timeout. Close a game that is no
 * longer needed: an engine may hold a thread for each unfinished game.
 */
public interface Game extends AutoCloseable {
    /** The current state: the pending decision, or the outcome once the game has ended. */
    State state();

    /** {@code state().decision()} without reading the rest of the state: the pending decision, or null once ended. */
    Decision decision();

    /** {@code state().isOver()} without reading the rest of the state. */
    boolean isOver();

    /**
     * The legal answers to the pending decision: finite, non-empty, sorted ({@link Action#compareTo}), and equal for
     * equal games. Empty once the game has ended.
     */
    List<Action> legalActions();

    /**
     * Answers the pending decision with {@code action} and advances the game to the next decision of any player, or to
     * its end. Deterministic given the state, the action and the game's random state, which belongs to the game.
     *
     * @throws IllegalArgumentException if {@code action} is not in {@link #legalActions()}
     * @throws IllegalStateException if the game has ended
     */
    void apply(Action action);

    /** {@link #clone(CloneMethod)} with {@link CloneMethod#AUTO}: exact. */
    Game clone();

    /**
     * An independent copy of this game, including its pending decision and random state: the copy lists the same legal
     * actions, applying the same actions to both gives the same states and outcome, and nothing done to the copy
     * changes this game. A {@link CloneMethod#COPY} is independent too, but only approximately the same.
     *
     * @throws UnsupportedOperationException if {@code method} cannot copy the pending decision
     */
    Game clone(CloneMethod method);

    /** Every action applied since the start of the game, in order, including those applied before a clone was made. */
    List<Action> history();

    /** The seed this game was created with. */
    long seed();

    /** Releases the game's resources. The game cannot be used afterwards; its clones are not affected. */
    @Override
    void close();
}
