// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import com.google.common.collect.ListMultimap;
import com.google.common.collect.Multimap;
import forge.LobbyPlayer;
import forge.ai.PlayerControllerAi;
import forge.card.ColorSet;
import forge.card.ICardFace;
import forge.card.mana.ManaCost;
import forge.card.mana.ManaCostShard;
import forge.deck.Deck;
import forge.deck.DeckSection;
import forge.game.*;
import forge.game.ability.effects.RollDiceEffect;
import forge.game.card.*;
import forge.game.card.sticker.Sticker;
import forge.game.cost.*;
import forge.game.keyword.KeywordInterface;
import forge.game.mana.Mana;
import forge.game.mana.ManaConversionMatrix;
import forge.game.mana.ManaCostBeingPaid;
import forge.game.player.*;
import forge.game.replacement.ReplacementEffect;
import forge.game.spellability.*;
import forge.game.staticability.StaticAbility;
import forge.game.trigger.WrappedAbility;
import forge.game.zone.PlayerZone;
import forge.game.zone.ZoneType;
import forge.item.PaperCard;
import forge.util.ITriggerEvent;
import forge.util.collect.FCollectionView;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.LongAdder;
import java.util.function.Predicate;
import org.apache.commons.lang3.tuple.Pair;

/**
 * Forge's AI ({@link PlayerControllerAi}) for every {@link forge.game.player.PlayerController} callback that is not an
 * adapter decision, counting each use. {@link AdapterController} overrides the callbacks that are adapter decisions;
 * this class overrides all the other abstract callbacks, so that the runner can report how often Forge's AI decided
 * for a player ({@link ForgeEngine#fallbackUses()}).
 *
 * <p>Generated from the abstract methods of {@code PlayerController} at the pinned Forge commit (each override counts
 * and calls {@code super}); {@code FallbackCoverageTest} fails if the pin adds an abstract callback that neither class
 * overrides. The key of each count is the callback's name and simple parameter types.
 */
@SuppressWarnings({"unchecked", "rawtypes"})
class FallbackCountingController extends PlayerControllerAi {
    /** Uses of Forge's AI by callback (and the explicit fallbacks of {@link AdapterController}), in this JVM. */
    private static final Map<String, LongAdder> USES = new ConcurrentHashMap<>();

    FallbackCountingController(Game game, Player p, LobbyPlayer lp) {
        super(game, p, lp);
    }

    static void used(String key) {
        USES.computeIfAbsent(key, k -> new LongAdder()).increment();
    }

    static Map<String, Long> uses() {
        Map<String, Long> out = new TreeMap<>();
        USES.forEach((k, v) -> out.put(k, v.sum()));
        return out;
    }

    @Override
    public SpellAbility getAbilityToPlay(Card hostCard, List<SpellAbility> abilities, ITriggerEvent triggerEvent) {
        used("getAbilityToPlay(Card, List, ITriggerEvent)");
        return super.getAbilityToPlay(hostCard, abilities, triggerEvent);
    }

    @Override
    public void playSpellAbilityNoStack(SpellAbility effectSA, boolean mayChoseNewTargets) {
        used("playSpellAbilityNoStack(SpellAbility, boolean)");
        super.playSpellAbilityNoStack(effectSA, mayChoseNewTargets);
    }

    @Override
    public List<SpellAbility> orderSimultaneousSa(List<SpellAbility> activePlayerSAs) {
        used("orderSimultaneousSa(List)");
        return super.orderSimultaneousSa(activePlayerSAs);
    }

    @Override
    public void orderAndPlaySimultaneousSa(List<SpellAbility> activePlayerSAs) {
        used("orderAndPlaySimultaneousSa(List)");
        super.orderAndPlaySimultaneousSa(activePlayerSAs);
    }

    @Override
    public boolean playTrigger(Card host, WrappedAbility wrapperAbility, boolean isMandatory) {
        used("playTrigger(Card, WrappedAbility, boolean)");
        return super.playTrigger(host, wrapperAbility, isMandatory);
    }

    @Override
    public boolean playSaFromPlayEffect(SpellAbility tgtSA) {
        used("playSaFromPlayEffect(SpellAbility)");
        return super.playSaFromPlayEffect(tgtSA);
    }

    @Override
    public List<PaperCard> sideboard(final Deck deck, GameType gameType, String message) {
        used("sideboard(Deck, GameType, String)");
        return super.sideboard(deck, gameType, message);
    }

    @Override
    public List<PaperCard> chooseCardsYouWonToAddToDeck(List<PaperCard> losses) {
        used("chooseCardsYouWonToAddToDeck(List)");
        return super.chooseCardsYouWonToAddToDeck(losses);
    }

    @Override
    public Map<Card, Integer> assignCombatDamage(
            Card attacker,
            CardCollectionView blockers,
            CardCollectionView remaining,
            int damageDealt,
            GameEntity defender,
            boolean overrideOrder) {
        used("assignCombatDamage(Card, CardCollectionView, CardCollectionView, int, GameEntity, boolean)");
        return super.assignCombatDamage(attacker, blockers, remaining, damageDealt, defender, overrideOrder);
    }

    @Override
    public Map<GameEntity, Integer> divideShield(
            Card effectSource, Map<GameEntity, Integer> affected, int shieldAmount) {
        used("divideShield(Card, Map, int)");
        return super.divideShield(effectSource, affected, shieldAmount);
    }

    @Override
    public Map<Byte, Integer> specifyManaCombo(SpellAbility sa, ColorSet colorSet, int manaAmount, boolean different) {
        used("specifyManaCombo(SpellAbility, ColorSet, int, boolean)");
        return super.specifyManaCombo(sa, colorSet, manaAmount, different);
    }

    @Override
    public CardCollectionView choosePermanentsToSacrifice(
            SpellAbility sa, int min, int max, CardCollectionView validTargets, String message) {
        used("choosePermanentsToSacrifice(SpellAbility, int, int, CardCollectionView, String)");
        return super.choosePermanentsToSacrifice(sa, min, max, validTargets, message);
    }

    @Override
    public CardCollectionView choosePermanentsToDestroy(
            SpellAbility sa, int min, int max, CardCollectionView validTargets, String message) {
        used("choosePermanentsToDestroy(SpellAbility, int, int, CardCollectionView, String)");
        return super.choosePermanentsToDestroy(sa, min, max, validTargets, message);
    }

    @Override
    public Integer announceRequirements(SpellAbility ability, int min, int max, String announce) {
        used("announceRequirements(SpellAbility, int, int, String)");
        return super.announceRequirements(ability, min, max, announce);
    }

    @Override
    public TargetChoices chooseNewTargetsFor(SpellAbility ability, Predicate<GameObject> filter, boolean optional) {
        used("chooseNewTargetsFor(SpellAbility, Predicate, boolean)");
        return super.chooseNewTargetsFor(ability, filter, optional);
    }

    @Override
    public Pair<SpellAbilityStackInstance, GameObject> chooseTarget(
            SpellAbility sa, List<Pair<SpellAbilityStackInstance, GameObject>> allTargets) {
        used("chooseTarget(SpellAbility, List)");
        return super.chooseTarget(sa, allTargets);
    }

    @Override
    public boolean helpPayForAssistSpell(ManaCostBeingPaid cost, SpellAbility sa, int max, int requested) {
        used("helpPayForAssistSpell(ManaCostBeingPaid, SpellAbility, int, int)");
        return super.helpPayForAssistSpell(cost, sa, max, requested);
    }

    @Override
    public Player choosePlayerToAssistPayment(
            FCollectionView<Player> optionList, SpellAbility sa, String title, int max) {
        used("choosePlayerToAssistPayment(FCollectionView, SpellAbility, String, int)");
        return super.choosePlayerToAssistPayment(optionList, sa, title, max);
    }

    @Override
    public CardCollection chooseCardsForEffectMultiple(
            Map<String, CardCollection> validMap, SpellAbility sa, String title, boolean isOptional) {
        used("chooseCardsForEffectMultiple(Map, SpellAbility, String, boolean)");
        return super.chooseCardsForEffectMultiple(validMap, sa, title, isOptional);
    }

    @Override
    public boolean confirmBidAction(
            SpellAbility sa, PlayerActionConfirmMode bidlife, String string, int bid, Player winner) {
        used("confirmBidAction(SpellAbility, PlayerActionConfirmMode, String, int, Player)");
        return super.confirmBidAction(sa, bidlife, string, bid, winner);
    }

    @Override
    public boolean confirmReplacementEffect(
            ReplacementEffect replacementEffect, SpellAbility effectSA, GameEntity affected, String question) {
        used("confirmReplacementEffect(ReplacementEffect, SpellAbility, GameEntity, String)");
        return super.confirmReplacementEffect(replacementEffect, effectSA, affected, question);
    }

    @Override
    public boolean confirmStaticApplication(Card hostCard, PlayerActionConfirmMode mode, String message, String logic) {
        used("confirmStaticApplication(Card, PlayerActionConfirmMode, String, String)");
        return super.confirmStaticApplication(hostCard, mode, message, logic);
    }

    @Override
    public List<Card> exertAttackers(List<Card> attackers) {
        used("exertAttackers(List)");
        return super.exertAttackers(attackers);
    }

    @Override
    public List<Card> enlistAttackers(List<Card> attackers) {
        used("enlistAttackers(List)");
        return super.enlistAttackers(attackers);
    }

    @Override
    public CardCollection orderBlockers(Card attacker, CardCollection blockers) {
        used("orderBlockers(Card, CardCollection)");
        return super.orderBlockers(attacker, blockers);
    }

    @Override
    public CardCollection orderBlocker(final Card attacker, final Card blocker, final CardCollection oldBlockers) {
        used("orderBlocker(Card, Card, CardCollection)");
        return super.orderBlocker(attacker, blocker, oldBlockers);
    }

    @Override
    public CardCollection orderAttackers(Card blocker, CardCollection attackers) {
        used("orderAttackers(Card, CardCollection)");
        return super.orderAttackers(blocker, attackers);
    }

    @Override
    public void reveal(
            CardCollectionView cards, ZoneType zone, Player owner, String messagePrefix, boolean addMsgSuffix) {
        used("reveal(CardCollectionView, ZoneType, Player, String, boolean)");
        super.reveal(cards, zone, owner, messagePrefix, addMsgSuffix);
    }

    @Override
    public void reveal(
            List<CardView> cards, ZoneType zone, PlayerView owner, String messagePrefix, boolean addMsgSuffix) {
        used("reveal(List, ZoneType, PlayerView, String, boolean)");
        super.reveal(cards, zone, owner, messagePrefix, addMsgSuffix);
    }

    @Override
    public void notifyOfValue(SpellAbility saSource, GameObject realtedTarget, String value) {
        used("notifyOfValue(SpellAbility, GameObject, String)");
        super.notifyOfValue(saSource, realtedTarget, value);
    }

    @Override
    public CardCollectionView chooseCardsToDiscardUnlessType(
            int min, CardCollectionView hand, String[] unlessTypes, SpellAbility sa) {
        used("chooseCardsToDiscardUnlessType(int, CardCollectionView, String[], SpellAbility)");
        return super.chooseCardsToDiscardUnlessType(min, hand, unlessTypes, sa);
    }

    @Override
    public CardCollectionView chooseCardsToDelve(int genericAmount, CardCollection grave) {
        used("chooseCardsToDelve(int, CardCollection)");
        return super.chooseCardsToDelve(genericAmount, grave);
    }

    @Override
    public Map<Card, ManaCostShard> chooseCardsForConvokeOrImprovise(
            SpellAbility sa,
            ManaCost manaCost,
            CardCollectionView untappedCards,
            boolean artifacts,
            boolean creatures,
            Integer maxReduction) {
        used("chooseCardsForConvokeOrImprovise(SpellAbility, ManaCost, CardCollectionView, boolean, boolean, Integer)");
        return super.chooseCardsForConvokeOrImprovise(sa, manaCost, untappedCards, artifacts, creatures, maxReduction);
    }

    @Override
    public List<Card> chooseCardsForSplice(SpellAbility sa, List<Card> cards) {
        used("chooseCardsForSplice(SpellAbility, List)");
        return super.chooseCardsForSplice(sa, cards);
    }

    @Override
    public List<SpellAbility> chooseSaToActivateFromOpeningHand(List<SpellAbility> usableFromOpeningHand) {
        used("chooseSaToActivateFromOpeningHand(List)");
        return super.chooseSaToActivateFromOpeningHand(usableFromOpeningHand);
    }

    @Override
    public PlayerZone chooseStartingHand(List<PlayerZone> zones) {
        used("chooseStartingHand(List)");
        return super.chooseStartingHand(zones);
    }

    @Override
    public Mana chooseManaFromPool(List<Mana> manaChoices) {
        used("chooseManaFromPool(List)");
        return super.chooseManaFromPool(manaChoices);
    }

    @Override
    public String chooseSomeType(
            String kindOfType, SpellAbility sa, Collection<String> validTypes, boolean isOptional) {
        used("chooseSomeType(String, SpellAbility, Collection, boolean)");
        return super.chooseSomeType(kindOfType, sa, validTypes, isOptional);
    }

    @Override
    public String chooseSector(Card assignee, String ai, List<String> sectors) {
        used("chooseSector(Card, String, List)");
        return super.chooseSector(assignee, ai, sectors);
    }

    @Override
    public Sticker chooseSticker(List<Sticker> options, Card target, SpellAbility sa, boolean isOptional) {
        used("chooseSticker(List, Card, SpellAbility, boolean)");
        return super.chooseSticker(options, target, sa, isOptional);
    }

    @Override
    public int chooseStickerNamePosition(Sticker sticker, Card target) {
        used("chooseStickerNamePosition(Sticker, Card)");
        return super.chooseStickerNamePosition(sticker, target);
    }

    @Override
    public Card chooseCardToKeepStickers(CardCollectionView options) {
        used("chooseCardToKeepStickers(CardCollectionView)");
        return super.chooseCardToKeepStickers(options);
    }

    @Override
    public List<Card> chooseContraptionsToCrank(List<Card> contraptions) {
        used("chooseContraptionsToCrank(List)");
        return super.chooseContraptionsToCrank(contraptions);
    }

    @Override
    public int chooseSprocket(Card assignee, List<Integer> sprockets) {
        used("chooseSprocket(Card, List)");
        return super.chooseSprocket(assignee, sprockets);
    }

    @Override
    public PlanarDice choosePDRollToIgnore(List<PlanarDice> rolls) {
        used("choosePDRollToIgnore(List)");
        return super.choosePDRollToIgnore(rolls);
    }

    @Override
    public Integer chooseRollToIgnore(List<Integer> rolls) {
        used("chooseRollToIgnore(List)");
        return super.chooseRollToIgnore(rolls);
    }

    @Override
    public List<Integer> chooseDiceToReroll(List<Integer> rolls) {
        used("chooseDiceToReroll(List)");
        return super.chooseDiceToReroll(rolls);
    }

    @Override
    public Integer chooseRollToModify(List<Integer> rolls) {
        used("chooseRollToModify(List)");
        return super.chooseRollToModify(rolls);
    }

    @Override
    public RollDiceEffect.DieRollResult chooseRollToSwap(List<RollDiceEffect.DieRollResult> rolls) {
        used("chooseRollToSwap(List)");
        return super.chooseRollToSwap(rolls);
    }

    @Override
    public String chooseRollSwapValue(List<String> swapChoices, Integer currentResult, int power, int toughness) {
        used("chooseRollSwapValue(List, Integer, int, int)");
        return super.chooseRollSwapValue(swapChoices, currentResult, power, toughness);
    }

    @Override
    public Object vote(
            SpellAbility sa,
            String prompt,
            List<Object> options,
            ListMultimap<Object, Player> votes,
            Player forPlayer,
            boolean optional) {
        used("vote(SpellAbility, String, List, ListMultimap, Player, boolean)");
        return super.vote(sa, prompt, options, votes, forPlayer, optional);
    }

    @Override
    public int chooseNumberForCostReduction(final SpellAbility sa, final int min, final int max) {
        used("chooseNumberForCostReduction(SpellAbility, int, int)");
        return super.chooseNumberForCostReduction(sa, min, max);
    }

    @Override
    public int chooseNumberForKeywordCost(
            SpellAbility sa, Cost cost, KeywordInterface keyword, String prompt, int max) {
        used("chooseNumberForKeywordCost(SpellAbility, Cost, KeywordInterface, String, int)");
        return super.chooseNumberForKeywordCost(sa, cost, keyword, prompt, max);
    }

    @Override
    public boolean chooseFlipResult(SpellAbility sa, Player flipper, boolean call) {
        used("chooseFlipResult(SpellAbility, Player, boolean)");
        return super.chooseFlipResult(sa, flipper, call);
    }

    @Override
    public byte chooseColorAllowColorless(String message, Card c, ColorSet colors) {
        used("chooseColorAllowColorless(String, Card, ColorSet)");
        return super.chooseColorAllowColorless(message, c, colors);
    }

    @Override
    public ColorSet chooseColors(String message, SpellAbility sa, int min, int max, ColorSet options) {
        used("chooseColors(String, SpellAbility, int, int, ColorSet)");
        return super.chooseColors(message, sa, min, max, options);
    }

    @Override
    public ICardFace chooseSingleCardFace(SpellAbility sa, String message, Predicate<ICardFace> cpp, String name) {
        used("chooseSingleCardFace(SpellAbility, String, Predicate, String)");
        return super.chooseSingleCardFace(sa, message, cpp, name);
    }

    @Override
    public ICardFace chooseSingleCardFace(SpellAbility sa, List<ICardFace> faces, String message) {
        used("chooseSingleCardFace(SpellAbility, List, String)");
        return super.chooseSingleCardFace(sa, faces, message);
    }

    @Override
    public CardState chooseSingleCardState(
            SpellAbility sa, List<CardState> states, String message, Map<String, Object> params) {
        used("chooseSingleCardState(SpellAbility, List, String, Map)");
        return super.chooseSingleCardState(sa, states, message, params);
    }

    @Override
    public boolean chooseCardsPile(SpellAbility sa, CardCollectionView pile1, CardCollectionView pile2, String faceUp) {
        used("chooseCardsPile(SpellAbility, CardCollectionView, CardCollectionView, String)");
        return super.chooseCardsPile(sa, pile1, pile2, faceUp);
    }

    @Override
    public CounterType chooseCounterType(
            List<CounterType> options, SpellAbility sa, String prompt, Map<String, Object> params) {
        used("chooseCounterType(List, SpellAbility, String, Map)");
        return super.chooseCounterType(options, sa, prompt, params);
    }

    @Override
    public String chooseKeywordForPump(List<String> options, SpellAbility sa, String prompt, Card tgtCard) {
        used("chooseKeywordForPump(List, SpellAbility, String, Card)");
        return super.chooseKeywordForPump(options, sa, prompt, tgtCard);
    }

    @Override
    public boolean confirmPayment(CostPart costPart, String string, SpellAbility sa) {
        used("confirmPayment(CostPart, String, SpellAbility)");
        return super.confirmPayment(costPart, string, sa);
    }

    @Override
    public ReplacementEffect chooseSingleReplacementEffect(List<ReplacementEffect> possibleReplacers) {
        used("chooseSingleReplacementEffect(List)");
        return super.chooseSingleReplacementEffect(possibleReplacers);
    }

    @Override
    public StaticAbility chooseSingleStaticAbility(List<StaticAbility> possibleReplacers) {
        used("chooseSingleStaticAbility(List)");
        return super.chooseSingleStaticAbility(possibleReplacers);
    }

    @Override
    public String chooseProtectionType(SpellAbility sa, List<String> choices) {
        used("chooseProtectionType(SpellAbility, List)");
        return super.chooseProtectionType(sa, choices);
    }

    @Override
    public void revealAnte(String message, Multimap<Player, PaperCard> removedAnteCards) {
        used("revealAnte(String, Multimap)");
        super.revealAnte(message, removedAnteCards);
    }

    @Override
    public void revealAISkipCards(String message, Map<Player, Map<DeckSection, List<? extends PaperCard>>> deckCards) {
        used("revealAISkipCards(String, Map)");
        super.revealAISkipCards(message, deckCards);
    }

    @Override
    public void revealUnsupported(Map<Player, List<PaperCard>> unsupported) {
        used("revealUnsupported(Map)");
        super.revealUnsupported(unsupported);
    }

    @Override
    public List<CostPart> orderCosts(List<CostPart> costs) {
        used("orderCosts(List)");
        return super.orderCosts(costs);
    }

    @Override
    public boolean payCostToPreventEffect(
            Cost cost, SpellAbility sa, boolean alreadyPaid, FCollectionView<Player> allPayers) {
        used("payCostToPreventEffect(Cost, SpellAbility, boolean, FCollectionView)");
        return super.payCostToPreventEffect(cost, sa, alreadyPaid, allPayers);
    }

    @Override
    public boolean payCostDuringRoll(Cost cost, SpellAbility sa) {
        used("payCostDuringRoll(Cost, SpellAbility)");
        return super.payCostDuringRoll(cost, sa);
    }

    @Override
    public boolean payCombatCost(Card card, Cost cost, SpellAbility sa, String prompt) {
        used("payCombatCost(Card, Cost, SpellAbility, String)");
        return super.payCombatCost(card, cost, sa, prompt);
    }

    @Override
    public boolean payManaCost(
            ManaCost toPay,
            CostPartMana costPartMana,
            SpellAbility sa,
            String prompt,
            ManaConversionMatrix matrix,
            boolean effect) {
        used("payManaCost(ManaCost, CostPartMana, SpellAbility, String, ManaConversionMatrix, boolean)");
        return super.payManaCost(toPay, costPartMana, sa, prompt, matrix, effect);
    }

    @Override
    public boolean applyManaToCost(
            ManaCostBeingPaid toPay, SpellAbility ability, String prompt, ManaConversionMatrix matrix, boolean effect) {
        used("applyManaToCost(ManaCostBeingPaid, SpellAbility, String, ManaConversionMatrix, boolean)");
        return super.applyManaToCost(toPay, ability, prompt, matrix, effect);
    }

    @Override
    public CardCollectionView chooseCardsForCost(
            CardCollectionView optionList,
            SpellAbility sa,
            CostPartWithList cpl,
            int amount,
            boolean isOptional,
            String prompt) {
        used("chooseCardsForCost(CardCollectionView, SpellAbility, CostPartWithList, int, boolean, String)");
        return super.chooseCardsForCost(optionList, sa, cpl, amount, isOptional, prompt);
    }

    @Override
    public CostDecisionMakerBase getCostDecisionMaker(
            Player player, SpellAbility ability, boolean effect, String orString) {
        used("getCostDecisionMaker(Player, SpellAbility, boolean, String)");
        return super.getCostDecisionMaker(player, ability, effect, orString);
    }

    @Override
    public String chooseCardName(SpellAbility sa, Predicate<ICardFace> cpp, String valid, String message) {
        used("chooseCardName(SpellAbility, Predicate, String, String)");
        return super.chooseCardName(sa, cpp, valid, message);
    }

    @Override
    public String chooseCardName(SpellAbility sa, List<ICardFace> faces, String message) {
        used("chooseCardName(SpellAbility, List, String)");
        return super.chooseCardName(sa, faces, message);
    }

    @Override
    public List<Card> chooseCardsForZoneChange(
            ZoneType destination,
            List<ZoneType> origin,
            SpellAbility sa,
            CardCollection fetchList,
            int min,
            int max,
            DelayedReveal delayedReveal,
            String selectPrompt,
            Player decider) {
        used(
                "chooseCardsForZoneChange(ZoneType, List, SpellAbility, CardCollection, int, int, DelayedReveal, String, Player)");
        return super.chooseCardsForZoneChange(
                destination, origin, sa, fetchList, min, max, delayedReveal, selectPrompt, decider);
    }

    @Override
    public void autoPassCancel() {
        used("autoPassCancel()");
        super.autoPassCancel();
    }

    @Override
    public void awaitNextInput() {
        used("awaitNextInput()");
        super.awaitNextInput();
    }

    @Override
    public void cancelAwaitNextInput() {
        used("cancelAwaitNextInput()");
        super.cancelAwaitNextInput();
    }
}
