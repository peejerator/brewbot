// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter;

import static org.testng.Assert.assertEquals;
import static org.testng.Assert.assertThrows;
import static org.testng.Assert.assertTrue;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import org.testng.annotations.Test;

public class ActionTest {
    @Test
    public void textRoundTrips() {
        for (Action a : List.of(
                Action.PASS,
                Action.DONE,
                new Action(ActionKind.PLAY, 17, "Lightning Bolt: CARDNAME deals 3 damage to any target."),
                new Action(ActionKind.PLAYER, 1, "B"),
                new Action(ActionKind.NUMBER, -3, "-3"),
                new Action(ActionKind.OPTION, 0, ""))) {
            assertEquals(Action.parse(a.toString()), a);
        }
        assertThrows(IllegalArgumentException.class, () -> Action.parse("PLAY 17"));
        assertThrows(IllegalArgumentException.class, () -> Action.parse("JUMP 1 x"));
    }

    @Test
    public void orderIsKindThenValueThenLabel() {
        List<Action> list = new ArrayList<>(List.of(
                new Action(ActionKind.PLAY, 20, "b"),
                new Action(ActionKind.PLAY, 3, "z"),
                Action.PASS,
                new Action(ActionKind.PLAY, 20, "a")));
        Collections.sort(list);
        assertEquals(
                list,
                List.of(
                        Action.PASS,
                        new Action(ActionKind.PLAY, 3, "z"),
                        new Action(ActionKind.PLAY, 20, "a"),
                        new Action(ActionKind.PLAY, 20, "b")));
    }

    @Test
    public void stateHasExactlyOneOfDecisionAndOutcome() {
        Decision d = new Decision(0, DecisionKind.PRIORITY, "", "", 0, 0, List.of(), List.of());
        Outcome o = new Outcome(0, "AllOpponentsLost", 5, false, null);
        assertTrue(new State(1, "MAIN1", 0, List.of(), List.of(), d, null).decision() != null);
        assertTrue(new State(5, "MAIN1", 0, List.of(), List.of(), null, o).isOver());
        assertThrows(IllegalArgumentException.class, () -> new State(1, "", 0, List.of(), List.of(), d, o));
        assertThrows(IllegalArgumentException.class, () -> new State(1, "", 0, List.of(), List.of(), null, null));
    }
}
