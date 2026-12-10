// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

/** How {@link Game#clone(CloneMethod)} makes the copy. Every method gives a clone with the same properties. */
public enum CloneMethod {
    /** The engine's default: {@link #COPY} where the engine can copy the pending decision, else {@link #REPLAY}. */
    AUTO,
    /** Copy the current game state and resume the copy at the pending decision. Not available at every decision. */
    COPY,
    /** Start a new game from the same seed and apply the recorded actions: exact, at a cost that grows with the game. */
    REPLAY,
}
