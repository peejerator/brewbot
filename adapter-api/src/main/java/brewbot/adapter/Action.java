// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import java.io.Serializable;
import java.util.Comparator;
import java.util.Objects;

/**
 * One legal answer to a pending decision: an immutable value that can be compared, sorted, serialized and logged.
 * Two actions are equal when kind, value and label are equal. An action is valid only for the decision it was listed
 * for; the same value may mean something else at another decision.
 *
 * <p>{@link #value()} depends on the kind (a card id, a player index, a number, an option index); {@link #label()} is
 * a human-readable description that also tells apart actions with the same kind and value (two abilities of one
 * card). Both are deterministic functions of the game, so a game replayed from its seed lists equal actions.
 */
public record Action(ActionKind kind, int value, String label) implements Comparable<Action>, Serializable {
    private static final Comparator<Action> ORDER =
            Comparator.comparing(Action::kind).thenComparingInt(Action::value).thenComparing(Action::label);

    public Action {
        Objects.requireNonNull(kind, "kind");
        Objects.requireNonNull(label, "label");
    }

    public static final Action PASS = new Action(ActionKind.PASS, 0, "pass");
    public static final Action DONE = new Action(ActionKind.DONE, 0, "done");
    public static final Action YES = new Action(ActionKind.YES, 0, "yes");
    public static final Action NO = new Action(ActionKind.NO, 0, "no");

    @Override
    public int compareTo(Action o) {
        return ORDER.compare(this, o);
    }

    /** {@code KIND value label}, for example {@code PLAY 17 Lightning Bolt}; {@link #parse} reads it back. */
    @Override
    public String toString() {
        return kind + " " + value + " " + label;
    }

    /** The inverse of {@link #toString()}. */
    public static Action parse(String text) {
        int a = text.indexOf(' ');
        int b = a < 0 ? -1 : text.indexOf(' ', a + 1);
        if (a < 0 || b < 0) {
            throw new IllegalArgumentException("not an action: " + text);
        }
        try {
            return new Action(
                    ActionKind.valueOf(text.substring(0, a)),
                    Integer.parseInt(text.substring(a + 1, b)),
                    text.substring(b + 1));
        } catch (IllegalArgumentException e) {
            throw new IllegalArgumentException("not an action: " + text, e);
        }
    }
}
