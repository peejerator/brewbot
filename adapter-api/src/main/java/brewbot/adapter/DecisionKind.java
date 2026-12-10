// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

/**
 * What a pending decision asks for. One kind per player choice the adapter exposes; a choice too large to list at once
 * (a subset, an order, an attack) is asked as a sequence of decisions of the same kind, one small step each.
 * {@link Decision#chosen()} holds the steps already taken.
 */
public enum DecisionKind {
    /** Priority: play a spell, ability or land ({@link ActionKind#PLAY}), or pass ({@link ActionKind#PASS}). */
    PRIORITY,
    /** Targets of a spell or ability being played: add one legal target, or stop once enough are chosen. */
    TARGETS,
    /** Who takes the first turn: one player. */
    STARTING_PLAYER,
    /** Keep the opening hand ({@link ActionKind#YES}) or mulligan ({@link ActionKind#NO}). */
    MULLIGAN,
    /** After a mulligan, the cards to put on the bottom: one card per step. */
    MULLIGAN_BOTTOM,
    /** Declare attackers: for each creature that can attack, in card order, a defender or no attack. */
    ATTACKERS,
    /** Declare blockers: for each creature that can block, in card order, an attacker to block or no block. */
    BLOCKERS,
    /** Yes or no to an optional action of an effect or cost. */
    CONFIRM_ACTION,
    /** One of two named alternatives (yes for the first, no for the second). */
    BINARY,
    /** Whether an optional triggered ability is put on the stack. */
    CONFIRM_TRIGGER,
    /** Cards for an effect: add one card, or stop once at least the minimum is chosen. */
    CARDS_FOR_EFFECT,
    /** One card or player for an effect, or none when the choice is optional. */
    ENTITY_FOR_EFFECT,
    /** Cards or players for an effect: add one, or stop once at least the minimum is chosen. */
    ENTITIES_FOR_EFFECT,
    /** A fixed number of spells or abilities for an effect: one per step. */
    SPELLS_FOR_EFFECT,
    /** One spell or ability for an effect. */
    SPELL_FOR_EFFECT,
    /** Modes of a modal spell or ability: add one mode, or stop once at least the minimum is chosen. */
    MODES,
    /** A number; a wide range is narrowed in steps, each choosing one of at most 32 sub-ranges or values. */
    NUMBER,
    /** A colour. */
    COLOR,
    /** Scry: for each card in turn, keep it on top or put it on the bottom; then the order of each pile. */
    SCRY,
    /** Surveil: for each card in turn, keep it on top or put it into the graveyard; then the order of the top pile. */
    SURVEIL,
    /** Put a card on top of its library (yes) or on the bottom (no). */
    PUT_ON_TOP,
    /** The order of cards moving to a zone: the next card, one per step. */
    ORDER_CARDS,
    /** Cards to discard from a set offered by an effect: add one card, or stop once at least the minimum is chosen. */
    DISCARD,
    /** Discard down to maximum hand size: one card per step. */
    DISCARD_TO_HAND_SIZE,
    /** Cards to reveal from hand: add one card, or stop once at least the minimum is chosen. */
    REVEAL_FROM_HAND,
    /** One card to move between zones (a search, for example), or none when the choice is optional. */
    ZONE_CHANGE_CARD,
    /** Optional costs (kicker, for example) of the spell being played: add one, or stop. */
    OPTIONAL_COSTS,
}
