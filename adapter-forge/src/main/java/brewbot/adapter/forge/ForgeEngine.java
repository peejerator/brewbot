// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import brewbot.adapter.Action;
import brewbot.adapter.Deck;
import brewbot.adapter.Engine;
import brewbot.adapter.Game;
import brewbot.adapter.GameSpec;
import forge.game.GameRules;
import forge.game.GameType;
import forge.game.Match;
import forge.game.player.RegisteredPlayer;
import forge.gui.GuiBase;
import forge.model.FModel;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.EnumSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * The adapter over Java Forge. {@link #start} loads Forge's card database once per process (about 12 s on the Pi 5);
 * games are then created with {@link #newGame}. See {@code docs/research/adapter.md}.
 */
public final class ForgeEngine implements Engine {
    private static ForgeEngine instance;

    /** Set by {@link #enableListingCheck}: every priority listing is then compared with the spike's. */
    volatile ListingCheck listingCheck;

    private ForgeEngine() {}

    /**
     * Initializes Forge from {@code forgeGuiDir} (Forge's {@code forge-gui} directory, holding {@code res/}) on the
     * first call; later calls return the same engine.
     *
     * @throws IllegalArgumentException if the directory has no card scripts
     */
    public static synchronized ForgeEngine start(Path forgeGuiDir) {
        if (instance == null) {
            if (!Files.isDirectory(forgeGuiDir.resolve("res").resolve("cardsfolder"))) {
                throw new IllegalArgumentException(
                        forgeGuiDir + " has no res/cardsfolder; run scripts/setup-forge.sh or pass another directory");
            }
            GuiBase.setInterface(new HeadlessGui(forgeGuiDir));
            FModel.initialize(null, null);
            instance = new ForgeEngine();
        }
        return instance;
    }

    record ForgeDeck(forge.deck.Deck deck) implements Deck {
        @Override
        public String name() {
            return deck.getName();
        }
    }

    @Override
    public Deck loadDeck(Path file) {
        try {
            return new ForgeDeck(DeckLoader.load(new File(file.toString())));
        } catch (DeckLoader.DeckException e) {
            throw new IllegalArgumentException(e.getMessage(), e);
        }
    }

    @Override
    public Game newGame(GameSpec spec) {
        return ForgeGame.start(this, spec, List.of());
    }

    /**
     * A new game from {@code spec} that first applies {@code actions} without pausing (each checked to be legal when its
     * decision comes): what {@link brewbot.adapter.CloneMethod#REPLAY} does from the history of a game.
     */
    public Game replay(GameSpec spec, List<Action> actions) {
        return ForgeGame.start(this, spec, actions);
    }

    /** A match of two adapter players; deck A is always player 0 ("A"). */
    Match newMatch(GameSpec spec) {
        GameRules rules = new GameRules(GameType.Constructed);
        rules.setAppliedVariants(EnumSet.of(GameType.Constructed));
        rules.setGamesPerMatch(1);
        RegisteredPlayer ra = new RegisteredPlayer(deck(spec.deckA()));
        ra.setPlayer(new AdapterLobbyPlayer("A"));
        RegisteredPlayer rb = new RegisteredPlayer(deck(spec.deckB()));
        rb.setPlayer(new AdapterLobbyPlayer("B"));
        return new Match(rules, List.of(ra, rb), "brewbot-adapter");
    }

    private static forge.deck.Deck deck(Deck d) {
        Objects.requireNonNull(d, "deck");
        if (!(d instanceof ForgeDeck fd)) {
            throw new IllegalArgumentException("not a deck loaded by this engine: " + d);
        }
        return fd.deck();
    }

    @Override
    public List<String> fallbackDecisions() {
        return AdapterController.fallbackCallbacks();
    }

    /** The PlayerController callbacks that are adapter decisions. */
    public List<String> decisionCallbacks() {
        return AdapterController.decisionCallbacks();
    }

    @Override
    public Map<String, Long> fallbackUses() {
        return FallbackCountingController.uses();
    }

    /**
     * From now on, every priority listing of every game also runs the engine spike's listing and compares the two
     * (slower; the reference's side effects change later play, so games then differ from unchecked ones).
     */
    public ListingCheck enableListingCheck() {
        ListingCheck c = new ListingCheck();
        listingCheck = c;
        return c;
    }
}
