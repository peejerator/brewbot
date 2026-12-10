# SPDX-License-Identifier: AGPL-3.0-or-later
import contextlib
import io
import json
import unittest

from helpers import ROOT, load_script

jb = load_script("jfr-breakdown.py", "jfr_breakdown")
FIXTURE = ROOT / "tests" / "fixtures" / "jfr-print-sample.json"


def frames(*names):
    """Stack frames, leaf first, from "package.Class.method" names."""
    out = []
    for n in names:
        cls, m = n.rsplit(".", 1)
        out.append({"method": {"type": {"name": cls.replace(".", "/")}, "name": m}})
    return out


ROOT_FRAMES = ("forge.game.phase.PhaseHandler.mainGameLoop", "brewbot.spike.Main.playOne", "java.lang.Thread.run")


class CategorizeTest(unittest.TestCase):
    def cat(self, *names):
        return jb.categorize(frames(*names, *ROOT_FRAMES))

    def test_engine_by_leaf_forge_frame(self):
        self.assertEqual(self.cat("java.util.HashMap.get", "forge.game.card.Card.getController"), "engine")
        self.assertEqual(self.cat("forge.card.mana.ManaCost.getCMC"), "engine")

    def test_listing_covers_what_legal_plays_calls(self):
        self.assertEqual(
            self.cat("forge.game.spellability.SpellAbility.canPlay", "brewbot.spike.RandomController.legalPlays"),
            "listing",
        )
        self.assertEqual(
            self.cat("forge.ai.ComputerUtilCost.canPayCost", "brewbot.spike.RandomController.legalPlays"), "listing"
        )

    def test_listing_covers_the_adapter_listing(self):
        self.assertEqual(
            self.cat("forge.ai.ComputerUtilCost.canPayCost", "brewbot.adapter.forge.PriorityListing.list"), "listing"
        )
        # the reference listing runs only in the listing check; it is not the adapter's listing
        self.assertEqual(
            self.cat("forge.ai.ComputerUtilCost.canPayCost", "brewbot.adapter.forge.PriorityListing.reference"),
            "payment",
        )

    def test_adapter_logging(self):
        self.assertEqual(self.cat("brewbot.adapter.forge.TurnRecorder.onTurnBegan"), "logging")
        self.assertEqual(self.cat("brewbot.runner.EventLog.emit"), "logging")

    def test_payment(self):
        self.assertEqual(
            self.cat(
                "forge.game.mana.ManaPool.payMana",
                "forge.ai.ComputerUtilMana.payManaCost",
                "forge.ai.ComputerUtil.handlePlayingSpellAbility",
            ),
            "payment",
        )
        self.assertEqual(self.cat("forge.ai.ComputerUtilCost$1.test"), "payment")

    def test_logging_and_stash_take_precedence(self):
        self.assertEqual(self.cat("java.lang.StringBuilder.append", "forge.game.GameLog.add"), "logging")
        self.assertEqual(self.cat("brewbot.spike.EventLog$GameRecorder.receiveGameEvent"), "logging")
        self.assertEqual(self.cat("forge.game.GameLog.add", "forge.game.phase.PhaseHandler.stashGameState"), "stash")
        self.assertEqual(
            self.cat("forge.game.card.CardCopyService.copyLastState", "brewbot.spike.RandomController.legalPlays"),
            "stash",
        )

    def test_other(self):
        self.assertEqual(self.cat("java.util.ArrayList.add", "forge.ai.AiBlockController.orderBlockers"), "other")
        self.assertEqual(
            self.cat("java.util.Random.nextInt", "brewbot.spike.RandomController.declareAttackers"), "other"
        )
        self.assertEqual(jb.categorize(frames("java.lang.Object.wait")), "other")
        self.assertEqual(jb.categorize([]), "other")


class ParseTest(unittest.TestCase):
    def test_durations_and_timestamps(self):
        self.assertEqual(jb.duration_s("PT1.5S"), 1.5)
        self.assertEqual(jb.duration_s("PT2M3.25S"), 123.25)
        self.assertEqual(jb.duration_s("PT1H"), 3600)
        self.assertEqual(jb.duration_s("PT0S"), 0)
        a = jb.timestamp_s("2026-12-05T10:00:01.000000001-05:00")
        b = jb.timestamp_s("2026-12-05T15:00:02.5Z")
        self.assertAlmostEqual(b - a, 1.5, places=6)
        self.assertEqual(
            jb.recording_start(" Version: 2.1\n Start: 2026-12-06 00:00:54 (UTC)\n"),
            jb.timestamp_s("2026-12-06T00:00:54Z"),
        )

    def test_stream_matches_json_load_across_chunk_boundaries(self):
        text = FIXTURE.read_text()
        expected = json.loads(text)["recording"]["events"]
        for size in (7, 64, 1 << 20):
            self.assertEqual(list(jb.stream_events(io.StringIO(text), chunk_size=size)), expected)
        self.assertEqual(list(jb.stream_events(io.StringIO('{"recording": {"events": []}}'))), [])


class FixtureTest(unittest.TestCase):
    def analyze(self, **kw):
        with open(FIXTURE, encoding="utf-8") as f:
            return jb.analyze(jb.stream_events(f), **kw)

    def test_whole_recording(self):
        r = self.analyze()
        self.assertEqual(r["samples"], {"engine": 3, "listing": 2, "payment": 1, "logging": 2, "stash": 2, "other": 3})
        self.assertEqual(r["game_samples"], 13)  # the main-thread sample is not a game thread
        self.assertEqual(r["samples_by_thread"]["main"], 1)
        self.assertEqual(r["truncated"], 1)
        self.assertAlmostEqual(r["jit_s"], 62.5)  # last cumulative jdk.CompilerStatistics value
        self.assertEqual(r["jit_compiles"], 400)
        self.assertAlmostEqual(r["compile_s"]["c2"], 2.0)
        self.assertEqual(r["gc_count"], 2)
        self.assertAlmostEqual(r["gc_s"], 0.5)
        self.assertAlmostEqual(r["gc_pause_s"], 0.4)
        self.assertAlmostEqual(r["span_s"], 12.0)

    def test_window(self):
        r = self.analyze(from_s=6)
        self.assertEqual(r["samples"], {"engine": 1, "listing": 0, "payment": 0, "logging": 1, "stash": 2, "other": 3})
        self.assertAlmostEqual(r["jit_s"], 62.5 - 4)  # minus the last value before the window
        self.assertEqual(r["gc_count"], 1)
        self.assertAlmostEqual(r["span_s"], 6.0)

    def test_thread_prefixes(self):
        events = [
            {
                "type": "jdk.ExecutionSample",
                "values": {
                    "startTime": "2026-12-05T20:00:00Z",
                    "sampledThread": {"javaName": name},
                    "stackTrace": {"frames": frames("forge.card.mana.ManaCost.getCMC"), "truncated": False},
                },
            }
            for name in ("pool-1-thread-1", "game-7", "runner-1", "main")
        ]
        self.assertEqual(jb.analyze(events)["game_samples"], 2)  # default: spike workers and adapter game threads
        self.assertEqual(jb.analyze(events, thread_prefix="game-")["game_samples"], 1)
        self.assertEqual(jb.analyze(events, thread_prefix="runner-,main")["game_samples"], 2)

    def test_main_prints_table(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(jb.main(["--json", str(FIXTURE)]), 0)
        text = out.getvalue()
        self.assertIn("| engine (Forge rules code) | 3 | 23.1% |", text)
        self.assertIn("| state stash and copy | 2 | 15.4% |", text)
        self.assertIn("JIT: 62.5 s compiling", text)
        self.assertIn("GC: 2 collections", text)


if __name__ == "__main__":
    unittest.main()
