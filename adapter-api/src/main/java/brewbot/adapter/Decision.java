// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.util.List;
import java.util.Objects;

/**
 * A pending decision: which player decides, what kind of decision it is, and its parameters.
 *
 * @param player index of the deciding player (0 for deck A, 1 for deck B)
 * @param kind what is being decided
 * @param source the card whose spell, ability or effect asks, or "" when none does (priority, combat, mulligans)
 * @param prompt what is asked, as the engine words it ("" when it gives no text)
 * @param min the fewest items the whole choice needs (cards, targets, modes), or the lowest number; 0 when unused
 * @param max the most items the whole choice allows, or the highest number; 0 when unused
 * @param options named options that {@link ActionKind#OPTION} actions index (modes, colours, costs), or empty
 * @param chosen the steps already taken in this choice, in order (empty at its first step)
 */
public record Decision(
        int player,
        DecisionKind kind,
        String source,
        String prompt,
        int min,
        int max,
        List<String> options,
        List<Action> chosen) {
    public Decision {
        Objects.requireNonNull(kind, "kind");
        Objects.requireNonNull(source, "source");
        Objects.requireNonNull(prompt, "prompt");
        options = List.copyOf(options);
        chosen = List.copyOf(chosen);
    }
}
