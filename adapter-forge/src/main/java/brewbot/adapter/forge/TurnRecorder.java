// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import brewbot.adapter.TurnSummary;
import com.google.common.eventbus.Subscribe;
import forge.game.Game;
import forge.game.GameLogEntry;
import forge.game.GameLogEntryType;
import forge.game.event.GameEventTurnBegan;
import forge.game.player.Player;
import forge.game.zone.ZoneType;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

/**
 * Reports each turn of one game to a {@link brewbot.adapter.GameSpec#turnListener()}: subscribed to the game's event
 * bus, it reports a turn when the next one begins and, through {@link #finish()}, the last turn. The same snapshot as
 * the engine spike's {@code EventLog.GameRecorder}: life and zone sizes at the end of the turn, and the game-log lines
 * added during it (lines from before turn 1, such as mulligans, go with turn 1). It only reads game state.
 */
public final class TurnRecorder {
    private final Game game;
    private final Consumer<TurnSummary> listener;
    private int turn;
    private String active = "-";
    private int logMark;

    TurnRecorder(Game game, Consumer<TurnSummary> listener) {
        this.game = game;
        this.listener = listener;
    }

    @Subscribe
    public void onTurnBegan(GameEventTurnBegan e) {
        if (turn > 0) {
            snapshot(true);
        }
        turn = e.turnNumber();
        active = e.turnOwner() == null ? "-" : e.turnOwner().getName();
    }

    /** Reports the turn in progress when the game ended or crashed. */
    void finish() {
        if (turn > 0) {
            snapshot(false);
        }
    }

    private void snapshot(boolean nextTurnBegan) {
        List<GameLogEntry> all = game.getGameLog().getAllEntries();
        int end = all.size();
        if (logMark > end) { // the log was truncated (undo); start again from its end
            logMark = end;
        }
        // The next turn's own "Turn N" line may already be logged; it belongs to the next snapshot.
        if (nextTurnBegan && end > logMark && all.get(end - 1).type() == GameLogEntryType.TURN) {
            end--;
        }
        List<String> lines = new ArrayList<>(end - logMark);
        for (int i = logMark; i < end; i++) {
            GameLogEntry le = all.get(i);
            lines.add(le.type().getCaption() + ": " + le.message());
        }
        logMark = end;
        List<TurnSummary.Player> players = new ArrayList<>();
        for (Player p : game.getRegisteredPlayers()) {
            players.add(new TurnSummary.Player(
                    p.getName(),
                    p.getLife(),
                    p.getZone(ZoneType.Library).size(),
                    p.getZone(ZoneType.Hand).size(),
                    p.getZone(ZoneType.Battlefield).size(),
                    p.getZone(ZoneType.Graveyard).size()));
        }
        listener.accept(new TurnSummary(turn, active, players, lines));
    }
}
