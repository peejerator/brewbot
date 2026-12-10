// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import brewbot.adapter.Action;
import brewbot.adapter.ActionKind;
import brewbot.adapter.Decision;
import brewbot.adapter.DecisionKind;
import forge.LobbyPlayer;
import forge.ai.AiCache;
import forge.ai.ComputerUtil;
import forge.ai.ComputerUtilCost;
import forge.card.ColorSet;
import forge.card.MagicColor;
import forge.game.Game;
import forge.game.GameActionUtil;
import forge.game.GameEndReason;
import forge.game.GameEntity;
import forge.game.GameObject;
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
import forge.game.spellability.AbilitySub;
import forge.game.spellability.OptionalCostValue;
import forge.game.spellability.SpellAbility;
import forge.game.spellability.SpellAbilityStackInstance;
import forge.game.spellability.TargetRestrictions;
import forge.game.trigger.WrappedAbility;
import forge.game.zone.ZoneType;
import forge.util.collect.FCollectionView;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;
import java.util.function.Function;
import org.apache.commons.lang3.tuple.ImmutablePair;

/**
 * The controller of an adapter player: each callback below is an adapter decision, asked through {@link ForgeGame#decide}
 * and answered by whoever drives the game. These are the 28 callbacks the engine spike's random player overrode; one of
 * them, {@link #playChosenSpellAbility}, only carries out the priority decision (its targets and optional costs are
 * decisions of their own), so 27 kinds of decision result ({@link DecisionKind}). Every other callback falls back to
 * Forge's AI ({@link FallbackCountingController}), and so does a declaration of attackers or blockers that turns out
 * illegal as a whole, counted under its own key.
 *
 * <p>Choices too large to list at once are asked in steps: a subset as "add one or stop", an order as "the next one",
 * a number as narrowing sub-ranges, attackers and blockers creature by creature.
 */
final class AdapterController extends FallbackCountingController {
    /** Widest set of numbers one {@link DecisionKind#NUMBER} step lists; wider ranges are narrowed in sub-ranges. */
    static final int NUMBER_STEP = 32;

    private final ForgeGame session;
    /** True while the reference listing runs (listing check): optional costs are then not a decision. */
    private boolean inReferenceListing;

    AdapterController(Game game, Player p, LobbyPlayer lp, ForgeGame session) {
        super(game, p, lp);
        this.session = session;
    }

    // ---------------------------------------------------------------- decisions

    private int me() {
        return ForgeGame.indexOf(getGame(), player);
    }

    private static String source(SpellAbility sa) {
        return sa == null || sa.getHostCard() == null ? "" : sa.getHostCard().getName();
    }

    private Action decide(
            DecisionKind kind,
            SpellAbility sa,
            String prompt,
            int min,
            int max,
            List<String> options,
            List<Action> chosen,
            List<Action> legal) {
        Collections.sort(legal);
        Decision d = new Decision(me(), kind, source(sa), prompt == null ? "" : prompt, min, max, options, chosen);
        return session.decide(d, legal);
    }

    private Action yesNo(DecisionKind kind, SpellAbility sa, String prompt) {
        return decide(kind, sa, prompt, 0, 0, List.of(), List.of(), new ArrayList<>(List.of(Action.YES, Action.NO)));
    }

    private Action entity(GameEntity e) {
        if (e instanceof Card c) {
            return new Action(ActionKind.CARD, c.getId(), c.getName());
        }
        if (e instanceof Player p) {
            return new Action(ActionKind.PLAYER, ForgeGame.indexOf(getGame(), p), p.getName());
        }
        throw new IllegalArgumentException("not a card or player: " + e);
    }

    private static <T> Map<Action, T> byAction(Collection<T> items, Function<T, Action> f) {
        Map<Action, T> m = new LinkedHashMap<>();
        for (T t : items) {
            m.putIfAbsent(f.apply(t), t);
        }
        return m;
    }

    /**
     * A subset of {@code items} asked in steps: each step adds one remaining item, or stops ({@link Action#DONE}) once
     * at least {@code min} are chosen; it ends by itself at {@code max} items or when none remain.
     */
    private <T> List<T> subset(
            DecisionKind kind,
            SpellAbility sa,
            String prompt,
            Collection<T> items,
            Function<T, Action> f,
            int min,
            int max,
            List<String> options) {
        Map<Action, T> remaining = byAction(items, f);
        int hi = Math.min(max, remaining.size());
        List<T> out = new ArrayList<>();
        List<Action> chosen = new ArrayList<>();
        while (out.size() < hi) {
            List<Action> legal = new ArrayList<>(remaining.keySet());
            if (out.size() >= min) {
                legal.add(Action.DONE);
            }
            Action a = decide(kind, sa, prompt, min, max, options, chosen, legal);
            if (a.kind() == ActionKind.DONE) {
                break;
            }
            out.add(remaining.remove(a));
            chosen.add(a);
        }
        return out;
    }

    /** An order of {@code items} asked in steps: the next item, until one is left. */
    private <T> List<T> order(
            DecisionKind kind, SpellAbility sa, String prompt, Collection<T> items, Function<T, Action> f) {
        Map<Action, T> remaining = byAction(items, f);
        List<T> out = new ArrayList<>();
        List<Action> chosen = new ArrayList<>();
        while (remaining.size() > 1) {
            Action a = decide(kind, sa, prompt, 0, 0, List.of(), chosen, new ArrayList<>(remaining.keySet()));
            out.add(remaining.remove(a));
            chosen.add(a);
        }
        out.addAll(remaining.values());
        return out;
    }

    private static Action option(int index, String name) {
        return new Action(ActionKind.OPTION, index, name);
    }

    private static <T> List<String> names(List<T> items, Function<T, String> f) {
        List<String> out = new ArrayList<>();
        for (T t : items) {
            out.add(f.apply(t));
        }
        return out;
    }

    /** Indices 0..n-1 as {@link ActionKind#OPTION} actions labelled with {@code names}. */
    private static <T> List<Integer> indices(List<T> items) {
        List<Integer> out = new ArrayList<>();
        for (int i = 0; i < items.size(); i++) {
            out.add(i);
        }
        return out;
    }

    // ---------------------------------------------------------------- priority

    @Override
    public List<SpellAbility> chooseSpellAbilityToPlay() {
        Game game = getGame();
        if (game.getPhaseHandler().getTurn() > session.spec.maxTurns()) {
            // Turn cap: mark every player still in the game as drawn first, otherwise Forge's Player.onGameOver()
            // records a win for each of them. The outcome reports the draw as a timeout.
            session.timedOut = true;
            for (Player p : game.getPlayers()) {
                p.intentionalDraw();
            }
            game.setGameOver(GameEndReason.Draw);
            return null;
        }
        // As Forge's own AI does at each of its priority decisions (AiController.chooseSpellAbilityToPlayImpl): values
        // its helpers cached earlier in the game are not reused (decision 8 of the adapter task).
        AiCache.clear();
        List<SpellAbility> plays = session.withListingRandom(() -> PriorityListing.list(game, player));
        if (session.engine.listingCheck != null) {
            inReferenceListing = true;
            try {
                session.engine.listingCheck.compare(
                        plays, session.withListingRandom(() -> PriorityListing.reference(game, player)));
            } finally {
                inReferenceListing = false;
            }
        }
        Map<Action, SpellAbility> byAction = playActions(plays);
        List<Action> legal = new ArrayList<>(byAction.keySet());
        legal.add(Action.PASS);
        Action a = decide(DecisionKind.PRIORITY, null, "", 0, 0, List.of(), List.of(), legal);
        if (a.kind() == ActionKind.PASS) {
            return null;
        }
        return Collections.singletonList(byAction.get(a));
    }

    /** The actions for {@code plays}: the host card's id and a description that tells its abilities apart. */
    static Map<Action, SpellAbility> playActions(List<SpellAbility> plays) {
        Map<Action, SpellAbility> out = new HashMap<>();
        for (SpellAbility sa : plays) {
            String label = playLabel(sa);
            Action a = new Action(ActionKind.PLAY, sa.getHostCard().getId(), label);
            for (int k = 2; out.containsKey(a); k++) {
                a = new Action(ActionKind.PLAY, sa.getHostCard().getId(), label + " #" + k);
            }
            out.put(a, sa);
        }
        return out;
    }

    static String playLabel(SpellAbility sa) {
        StringBuilder sb = new StringBuilder(sa.getHostCard().getName());
        if (sa.isLandAbility()) {
            return sb.append(": play land").toString();
        }
        sb.append(": ").append(sa.getDescription());
        if (sa.getAlternativeCost() != null) {
            sb.append(" [").append(sa.getAlternativeCost()).append(']');
        }
        return sb.toString();
    }

    @Override
    public boolean playChosenSpellAbility(SpellAbility sa) {
        if (sa.isLandAbility()) {
            if (sa.canPlay()) {
                sa.resolve();
            }
            return true;
        }
        List<OptionalCostValue> optional = GameActionUtil.getOptionalCostValues(sa);
        if (!optional.isEmpty()) {
            sa = withOptionalCosts(sa, optional);
        }
        // Targets are chosen after the spell moves to the stack (CR 601.2c); Forge's AI pays the costs.
        ComputerUtil.handlePlayingSpellAbility(player, sa, this::chooseTargets);
        return true;
    }

    /**
     * The chosen play with the optional costs its player adds, one per step ({@link DecisionKind#OPTIONAL_COSTS}). Only
     * costs that keep the play payable are offered, as the listing offered only payable plays.
     */
    private SpellAbility withOptionalCosts(SpellAbility sa, List<OptionalCostValue> optional) {
        List<String> names = names(optional, OptionalCostValue::toString);
        List<OptionalCostValue> chosen = new ArrayList<>();
        List<Action> steps = new ArrayList<>();
        SpellAbility current = sa;
        while (chosen.size() < optional.size()) {
            Map<Action, SpellAbility> options = new LinkedHashMap<>();
            for (int i = 0; i < optional.size(); i++) {
                if (chosen.contains(optional.get(i))) {
                    continue;
                }
                List<OptionalCostValue> with = new ArrayList<>(chosen);
                with.add(optional.get(i));
                SpellAbility candidate = GameActionUtil.addOptionalCosts(sa, with);
                candidate.setActivatingPlayer(player);
                if (ComputerUtilCost.canPayCost(candidate, player, candidate.isTrigger())) {
                    options.put(option(i, names.get(i)), candidate);
                }
            }
            List<Action> legal = new ArrayList<>(options.keySet());
            legal.add(Action.DONE);
            Action a = decide(DecisionKind.OPTIONAL_COSTS, sa, "", 0, optional.size(), names, steps, legal);
            if (a.kind() == ActionKind.DONE) {
                break;
            }
            chosen.add(optional.get(a.value()));
            steps.add(a);
            current = options.get(a);
        }
        return current;
    }

    /** Targets for every targeting part of {@code root}, step by step; false if some part cannot get enough. */
    private boolean chooseTargets(SpellAbility root) {
        boolean ok = true;
        for (SpellAbility sa = root; sa != null; sa = sa.getSubAbility()) {
            if (!sa.usesTargeting()) {
                continue;
            }
            sa.clearTargets(); // also computes the amount to divide, if the ability divides one among its targets
            TargetRestrictions tgt = sa.getTargetRestrictions();
            Card host = sa.getHostCard();
            int min = tgt.getMinTargets(host, sa);
            int max = tgt.getMaxTargets(host, sa);
            if (sa.isDividedAsYouChoose()) {
                max = Math.min(max, sa.getStillToDivide()); // each target gets at least 1
            }
            boolean stack = tgt.getZone().contains(ZoneType.Stack);
            List<SpellAbility> onStack = new ArrayList<>();
            if (stack) {
                for (SpellAbilityStackInstance si : getGame().getStack()) {
                    onStack.add(si.getSpellAbility());
                }
            }
            List<String> names =
                    onStack.stream().map(SpellAbility::getStackDescription).toList();
            List<Action> chosen = new ArrayList<>();
            while (sa.getTargets().size() < max) {
                Map<Action, GameObject> options = new LinkedHashMap<>();
                for (GameEntity o : tgt.getAllCandidates(sa)) {
                    // a spell on the stack is targeted as the spell (below), not as its card
                    if (!(o instanceof Card c && c.isInZone(ZoneType.Stack))
                            && !sa.getTargets().contains(o)
                            && sa.canTarget(o)) {
                        options.putIfAbsent(entity(o), o);
                    }
                }
                for (int i = 0; i < onStack.size(); i++) {
                    SpellAbility o = onStack.get(i);
                    if (!sa.getTargets().contains(o) && sa.canTargetSpellAbility(o)) {
                        options.put(new Action(ActionKind.OPTION, i, names.get(i)), o);
                    }
                }
                List<Action> legal = new ArrayList<>(options.keySet());
                if (sa.getTargets().size() >= min) {
                    legal.add(Action.DONE);
                }
                if (legal.isEmpty()) {
                    break;
                }
                Action a = decide(DecisionKind.TARGETS, sa, sa.getDescription(), min, max, names, chosen, legal);
                if (a.kind() == ActionKind.DONE) {
                    break;
                }
                sa.getTargets().add(options.get(a));
                chosen.add(a);
            }
            divide(sa);
            ok &= sa.isTargetNumberValid();
        }
        return ok;
    }

    /** Divides an amount (damage, counters) among the chosen targets: at least 1 each, the last one gets the rest. */
    private void divide(SpellAbility sa) {
        if (!sa.isDividedAsYouChoose()) {
            return;
        }
        List<GameObject> targets = new ArrayList<>(sa.getTargets());
        for (int i = 0; i < targets.size(); i++) {
            int left = targets.size() - i - 1;
            int most = sa.getStillToDivide() - left;
            int n = left == 0 ? most : chooseNumber(sa, "how much to " + targets.get(i), 1, most);
            sa.addDividedAllocation(targets.get(i), n);
        }
    }

    @Override
    public boolean chooseTargetsFor(SpellAbility currentAbility) {
        return chooseTargets(currentAbility);
    }

    // ---------------------------------------------------------------- game start

    @Override
    public Player chooseStartingPlayer(boolean isFirstGame) {
        Map<Action, Player> m = byAction(getGame().getPlayers(), this::entity);
        Action a =
                decide(DecisionKind.STARTING_PLAYER, null, "", 0, 0, List.of(), List.of(), new ArrayList<>(m.keySet()));
        return m.get(a);
    }

    @Override
    public boolean mulliganKeepHand(Player firstPlayer, int cardsToReturn) {
        if (cardsToReturn >= player.getStartingHandSize()) {
            return true; // nothing left to mulligan to
        }
        return yesNo(DecisionKind.MULLIGAN, null, "keep, putting " + cardsToReturn + " on the bottom")
                        .kind()
                == ActionKind.YES;
    }

    @Override
    public CardCollectionView tuckCardsViaMulligan(CardCollectionView hand, int cardsToReturn) {
        return new CardCollection(subset(
                DecisionKind.MULLIGAN_BOTTOM, null, "", hand, this::entity, cardsToReturn, cardsToReturn, List.of()));
    }

    // ---------------------------------------------------------------- combat

    @Override
    public void declareAttackers(Player attacker, Combat combat) {
        clearAttackers(attacker, combat);
        List<GameEntity> defenders = new ArrayList<>(combat.getDefenders());
        List<Action> chosen = new ArrayList<>();
        for (Card c : attacker.getCreaturesInPlay()) {
            if (!CombatUtil.canAttack(c)) {
                continue;
            }
            Map<Action, GameEntity> options = new LinkedHashMap<>();
            for (GameEntity d : defenders) {
                if (CombatUtil.canAttack(c, d)) {
                    options.putIfAbsent(entity(d), d);
                }
            }
            List<Action> legal = new ArrayList<>(options.keySet());
            legal.add(Action.NO);
            Action a = decide(
                    DecisionKind.ATTACKERS,
                    null,
                    "attack with " + c.getId() + " " + c.getName(),
                    0,
                    0,
                    List.of(),
                    chosen,
                    legal);
            if (a.kind() != ActionKind.NO) {
                combat.addAttacker(c, options.get(a));
            }
            chosen.add(a);
        }
        if (!CombatUtil.validateAttackers(combat)) {
            clearAttackers(attacker, combat);
            used("declareAttackers: chosen attack not legal as a whole");
            super.declareAttackers(attacker, combat);
        }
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
        clearBlockers(defender, combat);
        List<Card> attackers = new ArrayList<>(combat.getAttackers());
        List<Action> chosen = new ArrayList<>();
        for (Card b : defender.getCreaturesInPlay()) {
            if (!CombatUtil.canBlock(b, combat)) {
                continue;
            }
            Map<Action, Card> options = new LinkedHashMap<>();
            for (Card a : attackers) {
                if (CombatUtil.canBlock(a, b, combat)) {
                    options.putIfAbsent(entity(a), a);
                }
            }
            List<Action> legal = new ArrayList<>(options.keySet());
            legal.add(Action.NO);
            Action a = decide(
                    DecisionKind.BLOCKERS,
                    null,
                    "block with " + b.getId() + " " + b.getName(),
                    0,
                    0,
                    List.of(),
                    chosen,
                    legal);
            if (a.kind() != ActionKind.NO) {
                combat.addBlocker(options.get(a), b);
            }
            chosen.add(a);
        }
        if (CombatUtil.validateBlocks(combat, defender) != null) {
            clearBlockers(defender, combat);
            used("declareBlockers: chosen blocks not legal as a whole");
            super.declareBlockers(defender, combat);
        }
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
        return yesNo(DecisionKind.CONFIRM_ACTION, sa, message).kind() == ActionKind.YES;
    }

    @Override
    public boolean chooseBinary(
            SpellAbility sa, String question, PlayerController.BinaryChoiceType kindOfChoice, Boolean defaultVal) {
        return yesNo(DecisionKind.BINARY, sa, question + " (" + kindOfChoice + ")")
                        .kind()
                == ActionKind.YES;
    }

    @Override
    public boolean chooseBinary(
            SpellAbility sa,
            String question,
            PlayerController.BinaryChoiceType kindOfChoice,
            Map<String, Object> params) {
        return yesNo(DecisionKind.BINARY, sa, question + " (" + kindOfChoice + ")")
                        .kind()
                == ActionKind.YES;
    }

    @Override
    public boolean confirmTrigger(WrappedAbility wrapper) {
        if (wrapper.isMandatory()) {
            return true;
        }
        return yesNo(DecisionKind.CONFIRM_TRIGGER, wrapper, wrapper.getDescription())
                        .kind()
                == ActionKind.YES;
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
        return new CardCollection(subset(
                DecisionKind.CARDS_FOR_EFFECT,
                sa,
                title,
                sourceList,
                this::entity,
                isOptional ? 0 : min,
                max,
                List.of()));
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
        Map<Action, T> m = byAction(optionList, this::entity);
        List<Action> legal = new ArrayList<>(m.keySet());
        if (isOptional) {
            legal.add(Action.DONE);
        }
        Action a =
                decide(DecisionKind.ENTITY_FOR_EFFECT, sa, title, isOptional ? 0 : 1, 1, List.of(), List.of(), legal);
        return m.get(a); // null for DONE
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
        return subset(DecisionKind.ENTITIES_FOR_EFFECT, sa, title, optionList, this::entity, min, max, List.of());
    }

    @Override
    public List<SpellAbility> chooseSpellAbilitiesForEffect(
            List<SpellAbility> spells, SpellAbility sa, String title, int num, Map<String, Object> params) {
        List<String> names = names(spells, SpellAbility::getDescription);
        List<Integer> picked = subset(
                DecisionKind.SPELLS_FOR_EFFECT,
                sa,
                title,
                indices(spells),
                i -> option(i, names.get(i)),
                num,
                num,
                names);
        List<SpellAbility> out = new ArrayList<>();
        for (int i : picked) {
            out.add(spells.get(i));
        }
        return out;
    }

    @Override
    public SpellAbility chooseSingleSpellForEffect(
            List<SpellAbility> spells, SpellAbility sa, String title, Map<String, Object> params) {
        if (spells.isEmpty()) {
            return null;
        }
        List<String> names = names(spells, SpellAbility::getDescription);
        List<Action> legal = new ArrayList<>();
        for (int i = 0; i < spells.size(); i++) {
            legal.add(option(i, names.get(i)));
        }
        Action a = decide(DecisionKind.SPELL_FOR_EFFECT, sa, title, 1, 1, names, List.of(), legal);
        return spells.get(a.value());
    }

    @Override
    public List<AbilitySub> chooseModeForAbility(
            SpellAbility sa, List<AbilitySub> possible, int min, int num, boolean allowRepeat) {
        List<String> names = names(possible, AbilitySub::getDescription);
        if (!allowRepeat) {
            List<Integer> picked = subset(
                    DecisionKind.MODES, sa, "", indices(possible), i -> option(i, names.get(i)), min, num, names);
            List<AbilitySub> out = new ArrayList<>();
            for (int i : picked) {
                out.add(possible.get(i));
            }
            return out;
        }
        List<AbilitySub> out = new ArrayList<>();
        List<Action> chosen = new ArrayList<>();
        while (out.size() < num && !possible.isEmpty()) {
            List<Action> legal = new ArrayList<>();
            for (int i = 0; i < possible.size(); i++) {
                legal.add(option(i, names.get(i)));
            }
            if (out.size() >= min) {
                legal.add(Action.DONE);
            }
            Action a = decide(DecisionKind.MODES, sa, "", min, num, names, chosen, legal);
            if (a.kind() == ActionKind.DONE) {
                break;
            }
            out.add(possible.get(a.value()));
            chosen.add(a);
        }
        return out;
    }

    @Override
    public int chooseNumber(SpellAbility sa, String title, int min, int max) {
        int lo = min;
        int hi = max;
        List<Action> chosen = new ArrayList<>();
        while ((long) hi - lo + 1 > NUMBER_STEP) {
            long width = ((long) hi - lo + NUMBER_STEP) / NUMBER_STEP; // ceil((hi - lo + 1) / NUMBER_STEP)
            List<Action> legal = new ArrayList<>();
            for (long start = lo; start <= hi; start += width) {
                long end = Math.min(hi, start + width - 1);
                legal.add(new Action(ActionKind.RANGE, (int) start, start + ".." + end));
            }
            Action a = decide(DecisionKind.NUMBER, sa, title, min, max, List.of(), chosen, legal);
            chosen.add(a);
            lo = a.value();
            hi = (int) Math.min(hi, lo + width - 1);
        }
        List<Action> legal = new ArrayList<>();
        for (int v = lo; v <= hi; v++) {
            legal.add(new Action(ActionKind.NUMBER, v, String.valueOf(v)));
        }
        return decide(DecisionKind.NUMBER, sa, title, min, max, List.of(), chosen, legal)
                .value();
    }

    @Override
    public int chooseNumber(SpellAbility sa, String title, int min, int max, Map<String, Object> params) {
        return chooseNumber(sa, title, min, max);
    }

    @Override
    public int chooseNumber(SpellAbility sa, String title, List<Integer> options, Player relatedPlayer) {
        List<Action> legal = new ArrayList<>(new TreeSet<>(options)
                .stream()
                        .map(v -> new Action(ActionKind.NUMBER, v, String.valueOf(v)))
                        .toList());
        int lo = options.stream().mapToInt(Integer::intValue).min().orElse(0);
        int hi = options.stream().mapToInt(Integer::intValue).max().orElse(0);
        return decide(DecisionKind.NUMBER, sa, title, lo, hi, List.of(), List.of(), legal)
                .value();
    }

    @Override
    public byte chooseColor(String message, SpellAbility sa, ColorSet colors) {
        List<Byte> offered = new ArrayList<>();
        for (byte c : MagicColor.WUBRG) {
            if (colors.hasAnyColor(c)) {
                offered.add(c);
            }
        }
        if (offered.isEmpty()) {
            used("chooseColor: no colour offered");
            return super.chooseColor(message, sa, colors);
        }
        List<String> names = names(offered, MagicColor::toLongString);
        List<Action> legal = new ArrayList<>();
        for (int i = 0; i < offered.size(); i++) {
            legal.add(option(i, names.get(i)));
        }
        Action a = decide(DecisionKind.COLOR, sa, message, 1, 1, names, List.of(), legal);
        return offered.get(a.value());
    }

    @Override
    public ImmutablePair<CardCollection, CardCollection> arrangeForScry(CardCollection topN) {
        return split(DecisionKind.SCRY, topN, "bottom");
    }

    @Override
    public ImmutablePair<CardCollection, CardCollection> arrangeForSurveil(CardCollection topN) {
        return split(DecisionKind.SURVEIL, topN, "graveyard");
    }

    /** Each card in turn stays on top (yes) or goes to the other pile (no); then the order of each pile. */
    private ImmutablePair<CardCollection, CardCollection> split(DecisionKind kind, CardCollection cards, String other) {
        CardCollection top = new CardCollection();
        CardCollection rest = new CardCollection();
        List<Action> chosen = new ArrayList<>();
        for (Card c : cards) {
            Action a = decide(
                    kind,
                    null,
                    "keep " + c.getId() + " " + c.getName() + " on top, or " + other,
                    0,
                    0,
                    List.of(),
                    chosen,
                    new ArrayList<>(List.of(Action.YES, Action.NO)));
            (a.kind() == ActionKind.YES ? top : rest).add(c);
            chosen.add(a);
        }
        return ImmutablePair.of(
                new CardCollection(order(kind, null, "order of the cards on top, top first", top, this::entity)),
                new CardCollection(order(kind, null, "order of the cards to the " + other, rest, this::entity)));
    }

    @Override
    public boolean willPutCardOnTop(Card c) {
        return yesNo(DecisionKind.PUT_ON_TOP, null, c.getId() + " " + c.getName())
                        .kind()
                == ActionKind.YES;
    }

    @Override
    public CardCollectionView orderMoveToZoneList(
            CardCollectionView cards, ZoneType destinationZone, SpellAbility source) {
        return new CardCollection(
                order(DecisionKind.ORDER_CARDS, source, "order into " + destinationZone, cards, this::entity));
    }

    @Override
    public CardCollection chooseCardsToDiscardFrom(
            Player p, SpellAbility sa, CardCollection validCards, int min, int max, DelayedReveal delayedReveal) {
        if (delayedReveal != null) {
            reveal(delayedReveal);
        }
        return new CardCollection(subset(DecisionKind.DISCARD, sa, "", validCards, this::entity, min, max, List.of()));
    }

    @Override
    public CardCollectionView chooseCardsToDiscardToMaximumHandSize(int numDiscard) {
        return new CardCollection(subset(
                DecisionKind.DISCARD_TO_HAND_SIZE,
                null,
                "",
                player.getCardsIn(ZoneType.Hand),
                this::entity,
                numDiscard,
                numDiscard,
                List.of()));
    }

    @Override
    public CardCollectionView chooseCardsToRevealFromHand(int min, int max, CardCollectionView valid) {
        return new CardCollection(
                subset(DecisionKind.REVEAL_FROM_HAND, null, "", valid, this::entity, min, max, List.of()));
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
        Map<Action, Card> m = byAction(fetchList, this::entity);
        List<Action> legal = new ArrayList<>(m.keySet());
        if (isOptional) {
            legal.add(Action.DONE);
        }
        Action a = decide(
                DecisionKind.ZONE_CHANGE_CARD, sa, selectPrompt, isOptional ? 0 : 1, 1, List.of(), List.of(), legal);
        return m.get(a);
    }

    @Override
    public List<OptionalCostValue> chooseOptionalCosts(
            SpellAbility chosen, List<OptionalCostValue> optionalCostValues) {
        if (inReferenceListing) {
            return new ArrayList<>();
        }
        List<String> names = names(optionalCostValues, OptionalCostValue::toString);
        List<Integer> picked = subset(
                DecisionKind.OPTIONAL_COSTS,
                chosen,
                "",
                indices(optionalCostValues),
                i -> option(i, names.get(i)),
                0,
                optionalCostValues.size(),
                names);
        List<OptionalCostValue> out = new ArrayList<>();
        for (int i : picked) {
            out.add(optionalCostValues.get(i));
        }
        return out;
    }

    // ---------------------------------------------------------------- reporting

    /** The abstract callbacks of {@link PlayerController} that are adapter decisions (overridden here), by name. */
    static List<String> decisionCallbacks() {
        TreeSet<String> names = new TreeSet<>();
        for (Method m : AdapterController.class.getDeclaredMethods()) {
            try {
                PlayerController.class.getMethod(m.getName(), m.getParameterTypes());
                names.add(m.getName());
            } catch (NoSuchMethodException e) {
                // helper, not a callback
            }
        }
        return new ArrayList<>(names);
    }

    /**
     * The abstract callbacks of {@link PlayerController} left to Forge's AI (not overridden here), as name and simple
     * parameter types: the keys {@link FallbackCountingController} counts them under. Derived by reflection, so the
     * list cannot drift from the code.
     */
    static List<String> fallbackCallbacks() {
        TreeSet<String> names = new TreeSet<>();
        for (Method m : PlayerController.class.getDeclaredMethods()) {
            if (!Modifier.isAbstract(m.getModifiers())) {
                continue;
            }
            try {
                AdapterController.class.getDeclaredMethod(m.getName(), m.getParameterTypes());
            } catch (NoSuchMethodException e) {
                names.add(signature(m));
            }
        }
        return new ArrayList<>(names);
    }

    static String signature(Method m) {
        StringBuilder sig = new StringBuilder(m.getName()).append('(');
        Class<?>[] ps = m.getParameterTypes();
        for (int i = 0; i < ps.length; i++) {
            sig.append(i > 0 ? ", " : "").append(ps[i].getSimpleName());
        }
        return sig.append(')').toString();
    }
}
