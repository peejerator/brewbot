# SPDX-License-Identifier: AGPL-3.0-or-later
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401
from helpers import ROOT, run_events, write_jsonl

import statuspage

NEUTRAL = ROOT / ".agents" / "skills" / "handoff" / "neutral"

ACTIVE_TASK = """# Task

Status: active
Tier: standard
Task ID:
Base commit: abc
Target branch: main

## Goal

Make <things> visible.

## Acceptance criteria

- AC-1: First criterion,
  continued on a second line.
- AC-2: Second criterion.

## Open questions
"""

ACTIVE_HANDOFF = """# Handoff

Last updated: 2026-12-02 by someone
Branch: observability
Task: standard

## Status

in progress

## Completed

## Current working area

## Validation

- PASS | python3 -m unittest discover tests | 20 passed, covers AC-1 | Pi | implementer
- NOT RUN | something slow | skipped: slow | Pi | implementer

## Review

Outcome: PASS

## Exact next steps

## Blockers / open questions

## Relevant decisions
"""

DECISIONS = """# Decisions

<!--
    ## D-001: Example in a comment
-->

## D-001: Use Java Forge

Date: 2026-12-02
Status: Accepted

### Decision

## D-002: Pin Forge

Date: 2026-12-02
Status: Accepted
"""


class StatusPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.m2 = self.tmp / "m2"
        (self.tmp / "docs" / "research").mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def render(self, runs=None):
        return statuspage.render(self.tmp, m2=self.m2, runs=runs or self.tmp / "runs")

    def test_neutral_files_no_runs_no_git(self):
        shutil.copy(NEUTRAL / "TASK.md", self.tmp / "TASK.md")
        shutil.copy(NEUTRAL / "HANDOFF.md", self.tmp / "HANDOFF.md")
        page = self.render()
        self.assertIn("No active task.", page)
        self.assertIn("none in runs/", page)
        self.assertIn("No measurements", page)
        self.assertIn("No decisions recorded.", page)
        self.assertIn("missing", page)  # no jar, no Forge in the fake ~/.m2

    def test_missing_files(self):
        page = self.render()
        self.assertIn("Project status", page)
        (self.tmp / "runs").mkdir()
        self.assertIn("none in runs/", self.render())

    def test_active_task(self):
        (self.tmp / "TASK.md").write_text(ACTIVE_TASK)
        (self.tmp / "HANDOFF.md").write_text(ACTIVE_HANDOFF)
        (self.tmp / "docs" / "DECISIONS.md").write_text(DECISIONS)
        (self.tmp / "docs" / "research" / "measurements.csv").write_text(
            "date,forge_commit,machine,metric,value,unit,source\n"
            "2026-12-02,f6a5,Pi,throughput_threads1,0.866,games/s,doc\n"
            "2026-12-03,f6a5,Pi,throughput_threads1,0.9,games/s,run x\n"
        )
        for mod in statuspage.FORGE_MODULES:
            d = self.m2 / "repository" / "forge" / mod / "2.0.17-SNAPSHOT"
            d.mkdir(parents=True)
            (d / f"{mod}-2.0.17-SNAPSHOT.jar").write_bytes(b"")
        det = self.tmp / "runs" / "determinism-20261202-000000"
        write_jsonl(det / "seed1-run1.jsonl", run_events(seed=1))
        (det / "determinism.log").write_text("SAME  game=0\ndeterminism: PASS (10 seeds)\n")
        page = self.render()
        self.assertIn("Make &lt;things&gt; visible.", page)
        self.assertIn("First criterion, continued on a second line.", page)
        self.assertIn("covers AC-1", page)
        self.assertIn("<b>AC-2</b></td><td>Second criterion.</td><td><span class=muted>no validation entry", page)
        self.assertIn('<h2>Review</h2><span class="chip good">PASS</span>', page)  # review outcome
        self.assertIn('<span class="chip warn">NOT RUN</span>', page)  # validation entry
        self.assertIn("1 of 2 criteria pass", page)
        self.assertIn("in progress", page)
        self.assertIn("D-001", page)
        self.assertIn("Use Java Forge", page)
        self.assertNotIn("Example in a comment", page)
        self.assertIn("determinism-20261202-000000", page)
        self.assertIn("determinism: PASS (10 seeds)", page)
        self.assertIn("throughput_threads1", page)
        # one trend point per recorded run (rows sharing date and source), drawn by the browser
        self.assertIn('"runs": [["12-02", {"1": 0.866}], ["12-03", {"1": 0.9}]]', page)
        self.assertIn("2.0.17-SNAPSHOT", page)

    def test_unfinished_determinism_run(self):
        det = self.tmp / "runs" / "determinism-20261202-000000"
        write_jsonl(det / "seed1-run1.jsonl", run_events(end=False))
        self.assertIn("running", self.render())

    def test_repository_page_uses_no_external_resources(self):
        page = statuspage.render(ROOT)
        self.assertIsNone(re.search(r"""(src|href)\s*=\s*["']?(https?:)?//""", page))
        self.assertIn("D-001", page)


class ParserTest(unittest.TestCase):
    def test_decisions(self):
        self.assertEqual(
            statuspage.parse_decisions(DECISIONS),
            [("D-001", "Use Java Forge", "Accepted"), ("D-002", "Pin Forge", "Accepted")],
        )

    def test_handoff(self):
        h = statuspage.parse_handoff(ACTIVE_HANDOFF)
        self.assertEqual(h["status"], "in progress")
        self.assertEqual(h["review_outcome"], "PASS")
        self.assertEqual(len(h["validation"]), 2)


if __name__ == "__main__":
    unittest.main()
