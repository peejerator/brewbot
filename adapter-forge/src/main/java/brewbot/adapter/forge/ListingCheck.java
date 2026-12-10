// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import forge.game.spellability.SpellAbility;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Compares the adapter's priority listing with the engine spike's ({@link PriorityListing#reference}) at every
 * priority decision while enabled ({@link ForgeEngine#enableListingCheck()}). Two listings are the same when they hold
 * the same abilities: the same multiset of (host card id, ability label) pairs, since each listing makes fresh copies
 * of alternative-cost abilities.
 */
public final class ListingCheck {
    private final AtomicLong states = new AtomicLong();
    private final AtomicLong actions = new AtomicLong();
    private final AtomicLong differing = new AtomicLong();
    private final List<String> examples = Collections.synchronizedList(new ArrayList<>());

    ListingCheck() {}

    void compare(List<SpellAbility> fast, List<SpellAbility> reference) {
        states.incrementAndGet();
        actions.addAndGet(reference.size());
        Map<String, Integer> a = keys(fast);
        Map<String, Integer> b = keys(reference);
        if (!a.equals(b)) {
            differing.incrementAndGet();
            if (examples.size() < 20) {
                Map<String, Integer> onlyA = new TreeMap<>(a);
                Map<String, Integer> onlyB = new TreeMap<>(b);
                onlyA.entrySet().removeAll(b.entrySet());
                onlyB.entrySet().removeAll(a.entrySet());
                examples.add("only adapter " + onlyA + ", only spike " + onlyB);
            }
        }
    }

    private static Map<String, Integer> keys(List<SpellAbility> plays) {
        Map<String, Integer> m = new TreeMap<>();
        for (SpellAbility sa : plays) {
            m.merge(sa.getHostCard().getId() + " " + AdapterController.playLabel(sa), 1, Integer::sum);
        }
        return m;
    }

    /** Priority states compared. */
    public long states() {
        return states.get();
    }

    /** Actions (plays) listed by the reference over all compared states. */
    public long actions() {
        return actions.get();
    }

    /** States where the two listings differ. */
    public long differing() {
        return differing.get();
    }

    /** Up to 20 differing listings, for the report. */
    public List<String> examples() {
        return List.copyOf(examples);
    }
}
