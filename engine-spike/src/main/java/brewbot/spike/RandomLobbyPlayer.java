// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.spike;

import java.util.function.BiConsumer;

import forge.LobbyPlayer;
import forge.ai.LobbyPlayerAi;
import forge.game.Game;
import forge.game.player.Player;
import forge.game.player.PlayerController;

/**
 * Lobby entry for a random-choice player. It extends {@link LobbyPlayerAi} so that Forge's {@code GameCopier} keeps it
 * when copying a game: the copy's players then get a {@link RandomController} too.
 */
final class RandomLobbyPlayer extends LobbyPlayerAi {
    private final long seed;
    private final int maxTurns;
    /** Called at each priority decision of a non-copy game, before choosing; used by the clone benchmark. */
    private final BiConsumer<Game, Player> priorityHook;

    RandomLobbyPlayer(String name, long seed, int maxTurns, BiConsumer<Game, Player> priorityHook) {
        super(name, null);
        this.seed = seed;
        this.maxTurns = maxTurns;
        this.priorityHook = priorityHook;
    }

    private RandomController createControllerFor(Player p) {
        return new RandomController(p.getGame(), p, this, seed, maxTurns, priorityHook);
    }

    @Override
    public Player createIngamePlayer(Game game, int id) {
        Player p = new Player(getName(), game, id);
        p.setFirstController(createControllerFor(p));
        return p;
    }

    @Override
    public PlayerController createMindSlaveController(Player master, Player slave) {
        return createControllerFor(slave);
    }

    @Override
    public void hear(LobbyPlayer player, String message) { }
}
