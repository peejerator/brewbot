// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

/** A decklist loaded by an {@link Engine}. Opaque: only the engine that loaded it can use it. */
public interface Deck {
    String name();
}
