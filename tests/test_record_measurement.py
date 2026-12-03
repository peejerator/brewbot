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
        self.assertEqual([r["metric"] for r in rows],
                         ["throughput_threads4", "throughput_first10_threads4", "throughput_after10_threads4"])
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

    def test_repository_csv_has_header(self):
        from helpers import ROOT
        first = (ROOT / "docs" / "research" / "measurements.csv").read_text().splitlines()[0]
        self.assertEqual(first, "date,forge_commit,machine,metric,value,unit,source")


if __name__ == "__main__":
    unittest.main()
