// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import forge.LobbyPlayer;
import forge.ai.LobbyPlayerAi;
import forge.game.Game;
import forge.game.player.Player;
import forge.game.player.PlayerController;

/**
 * Lobby entry of an adapter player. It extends {@link LobbyPlayerAi} so that Forge's {@code GameCopier} keeps it when
 * copying a game; the copy's players then get an {@link AdapterController} of the copy's adapter game (the game whose
 * thread creates them).
 */
final class AdapterLobbyPlayer extends LobbyPlayerAi {
    AdapterLobbyPlayer(String name) {
        super(name, null);
    }

    @Override
    public Player createIngamePlayer(Game game, int id) {
        Player p = new Player(getName(), game, id);
        p.setFirstController(new AdapterController(game, p, this, ForgeGame.current()));
        return p;
    }

    @Override
    public PlayerController createMindSlaveController(Player master, Player slave) {
        return new AdapterController(slave.getGame(), slave, this, ForgeGame.current());
    }

    @Override
    public void hear(LobbyPlayer player, String message) {}
}
