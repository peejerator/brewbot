// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import forge.ai.ComputerUtilAbility;
import forge.ai.ComputerUtilCard;
import forge.ai.ComputerUtilCost;
import forge.card.CardStateName;
import forge.game.Game;
import forge.game.GameAction;
import forge.game.GameActionUtil;
import forge.game.card.Card;
import forge.game.card.CardCollection;
import forge.game.card.CardState;
import forge.game.keyword.Keyword;
import forge.game.keyword.KeywordInterface;
import forge.game.player.Player;
import forge.game.spellability.SpellAbility;
import forge.game.spellability.SpellAbilityCondition;
import forge.game.zone.Zone;
import forge.game.zone.ZoneType;
import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;

/**
 * The non-mana spells, abilities and land plays a player could start at priority: the same set as the engine spike's
 * {@code RandomController.legalPlays} ({@link #reference}), computed with less work ({@link #list}).
 *
 * <p>The spike built every ability of every card the player might use with {@code Card.getAllPossibleAbilities}, which
 * checks each ability with {@code canPlay(true)} (and {@code isPossible()} when that fails) to drop the unplayable
 * ones, then checked the survivors again with {@code canPlay()}. Since {@code canPlay()} implies {@code canPlay(true)},
 * that first pass can only drop abilities the second drops too, so {@link #list} skips it: each candidate is checked
 * once. It also skips mana abilities before checking them (the listing excludes them in the end anyway, after paying
 * for their checks: about a fifth of the spike's listing time went to tapping checks of lands), and it checks targets
 * before the expensive payability prediction ({@code ComputerUtilCost.canPayCost}). Both are pure predicates, so the
 * order does not change the result. The set is otherwise computed with the spike's own helpers and checks.
 *
 * <p>Optional costs (kicker and the like) are not chosen while listing, as the spike's player did, but after the play is
 * chosen, as an adapter decision ({@link brewbot.adapter.DecisionKind#OPTIONAL_COSTS}); the reference is therefore
 * compared with its controller choosing no optional cost.
 */
final class PriorityListing {
    private PriorityListing() {}

    /**
     * The listing used by the adapter, inside Forge's listing memo (patch 0003, D-005): results that each check
     * recomputes from the unchanged game state (the grouping of the player's mana sources, the static abilities that
     * grant alternative costs or affect the stack) are computed once per listing.
     */
    static List<SpellAbility> list(Game game, Player player) {
        return GameAction.withListingMemo(() -> listUnmemoized(game, player));
    }

    private static List<SpellAbility> listUnmemoized(Game game, Player player) {
        CardCollection cards = ComputerUtilCard.dedupeCards(ComputerUtilAbility.getAvailableCards(game, player));
        List<SpellAbility> plays = new ArrayList<>();
        List<SpellAbility> bases = new ArrayList<>();
        // alternative costs of the bases, computed by candidates(): the same call the expansion below makes
        Map<SpellAbility, List<SpellAbility>> alternatives = new IdentityHashMap<>();
        for (Card c : cards) {
            bases.clear();
            candidates(c, player, bases, alternatives);
            for (SpellAbility base : bases) {
                // as ComputerUtilAbility.getOriginalAndAltCostAbilities: additional-cost variants, each with its
                // alternative costs
                base.setActivatingPlayer(player);
                for (SpellAbility variant : GameActionUtil.getAdditionalCostSpell(base)) {
                    List<SpellAbility> alts = alternatives.remove(variant);
                    if (alts == null) {
                        alts = GameActionUtil.getAlternativeCosts(variant, player, false);
                    }
                    for (SpellAbility alt : alts) {
                        consider(alt, player, plays);
                    }
                    consider(variant, player, plays);
                }
            }
        }
        return plays;
    }

    private static void consider(SpellAbility sa, Player player, List<SpellAbility> plays) {
        sa.setActivatingPlayer(player);
        if (sa.isManaAbility()) {
            return;
        }
        if (outsideCastableZone(sa, player) || !sa.checkRestrictions(sa.getHostCard(), player) || !sa.canPlay()) {
            return;
        }
        if (sa.isLandAbility()) {
            plays.add(sa);
            return;
        }
        if (!sa.isLegalAfterStack()
                || !conditionMet(sa)
                || !ComputerUtilAbility.isFullyTargetable(sa)
                || !ComputerUtilCost.canPayCost(sa, player, sa.isTrigger())) {
            return;
        }
        plays.add(sa);
    }

    /**
     * The abilities {@code Card.getAllPossibleAbilities(player, false, ...)} returns, without mana abilities, and with its
     * playability filter applied only where it changes the final list: an ability with alternative costs (spectacle,
     * suspend, "you may cast" effects). There the spike's listing kept the ability, and dropped its alternative costs
     * (the caller adds them again, as the spike's listing did later), if the ability passed the filter; otherwise it kept
     * the alternative costs that passed it. Every other ability that fails the filter fails {@code canPlay()} later
     * anyway. Follows that method at the pinned Forge commit case by case.
     */
    private static void candidates(
            Card c, Player player, List<SpellAbility> out, Map<SpellAbility, List<SpellAbility>> alternatives) {
        CardState oState = c.getOriginalState(CardStateName.Original);
        for (SpellAbility sa : c.getSpellAbilities()) {
            if (sa.isAdventure() && c.isOnAdventure()) {
                continue;
            }
            addWithAlternatives(sa, player, out, alternatives);
        }
        if (c.isFaceDown() && c.isInZone(ZoneType.Exile)) {
            for (SpellAbility sa : oState.getSpellAbilities()) {
                for (SpellAbility alt : GameActionUtil.getAlternativeCosts(sa, player, false)) {
                    addUnlessMana(alt, out);
                }
            }
        }
        if (c.isFaceDown() && c.isInZone(ZoneType.Command)) {
            for (KeywordInterface k : oState.getCachedKeyword(Keyword.HIDDEN_AGENDA)) {
                out.addAll(k.getAbilities());
            }
            for (KeywordInterface k : oState.getCachedKeyword(Keyword.DOUBLE_AGENDA)) {
                out.addAll(k.getAbilities());
            }
        }
        if (c.isModal() && c.hasState(CardStateName.Backside)) {
            for (SpellAbility sa : c.getState(CardStateName.Backside).getSpellAbilities()) {
                if (sa.isSpell() || sa.isLandAbility()) {
                    addWithAlternatives(sa, player, out, alternatives);
                }
            }
        }
        if (!c.isInPlay() && c.hasState(CardStateName.Secondary) && c.getCurrentStateName() == CardStateName.Original) {
            for (SpellAbility sa : c.getState(CardStateName.Secondary).getSpellAbilities()) {
                if (sa.isAdventure() && c.isOnAdventure()) {
                    continue;
                }
                if (sa.isSpell() || sa.isLandAbility()) {
                    addWithAlternatives(sa, player, out, alternatives);
                }
            }
        }
        if (c.isInPlay() && !c.isPhasedOut() && player.canCastSorcery()) {
            if (c.getCurrentStateName() == CardStateName.RightSplit
                    || c.getCurrentStateName() == CardStateName.EmptyRoom) {
                out.add(c.getUnlockAbility(CardStateName.LeftSplit));
            }
            if (c.getCurrentStateName() == CardStateName.LeftSplit
                    || c.getCurrentStateName() == CardStateName.EmptyRoom) {
                out.add(c.getUnlockAbility(CardStateName.RightSplit));
            }
        }
        if (c.isInPlay() && c.isFaceDown()) {
            if (c.getCurrentStateName() == CardStateName.FaceDown) {
                for (SpellAbility sa : oState.getNonManaAbilities()) {
                    if (sa.isTurnFaceUp()) {
                        out.add(sa);
                    }
                }
            }
            if (oState.getType().isCreature()
                    && oState.getManaCost() != null
                    && !oState.getManaCost().isNoCost()) {
                if (c.isManifested()) {
                    out.add(oState.getManifestUp());
                }
                if (c.isCloaked()) {
                    out.add(oState.getCloakUp());
                }
            }
        }
    }

    /** See {@link #candidates}: {@code sa}, or its alternative costs that pass the filter if {@code sa} does not. */
    private static void addWithAlternatives(
            SpellAbility sa,
            Player player,
            List<SpellAbility> out,
            Map<SpellAbility, List<SpellAbility>> alternatives) {
        if (sa.isManaAbility()) {
            return;
        }
        sa.setActivatingPlayer(player); // as the expansion does before it asks for the alternative costs
        List<SpellAbility> alts = GameActionUtil.getAlternativeCosts(sa, player, false);
        if (alts.isEmpty() || passesFilter(sa, player)) {
            out.add(sa);
            alternatives.put(sa, alts);
            return;
        }
        for (SpellAbility alt : alts) {
            if (!alt.isManaAbility() && passesFilter(alt, player)) {
                out.add(alt);
            }
        }
    }

    /** The playability filter of {@code Card.getAllPossibleAbilities}. */
    private static boolean passesFilter(SpellAbility sa, Player player) {
        sa.setActivatingPlayer(player);
        return sa.canPlay(true) || sa.isPossible();
    }

    private static void addUnlessMana(SpellAbility sa, List<SpellAbility> out) {
        if (!sa.isManaAbility()) {
            out.add(sa);
        }
    }

    /**
     * The engine spike's {@code RandomController.legalPlays} at the base commit, unchanged but for being static: the
     * reference {@link #list} is checked against ({@code --check-listing}). Optional costs are chosen by the player's
     * controller inside {@code getOriginalAndAltCostAbilities}; {@link AdapterController} chooses none while this runs.
     */
    static List<SpellAbility> reference(Game game, Player player) {
        CardCollection cards = ComputerUtilAbility.getAvailableCards(game, player);
        cards = ComputerUtilCard.dedupeCards(cards);
        List<SpellAbility> all = ComputerUtilAbility.getSpellAbilities(cards, player);
        List<SpellAbility> plays = new ArrayList<>();
        for (SpellAbility sa : ComputerUtilAbility.getOriginalAndAltCostAbilities(all, player)) {
            if (sa.isManaAbility()) {
                continue;
            }
            sa.setActivatingPlayer(player);
            if (!sa.checkRestrictions(sa.getHostCard(), player) || !sa.canPlay()) {
                continue;
            }
            if (sa.isLandAbility()) {
                plays.add(sa);
                continue;
            }
            if (!sa.isLegalAfterStack()
                    || !conditionMet(sa)
                    || !ComputerUtilCost.canPayCost(sa, player, sa.isTrigger())
                    || !ComputerUtilAbility.isFullyTargetable(sa)) {
                continue;
            }
            plays.add(sa);
        }
        return plays;
    }

    /**
     * True only if {@code sa.canPlay()} is certainly false because the spell's card is outside the zone it may be cast
     * from: a spell of a card the player does not control (the opponent's top library card, for example), not on the
     * battlefield, with no permission to cast it from elsewhere ("may play" option, additional activation zone,
     * alternate host), in a zone other than its restriction zone. {@code Spell.canPlayFromHost} then fails in
     * {@code SpellAbilityRestriction.checkZoneRestrictions}, but only after making a last-known-information copy of the
     * card to test it as the player's (about a fifth of the listing's time). Only that case is short-cut.
     */
    static boolean outsideCastableZone(SpellAbility sa, Player player) {
        if (!sa.isSpell()) {
            return false;
        }
        Card host = sa.getHostCard();
        if (host.isInPlay() || host.getController() == player) {
            return false;
        }
        if (sa.getMayPlayOption() != null || sa.isCastFromPlayEffect() || sa.hasParam("AdditionalActivationZone")) {
            return false;
        }
        ZoneType restriction = sa.getRestrictions().getZone();
        Zone zone = host.getLastKnownZone();
        if (restriction == null || zone == null || zone.is(restriction) || sa.getAlternateHost(host) != null) {
            return false;
        }
        return true;
    }

    private static boolean conditionMet(SpellAbility sa) {
        for (SpellAbility s = sa; s != null; s = s.getSubAbility()) {
            SpellAbilityCondition c = s.getConditions();
            if (c == null || c.areMet(s)) {
                return true;
            }
        }
        return false;
    }
}
