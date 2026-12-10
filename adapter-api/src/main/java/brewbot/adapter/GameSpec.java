// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.util.Objects;
import java.util.function.Consumer;

/**
 * What a new game is made from.
 *
 * @param deckA deck of player 0 ("A")
 * @param deckB deck of player 1 ("B")
 * @param seed the game's seed: with the actions applied, it decides everything that happens
 * @param maxTurns turn cap: a game still running when turn {@code maxTurns + 1} would begin ends as a timeout
 * @param turnListener called at the end of each turn of this game (not of its clones), on the engine's thread for the
 *     game, or null
 */
public record GameSpec(Deck deckA, Deck deckB, long seed, int maxTurns, Consumer<TurnSummary> turnListener) {
    public GameSpec {
        Objects.requireNonNull(deckA, "deckA");
        Objects.requireNonNull(deckB, "deckB");
        if (maxTurns < 1) {
            throw new IllegalArgumentException("maxTurns must be positive");
        }
    }

    public GameSpec(Deck deckA, Deck deckB, long seed, int maxTurns) {
        this(deckA, deckB, seed, maxTurns, null);
    }
}
