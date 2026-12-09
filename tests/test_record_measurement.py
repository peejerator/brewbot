# SPDX-License-Identifier: AGPL-3.0-or-later
import csv
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import load_script, run_events, write_jsonl

rm = load_script("record-measurement.py", "record_measurement")


class RecordMeasurementTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.csv = self.tmp / "m.csv"
        self.csv.write_text(",".join(rm.HEADER) + "\n")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rows(self):
        with open(self.csv, newline="") as f:
            return list(csv.DictReader(f))

    def test_finished_run_appends_rows(self):
        run = self.tmp / "run-a"
        write_jsonl(run / "seed1000-pid1.jsonl", run_events(games=20, threads=4, throughput=1.0526))
        self.assertEqual(rm.main([str(run), "--csv", str(self.csv)]), 0)
        rows = self.rows()
        self.assertEqual(
            [r["metric"] for r in rows],
            ["throughput_threads4", "throughput_first10_threads4", "throughput_after10_threads4"],
        )
        self.assertEqual(rows[0]["value"], "1.053")
        self.assertEqual(rows[2]["value"], "1.250")
        self.assertEqual(rows[0]["unit"], "games/s")
        self.assertIn("run-a/seed1000-pid1.jsonl", rows[0]["source"])
        self.assertRegex(rows[0]["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertTrue(rows[0]["forge_commit"])
        self.assertTrue(rows[0]["machine"])

    def test_short_run_has_only_total(self):
        run = self.tmp / "run-b"
        write_jsonl(run / "x.jsonl", run_events(games=2))
        self.assertEqual(rm.main([str(run), "--csv", str(self.csv)]), 0)
        self.assertEqual([r["metric"] for r in self.rows()], ["throughput_threads1"])

    def test_unfinished_run_is_refused(self):
        run = self.tmp / "run-c"
        write_jsonl(run / "done.jsonl", run_events(games=2))
        write_jsonl(run / "live.jsonl", run_events(games=2, end=False), partial='{"type":"run_e')
        before = self.csv.read_text()
        self.assertEqual(rm.main([str(run), "--csv", str(self.csv)]), 1)
        self.assertEqual(self.csv.read_text(), before)

    def test_empty_or_missing_run_is_refused(self):
        (self.tmp / "empty").mkdir()
        self.assertEqual(rm.main([str(self.tmp / "empty"), "--csv", str(self.csv)]), 1)
        self.assertEqual(rm.main([str(self.tmp / "nope"), "--csv", str(self.csv)]), 2)
        self.assertEqual(self.rows(), [])

    def test_header_written_for_new_file(self):
        run = self.tmp / "run-d"
        write_jsonl(run / "x.jsonl", run_events(games=2))
        new_csv = self.tmp / "new.csv"
        self.assertEqual(rm.main([str(run), "--csv", str(new_csv)]), 0)
        self.assertEqual(new_csv.read_text().splitlines()[0], ",".join(rm.HEADER))

    def test_long_run_has_last1000_row(self):
        # 2,000 games, one every 2 s; the 1,000th-last completes at 2,000 s and run_end is at 4,001 s.
        run = self.tmp / "run-long"
        write_jsonl(run / "x.jsonl", run_events(games=2000, threads=4))
        self.assertEqual(rm.main([str(run), "--csv", str(self.csv)]), 0)
        rows = self.rows()
        self.assertEqual(
            [r["metric"] for r in rows],
            [
                "throughput_threads4",
                "throughput_first10_threads4",
                "throughput_after10_threads4",
                "throughput_last1000_threads4",
            ],
        )
        self.assertEqual(rows[3]["value"], f"{1000 / 2001.0:.3f}")

    def test_run_under_2000_games_has_no_last1000_row(self):
        run = self.tmp / "run-1999"
        write_jsonl(run / "x.jsonl", run_events(games=1999))
        self.assertEqual(rm.main([str(run), "--csv", str(self.csv)]), 0)
        self.assertNotIn("throughput_last1000_threads1", [r["metric"] for r in self.rows()])

    def test_last_n_and_block_rates(self):
        evs = run_events(games=1000, t=0)
        # completions at 1 s, 3 s, 5 s, ...; run_end at 2,000 s
        self.assertAlmostEqual(
            rm.last_n_rate(evs, 10), 10 / (2000 - 1979)
        )  # from the 11th-last completion (game 989, 1,979 s)
        self.assertIsNone(rm.last_n_rate(evs, 1000))
        blocks = rm.block_rates(evs)
        self.assertEqual(len(blocks), 4)
        self.assertAlmostEqual(blocks[0], 250 / 499)
        self.assertAlmostEqual(blocks[1], 250 / 500)

    def test_several_files_get_a_combined_row(self):
        run = self.tmp / "run-jvms"
        write_jsonl(run / "w1.jsonl", run_events(seed=1000, games=20, t=1000))  # 1 s to 41 s
        write_jsonl(run / "w2.jsonl", run_events(seed=1020, games=20, t=11000))  # 11 s to 51 s
        self.assertEqual(rm.main([str(run), "--csv", str(self.csv)]), 0)
        rows = self.rows()
        self.assertEqual([r["metric"] for r in rows].count("throughput_threads1"), 2)
        self.assertEqual(rows[-1]["metric"], "throughput_combined_jvms2")
        self.assertEqual(rows[-1]["value"], "0.800")  # 40 games in 50 s
        self.assertIn("run-jvms", rows[-1]["source"])
        self.assertNotIn(",", rows[-1]["source"])

    def test_single_file_has_no_combined_row(self):
        run = self.tmp / "run-one"
        write_jsonl(run / "x.jsonl", run_events(games=20))
        self.assertEqual(rm.main([str(run), "--csv", str(self.csv)]), 0)
        self.assertFalse(any(r["metric"].startswith("throughput_combined") for r in self.rows()))

    def test_summary_records_nothing(self):
        run = self.tmp / "run-sum"
        write_jsonl(run / "x.jsonl", run_events(games=500))
        before = self.csv.read_text()
        lines = rm.summary(run)
        self.assertIn("wins_a 500", lines[0])
        self.assertIn("per 250 games:", lines[2])
        self.assertEqual(rm.main([str(run), "--csv", str(self.csv), "--summary"]), 0)
        self.assertEqual(self.csv.read_text(), before)

    def test_summary_combines_several_files(self):
        run = self.tmp / "run-sum2"
        write_jsonl(run / "w1.jsonl", run_events(seed=1000, games=250, t=0))  # completions 1 s, 3 s, ... 499 s
        write_jsonl(
            run / "w2.jsonl", run_events(seed=1250, games=250, t=1000)
        )  # completions 2 s, 4 s, ... 500 s; run_end 501 s
        lines = rm.summary(run)
        self.assertIn("combined (2 files): 500 games, overall 0.998 games/s over 501.0 s", lines[-2])
        self.assertEqual(lines[-1], f"  per 250 games: {250 / 250:.3f} {250 / 250:.3f}")

    def test_repository_csv_has_header(self):
        from helpers import ROOT

        first = (ROOT / "docs" / "research" / "measurements.csv").read_text().splitlines()[0]
        self.assertEqual(first, "date,forge_commit,machine,metric,value,unit,source")


if __name__ == "__main__":
    unittest.main()
