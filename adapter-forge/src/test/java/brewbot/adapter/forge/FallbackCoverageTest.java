// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import static org.testng.Assert.assertEquals;
import static org.testng.Assert.assertTrue;

import forge.game.player.PlayerController;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import org.testng.annotations.Test;

/** Every abstract callback of Forge's PlayerController is either an adapter decision or a counted fallback. */
public class FallbackCoverageTest {
    private static boolean declares(Class<?> c, Method m) {
        try {
            c.getDeclaredMethod(m.getName(), m.getParameterTypes());
            return true;
        } catch (NoSuchMethodException e) {
            return false;
        }
    }

    @Test
    public void everyAbstractCallbackIsADecisionOrACountedFallback() {
        List<String> missing = new ArrayList<>();
        List<String> both = new ArrayList<>();
        for (Method m : PlayerController.class.getDeclaredMethods()) {
            if (!Modifier.isAbstract(m.getModifiers())) {
                continue;
            }
            boolean decision = declares(AdapterController.class, m);
            boolean counted = declares(FallbackCountingController.class, m);
            if (!decision && !counted) {
                missing.add(AdapterController.signature(m));
            }
            if (decision && counted) {
                both.add(AdapterController.signature(m));
            }
        }
        assertTrue(missing.isEmpty(), "neither a decision nor counted: " + missing);
        assertTrue(both.isEmpty(), "a decision that is also counted as a fallback: " + both);
    }

    @Test
    public void theDecisionCallbacksAreTheEngineSpikes() {
        // RandomController.randomMethods() of the engine spike at the base commit of the adapter task
        Set<String> spike = new TreeSet<>(List.of(
                "arrangeForScry",
                "arrangeForSurveil",
                "chooseBinary",
                "chooseCardsForEffect",
                "chooseCardsToDiscardFrom",
                "chooseCardsToDiscardToMaximumHandSize",
                "chooseCardsToRevealFromHand",
                "chooseColor",
                "chooseEntitiesForEffect",
                "chooseModeForAbility",
                "chooseNumber",
                "chooseOptionalCosts",
                "chooseSingleCardForZoneChange",
                "chooseSingleEntityForEffect",
                "chooseSingleSpellForEffect",
                "chooseSpellAbilitiesForEffect",
                "chooseSpellAbilityToPlay",
                "chooseStartingPlayer",
                "chooseTargetsFor",
                "confirmAction",
                "confirmTrigger",
                "declareAttackers",
                "declareBlockers",
                "mulliganKeepHand",
                "orderMoveToZoneList",
                "playChosenSpellAbility",
                "tuckCardsViaMulligan",
                "willPutCardOnTop"));
        assertEquals(new TreeSet<>(AdapterController.decisionCallbacks()), spike);
    }
}
