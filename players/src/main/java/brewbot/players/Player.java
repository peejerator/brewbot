// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.players;

import brewbot.adapter.Action;
import brewbot.adapter.Game;

/**
 * A player: answers the pending decision of a game through the adapter interface only. The game is paused at a
 * decision of this player; the player may read it and clone it, and returns one of {@link Game#legalActions()} without
 * applying it.
 */
public interface Player {
    Action choose(Game game);
}
