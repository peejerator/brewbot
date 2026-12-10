// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import brewbot.adapter.CardView;
import brewbot.adapter.Decision;
import brewbot.adapter.Outcome;
import brewbot.adapter.PlayerView;
import brewbot.adapter.StackItem;
import brewbot.adapter.State;
import forge.game.Game;
import forge.game.GameEntity;
import forge.game.GameObject;
import forge.game.card.Card;
import forge.game.card.CardCollection;
import forge.game.card.CounterType;
import forge.game.combat.Combat;
import forge.game.mana.Mana;
import forge.game.phase.PhaseHandler;
import forge.game.player.Player;
import forge.game.spellability.SpellAbility;
import forge.game.spellability.SpellAbilityStackInstance;
import forge.game.zone.ZoneType;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/** Reads a paused (or ended) Forge game into the adapter's {@link State}. Only reads. */
final class StateReader {
    private StateReader() {}

    static State read(ForgeGame g, Decision decision, Outcome outcome) {
        Game game = g.forgeGame;
        if (game == null) { // crashed before the game existed
            return new State(0, "", -1, List.of(), List.of(), null, outcome);
        }
        PhaseHandler ph = game.getPhaseHandler();
        Combat combat = ph.getCombat();
        List<PlayerView> players = new ArrayList<>();
        for (Player p : game.getRegisteredPlayers()) {
            players.add(player(game, p, combat));
        }
        List<StackItem> stack = new ArrayList<>();
        for (SpellAbilityStackInstance si : game.getStack()) {
            List<String> targets = new ArrayList<>();
            for (SpellAbility sa = si.getSpellAbility(); sa != null; sa = sa.getSubAbility()) {
                if (sa.usesTargeting()) {
                    for (GameObject o : sa.getTargets()) {
                        targets.add(ref(game, o));
                    }
                }
            }
            Card src = si.getSourceCard();
            stack.add(new StackItem(
                    src == null ? 0 : src.getId(),
                    ForgeGame.indexOf(game, si.getActivatingPlayer()),
                    si.getStackDescription(),
                    targets));
        }
        Player active = ph.getPlayerTurn();
        return new State(
                ph.getTurn(),
                ph.getPhase() == null ? "" : ph.getPhase().name(),
                active == null ? -1 : ForgeGame.indexOf(game, active),
                players,
                stack,
                decision,
                outcome);
    }

    private static PlayerView player(Game game, Player p, Combat combat) {
        StringBuilder pool = new StringBuilder();
        for (Mana m : p.getManaPool()) {
            pool.append(pool.length() == 0 ? "" : " ").append(m);
        }
        return new PlayerView(
                p.getName(),
                p.getLife(),
                counters(p),
                pool.toString(),
                p.getLandsPlayedThisTurn(),
                p.hasLost(),
                cards(game, p, ZoneType.Library, combat),
                cards(game, p, ZoneType.Hand, combat),
                cards(game, p, ZoneType.Battlefield, combat),
                cards(game, p, ZoneType.Graveyard, combat),
                cards(game, p, ZoneType.Exile, combat),
                cards(game, p, ZoneType.Command, combat));
    }

    private static List<CardView> cards(Game game, Player p, ZoneType zone, Combat combat) {
        List<CardView> out = new ArrayList<>();
        for (Card c : p.getZone(zone).getCards()) {
            out.add(card(game, c, combat));
        }
        return out;
    }

    private static CardView card(Game game, Card c, Combat combat) {
        boolean creature = c.isCreature();
        GameEntity attachedTo = c.getEntityAttachedTo();
        return new CardView(
                c.getId(),
                c.getName(),
                ForgeGame.indexOf(game, c.getOwner()),
                ForgeGame.indexOf(game, c.getController()),
                c.isTapped(),
                c.hasSickness(),
                c.isFaceDown(),
                creature ? c.getNetPower() : 0,
                creature ? c.getNetToughness() : 0,
                c.getDamage(),
                counters(c),
                attachedTo instanceof Card a
                        ? a.getId()
                        : attachedTo instanceof Player ap ? -1 - ForgeGame.indexOf(game, ap) : 0,
                combat == null ? "" : combat(game, c, combat));
    }

    private static String combat(Game game, Card c, Combat combat) {
        if (combat.isAttacking(c)) {
            return "attacking " + ref(game, combat.getDefenderByAttacker(c));
        }
        CardCollection blocked = combat.getAttackersBlockedBy(c);
        if (blocked != null && !blocked.isEmpty()) {
            StringBuilder sb = new StringBuilder("blocking");
            for (Card a : blocked) {
                sb.append(' ').append(a.getId());
            }
            return sb.toString();
        }
        return "";
    }

    private static Map<String, Integer> counters(GameEntity e) {
        Map<String, Integer> out = new TreeMap<>();
        for (CounterType t : e.getCounters().elementSet()) {
            out.put(t.toString(), e.getCounters().count(t));
        }
        return out;
    }

    /** A card as its id, a player as "P0"/"P1", anything else (a spell on the stack) by its description. */
    static String ref(Game game, Object o) {
        if (o instanceof Card c) {
            return String.valueOf(c.getId());
        }
        if (o instanceof Player p) {
            return "P" + ForgeGame.indexOf(game, p);
        }
        if (o instanceof SpellAbility sa) { // a spell or ability on the stack: its card
            return "stack:" + sa.getHostCard().getId();
        }
        return String.valueOf(o);
    }
}
