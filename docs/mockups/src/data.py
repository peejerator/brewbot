# SPDX-License-Identifier: AGPL-3.0-or-later
"""Synthetic data shared by every mockup (deterministic)."""

import random
from html import escape as esc  # noqa: F401 -- re-exported through common for the mockups

R = random.Random(7)
DECK_A, DECK_B = "Mono-Red Burn", "Mono-Green Stompy"
RUN_ID = "sweep-burn-vs-stompy"
TOTAL, JVMS, SEED0, PER = 200, 4, 3000, 50
MAX_TURNS = 100
INIT = 12.0
DONE_PER_JVM = [34, 35, 34, 34]  # 137 finished
CRASH = (1, 21)  # jvm, index -> seed 3071

games = []
ends = []
for j in range(JVMS):
    t = INIT + R.uniform(0, 0.6)
    for k in range(PER):
        seed = SEED0 + j * PER + k
        g = {"game": k, "seed": seed, "jvm": j, "file": f"w{j}.jsonl"}
        if k < DONE_PER_JVM[j]:
            if (j, k) == CRASH:
                g.update(
                    state="crashed",
                    result="crash",
                    turns=7,
                    life=[9, 14],
                    error="NullPointerException in ComputerUtilMana.payManaCost",
                    ms=6100,
                )
            else:
                x = R.random()
                if x < 0.40:
                    turns = max(5, min(30, round(R.gauss(11, 3))))
                    g.update(result="A", turns=turns, life=[R.randint(1, 14), -R.randint(0, 6)])
                elif x < 0.965:
                    turns = max(6, min(40, round(R.gauss(16, 4))))
                    g.update(result="B", turns=turns, life=[-R.randint(0, 5), R.randint(2, 20)])
                elif x < 0.985:
                    g.update(result="timeout", turns=MAX_TURNS, life=[3, 7])
                else:
                    g.update(result="draw", turns=R.randint(10, 20), life=[0, 0])
                g["state"] = "done"
                g["ms"] = g["turns"] * R.uniform(650, 900) * (2.4 if k < 3 else 1)
            t += g["ms"] / 1000
            g["t_end"] = t
            ends.append(t)
        elif k == DONE_PER_JVM[j]:
            turn = R.randint(3, 12)
            la, lb, ser = 20, 20, []
            for _ in range(turn):
                la -= R.choice([0, 0, 1, 2, 3])
                lb -= R.choice([0, 0, 2, 3, 4])
                ser.append((max(la, 1), max(lb, 1)))
            g.update(
                state="running",
                turn=turn + 1,
                series=ser,
                life=list(ser[-1]),
                hand=[R.randint(1, 5), R.randint(1, 5)],
                bf=[R.randint(2, 7), R.randint(2, 7)],
            )
        else:
            g["state"] = "queued"
        games.append(g)
games.sort(key=lambda g: g["seed"])
# Retag one done game to give a draw for the legend if the RNG produced none.
ELAPSED = max(ends) + 2.3

finished = [g for g in games if g["state"] in ("done", "crashed")]
C = {k: sum(1 for g in games if g.get("result") == k) for k in ("A", "B", "timeout", "draw", "crash")}
C["running"] = sum(1 for g in games if g["state"] == "running")
C["done"] = len(finished)
C["queued"] = TOTAL - C["done"] - C["running"]
RATE = C["done"] / (max(ends) - min(ends) + 1e-9)
RATE_ALL = C["done"] / ELAPSED
ETA = C["queued"] / RATE if RATE else None
decided = C["A"] + C["B"]
PCT_A = C["A"] / decided * 100
PCT_B = C["B"] / decided * 100
MEAN_TURNS = sum(g["turns"] for g in finished if g["result"] in "AB") / decided

# throughput: completions per 5 s bucket since start
W = 5
NB = int(ELAPSED // W) + 1
buckets = [0] * NB
for e in ends:
    buckets[min(NB - 1, int(e // W))] += 1
RATE_PTS = [((i + 1) * W, b / W) for i, b in enumerate(buckets)]

# turns histogram, two-turn bins, A and B wins stacked
BINS = list(range(4, 42, 2))
HIST = [
    (
        lo,
        sum(1 for g in finished if g["result"] == "A" and lo <= g["turns"] < lo + 2),
        sum(1 for g in finished if g["result"] == "B" and lo <= g["turns"] < lo + 2),
    )
    for lo in BINS
]

JVM_ROWS = [
    {
        "file": f"w{j}.jsonl",
        "seeds": f"{SEED0 + j * PER}–{SEED0 + j * PER + PER - 1}",
        "done": DONE_PER_JVM[j],
        "total": PER,
        "kb": round(DONE_PER_JVM[j] * 41.3 + 9),
    }
    for j in range(JVMS)
]


def fmt_s(s):
    s = int(round(s))
    return f"{s // 60} min {s % 60:02d} s" if s >= 60 else f"{s} s"


# ---------------------------------------------------------------- status page data
TASK = {
    "status": "active",
    "tier": "standard",
    "branch": "ui-polish",
    "goal": "Make brewbot's web UI look better and easier to read at a glance, designed through mockups the user approves first.",
}
ACS = [
    (
        "AC-1",
        "Round-1 and approved round-2 mockups in docs/mockups/; approval recorded in HANDOFF.md.",
        "PASS",
        "implementer",
    ),
    ("AC-2", "Each served page follows its approved mockup; differences listed and justified.", None, None),
    (
        "AC-3",
        "Routes, query parameters, and /api/* formats unchanged; live views update about every second.",
        "PASS",
        "implementer",
    ),
    ("AC-4", "No resources from outside the server; scripts/ uses only the standard library.", "PASS", "implementer"),
    ("AC-5", "Light and dark themes; WCAG AA contrast; no horizontal scroll at 390 px.", "NOT RUN", "implementer"),
    (
        "AC-6",
        "/mockups/<file> serves only files directly inside docs/mockups/; traversal returns 404.",
        "PASS",
        "implementer",
    ),
    ("AC-7", "Unit tests pass, including every HTML route for neutral and active task files.", "PASS", "implementer"),
    ("AC-8", "AGENTS.md mentions docs/mockups/ and /mockups/ and stays under 150 lines.", None, None),
    ("AC-9", "Engine, runner, determinism script, and template files unchanged.", "FAIL", "implementer"),
]
HANDOFF = {"status": "in progress", "updated": "2026-12-03", "review": "none"}
DET = {
    "name": "determinism-20261202-230648",
    "result": "PASS",
    "summary": "determinism: PASS (10 seeds, 20 JVMs, 0 diverged)",
    "seeds": 10,
    "same": 10,
}
BUILD = {
    "jar": True,
    "forge": {
        "forge-core": "2.0.17-SNAPSHOT",
        "forge-game": "2.0.17-SNAPSHOT",
        "forge-ai": "2.0.17-SNAPSHOT",
        "forge-gui": "2.0.17-SNAPSHOT",
    },
}
TREE = ["M scripts/serve.py", "M tests/test_serve.py", "?? docs/mockups/"]
DECISIONS = [
    ("D-001", "Use Java Forge as the game engine instead of Manabrew's Rust engine", "Accepted"),
    ("D-002", "Vendor Forge as a shallow git submodule pinned to a commit", "Accepted"),
]
COMMITS = [
    ("15079be", "2026-12-03", "Start UI polish: mockups and redesign of run views and status page"),
    ("ad6ee0e", "2026-12-03", "Accept live run views and project status"),
    ("4b850fe", "2026-12-02", "Record observability re-review: PASS"),
    ("9d29b35", "2026-12-02", "Fix observability review findings and redesign the run and status pages"),
    ("6ea2fcc", "2026-12-02", "Record observability review: FAIL"),
    ("1c0b7aa", "2026-12-02", "Add live run views and the project status page"),
    ("8e2d417", "2026-12-02", "Write per-turn events as JSON Lines"),
    ("3f9a0c2", "2026-12-01", "Measure clone cost and threads on the Pi"),
]
THROUGHPUT = [("1 thread", 0.866, 1.006), ("4 threads", 1.050, 1.263), ("4 JVMs", 0.59, None)]
CLONE = [("seed 2000 · 200 samples", 20.7, 30.2, 54.1, 284), ("seed 3000 · 1000 samples", 11.1, 15.6, 24.9, 286)]
INIT_S = 12
