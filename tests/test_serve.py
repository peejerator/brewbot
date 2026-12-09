# SPDX-License-Identifier: AGPL-3.0-or-later
import http.client
import json
import os
import re
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from helpers import ROOT, run_events, write_jsonl

import serve

EXTERNAL = re.compile(
    r"""(src|href|action)\s*=\s*["']?(https?:)?//|url\(\s*["']?(https?:)?//|@import\s*(url\(|["'])|fetch\(\s*["'`]https?:"""
)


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
        for q in (
            "run=..&file=a.jsonl",
            "run=batch-1&file=../a.jsonl",
            "run=batch-1&file=a.txt",
            "run=nope&file=a.jsonl",
        ):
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
        for path, marker in (
            ("/", 'data-view="runs"'),
            ("/run/batch-1", 'data-view="batch"'),
            ("/run/determinism-20261202-000000", 'data-view="determinism"'),
            ("/run/batch-1/game?file=a.jsonl&game=1", 'data-view="game"'),
            ("/status", "Project status"),
        ):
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


class Served:
    """A server on a free loopback port over the given repository root and runs directory."""

    def __init__(self, root: Path, runs: Path):
        self.srv = serve.make_server("127.0.0.1", 0, runs, root=root)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def get(self, path):
        """Sends `path` byte for byte (no client-side normalisation of `..` or escapes)."""
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            c.request("GET", path)
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


class MockupsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        root = cls.tmp / "repo"
        m = root / "docs" / "mockups"
        (m / "sub").mkdir(parents=True)
        (m / "a.html").write_text("<!doctype html><p>mockup a</p>")
        (m / "style.css").write_text("p{}")
        (m / ".hidden.html").write_text("hidden")
        (m / "notes.py").write_text("print()")
        (m / "sub" / "b.html").write_text("nested")
        (root / "docs" / "secret.html").write_text("outside")
        (root / "TASK.md").write_text("outside")
        (cls.tmp / "outside.html").write_text("outside")
        os.symlink(cls.tmp / "outside.html", m / "link.html")
        cls.s = Served(root, cls.tmp / "runs")

    @classmethod
    def tearDownClass(cls):
        cls.s.close()
        shutil.rmtree(cls.tmp)

    def test_serves_files_directly_inside(self):
        status, headers, body = self.s.get("/mockups/a.html")
        self.assertEqual((status, body), (200, b"<!doctype html><p>mockup a</p>"))
        self.assertTrue(headers["Content-Type"].startswith("text/html"))
        status, headers, _ = self.s.get("/mockups/style.css")
        self.assertEqual(status, 200)
        self.assertTrue(headers["Content-Type"].startswith("text/css"))

    def test_index_lists_html_mockups(self):
        for path in ("/mockups/", "/mockups"):
            status, _, body = self.s.get(path)
            self.assertEqual(status, 200, path)
            self.assertIn(b'href="/mockups/a.html"', body)
            self.assertNotIn(b".hidden.html", body)
            self.assertNotIn(b"link.html", body)

    def test_everything_else_is_404(self):
        for path in (
            "/mockups/../TASK.md",
            "/mockups/..%2FTASK.md",
            "/mockups/%2e%2e/TASK.md",
            "/mockups/%2E%2E%2Fsecret.html",
            "/mockups/..%2f..%2foutside.html",
            "/mockups/..",
            "/mockups/%2e%2e",
            "/mockups/.",
            "/mockups/sub/b.html",
            "/mockups/sub%2Fb.html",
            "/mockups/sub",
            "/mockups/.hidden.html",
            "/mockups/notes.py",
            "/mockups/link.html",
            "/mockups/missing.html",
            "/mockups/a.html%00.css",
            "/mockups/%252e%252e%252fTASK.md",
            "/mockups/..\\TASK.md",
            "/mockups/%5c..%5cTASK.md",
        ):
            status, _, body = self.s.get(path)
            self.assertEqual(status, 404, path)
            self.assertNotIn(b"outside", body, path)

    def test_missing_directory(self):
        tmp = Path(tempfile.mkdtemp())
        s = Served(tmp, tmp / "runs")
        try:
            status, _, body = s.get("/mockups/")
            self.assertEqual(status, 200)
            self.assertIn(b"No mockups", body)
            self.assertEqual(s.get("/mockups/a.html")[0], 404)
        finally:
            s.close()
            shutil.rmtree(tmp)


class RouteMatrixTest(unittest.TestCase):
    """Every HTML route renders for neutral, active, and missing task files, and empty or missing runs/."""

    NEUTRAL = ROOT / ".agents" / "skills" / "handoff" / "neutral"

    def test_every_html_route(self):
        from test_statuspage import ACTIVE_HANDOFF, ACTIVE_TASK

        for files in ("neutral", "active", "missing"):
            for runs_state in ("populated", "empty", "missing"):
                with self.subTest(files=files, runs=runs_state):
                    tmp = Path(tempfile.mkdtemp())
                    try:
                        root, runs = tmp / "repo", tmp / "runs"
                        (root / "docs" / "mockups").mkdir(parents=True)
                        (root / "docs" / "mockups" / "m.html").write_text("<!doctype html>")
                        if files == "neutral":
                            shutil.copy(self.NEUTRAL / "TASK.md", root / "TASK.md")
                            shutil.copy(self.NEUTRAL / "HANDOFF.md", root / "HANDOFF.md")
                        elif files == "active":
                            (root / "TASK.md").write_text(ACTIVE_TASK)
                            (root / "HANDOFF.md").write_text(ACTIVE_HANDOFF)
                        paths = ["/", "/status", "/mockups/", "/mockups/m.html"]
                        if runs_state == "populated":
                            write_jsonl(runs / "b" / "a.jsonl", run_events(games=2, end=False))
                            write_jsonl(runs / "determinism-x" / "seed1-run1.jsonl", run_events(seed=1))
                            paths += [
                                "/run/b",
                                "/run/determinism-x",
                                "/run/b/game?file=a.jsonl&game=1",
                                "/run/determinism-x/game?file=seed1-run1.jsonl&game=0",
                            ]
                        elif runs_state == "empty":
                            runs.mkdir()
                        s = Served(root, runs)
                        try:
                            for path in paths:
                                status, _, body = s.get(path)
                                self.assertEqual(status, 200, path)
                                self.assertIsNone(EXTERNAL.search(body.decode()), path)
                            self.assertEqual(s.get("/api/runs")[0], 200)
                        finally:
                            s.close()
                    finally:
                        shutil.rmtree(tmp)


class ReplayTest(unittest.TestCase):
    """The game page's turn replay rebuilds the board from log lines; run its JavaScript in Node when available."""

    def test_game_page_has_replay_and_chart_tracing(self):
        page = serve.view_page("g", "game", serve.game_body("r", "f.jsonl", "0"))
        for marker in ('id="replay"', 'id="rp-tl"', 'id="rp-board"', "function replay(", "function trace("):
            self.assertIn(marker, page)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_board_reconstruction(self):
        src = "//" + serve.JS.split("// Board after each turn", 1)[1].split("// ---- turn replay", 1)[0]

        def P(a, b):
            return [
                dict(name="A", life=20, library=50, hand=5, graveyard=0, **a),
                dict(name="B", life=20, library=50, hand=5, graveyard=0, **b),
            ]

        turns = [
            {
                "turn": 1,
                "active": "A",
                "players": P({"battlefield": 2}, {"battlefield": 0}),
                "log": [
                    "Land: A played Mountain (30)",
                    "Add To Stack: A cast Goblin Guide",
                    "Resolve Stack: Goblin Guide - Creature 2 / 2",
                ],
            },
            {
                "turn": 2,
                "active": "B",
                "players": P({"battlefield": 2}, {"battlefield": 2}),
                "log": [
                    "Land: B played Forest (80)",
                    "Add To Stack: B cast Llanowar Elves",
                    "Resolve Stack: Llanowar Elves - Creature 1 / 1",
                ],
            },
            {
                "turn": 3,
                "active": "A",
                "players": P({"battlefield": 2}, {"battlefield": 1}),
                "log": [
                    "Combat: A assigned Goblin Guide (6) to attack B.",
                    "Combat: B assigned Llanowar Elves (93) to block Goblin Guide (6).",
                    "Damage: Goblin Guide (6) deals 2 combat damage to Llanowar Elves (93).",
                    "Zone Change: Llanowar Elves (93) was put into Graveyard from Battlefield.",
                ],
            },
            {"turn": 4, "active": "B", "players": P({"battlefield": 2}, {"battlefield": 2}), "log": []},
        ]
        prog = src + "\nconsole.log(JSON.stringify(replay(" + json.dumps(turns) + ", ['A', 'B'])));"
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "t.js").write_text(prog)
            import subprocess

            out = json.loads(
                subprocess.run(["node", str(tmp / "t.js")], capture_output=True, text=True, check=True).stdout
            )
        finally:
            shutil.rmtree(tmp)

        def names(st, s):
            return sorted(c["name"] for c in st["sides"][s]["cards"])

        self.assertEqual(names(out[0], 0), ["Goblin Guide", "Mountain"])
        self.assertTrue(all(c["isNew"] for c in out[0]["sides"][0]["cards"]))
        self.assertEqual(names(out[1], 1), ["Forest", "Llanowar Elves"])
        gg = next(c for c in out[2]["sides"][0]["cards"] if c["name"] == "Goblin Guide")
        self.assertTrue(gg["att"])
        self.assertEqual(gg["id"], "6")
        self.assertEqual(gg["pt"], "2/2")
        self.assertEqual(names(out[2], 1), ["Forest"])
        self.assertEqual(out[2]["sides"][1]["gone"], ["Llanowar Elves"])
        self.assertEqual([a["k"] for a in out[2]["acts"]], ["attack", "block", "dmg", "die"])
        self.assertEqual(out[3]["sides"][1]["unknown"], 1)  # a permanent the log never named: shown face down
        self.assertFalse(out[3]["sides"][0]["cards"][0]["isNew"])


if __name__ == "__main__":
    unittest.main()
