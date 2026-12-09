// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.spike;

import forge.LobbyPlayer;
import forge.ai.ComputerUtil;
import forge.ai.ComputerUtilAbility;
import forge.ai.ComputerUtilCard;
import forge.ai.ComputerUtilCost;
import forge.ai.PlayerControllerAi;
import forge.card.ColorSet;
import forge.card.MagicColor;
import forge.game.Game;
import forge.game.GameEndReason;
import forge.game.GameEntity;
import forge.game.card.Card;
import forge.game.card.CardCollection;
import forge.game.card.CardCollectionView;
import forge.game.card.CardLists;
import forge.game.combat.Combat;
import forge.game.combat.CombatUtil;
import forge.game.player.DelayedReveal;
import forge.game.player.Player;
import forge.game.player.PlayerActionConfirmMode;
import forge.game.player.PlayerController;
import forge.game.player.PlayerController.BinaryChoiceType;
import forge.game.spellability.AbilitySub;
import forge.game.spellability.OptionalCostValue;
import forge.game.spellability.SpellAbility;
import forge.game.spellability.SpellAbilityCondition;
import forge.game.spellability.TargetRestrictions;
import forge.game.trigger.WrappedAbility;
import forge.game.zone.ZoneType;
import forge.util.collect.FCollectionView;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.LongAdder;
import java.util.function.BiConsumer;
import org.apache.commons.lang3.tuple.ImmutablePair;

/**
 * A player that chooses uniformly at random among the options Forge offers, using its own seeded RNG.
 *
 * <p>It extends {@link PlayerControllerAi}: every decision this class overrides is random; every other decision falls
 * back to Forge's AI (see {@link #fallbackMethods()}). Inside an overridden method, a case where a uniform choice is
 * impractical also falls back to Forge's AI and is counted in {@link #FALLBACK_USES}.</p>
 */
final class RandomController extends PlayerControllerAi {
    /** Uses of the explicit fallbacks inside overridden methods, by reason, across all games in this JVM. */
    static final Map<String, LongAdder> FALLBACK_USES = new ConcurrentHashMap<>();
    /** Largest range {@link #chooseNumber(SpellAbility, String, int, int)} draws from uniformly. */
    static final int MAX_UNIFORM_NUMBER_RANGE = 20;

    private static final int COMBAT_ATTEMPTS = 10;

    private final Random rng;
    private final int maxTurns;
    private final BiConsumer<Game, Player> priorityHook;

    RandomController(
            Game game, Player p, LobbyPlayer lp, long seed, int maxTurns, BiConsumer<Game, Player> priorityHook) {
        super(game, p, lp);
        this.rng = new Random(seed);
        this.maxTurns = maxTurns;
        this.priorityHook = priorityHook;
    }

    private static void fallback(String reason) {
        FALLBACK_USES.computeIfAbsent(reason, k -> new LongAdder()).increment();
    }

    private <T> T pick(List<T> options) {
        return options.get(rng.nextInt(options.size()));
    }

    /** A uniformly random subset of {@code from} whose size is uniform in [min, max] (clamped to the list size). */
    private <T> List<T> randomSubset(Collection<T> from, int min, int max) {
        List<T> pool = new ArrayList<>(from);
        int hi = Math.min(max, pool.size());
        int lo = Math.max(0, Math.min(min, hi));
        int k = lo + rng.nextInt(hi - lo + 1);
        Collections.shuffle(pool, rng);
        return new ArrayList<>(pool.subList(0, k));
    }

    private <T> List<T> randomExactly(Collection<T> from, int n) {
        return randomSubset(from, n, n);
    }

    // ---------------------------------------------------------------- priority: cast, activate, play land, or pass

    /** Every non-mana spell, ability and land play the player could start now, in a deterministic order. */
    List<SpellAbility> legalPlays() {
        Game game = getGame();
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

    private static boolean conditionMet(SpellAbility sa) {
        for (SpellAbility s = sa; s != null; s = s.getSubAbility()) {
            SpellAbilityCondition c = s.getConditions();
            if (c == null || c.areMet(s)) {
                return true;
            }
        }
        return false;
    }

    @Override
    public List<SpellAbility> chooseSpellAbilityToPlay() {
        Game game = getGame();
        if (game.getPhaseHandler().getTurn() > maxTurns) {
            // Turn cap: mark every player still in the game as drawn first, otherwise Forge's Player.onGameOver()
            // records a win for each of them. The caller reports the draw as a timeout.
            for (Player p : game.getPlayers()) {
                p.intentionalDraw();
            }
            game.setGameOver(GameEndReason.Draw);
            return null;
        }
        if (priorityHook != null && !game.isSimulationCopy()) {
            priorityHook.accept(game, player);
        }
        List<SpellAbility> plays = legalPlays();
        int choice = rng.nextInt(plays.size() + 1); // index plays.size() = pass
        if (choice == plays.size()) {
            return null;
        }
        return Collections.singletonList(plays.get(choice));
    }

    @Override
    public boolean playChosenSpellAbility(SpellAbility sa) {
        if (sa.isLandAbility()) {
            if (sa.canPlay()) {
                sa.resolve();
            }
            return true;
        }
        // Targets are chosen after the spell moves to the stack (CR 601.2c), uniformly among legal ones.
        ComputerUtil.handlePlayingSpellAbility(player, sa, this::assignRandomTargets);
        return true;
    }

    /** Sets uniformly random legal targets on every targeting part of the chain; false if that is impossible. */
    boolean assignRandomTargets(SpellAbility root) {
        boolean ok = true;
        for (SpellAbility sa = root; sa != null; sa = sa.getSubAbility()) {
            if (!sa.usesTargeting()) {
                continue;
            }
            sa.resetTargets();
            TargetRestrictions tgt = sa.getTargetRestrictions();
            Card host = sa.getHostCard();
            int min = tgt.getMinTargets(host, sa);
            int max = tgt.getMaxTargets(host, sa);
            List<GameEntity> candidates = new ArrayList<>(tgt.getAllCandidates(sa));
            Collections.shuffle(candidates, rng);
            int hi = Math.min(max, candidates.size());
            if (hi < min) {
                ok = false;
                continue;
            }
            int want = min + rng.nextInt(hi - min + 1);
            for (GameEntity o : candidates) {
                if (sa.getTargets().size() >= want) {
                    break;
                }
                if (sa.canTarget(o)) {
                    sa.getTargets().add(o);
                }
            }
            ok &= sa.isTargetNumberValid();
        }
        return ok;
    }

    @Override
    public boolean chooseTargetsFor(SpellAbility currentAbility) {
        return assignRandomTargets(currentAbility);
    }

    // ---------------------------------------------------------------- game start

    @Override
    public forge.game.player.Player chooseStartingPlayer(boolean isFirstGame) {
        return pick(new ArrayList<>(getGame().getPlayers()));
    }

    @Override
    public boolean mulliganKeepHand(Player firstPlayer, int cardsToReturn) {
        if (cardsToReturn >= player.getStartingHandSize()) {
            return true; // nothing left to mulligan to
        }
        return rng.nextBoolean();
    }

    @Override
    public CardCollectionView tuckCardsViaMulligan(CardCollectionView hand, int cardsToReturn) {
        return new CardCollection(randomExactly(hand, cardsToReturn));
    }

    // ---------------------------------------------------------------- combat

    @Override
    public void declareAttackers(Player attacker, Combat combat) {
        for (int attempt = 0; attempt < COMBAT_ATTEMPTS; attempt++) {
            clearAttackers(attacker, combat);
            List<GameEntity> defenders = new ArrayList<>(combat.getDefenders());
            for (Card c : attacker.getCreaturesInPlay()) {
                if (!CombatUtil.canAttack(c)) {
                    continue;
                }
                List<GameEntity> legal = new ArrayList<>();
                for (GameEntity d : defenders) {
                    if (CombatUtil.canAttack(c, d)) {
                        legal.add(d);
                    }
                }
                int choice = rng.nextInt(legal.size() + 1); // 0 = does not attack
                if (choice > 0) {
                    combat.addAttacker(c, legal.get(choice - 1));
                }
            }
            if (CombatUtil.validateAttackers(combat)) {
                return;
            }
        }
        clearAttackers(attacker, combat);
        fallback("declareAttackers: no legal random attack in " + COMBAT_ATTEMPTS + " tries");
        super.declareAttackers(attacker, combat);
    }

    private static void clearAttackers(Player attacker, Combat combat) {
        for (Card c : new ArrayList<>(combat.getAttackers())) {
            if (c.getController() == attacker) {
                combat.removeFromCombat(c);
            }
        }
    }

    @Override
    public void declareBlockers(Player defender, Combat combat) {
        for (int attempt = 0; attempt < COMBAT_ATTEMPTS; attempt++) {
            clearBlockers(defender, combat);
            List<Card> attackers = new ArrayList<>(combat.getAttackers());
            for (Card b : defender.getCreaturesInPlay()) {
                if (!CombatUtil.canBlock(b, combat)) {
                    continue;
                }
                List<Card> legal = new ArrayList<>();
                for (Card a : attackers) {
                    if (CombatUtil.canBlock(a, b, combat)) {
                        legal.add(a);
                    }
                }
                int choice = rng.nextInt(legal.size() + 1); // 0 = does not block
                if (choice > 0) {
                    combat.addBlocker(legal.get(choice - 1), b);
                }
            }
            if (CombatUtil.validateBlocks(combat, defender) == null) {
                return;
            }
        }
        clearBlockers(defender, combat);
        fallback("declareBlockers: no legal random block in " + COMBAT_ATTEMPTS + " tries");
        super.declareBlockers(defender, combat);
    }

    private static void clearBlockers(Player defender, Combat combat) {
        for (Card b : CardLists.filterControlledBy(combat.getAllBlockers(), defender)) {
            combat.undoBlockingAssignment(b);
        }
    }

    // ---------------------------------------------------------------- choices offered by effects and costs

    @Override
    public boolean confirmAction(
            SpellAbility sa,
            PlayerActionConfirmMode mode,
            String message,
            List<String> options,
            Card cardToShow,
            Map<String, Object> params) {
        return rng.nextBoolean();
    }

    @Override
    public boolean chooseBinary(SpellAbility sa, String question, BinaryChoiceType kindOfChoice, Boolean defaultVal) {
        return rng.nextBoolean();
    }

    @Override
    public boolean chooseBinary(
            SpellAbility sa, String question, BinaryChoiceType kindOfChoice, Map<String, Object> params) {
        return rng.nextBoolean();
    }

    @Override
    public boolean confirmTrigger(WrappedAbility wrapper) {
        return wrapper.isMandatory() || rng.nextBoolean();
    }

    @Override
    public CardCollectionView chooseCardsForEffect(
            CardCollectionView sourceList,
            SpellAbility sa,
            String title,
            int min,
            int max,
            boolean isOptional,
            Map<String, Object> params) {
        return new CardCollection(randomSubset(sourceList, isOptional ? 0 : min, max));
    }

    @Override
    public <T extends GameEntity> T chooseSingleEntityForEffect(
            FCollectionView<T> optionList,
            DelayedReveal delayedReveal,
            SpellAbility sa,
            String title,
            boolean isOptional,
            Player targetedPlayer,
            Map<String, Object> params) {
        if (delayedReveal != null) {
            reveal(delayedReveal);
        }
        if (optionList.isEmpty()) {
            return null;
        }
        List<T> options = new ArrayList<>(optionList);
        if (isOptional) {
            options.add(null);
        }
        return pick(options);
    }

    @Override
    public <T extends GameEntity> List<T> chooseEntitiesForEffect(
            FCollectionView<T> optionList,
            int min,
            int max,
            DelayedReveal delayedReveal,
            SpellAbility sa,
            String title,
            Player targetedPlayer,
            Map<String, Object> params) {
        if (delayedReveal != null) {
            reveal(delayedReveal);
        }
        return randomSubset(optionList, min, max);
    }

    @Override
    public List<SpellAbility> chooseSpellAbilitiesForEffect(
            List<SpellAbility> spells, SpellAbility sa, String title, int num, Map<String, Object> params) {
        return randomExactly(spells, num);
    }

    @Override
    public SpellAbility chooseSingleSpellForEffect(
            List<SpellAbility> spells, SpellAbility sa, String title, Map<String, Object> params) {
        return spells.isEmpty() ? null : pick(spells);
    }

    @Override
    public List<AbilitySub> chooseModeForAbility(
            SpellAbility sa, List<AbilitySub> possible, int min, int num, boolean allowRepeat) {
        if (possible.isEmpty()) {
            return new ArrayList<>();
        }
        int k = min + rng.nextInt(Math.max(0, num - min) + 1);
        if (allowRepeat) {
            List<AbilitySub> out = new ArrayList<>();
            for (int i = 0; i < k; i++) {
                out.add(pick(possible));
            }
            return out;
        }
        return randomExactly(possible, Math.min(k, possible.size()));
    }

    @Override
    public int chooseNumber(SpellAbility sa, String title, int min, int max) {
        if (max - min > MAX_UNIFORM_NUMBER_RANGE) {
            fallback("chooseNumber: range wider than " + MAX_UNIFORM_NUMBER_RANGE);
            return super.chooseNumber(sa, title, min, max);
        }
        return min + rng.nextInt(max - min + 1);
    }

    @Override
    public int chooseNumber(SpellAbility sa, String title, int min, int max, Map<String, Object> params) {
        return chooseNumber(sa, title, min, max);
    }

    @Override
    public int chooseNumber(SpellAbility sa, String title, List<Integer> options, Player relatedPlayer) {
        return pick(options);
    }

    @Override
    public byte chooseColor(String message, SpellAbility sa, ColorSet colors) {
        List<Byte> options = new ArrayList<>();
        for (byte c : MagicColor.WUBRG) {
            if (colors.hasAnyColor(c)) {
                options.add(c);
            }
        }
        if (options.isEmpty()) {
            fallback("chooseColor: no colour offered");
            return super.chooseColor(message, sa, colors);
        }
        return pick(options);
    }

    @Override
    public ImmutablePair<CardCollection, CardCollection> arrangeForScry(CardCollection topN) {
        return randomSplit(topN);
    }

    @Override
    public ImmutablePair<CardCollection, CardCollection> arrangeForSurveil(CardCollection topN) {
        return randomSplit(topN);
    }

    /** Each card independently goes to the first or second pile; each pile in random order. */
    private ImmutablePair<CardCollection, CardCollection> randomSplit(CardCollection cards) {
        List<Card> shuffled = new ArrayList<>(cards);
        Collections.shuffle(shuffled, rng);
        CardCollection first = new CardCollection();
        CardCollection second = new CardCollection();
        for (Card c : shuffled) {
            (rng.nextBoolean() ? first : second).add(c);
        }
        return ImmutablePair.of(first, second);
    }

    @Override
    public boolean willPutCardOnTop(Card c) {
        return rng.nextBoolean();
    }

    @Override
    public CardCollectionView orderMoveToZoneList(
            CardCollectionView cards, ZoneType destinationZone, SpellAbility source) {
        List<Card> shuffled = new ArrayList<>(cards);
        Collections.shuffle(shuffled, rng);
        return new CardCollection(shuffled);
    }

    @Override
    public CardCollection chooseCardsToDiscardFrom(
            Player p, SpellAbility sa, CardCollection validCards, int min, int max, DelayedReveal delayedReveal) {
        if (delayedReveal != null) {
            reveal(delayedReveal);
        }
        return new CardCollection(randomSubset(validCards, min, max));
    }

    @Override
    public CardCollectionView chooseCardsToDiscardToMaximumHandSize(int numDiscard) {
        return new CardCollection(randomExactly(player.getCardsIn(ZoneType.Hand), numDiscard));
    }

    @Override
    public CardCollectionView chooseCardsToRevealFromHand(int min, int max, CardCollectionView valid) {
        return new CardCollection(randomSubset(valid, min, max));
    }

    @Override
    public Card chooseSingleCardForZoneChange(
            ZoneType destination,
            List<ZoneType> origin,
            SpellAbility sa,
            CardCollection fetchList,
            DelayedReveal delayedReveal,
            String selectPrompt,
            boolean isOptional,
            Player decider) {
        if (delayedReveal != null) {
            reveal(delayedReveal);
        }
        if (fetchList.isEmpty()) {
            return null;
        }
        List<Card> options = new ArrayList<>(fetchList);
        if (isOptional) {
            options.add(null);
        }
        return pick(options);
    }

    @Override
    public List<OptionalCostValue> chooseOptionalCosts(
            SpellAbility chosen, List<OptionalCostValue> optionalCostValues) {
        return randomSubset(optionalCostValues, 0, optionalCostValues.size());
    }

    // ---------------------------------------------------------------- reporting

    /**
     * The abstract decision methods of {@link PlayerController} this class does not override, so Forge's AI
     * ({@link PlayerControllerAi}) makes those decisions. Derived by reflection, so the list cannot drift from the code.
     */
    static List<String> fallbackMethods() {
        TreeSet<String> names = new TreeSet<>();
        for (Method m : PlayerController.class.getDeclaredMethods()) {
            if (!Modifier.isAbstract(m.getModifiers())) {
                continue;
            }
            try {
                RandomController.class.getDeclaredMethod(m.getName(), m.getParameterTypes());
            } catch (NoSuchMethodException e) {
                StringBuilder sig = new StringBuilder(m.getName()).append('(');
                Class<?>[] ps = m.getParameterTypes();
                for (int i = 0; i < ps.length; i++) {
                    sig.append(i > 0 ? ", " : "").append(ps[i].getSimpleName());
                }
                names.add(sig.append(')').toString());
            }
        }
        return new ArrayList<>(names);
    }

    /** Overridden (random) decision methods, for the same report. */
    static List<String> randomMethods() {
        TreeSet<String> names = new TreeSet<>();
        for (Method m : RandomController.class.getDeclaredMethods()) {
            try {
                PlayerController.class.getMethod(m.getName(), m.getParameterTypes());
                names.add(m.getName());
            } catch (NoSuchMethodException e) {
                // helper, not a decision
            }
        }
        return new ArrayList<>(names);
    }

    static Map<String, Long> fallbackUses() {
        Map<String, Long> out = new TreeMap<>();
        FALLBACK_USES.forEach((k, v) -> out.put(k, v.sum()));
        return out;
    }
}
