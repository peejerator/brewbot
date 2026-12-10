// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

/**
 * How a game ended.
 *
 * @param winner index of the winning player, or -1 for a draw, a timeout, or a crash
 * @param reason the engine's reason (for example "AllOpponentsLost", "Draw"), or "TurnCap" for a timeout
 * @param turns the number of the last turn played (at most the turn cap)
 * @param timeout true when the game reached the turn cap: it is reported as a draw
 * @param error null, or the exception that stopped the game (class name and message): a crash, not a result
 */
public record Outcome(int winner, String reason, int turns, boolean timeout, String error) {
    public boolean isDraw() {
        return winner < 0 && error == null;
    }
}
