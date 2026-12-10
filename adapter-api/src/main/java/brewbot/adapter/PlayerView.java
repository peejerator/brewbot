// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.util.List;
import java.util.Map;

/**
 * One player as the state shows it. Zones are listed in the engine's order: the library from the top.
 *
 * @param name the player's name ("A" for deck A, "B" for deck B)
 * @param life life total
 * @param counters player counters (poison, energy, ...) by type, sorted by type name
 * @param manaPool the mana in the player's pool, as the engine writes it ("" when empty)
 * @param landsPlayedThisTurn lands played this turn
 * @param lost whether the player has lost
 */
public record PlayerView(
        String name,
        int life,
        Map<String, Integer> counters,
        String manaPool,
        int landsPlayedThisTurn,
        boolean lost,
        List<CardView> library,
        List<CardView> hand,
        List<CardView> battlefield,
        List<CardView> graveyard,
        List<CardView> exile,
        List<CardView> command) {
    public PlayerView {
        counters = Map.copyOf(counters);
        library = List.copyOf(library);
        hand = List.copyOf(hand);
        battlefield = List.copyOf(battlefield);
        graveyard = List.copyOf(graveyard);
        exile = List.copyOf(exile);
        command = List.copyOf(command);
    }
}
