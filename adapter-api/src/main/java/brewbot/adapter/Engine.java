// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.nio.file.Path;
import java.util.List;
import java.util.Map;

/** A rules engine behind the adapter: loads decks and creates games. One per process; safe to use from any thread. */
public interface Engine {
    /** Loads a decklist file, or throws {@link IllegalArgumentException} naming every problem found. */
    Deck loadDeck(Path file);

    /** A new game, paused at its first decision. */
    Game newGame(GameSpec spec);

    /**
     * The engine's own decisions that are not adapter decisions: the engine's built-in AI makes them for both players
     * (for example mana payment). Sorted.
     */
    List<String> fallbackDecisions();

    /** How often each {@link #fallbackDecisions()} entry was used since the engine started, by entry. */
    Map<String, Long> fallbackUses();
}
