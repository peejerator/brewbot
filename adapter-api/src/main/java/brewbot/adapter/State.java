// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.util.List;

/**
 * A read-only view of a game at a decision point or at its end. Records all the way down, so two states compare with
 * {@code equals}. Hidden information is present in full; a view for one player is not part of this interface.
 *
 * @param turn the turn number (0 before the first turn)
 * @param phase the current phase or step (for example "MAIN1", "COMBAT_DECLARE_ATTACKERS"), or "" before the game
 * @param activePlayer index of the player whose turn it is, or -1 before the first turn
 * @param players the players, deck A first
 * @param stack the stack, top first
 * @param decision the pending decision, or null when the game has ended
 * @param outcome the outcome, or null while the game is running
 */
public record State(
        int turn,
        String phase,
        int activePlayer,
        List<PlayerView> players,
        List<StackItem> stack,
        Decision decision,
        Outcome outcome) {
    public State {
        players = List.copyOf(players);
        stack = List.copyOf(stack);
        if ((decision == null) == (outcome == null)) {
            throw new IllegalArgumentException("a state has exactly one of a pending decision and an outcome");
        }
    }

    public boolean isOver() {
        return outcome != null;
    }
}
