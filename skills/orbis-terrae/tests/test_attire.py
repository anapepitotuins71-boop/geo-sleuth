#!/usr/bin/env python3
"""Attire hints must stay weak and never exclude."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import attire  # noqa: E402


class AttireTests(unittest.TestCase):
    def test_scoring_is_deduplicated_and_capped(self):
        self.assertEqual(attire.score(["kimono", "kimono"])["candidates"], attire.score(["kimono"])["candidates"])
        result = attire.score(["kimono", "hanbok", "sari", "ao-dai", "deel", "dirndl"])
        self.assertTrue(all(1 <= row["score"] <= 5 for row in result["candidates"]))
        self.assertEqual(attire.score(["turban", "head-veil", "hi-vis-vest", "motorcycle-helmet", "heavy-parka"])["candidates"], [])
        with self.assertRaises(ValueError):
            attire.score(["face"])

    def test_board_records_one_observed_clue_and_cannot_exclude(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "board.json"
            def run(*args, ok=True):
                result = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(path), *args],
                                        cwd=tmp, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
                return result
            run("init", "--photo", "photo.jpg")
            run("attire", "kimono", "hi-vis-vest")
            run("attire", "kimono", "hi-vis-vest")
            board = json.loads(path.read_text())
            self.assertEqual(len(board["clues"]), 1)
            self.assertEqual(board["clues"]["K1"]["status"], "observed")
            self.assertEqual(board["clues"]["K1"]["kind"], "attire")
            self.assertEqual(len(board["evidence"]), 1)
            self.assertLessEqual(board["evidence"][0]["lr"], 5)
            country = board["evidence"][0]["candidate"]
            run("exclude", country, "--clue", "K1", "--computed", str(path), ok=False)
            run("clue", "A garment", "--kind", "attire", "--status", "computed", ok=False)
            run("attire", "turban")
            board = json.loads(path.read_text())
            self.assertEqual(board["evidence"], [])


if __name__ == "__main__":
    unittest.main()
