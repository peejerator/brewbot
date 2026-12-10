// SPDX-License-Identifier: AGPL-3.0-or-later
package brewbot.adapter.forge;

import brewbot.adapter.Action;
import brewbot.adapter.CloneMethod;
import brewbot.adapter.Decision;
import brewbot.adapter.DecisionKind;
import brewbot.adapter.GameSpec;
import brewbot.adapter.Outcome;
import brewbot.adapter.State;
import forge.ai.AiCache;
import forge.ai.simulation.GameCopier;
import forge.game.Game;
import forge.game.GameOutcome;
import forge.game.Match;
import forge.game.player.Player;
import forge.util.MyRandom;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.io.UncheckedIOException;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.locks.LockSupport;
import java.util.function.Supplier;

/**
 * One adapter game: a Forge game running on a thread of its own, parked inside a {@link AdapterController} callback at
 * each decision until {@link #apply} hands it an answer.
 *
 * <p>Forge drives a game from its main loop and asks the players through callbacks, so control is inverted by giving
 * each game a thread: the caller's thread and the game's thread take turns, never running at the same time, and every
 * hand-over is a volatile write, so the caller may read the paused game ({@link #state()}). A game thread also keeps the
 * Forge state that is per thread (the random generator {@link MyRandom}, the AI cache, trigger ids; D-003) apart from
 * every other game's, so games are independent however many run at once.
 */
final class ForgeGame implements brewbot.adapter.Game {
    /** The adapter game whose thread is the current thread; controllers created on it belong to it. */
    private static final ThreadLocal<ForgeGame> CURRENT = new ThreadLocal<>();

    private static final AtomicLong THREADS = new AtomicLong();
    /** Forge's rules code recurses deeply on some boards; the main thread's default would do, but be generous. */
    private static final long STACK_BYTES = 16L << 20;
    /** Spins before parking: a hand-over usually completes in a few microseconds, sooner than a park and unpark. */
    private static final int SPINS = 200;

    private static final int RUNNING = 0; // the game thread runs; the caller waits
    private static final int WAITING = 1; // a decision is published; the game thread waits
    private static final int ENDED = 2; // the game is over (or crashed); its thread has finished

    final ForgeEngine engine;
    final GameSpec spec;
    /** The game's random state: Forge's {@link MyRandom} on the game thread delegates to it. */
    private final Random rng;

    private final List<Action> history;
    /** Actions still to apply without pausing (a replay): taken one per decision, each checked to be legal. */
    private final ArrayDeque<Action> script;
    /** For a copy, until it is made: the game paused at the decision to copy from (only read, while it is paused). */
    private ForgeGame copyOf;

    private final Thread thread;
    private volatile int phase = RUNNING;
    private volatile boolean closed;
    private volatile Thread caller;

    // Written by the game thread before it publishes WAITING or ENDED, read by the caller after it sees that.
    Game forgeGame;
    private Decision decision;
    private List<Action> legal = List.of();
    private Outcome outcome;
    private Throwable failure;
    /** Trigger ids are numbered per thread in Forge (D-003): this game thread's counter, for copies to continue it. */
    private int[] triggerCounter;

    private State state;

    // Written by the caller before it hands over to the game thread.
    private Action answer;

    /** Set on the game thread when a controller ends the game at the turn cap. */
    boolean timedOut;

    private ForgeGame(
            ForgeEngine engine,
            GameSpec spec,
            Random rng,
            List<Action> history,
            List<Action> script,
            ForgeGame copyOf) {
        this.engine = engine;
        this.spec = spec;
        this.rng = rng;
        this.history = new ArrayList<>(history);
        this.script = new ArrayDeque<>(script);
        this.copyOf = copyOf;
        this.thread = new Thread(null, this::run, "game-" + THREADS.incrementAndGet(), STACK_BYTES);
        this.thread.setDaemon(true);
    }

    /** A new game from {@code spec}, paused at its first decision (or ended). */
    static ForgeGame start(ForgeEngine engine, GameSpec spec, List<Action> script) {
        ForgeGame g = new ForgeGame(engine, spec, new Random(spec.seed()), List.of(), script, null);
        g.launch();
        return g;
    }

    static ForgeGame current() {
        ForgeGame g = CURRENT.get();
        if (g == null) {
            throw new IllegalStateException("not on an adapter game thread");
        }
        return g;
    }

    private void launch() {
        caller = Thread.currentThread();
        thread.start();
        awaitGameThread();
    }

    // ---------------------------------------------------------------- the game thread

    private void run() {
        CURRENT.set(this);
        // Every game thread gets its own generator: MyRandom's thread-local is inheritable, so without this a game
        // thread would share its creator's.
        MyRandom.setRandom(rng);
        AiCache.clear();
        triggerCounter = Copies.triggerCounterOfThisThread();
        try {
            if (copyOf == null) {
                Match match = engine.newMatch(spec);
                forgeGame = match.createGame();
                forgeGame.setNoGUIUser();
                TurnRecorder recorder = null;
                if (spec.turnListener() != null) {
                    recorder = new TurnRecorder(forgeGame, spec.turnListener());
                    forgeGame.subscribeToEvents(recorder);
                }
                try {
                    match.startGame(forgeGame);
                } finally {
                    if (recorder != null && !closed) {
                        recorder.finish();
                    }
                }
            } else {
                // Continue the original's trigger numbering so that ids made by the copy never repeat one it copied.
                triggerCounter[0] = copyOf.triggerCounter[0];
                forgeGame = new GameCopier(copyOf.forgeGame).withStack(true).makeCopy();
                Copies.prepareToResume(copyOf.forgeGame, forgeGame);
                copyOf = null; // the copy must not keep the original reachable
                forgeGame.getPhaseHandler().mainGameLoop();
            }
            outcome = outcomeOf(forgeGame, null);
        } catch (GameAborted e) {
            return; // closed: nobody waits for this thread
        } catch (Throwable e) {
            failure = e;
            outcome = outcomeOf(forgeGame, e);
            System.err.println("crash in adapter game (seed " + spec.seed() + ", " + history.size() + " actions):");
            e.printStackTrace();
        }
        decision = null;
        legal = List.of();
        state = null;
        publish(ENDED);
    }

    /**
     * Called on the game thread by the controllers: the answer to a decision. Applies the next scripted action if there
     * is one, decides a decision with a single legal answer without pausing, and otherwise publishes the decision and
     * waits for {@link #apply}.
     */
    Action decide(Decision d, List<Action> actions) {
        if (closed) {
            throw new GameAborted();
        }
        if (actions.isEmpty()) {
            throw new IllegalStateException("decision with no legal action: " + d);
        }
        if (actions.size() == 1) {
            return actions.get(0); // no choice; a replay decides it the same way, so it is not recorded
        }
        if (!script.isEmpty()) {
            Action a = script.poll();
            if (Collections.binarySearch(actions, a) < 0) {
                throw new IllegalStateException(
                        "replay diverged: " + a + " is not legal at " + d + "; legal: " + actions);
            }
            history.add(a);
            return a;
        }
        decision = d;
        legal = actions;
        state = null;
        publish(WAITING);
        while (phase == WAITING) {
            LockSupport.park(this);
        }
        if (closed) {
            throw new GameAborted();
        }
        Action a = answer;
        answer = null;
        history.add(a);
        return a;
    }

    /**
     * Runs {@code listing} on the game thread with a generator of its own. Forge's payability prediction flips a coin for
     * an ability that would take a planeswalker's last loyalty counters ({@code ComputerUtilCost.canPayCost}: the AI
     * hesitates). With the game's generator the legal actions would be random, and listing them would change the game.
     * This one always has its top bit set, so that coin always allows the ability, and the game's is left alone.
     */
    <T> T withListingRandom(Supplier<T> listing) {
        MyRandom.setRandom(new ListingRandom());
        try {
            return listing.get();
        } finally {
            MyRandom.setRandom(rng);
        }
    }

    private static final class ListingRandom extends Random {
        private static final long serialVersionUID = 1L;

        ListingRandom() {
            super(0);
        }

        @Override
        public int nextInt() { // the only method MyRandom's wrapper calls
            return super.nextInt() | Integer.MIN_VALUE;
        }
    }

    private void publish(int p) {
        phase = p;
        LockSupport.unpark(caller);
    }

    // ---------------------------------------------------------------- the caller

    private void awaitGameThread() {
        for (int i = 0; i < SPINS && phase == RUNNING; i++) {
            Thread.onSpinWait();
        }
        while (phase == RUNNING) {
            LockSupport.park(this);
        }
    }

    private void ensureOpen() {
        if (closed) {
            throw new IllegalStateException("game is closed");
        }
    }

    @Override
    public State state() {
        ensureOpen();
        if (state == null) {
            state = StateReader.read(this, decision, outcome);
        }
        return state;
    }

    @Override
    public List<Action> legalActions() {
        ensureOpen();
        return legal;
    }

    @Override
    public void apply(Action action) {
        ensureOpen();
        if (phase == ENDED) {
            throw new IllegalStateException("the game has ended");
        }
        if (Collections.binarySearch(legal, action) < 0) {
            throw new IllegalArgumentException("not a legal action: " + action + "; legal: " + legal);
        }
        answer = action;
        caller = Thread.currentThread();
        phase = RUNNING;
        LockSupport.unpark(thread);
        awaitGameThread();
    }

    @Override
    public ForgeGame clone() {
        return clone(CloneMethod.AUTO);
    }

    @Override
    public ForgeGame clone(CloneMethod method) {
        ensureOpen();
        boolean copy = switch (method) {
            case COPY -> {
                String why = whyNotCopyable();
                if (why != null) {
                    throw new UnsupportedOperationException("cannot copy this decision: " + why);
                }
                yield true;
            }
            case AUTO, REPLAY -> false; // a copy is not always exact (D-006)
        };
        GameSpec cloneSpec = new GameSpec(spec.deckA(), spec.deckB(), spec.seed(), spec.maxTurns());
        ForgeGame g = copy
                ? new ForgeGame(engine, cloneSpec, copyOf(rng), history, List.of(), this)
                : new ForgeGame(engine, cloneSpec, new Random(spec.seed()), List.of(), history, null);
        g.launch();
        if (copy && g.failure != null) {
            throw new UnsupportedOperationException(
                    "cannot copy this decision: the copy failed with "
                            + g.failure.getClass().getSimpleName(),
                    g.failure);
        }
        return g;
    }

    /** Null if {@link CloneMethod#COPY} can copy the pending decision, else the reason it cannot. */
    String whyNotCopyable() {
        if (phase != WAITING) {
            return "the game has ended";
        }
        if (decision.kind() != DecisionKind.PRIORITY) {
            return "only priority decisions can be copied";
        }
        return Copies.whyNotCopyable(forgeGame);
    }

    @Override
    public List<Action> history() {
        return Collections.unmodifiableList(history);
    }

    @Override
    public long seed() {
        return spec.seed();
    }

    @Override
    public void close() {
        if (closed) {
            return;
        }
        closed = true;
        if (phase == WAITING) {
            phase = RUNNING;
            LockSupport.unpark(thread); // it sees closed and unwinds with GameAborted
        }
    }

    /** The failure that ended the game, or null. */
    Throwable failure() {
        return failure;
    }

    @Override
    public boolean isOver() {
        ensureOpen();
        return phase == ENDED;
    }

    @Override
    public Decision decision() {
        ensureOpen();
        return decision;
    }

    // ---------------------------------------------------------------- helpers

    /** Thrown on a game thread whose game was closed while it waited, to unwind Forge's call stack. */
    static final class GameAborted extends Error {
        GameAborted() {
            super("adapter game closed", null, false, false);
        }
    }

    /** An independent generator in the same state (java.util.Random is serializable for exactly this). */
    private static Random copyOf(Random r) {
        try {
            ByteArrayOutputStream bytes = new ByteArrayOutputStream();
            try (ObjectOutputStream out = new ObjectOutputStream(bytes)) {
                out.writeObject(r);
            }
            try (ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(bytes.toByteArray()))) {
                return (Random) in.readObject();
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        } catch (ClassNotFoundException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Index of {@code p} in the game's registered players (0 for deck A). */
    static int indexOf(Game game, Player p) {
        return game.getRegisteredPlayers().indexOf(p);
    }

    private Outcome outcomeOf(Game game, Throwable error) {
        int turn = game == null ? 0 : game.getPhaseHandler().getTurn();
        if (error != null || game == null || game.getOutcome() == null) {
            String text = error == null
                    ? "no outcome"
                    : error.getClass().getSimpleName() + (error.getMessage() == null ? "" : ": " + error.getMessage());
            return new Outcome(-1, "Crash", Math.min(turn, spec.maxTurns()), false, text);
        }
        GameOutcome o = game.getOutcome();
        int turns = o.getLastTurnNumber();
        if (o.isDraw()) {
            boolean timeout = timedOut || turns > spec.maxTurns();
            return new Outcome(
                    -1,
                    timeout ? "TurnCap" : String.valueOf(o.getWinCondition()),
                    Math.min(turns, spec.maxTurns()),
                    timeout,
                    null);
        }
        String name = o.getWinningLobbyPlayer().getName();
        return new Outcome("A".equals(name) ? 0 : 1, String.valueOf(o.getWinCondition()), turns, false, null);
    }
}
