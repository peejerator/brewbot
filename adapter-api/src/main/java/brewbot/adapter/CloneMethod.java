// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

/** How {@link Game#clone(CloneMethod)} makes the copy. */
public enum CloneMethod {
    /** The engine's default, always exact. For Forge: {@link #REPLAY} (D-006). */
    AUTO,
    /**
     * Copy the current game state and resume the copy at the pending decision: faster, not available at every decision,
     * and <b>approximate</b>. The engine's copier may leave out parts of the state (with Forge, history such as what was
     * cast or attacked this turn, links between cards, some card layouts), so a copy can list other actions or diverge
     * later.
     */
    COPY,
    /** Start a new game from the same seed and apply the recorded actions: exact, at a cost that grows with the game. */
    REPLAY,
}
