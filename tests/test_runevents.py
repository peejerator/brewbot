# SPDX-License-Identifier: AGPL-3.0-or-later
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401  (adds scripts/ to sys.path)
from helpers import ROOT, game_events, write_jsonl

import runevents


class ParseTest(unittest.TestCase):
    def test_complete_lines(self):
        data = b'{"type":"a"}\n{"type":"b"}\n'
        evs, used = runevents.parse_lines(data)
        self.assertEqual([e["type"] for e in evs], ["a", "b"])
        self.assertEqual(used, len(data))

    def test_partial_trailing_line_is_not_consumed(self):
        data = b'{"type":"a"}\n{"type":"b","log":["hal'
        evs, used = runevents.parse_lines(data)
        self.assertEqual([e["type"] for e in evs], ["a"])
        self.assertEqual(used, len(b'{"type":"a"}\n'))

    def test_invalid_complete_line_is_skipped(self):
        evs, used = runevents.parse_lines(b'not json\n{"type":"a"}\n')
        self.assertEqual([e["type"] for e in evs], ["a"])

    def test_incremental_reading_picks_up_completed_line(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.jsonl"
            p.write_bytes(b'{"type":"a"}\n{"type":"b"')
            evs, off = runevents.read_from(p)
            self.assertEqual(len(evs), 1)
            with open(p, "ab") as f:
                f.write(b',"n":1}\n{"type":"c"}\n')
            evs, off2 = runevents.read_from(p, off)
            self.assertEqual([e["type"] for e in evs], ["b", "c"])
            self.assertEqual(off2, p.stat().st_size)
            self.assertEqual(runevents.read_from(p, off2), ([], off2))


class CompareTest(unittest.TestCase):
    def test_identical_apart_from_timings(self):
        a = game_events(t=1000)
        b = game_events(t=5007)  # different t, ms and "Match Duration" line
        self.assertIsNone(runevents.first_divergence(a, b))

    def test_run_events_are_ignored(self):
        a = [{"type": "run_start", "pid": 1}] + game_events()
        b = [{"type": "run_start", "pid": 2}] + game_events()
        self.assertIsNone(runevents.first_divergence(a, b))

    def test_reports_first_diverging_turn(self):
        a = game_events(turns=6)
        b = copy.deepcopy(a)
        b[4]["players"][1]["life"] = 1  # turn 4 snapshot
        b[5]["players"][1]["life"] = 0
        d = runevents.first_divergence(a, b)
        self.assertEqual(d["turn"], 4)

    def test_log_line_difference(self):
        a = game_events(turns=6)
        b = copy.deepcopy(a)
        b[3]["log"].append("Damage: something else")
        self.assertEqual(runevents.first_divergence(a, b)["turn"], 3)

    def test_shorter_stream(self):
        a = game_events(turns=6)
        b = game_events(turns=4)
        d = runevents.first_divergence(a, b)
        # b's game_end comes where a has its turn 5 snapshot
        self.assertEqual(d["turn"], 5)

    def test_difference_only_in_result(self):
        a = game_events(turns=3)
        b = copy.deepcopy(a)
        b[-1]["result"] = "B"
        self.assertEqual(runevents.first_divergence(a, b)["turn"], 4)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            p1, p2, p3 = Path(d) / "1.jsonl", Path(d) / "2.jsonl", Path(d) / "3.jsonl"
            write_jsonl(p1, game_events(t=1000))
            write_jsonl(p2, game_events(t=2000))
            bad = game_events(t=1000)
            bad[2]["players"][0]["life"] = 7
            write_jsonl(p3, bad)
            cmd = [sys.executable, str(ROOT / "scripts" / "runevents.py"), "compare"]
            r = subprocess.run(cmd + [str(p1), str(p2)], capture_output=True, text=True)
            self.assertEqual((r.returncode, r.stdout.strip()), (0, "same"))
            r = subprocess.run(cmd + [str(p1), str(p3)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("first diverging turn 2", r.stdout)
            r = subprocess.run(cmd + [str(p1), str(Path(d) / "missing.jsonl")], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("missing", r.stdout)


if __name__ == "__main__":
    unittest.main()
