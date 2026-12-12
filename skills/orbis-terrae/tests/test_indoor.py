#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Indoor mode: catalog, caps, privacy limit. Run: uv run skills/orbis-terrae/tests/test_indoor.py"""
from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import indoor  # noqa: E402
import patterns  # noqa: E402

FIELDS = {"id", "category", "name", "look_for", "countries", "also", "against", "closed", "strength",
          "counterexamples", "compare", "sources"}


class CatalogTests(unittest.TestCase):
    def test_entries_are_complete_and_unique(self):
        cs = indoor.clues()
        ids = [c["id"] for c in cs]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(indoor.catalog()["_meta"]["count"], len(cs))
        for c in cs:
            with self.subTest(c["id"]):
                self.assertEqual(set(c), FIELDS)
                self.assertIn(c["category"], indoor.CATEGORY_HELP)
                self.assertIn(c["strength"], indoor.LR_FOR)
                self.assertTrue(c["counterexamples"].strip(), "every entry states counterexamples")
                self.assertTrue(c["sources"])
                self.assertTrue(all(s.startswith("https://") for s in c["sources"]))
                self.assertFalse(c["closed"], "indoor clues are open lists: they never exclude")

    def test_country_codes_are_known_and_lists_do_not_overlap(self):
        for c in indoor.clues():
            with self.subTest(c["id"]):
                for k in c["countries"] + c["also"] + c["against"]:
                    self.assertEqual(patterns.country_code(k), k)
                self.assertFalse(set(c["countries"]) & set(c["also"]))
                self.assertFalse(set(c["countries"] + c["also"]) & set(c["against"]))

    def test_every_category_has_help_and_entries(self):
        cats = {c["category"] for c in indoor.clues()}
        self.assertEqual(cats, set(indoor.CATEGORY_HELP))

    def test_catalog_covers_the_requested_clue_families(self):
        ids = " ".join(c["id"] for c in indoor.clues())
        for word in ("socket", "switch", "heat", "window", "door", "floor", "bath", "kitchen", "brand", "mark", "view"):
            self.assertIn(word, ids)

    def test_strong_is_rare(self):
        n = sum(1 for c in indoor.clues() if c["strength"] == "strong")
        self.assertLess(n / len(indoor.clues()), 0.4)


class ScoringTests(unittest.TestCase):
    def test_single_clue_is_weak(self):
        r = {x["code"]: x["lr"] for x in indoor.match(["socket-g"])["ranking"]}
        self.assertEqual(r["GB"], 2.5)
        self.assertLess(r["MT"], 2.5)

    def test_total_cap_and_floor(self):
        ids = [c["id"] for c in indoor.clues() if "GB" in c["countries"] + c["also"]]
        r = {x["code"]: x["lr"] for x in indoor.match(ids)["ranking"]}
        self.assertLessEqual(r["GB"], indoor.TOTAL_CAP)
        allids = [c["id"] for c in indoor.clues()]
        for x in indoor.match(allids)["ranking"]:
            self.assertGreaterEqual(x["lr"], indoor.FLOOR - 1e-9)
            self.assertLessEqual(x["lr"], indoor.TOTAL_CAP + 1e-9)

    def test_category_cap(self):
        r = {x["code"]: x["lr"] for x in indoor.match(["socket-g", "switch-uk-square", "bulb-b22"])["ranking"]}
        self.assertLessEqual(r["GB"], indoor.TOTAL_CAP)
        # two electrical clues together can't exceed the category cap
        e = {x["code"]: x["lr"] for x in indoor.match(["socket-g", "switch-uk-square"])["ranking"]}
        self.assertLessEqual(e["GB"], indoor.CATEGORY_CAP)

    def test_repeated_ids_count_once(self):
        r = {x["code"]: x["lr"] for x in indoor.match(["socket-g", "socket-g"])["ranking"]}
        self.assertEqual(r["GB"], 2.5)

    def test_never_exclusive(self):
        # even a clue that argues against a country can only down-weight it mildly
        for c in indoor.clues():
            for k, lr in indoor.weights(c).items():
                self.assertGreater(lr, 0.5)
        self.assertGreaterEqual(indoor.FLOOR, 0.3)


class ClassifyTests(unittest.TestCase):
    def test_home_is_private(self):
        r = indoor.classify("home", "none")
        self.assertEqual((r["mode"], r["private"], r["finest_level"]), ("private", True, "district"))
        self.assertIn("No home address", r["warning"])

    def test_window_from_home_is_private_window(self):
        r = indoor.classify("home", "window")
        self.assertEqual((r["mode"], r["private"]), ("window", True))

    def test_unknown_is_treated_as_private(self):
        self.assertTrue(indoor.classify("unknown", "none")["private"])
        self.assertTrue(indoor.classify("hotel", "window")["private"])

    def test_public_and_street_have_no_limit(self):
        self.assertFalse(indoor.classify("shop", "none")["private"])
        self.assertEqual(indoor.classify("outdoor", "street")["mode"], "street")
        self.assertIsNone(indoor.classify("public", "window")["warning"])

    def test_coarsen(self):
        la, lo, r = indoor.coarsen(40.416775, -3.703790, 20)
        self.assertEqual((la, lo), (40.42, -3.7))
        self.assertGreaterEqual(r, indoor.PRIVATE_MIN_RADIUS_M)
        self.assertEqual(indoor.coarsen(1, 2, 5000)[2], 5000)

    def test_window_plan_has_the_safety_line(self):
        r = subprocess.run([sys.executable, str(SCRIPTS / "indoor.py"), "window-plan"], capture_output=True, text=True, encoding="utf-8")
        self.assertIn(indoor.WARNING, r.stdout)
        for tool in ("sun.py", "geo.py bearings", "terrain.py ridge", "osm.py", "match.py"):
            self.assertIn(tool, r.stdout)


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

    def test_clue_adds_observed_capped_evidence_and_never_excludes(self):
        self.board("add", "France", "--level", "country")
        self.board("indoor", "socket-g", "--file", "crop.png")
        b = self.read()
        self.assertEqual(b["clues"]["K1"]["kind"], "indoor")
        self.assertEqual(b["clues"]["K1"]["status"], "observed")
        ev = {e["candidate"]: e["lr"] for e in b["evidence"]}
        self.assertEqual(ev["United Kingdom"], 2.5)
        self.assertEqual(b["candidates"]["France"]["status"], "open")
        self.assertTrue(all(1 / 3 - 1e-9 <= e["lr"] <= indoor.TOTAL_CAP for e in b["evidence"]))

    def test_total_cap_across_many_clues(self):
        self.board("add", "United Kingdom", "--level", "country")
        for cid in ("socket-g", "switch-uk-square", "bulb-b22", "mark-ukca", "door-mail-slot", "window-sash", "bath-separate-taps"):
            self.board("indoor", cid)
        b = self.read()
        total = math.prod(e["lr"] for e in b["evidence"] if e["candidate"] == "United Kingdom")
        self.assertLessEqual(total, indoor.TOTAL_CAP + 1e-6)

    def test_rerun_updates_instead_of_duplicating(self):
        self.board("indoor", "socket-j")
        self.board("indoor", "socket-j", "--file", "b.png")
        b = self.read()
        self.assertEqual(len([c for c in b["clues"].values() if c["kind"] == "indoor"]), 1)
        self.assertEqual(b["clues"]["K1"]["file"], "b.png")
        self.assertEqual(len([e for e in b["evidence"] if e["clue"] == "K1"]), 2)   # CH and LI

    def test_private_mode_refuses_fine_candidates(self):
        self.board("indoor", "--mode", "private")
        r = self.board("add", "Some street", "--level", "road", ok=False)
        self.assertIn("neighbourhood", r.stdout + r.stderr)
        self.board("add", "Some district", "--level", "district")
        self.board("add", "Some city", "--level", "city")

    def test_default_mode_is_private_when_clues_are_recorded(self):
        self.board("indoor", "socket-j")
        self.assertTrue(self.read()["indoor"]["private"])
        self.board("add", "x", "--level", "point", ok=False)

    def test_public_mode_has_no_limit(self):
        self.board("indoor", "--mode", "public")
        self.board("add", "Some road", "--level", "road")

    def test_leaving_private_mode_needs_confirmation(self):
        self.board("indoor", "--mode", "window")
        self.board("indoor", "--mode", "public", ok=False)
        self.assertTrue(self.read()["indoor"]["private"])
        self.board("indoor", "--mode", "public", "--confirm-public")
        self.assertFalse(self.read()["indoor"]["private"])

    def test_report_stops_at_neighbourhood_and_warns(self):
        # fine candidates added before the mode was set can't become the answer
        self.board("add", "Cityville", "--level", "city")
        self.board("add", "Old Town", "--level", "district", "--parent", "Cityville")
        self.board("add", "Main St", "--level", "road", "--parent", "Old Town")
        self.board("indoor", "--mode", "window")
        res = Path(self.tmp.name) / "result.json"
        res.write_text(json.dumps({"lat": 40.416775, "lon": -3.70379, "radius_m": 15}), encoding="utf-8")
        r = self.board("report", "--merge", str(res))
        rep = json.loads(res.read_text(encoding="utf-8"))
        self.assertIn(indoor.WARNING, r.stdout)
        self.assertEqual(rep["privacy_warning"], indoor.WARNING)
        self.assertNotEqual(rep["board"]["main"]["name"], "Main St")
        self.assertIn(rep["board"]["main"]["level"], ("country", "admin1", "admin2", "city", "district"))
        self.assertNotIn("road", rep["board"]["candidate_levels"])
        self.assertEqual((rep["lat"], rep["lon"]), (40.42, -3.7))
        self.assertGreaterEqual(rep["radius_m"], indoor.PRIVATE_MIN_RADIUS_M)
        self.assertEqual(rep["board"]["privacy"]["finest_level"], "district")

    def test_check_fails_when_fine_candidates_remain(self):
        self.board("add", "Main St", "--level", "road")
        self.board("indoor", "--mode", "private")
        r = self.board("check")
        self.assertIn("finer than district", r.stdout)

    def test_next_points_to_the_checklist_and_window_plan(self):
        self.board("indoor", "--mode", "window")
        self.board("add", "Cityville", "--level", "city")
        r = self.board("next")
        self.assertIn("indoor.py checklist", r.stdout)
        self.assertIn("window-plan", r.stdout)

    def test_ordinary_boards_are_unaffected(self):
        self.board("add", "Main St", "--level", "road")
        r = self.board("report")
        self.assertNotIn("PRIVACY", r.stdout)


if __name__ == "__main__":
    unittest.main()
