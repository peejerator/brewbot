// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.runner;

import java.io.BufferedWriter;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Run events as JSON Lines, one file per JVM process (option {@code --events DIR}). Each event is one JSON object on
 * one line, written whole under a lock and flushed, so concurrent games never interleave within a line and a reader
 * sees at most one partial line, at the end of the file. Event types: {@code run_start}, {@code game_start},
 * {@code turn}, {@code game_end}, {@code run_end}. Every event has {@code t}, the wall-clock time in epoch milliseconds.
 * The format is read by {@code scripts/serve.py} and {@code scripts/determinism-check.sh}. The same format as the engine
 * spike's {@code EventLog}; per-turn events come from the adapter ({@link brewbot.adapter.TurnSummary}).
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
