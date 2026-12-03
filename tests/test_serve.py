# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import re
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from helpers import run_events, write_jsonl

import serve

EXTERNAL = re.compile(r"""(src|href|action)\s*=\s*["']?(https?:)?//|url\(\s*["']?(https?:)?//|@import|fetch\(\s*["'`]https?:""")


class ChooseHostTest(unittest.TestCase):
    def test_tailscale_address_by_default(self):
        host, why = serve.choose_host(None, lookup=lambda: "100.64.0.7")
        self.assertEqual(host, "100.64.0.7")
        self.assertIn("Tailscale", why)

    def test_fallback_to_loopback(self):
        host, why = serve.choose_host(None, lookup=lambda: None)
        self.assertEqual(host, "127.0.0.1")
        self.assertIn("127.0.0.1", why)
        self.assertIn("unavailable", why)

    def test_explicit_host(self):
        self.assertEqual(serve.choose_host("10.0.0.2", lookup=lambda: "100.64.0.7")[0], "10.0.0.2")
        self.assertEqual(serve.choose_host("0.0.0.0")[0], "0.0.0.0")

    def test_empty_host_refused(self):
        with self.assertRaises(ValueError):
            serve.choose_host("")


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.runs = cls.tmp / "runs"
        write_jsonl(cls.runs / "batch-1" / "a.jsonl", run_events(games=3), partial='{"type":"turn","t":1')
        write_jsonl(cls.runs / "determinism-20261202-000000" / "seed1-run1.jsonl", run_events(seed=1))
        (cls.runs / "determinism-20261202-000000" / "determinism.log").write_text("SAME\n")
        # Labels the runner accepts (Main.java: [A-Za-z0-9._-]{1,100}) may start with '-' or '.'.
        for label in ("-review", ".review", "."):
            write_jsonl(cls.runs / "labels" / f"{label}.jsonl", run_events(games=2))
        cls.srv = serve.make_server("127.0.0.1", 0, cls.runs)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        shutil.rmtree(cls.tmp)

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def test_tail_returns_only_complete_lines_after_offset(self):
        status, headers, body = self.get("/api/tail?run=batch-1&file=a.jsonl&offset=0")
        self.assertEqual(status, 200)
        self.assertTrue(body.endswith(b"\n"))
        self.assertNotIn(b'"t":1\n', body)
        nxt = int(headers["X-Next-Offset"])
        self.assertEqual(nxt, len(body))
        lines = body.decode().splitlines()
        self.assertEqual(json.loads(lines[0])["type"], "run_start")
        status, headers, body = self.get(f"/api/tail?run=batch-1&file=a.jsonl&offset={nxt}")
        self.assertEqual((status, body, headers["X-Next-Offset"]), (200, b"", str(nxt)))

    def test_tail_rejects_bad_names_and_offsets(self):
        for q in ("run=..&file=a.jsonl", "run=batch-1&file=../a.jsonl", "run=batch-1&file=a.txt",
                  "run=nope&file=a.jsonl"):
            self.assertEqual(self.get("/api/tail?" + q)[0], 404, q)
        self.assertEqual(self.get("/api/tail?run=batch-1&file=a.jsonl&offset=99999999")[0], 409)

    def test_labels_starting_with_dash_or_dot_are_served(self):
        _, _, body = self.get("/api/files?run=labels")
        files = json.loads(body)["files"]
        self.assertEqual(sorted(files), ["-review.jsonl", "..jsonl", ".review.jsonl"])
        for name in files:
            q = urllib.parse.quote(name)
            status, _, body = self.get(f"/api/tail?run=labels&file={q}&offset=0")
            self.assertEqual(status, 200, name)
            self.assertEqual(json.loads(body.splitlines()[0])["type"], "run_start")
            self.assertEqual(self.get(f"/run/labels/game?file={q}&game=1")[0], 200, name)

    def test_dot_names_are_not_runs_or_files(self):
        for q in ("run=.&file=a.jsonl", "run=..&file=a.jsonl", "run=batch-1&file=.", "run=batch-1&file=.."):
            self.assertEqual(self.get("/api/tail?" + q)[0], 404, q)
        self.assertEqual(self.get("/api/files?run=..")[0], 404)

    def test_run_list(self):
        status, _, body = self.get("/api/runs")
        runs = {r["id"]: r for r in json.loads(body)}
        self.assertEqual(runs["batch-1"]["kind"], "batch")
        self.assertEqual(runs["determinism-20261202-000000"]["kind"], "determinism")
        self.assertEqual(runs["batch-1"]["state"], "live")  # no run_end yet, written just now

    def test_pages_load_and_use_no_external_resources(self):
        for path, marker in (("/", 'data-view="runs"'), ("/run/batch-1", 'data-view="batch"'),
                             ("/run/determinism-20261202-000000", 'data-view="determinism"'),
                             ("/run/batch-1/game?file=a.jsonl&game=1", 'data-view="game"'),
                             ("/status", "Project status")):
            status, headers, body = self.get(path)
            page = body.decode()
            self.assertEqual(status, 200, path)
            self.assertIn(marker, page)
            self.assertIsNone(EXTERNAL.search(page), path)
            self.assertIn("default-src 'self'", headers["Content-Security-Policy"])

    def test_unknown_pages(self):
        self.assertEqual(self.get("/run/nope")[0], 404)
        self.assertEqual(self.get("/run/batch-1/game?file=zz.jsonl&game=0")[0], 404)
        self.assertEqual(self.get("/elsewhere")[0], 404)


if __name__ == "__main__":
    unittest.main()
