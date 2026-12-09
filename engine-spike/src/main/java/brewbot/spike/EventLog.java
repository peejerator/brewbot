// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.spike;

import com.google.common.eventbus.Subscribe;
import forge.game.Game;
import forge.game.GameLogEntry;
import forge.game.GameLogEntryType;
import forge.game.event.GameEventTurnBegan;
import forge.game.player.Player;
import forge.game.zone.ZoneType;
import java.io.BufferedWriter;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Run events as JSON Lines, one file per JVM process (option {@code --events DIR}). Each event is one JSON object on
 * one line, written whole under a lock and flushed, so concurrent games never interleave within a line and a reader
 * sees at most one partial line, at the end of the file. Event types: {@code run_start}, {@code game_start},
 * {@code turn}, {@code game_end}, {@code run_end}. Every event has {@code t}, the wall-clock time in epoch milliseconds.
 * The format is read by {@code scripts/serve.py} and {@code scripts/determinism-check.sh}.
 */
final class EventLog implements AutoCloseable {
    private final Path file;
    private final BufferedWriter out;

    private EventLog(Path file, BufferedWriter out) {
        this.file = file;
        this.out = out;
    }

    /** Creates {@code dir} if needed and a new file {@code <name>.jsonl} in it; fails if that file already exists. */
    static EventLog create(Path dir, String name) throws IOException {
        Files.createDirectories(dir);
        Path file = dir.resolve(name + ".jsonl");
        BufferedWriter w = Files.newBufferedWriter(
                file, StandardCharsets.UTF_8, StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE);
        return new EventLog(file, w);
    }

    Path file() {
        return file;
    }

    /** Writes one event; {@code type} and {@code t} come first, then {@code fields} in order. */
    void emit(String type, Map<String, Object> fields) {
        Map<String, Object> ev = new LinkedHashMap<>();
        ev.put("type", type);
        ev.put("t", System.currentTimeMillis());
        ev.putAll(fields);
        StringBuilder sb = new StringBuilder(256);
        Json.write(sb, ev);
        sb.append('\n');
        String line = sb.toString();
        synchronized (this) {
            try {
                out.write(line);
                out.flush();
            } catch (IOException e) {
                throw new UncheckedIOException("cannot write " + file, e);
            }
        }
    }

    @Override
    public synchronized void close() throws IOException {
        out.close();
    }

    static Map<String, Object> fields(Object... kv) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i < kv.length; i += 2) {
            m.put((String) kv[i], kv[i + 1]);
        }
        return m;
    }

    /**
     * Records one game: subscribed to the game's event bus, it writes a {@code turn} snapshot when each turn ends (seen
     * as the next turn beginning) and, through {@link #finish()}, for the last turn. A snapshot holds the turn, its
     * active player, each player's life and zone sizes at the end of the turn, and the game-log lines added during the
     * turn (lines from before turn 1, such as mulligans, go with turn 1). It only reads game state.
     */
    public static final class GameRecorder {
        private final EventLog log;
        private final int index;
        private final long seed;
        private final Game game;
        private int turn;
        private String active = "-";
        private int logMark;

        GameRecorder(EventLog log, int index, long seed, Game game) {
            this.log = log;
            this.index = index;
            this.seed = seed;
            this.game = game;
        }

        @Subscribe
        public void onTurnBegan(GameEventTurnBegan e) {
            if (turn > 0) {
                snapshot(true);
            }
            turn = e.turnNumber();
            active = e.turnOwner() == null ? "-" : e.turnOwner().getName();
        }

        /** Writes the snapshot of the turn in progress when the game ended or crashed. */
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
            List<Object> lines = new ArrayList<>(end - logMark);
            for (int i = logMark; i < end; i++) {
                GameLogEntry le = all.get(i);
                lines.add(le.type().getCaption() + ": " + le.message());
            }
            logMark = end;
            List<Object> players = new ArrayList<>();
            for (Player p : game.getRegisteredPlayers()) {
                players.add(fields(
                        "name", p.getName(),
                        "life", p.getLife(),
                        "library", p.getZone(ZoneType.Library).size(),
                        "hand", p.getZone(ZoneType.Hand).size(),
                        "battlefield", p.getZone(ZoneType.Battlefield).size(),
                        "graveyard", p.getZone(ZoneType.Graveyard).size()));
            }
            log.emit(
                    "turn",
                    fields(
                            "game", index, "seed", seed, "turn", turn, "active", active, "players", players, "log",
                            lines));
        }
    }

    /** Minimal JSON serialization for maps, lists, strings, numbers, booleans and null. */
    static final class Json {
        private Json() {}

        static void write(StringBuilder sb, Object v) {
            if (v == null) {
                sb.append("null");
            } else if (v instanceof String s) {
                string(sb, s);
            } else if (v instanceof Double d) {
                sb.append(d.isNaN() || d.isInfinite() ? "null" : String.valueOf(d));
            } else if (v instanceof Number || v instanceof Boolean) {
                sb.append(v);
            } else if (v instanceof Map<?, ?> m) {
                sb.append('{');
                boolean first = true;
                for (Map.Entry<?, ?> e : m.entrySet()) {
                    if (!first) {
                        sb.append(',');
                    }
                    first = false;
                    string(sb, String.valueOf(e.getKey()));
                    sb.append(':');
                    write(sb, e.getValue());
                }
                sb.append('}');
            } else if (v instanceof List<?> l) {
                sb.append('[');
                for (int i = 0; i < l.size(); i++) {
                    if (i > 0) {
                        sb.append(',');
                    }
                    write(sb, l.get(i));
                }
                sb.append(']');
            } else {
                string(sb, v.toString());
            }
        }

        static void string(StringBuilder sb, String s) {
            sb.append('"');
            for (int i = 0; i < s.length(); i++) {
                char c = s.charAt(i);
                switch (c) {
                    case '"' -> sb.append("\\\"");
                    case '\\' -> sb.append("\\\\");
                    case '\n' -> sb.append("\\n");
                    case '\r' -> sb.append("\\r");
                    case '\t' -> sb.append("\\t");
                    default -> {
                        if (c < 0x20 || c == 0x2028 || c == 0x2029) {
                            sb.append(String.format("\\u%04x", (int) c));
                        } else {
                            sb.append(c);
                        }
                    }
                }
            }
            sb.append('"');
        }
    }
}
