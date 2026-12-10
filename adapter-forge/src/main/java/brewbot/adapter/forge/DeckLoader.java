// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import forge.StaticData;
import forge.deck.CardPool;
import forge.deck.Deck;
import forge.deck.DeckSection;
import forge.deck.io.DeckSerializer;
import forge.util.FileSection;
import forge.util.FileUtil;
import java.io.File;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Loads a Forge {@code .dck} file and rejects it if any card name is unknown to the loaded card database. */
final class DeckLoader {
    private DeckLoader() {}

    /** Thrown when a deck file cannot be used; the message lists every problem found. */
    static final class DeckException extends Exception {
        DeckException(String message) {
            super(message);
        }
    }

    static Deck load(File file) throws DeckException {
        if (!file.isFile()) {
            throw new DeckException("deck file not found: " + file);
        }
        Map<String, List<String>> sections = FileSection.parseSections(FileUtil.readFile(file));

        // Forge's own parser drops lines it cannot resolve, so check every card line ourselves first.
        Set<String> unknown = new LinkedHashSet<>();
        for (Map.Entry<String, List<String>> e : sections.entrySet()) {
            if ("metadata".equalsIgnoreCase(e.getKey())
                    || e.getKey().toLowerCase().startsWith("tags")) {
                continue;
            }
            for (String line : e.getValue()) {
                String name = cardName(line);
                if (name != null && StaticData.instance().getCommonCards().getCard(name) == null) {
                    unknown.add(name);
                }
            }
        }
        if (!unknown.isEmpty()) {
            throw new DeckException("unrecognised card names in " + file + ":\n  " + String.join("\n  ", unknown));
        }

        Deck deck = DeckSerializer.fromFile(file);
        if (deck == null) {
            throw new DeckException("Forge could not parse deck file " + file);
        }
        List<String> problems = new ArrayList<>();
        CardPool main = deck.getMain();
        if (main.countAll() != 60) {
            problems.add("main deck has " + main.countAll() + " cards, expected 60");
        }
        CardPool side = deck.has(DeckSection.Sideboard) ? deck.get(DeckSection.Sideboard) : null;
        if (side != null && side.countAll() > 0) {
            problems.add("sideboard has " + side.countAll() + " cards, expected none");
        }
        if (!problems.isEmpty()) {
            throw new DeckException("invalid deck " + file + ":\n  " + String.join("\n  ", problems));
        }
        return deck;
    }

    /** "4 Lightning Bolt|M10|1" -> "Lightning Bolt"; blank and comment lines -> null. */
    static String cardName(String line) {
        String s = line.trim();
        if (s.isEmpty() || s.startsWith("#")) {
            return null;
        }
        int sp = s.indexOf(' ');
        if (sp > 0 && s.substring(0, sp).chars().allMatch(Character::isDigit)) {
            s = s.substring(sp + 1).trim();
        }
        int bar = s.indexOf('|');
        if (bar >= 0) {
            s = s.substring(0, bar).trim();
        }
        return s.isEmpty() ? null : s;
    }
}
