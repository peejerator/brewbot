// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

/** The kind of an {@link Action}. The declaration order is the sort order of actions. */
public enum ActionKind {
    /** Pass priority. */
    PASS,
    /** Stop adding to the current choice (a subset, targets, modes), or "none" for an optional single choice. */
    DONE,
    /** Yes, keep, put on top, the first alternative. */
    YES,
    /** No, mulligan, put on the bottom (or graveyard), the second alternative. */
    NO,
    /** Play the spell, ability or land {@link Action#label()} of the card {@link Action#value()}. */
    PLAY,
    /** Choose a card: {@link Action#value()} is its card id. */
    CARD,
    /** Choose a player: {@link Action#value()} is the player's index (0 for deck A, 1 for deck B). */
    PLAYER,
    /** Choose a number: {@link Action#value()} is the number. */
    NUMBER,
    /** Choose a range of numbers while narrowing a wide number choice: {@link Action#value()} is its lowest number. */
    RANGE,
    /** Choose an option by its index into the options the decision names (modes, colours, spells, costs). */
    OPTION,
}
