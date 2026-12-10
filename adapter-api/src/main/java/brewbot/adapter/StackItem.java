// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.util.List;

/**
 * One spell or ability on the stack.
 *
 * @param source id of the card it comes from
 * @param controller index of its controller
 * @param description the engine's description of it
 * @param targets its targets: card ids, players as "P0"/"P1", spells and abilities on the stack as "stack:" and
 *     the id of their card
 */
public record StackItem(int source, int controller, String description, List<String> targets) {
    public StackItem {
        targets = List.copyOf(targets);
    }
}
