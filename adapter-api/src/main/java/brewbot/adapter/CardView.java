// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.util.Map;

/**
 * One card as the state shows it. Hidden information is present in full (library order, hands).
 *
 * @param id the card's id: unique in its game and stable while the card stays in the game; a game and its clones and
 *     replays give the same card the same id
 * @param name the card's current name
 * @param owner index of the owner
 * @param controller index of the controller
 * @param tapped whether it is tapped
 * @param sick whether it has summoning sickness (it came under its controller's control this turn)
 * @param faceDown whether it is face down
 * @param power current power (0 if not a creature)
 * @param toughness current toughness (0 if not a creature)
 * @param damage damage marked on it
 * @param counters counters on it by type, sorted by type name
 * @param attachedTo id of the card it is attached to, or 0
 * @param combat "" outside combat; otherwise "attacking P0"/"attacking 17" (a player index or card id) or
 *     "blocking 23 25" (the ids of the attackers it blocks)
 */
public record CardView(
        int id,
        String name,
        int owner,
        int controller,
        boolean tapped,
        boolean sick,
        boolean faceDown,
        int power,
        int toughness,
        int damage,
        Map<String, Integer> counters,
        int attachedTo,
        String combat) {
    public CardView {
        counters = Map.copyOf(counters);
    }
}
