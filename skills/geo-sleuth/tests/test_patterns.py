#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Pattern catalog and board integration. Run: uv run skills/geo-sleuth/tests/test_patterns.py"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import patterns  # noqa: E402

FIELDS = {"id", "category", "name", "look_for", "countries", "also", "against", "closed", "strength",
          "within", "counterexamples", "compare", "sources"}


class CatalogTests(unittest.TestCase):
    def test_entries_are_complete_and_unique(self):
        ps = patterns.patterns()
        cats = set(patterns.catalog()["_meta"]["categories"])
        ids = [p["id"] for p in ps]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(patterns.catalog()["_meta"]["count"], len(ps))
        for p in ps:
            with self.subTest(p["id"]):
                self.assertEqual(set(p), FIELDS)
                self.assertIn(p["category"], cats)
                self.assertIn(p["strength"], patterns.LR_FOR)
                self.assertTrue(p["counterexamples"].strip(), "every entry states counterexamples")
                self.assertTrue(p["sources"])
                self.assertTrue(p["countries"] or p["against"])

    def test_country_codes_are_known(self):
        for p in patterns.patterns():
            for c in p["countries"] + p["also"] + p["against"]:
                with self.subTest(p["id"], code=c):
                    self.assertEqual(patterns.country_code(c), c)
                    self.assertNotEqual(patterns.country_name(c), c)

    def test_lists_do_not_overlap(self):
        for p in patterns.patterns():
            with self.subTest(p["id"]):
                self.assertFalse(set(p["countries"]) & set(p["also"]))
                self.assertFalse(set(p["countries"] + p["also"]) & set(p["against"]))

    def test_strong_entries_have_a_reference_source(self):
        # community GeoGuessr references alone cap an entry at medium (references/clues/README.md)
        for p in patterns.patterns():
            if p["strength"] == "strong":
                with self.subTest(p["id"]):
                    self.assertTrue(any(s.startswith("wikipedia:") for s in p["sources"]))


class ScoringTests(unittest.TestCase):
    def test_match_combines_patterns(self):
        r = patterns.match(["plate-mercosur", "lat-portuguese", "sign-warning-diamond"])
        self.assertEqual(r["ranking"][0]["code"], "BR")
        pt = next(x for x in r["ranking"] if x["code"] == "PT")
        self.assertLess(pt["lr"], 1)   # Portuguese text but European signs and no Mercosur plate

    def test_closed_pattern_downweights_only_the_universe(self):
        w = patterns.weights(patterns.get("script-georgian"), {"AM", "GE"})
        self.assertEqual(w["GE"], 5.0)
        self.assertAlmostEqual(w["AM"], 1 / 3)
        self.assertNotIn("FR", w)

    def test_names_resolve(self):
        self.assertEqual(patterns.country_code("Spain"), "ES")
        self.assertEqual(patterns.country_code("es"), "ES")
        self.assertEqual(patterns.country_code("Kosovo"), "XK")
        self.assertIsNone(patterns.country_code("Atlantis"))


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "board.json"
        self.board("init", "--photo", "photo.jpg")

    def board(self, *args, ok=True):
        r = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
                           cwd=self.tmp.name, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_pattern_adds_observed_clue_and_capped_evidence(self):
        self.board("pattern", "plate-mercosur", "--file", "crop.png")
        b = self.read()
        self.assertEqual(b["clues"]["K1"]["status"], "observed")
        self.assertEqual(b["clues"]["K1"]["kind"], "pattern")
        self.assertTrue(b["clues"]["K1"]["used"])
        self.assertEqual({k for k, c in b["candidates"].items() if c["level"] == "country"},
                         {"Brazil", "Argentina", "Uruguay", "Paraguay"})
        self.assertTrue(all(e["lr"] <= 5 for e in b["evidence"]))

    def test_closed_pattern_downweights_existing_countries_without_excluding(self):
        self.board("add", "France", "--level", "country")
        self.board("pattern", "script-georgian")
        b = self.read()
        ev = {e["candidate"]: e["lr"] for e in b["evidence"]}
        self.assertEqual(ev["Georgia"], 5.0)
        self.assertLess(ev["France"], 1)
        self.assertEqual(b["candidates"]["France"]["status"], "open")

    def test_broad_pattern_does_not_flood_the_board(self):
        r = self.board("pattern", "sign-warning-diamond")
        self.assertEqual(self.read()["candidates"], {})
        self.assertIn("none added", r.stdout)

    def test_existing_candidate_matched_by_name(self):
        self.board("add", "Japan", "--level", "country")
        self.board("pattern", "plate-japan")
        self.assertEqual([k for k, c in self.read()["candidates"].items() if c["level"] == "country"], ["Japan"])

    def test_board_country_conflict_warns(self):
        self.board("country", "ES")
        r = self.board("pattern", "script-kana")
        self.assertIn("Warning", r.stdout)

    def test_unknown_id_suggests(self):
        r = self.board("pattern", "bollard-orange", ok=False)
        self.assertIn("bollard-orange-front", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
