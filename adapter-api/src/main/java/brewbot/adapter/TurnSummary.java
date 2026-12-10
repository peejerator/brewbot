// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.util.List;

/**
 * The end of one turn, for observers ({@link GameSpec#turnListener()}): the turn, its active player, each player's life
 * and zone sizes when it ended, and the game-log lines written during it.
 */
public record TurnSummary(int turn, String active, List<Player> players, List<String> log) {
    public TurnSummary {
        players = List.copyOf(players);
        log = List.copyOf(log);
    }

    /** One player's life and zone sizes. */
    public record Player(String name, int life, int library, int hand, int battlefield, int graveyard) {}
}
