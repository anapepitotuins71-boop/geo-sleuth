#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Pattern catalog and board integration. Run: uv run skills/orbis-terrae/tests/test_patterns.py"""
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

    def test_sources_are_urls(self):
        for p in patterns.patterns():
            for s in p["sources"]:
                with self.subTest(p["id"], source=s):
                    self.assertTrue(s.startswith("https://"))

    def test_strong_entries_have_two_reference_sources(self):
        # community GeoGuessr references alone cap an entry at medium (references/clues/README.md)
        community = ("https://geometas.com", "https://geohints.com")
        for p in patterns.patterns():
            if p["strength"] == "strong":
                with self.subTest(p["id"]):
                    refs = [s for s in p["sources"] if not s.startswith(community)]
                    self.assertGreaterEqual(len(refs), 2)
                    self.assertTrue(any("wikipedia.org" in s for s in refs))

    def test_show_explains_script_closure(self):
        r = subprocess.run([sys.executable, str(SCRIPTS / "patterns.py"), "show", "script-kana"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertIn("only with --official", r.stdout)


class ScoringTests(unittest.TestCase):
    def test_match_combines_patterns(self):
        r = patterns.match(["plate-mercosur", "lat-portuguese", "sign-warning-diamond"])
        self.assertEqual(r["ranking"][0]["code"], "BR")
        pt = next(x for x in r["ranking"] if x["code"] == "PT")
        self.assertLess(pt["lr"], 1)   # Portuguese text but European signs and no Mercosur plate

    def test_closed_pattern_downweights_only_the_universe(self):
        w = patterns.weights(patterns.get("script-georgian"), {"AM", "GE"}, official=True)
        self.assertEqual(w["GE"], 5.0)
        self.assertAlmostEqual(w["AM"], 1 / 3)
        self.assertNotIn("FR", w)

    def test_also_gets_square_root(self):
        w = patterns.weights(patterns.get("plate-yellow-rear-white-front"))
        self.assertEqual(w["GB"], 5.0)
        self.assertAlmostEqual(w["HK"], 5 ** 0.5)

    def test_against_only_pattern(self):
        r = {x["code"]: x for x in patterns.match(["marking-white-center"])["ranking"]}
        self.assertLess(r["US"]["lr"], 1)
        self.assertNotIn("ES", r)   # unmentioned countries stay at x1

    def test_nordic(self):
        r = patterns.match(["lat-danish-norwegian", "marking-yellow-center"])["ranking"]
        self.assertEqual(r[0]["code"], "NO")
        lr = {x["code"]: x["lr"] for x in r}
        self.assertGreater(lr["NO"], lr["DK"])

    def test_ireland_over_britain(self):
        lr = {x["code"]: x["lr"] for x in patterns.match(["marking-zigzag", "sign-warning-diamond"])["ranking"]}
        self.assertGreater(lr["IE"], lr["GB"])

    def test_germanic(self):
        lr = {x["code"]: x["lr"] for x in patterns.match(["lat-german-eszett"])["ranking"]}
        self.assertGreater(lr["DE"], 1)
        self.assertLess(lr["CH"], 1)
        lr = {x["code"]: x["lr"] for x in patterns.match(["marking-yellow-zebra", "lat-german-eszett"])["ranking"]}
        self.assertGreater(lr["CH"], 1)   # the yellow zebra outweighs the eszett against Switzerland

    def test_search_special_letters(self):
        for q, pid in (("ł", "lat-polish"), ("ß", "lat-german-eszett"), ("止まれ", "sign-stop-japan"), ("ø", "lat-danish-norwegian"),
                       ("ъ", "cyr-bulgarian"), ("þ", "lat-icelandic"), ("orange reflector", "bollard-orange-front")):
            with self.subTest(q):
                self.assertEqual(patterns.search(q)[0]["id"], pid)

    def test_search_does_not_span_words(self):
        # "dt" only appears across a word boundary ("red top" -> "redtop") when spaces are stripped
        self.assertEqual(patterns.search("dt"), [])

    def test_repeated_ids_count_once(self):
        r = {x["code"]: x["lr"] for x in patterns.match(["script-kana", "script-kana"])["ranking"]}
        self.assertEqual(r["JP"], 5.0)

    def test_script_closed_only_when_official(self):
        p = patterns.get("script-kana")
        self.assertNotIn("FR", patterns.weights(p, {"FR", "JP"}))
        self.assertAlmostEqual(patterns.weights(p, {"FR", "JP"}, official=True)["FR"], 1 / 3)
        self.assertTrue(patterns.closed(patterns.get("plate-mercosur")))   # non-script closed lists need no context

    def test_negative_only_match_shows_the_others(self):
        r = subprocess.run([sys.executable, str(SCRIPTS / "patterns.py"), "match", "marking-white-center"],
                           capture_output=True, text=True, encoding="utf-8")
        lines = r.stdout.splitlines()
        others = next(i for i, l in enumerate(lines) if "every country not listed here" in l)
        first_penalized = next(i for i, l in enumerate(lines) if "×0.667" in l)
        self.assertLess(others, first_penalized)

    def test_names_resolve(self):
        self.assertEqual(patterns.country_code("Spain"), "ES")
        self.assertEqual(patterns.country_code("es"), "ES")
        self.assertEqual(patterns.country_code("Kosovo"), "XK")
        self.assertIsNone(patterns.country_code("Atlantis"))


class ContrastTests(unittest.TestCase):
    """Rural photos with no text: the truth was in one of the solver's candidate countries 38/40 times but the top one only 25/40
    (pueblos baseline). `contrast` lists what to look for again to tell the leading candidates apart."""

    def test_only_patterns_that_split_the_candidates(self):
        rows = patterns.contrast(["MX", "US"])
        ids = [r["id"] for r in rows]
        self.assertIn("bollard-mexico", ids)                  # MX x3, US x1
        self.assertNotIn("marking-yellow-center", ids)        # both listed: seeing it does not move MX against US
        self.assertNotIn("script-kana", ids)                  # no candidate is touched
        b = next(r for r in rows if r["id"] == "bollard-mexico")
        self.assertEqual(b["favors"], ["MX"])
        self.assertAlmostEqual(b["ratio"], 3.0)

    def test_sorted_by_how_much_they_split(self):
        rows = patterns.contrast(["RO", "UA"])
        self.assertTrue(rows)
        self.assertEqual([r["ratio"] for r in rows], sorted((r["ratio"] for r in rows), reverse=True))

    def test_scripts_are_left_out_unless_asked(self):
        self.assertFalse([r for r in patterns.contrast(["RU", "MN"]) if r["category"] == "script"])
        self.assertTrue([r for r in patterns.contrast(["RU", "MN"], scripts=True) if r["category"] == "script"])

    def test_names_and_one_country(self):
        self.assertEqual(patterns.contrast(["Mexico", "United States"]), patterns.contrast(["MX", "US"]))
        with self.assertRaises(SystemExit):
            patterns.contrast(["MX"])

    def test_cli_prints_the_look_for_and_the_no_exclusion_rule(self):
        r = subprocess.run([sys.executable, str(SCRIPTS / "patterns.py"), "contrast", "MX", "US"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("bollard-mexico", r.stdout)
        self.assertIn("yellow section on the back", r.stdout)
        self.assertIn("not seeing it proves nothing", r.stdout)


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
        self.board("pattern", "script-georgian", "--official")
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

    def test_against_only_pattern_on_board(self):
        self.board("country", "ES")
        r = self.board("pattern", "marking-white-center")
        self.assertNotIn("Warning", r.stdout)
        self.board("country", "US")
        r = self.board("pattern", "marking-white-center")
        self.assertIn("argues against", r.stdout)

    def test_against_only_pattern_downweights_existing(self):
        self.board("add", "United States", "--level", "country")
        self.board("pattern", "marking-white-center")
        ev = {e["candidate"]: e["lr"] for e in self.read()["evidence"]}
        self.assertLess(ev["United States"], 1)

    def test_rerun_updates_instead_of_duplicating(self):
        r = self.board("pattern", "sign-warning-diamond")
        self.assertIn("none added", r.stdout)
        self.board("add", "Brazil", "--level", "country")
        self.board("pattern", "sign-warning-diamond")
        self.board("pattern", "sign-warning-diamond")
        b = self.read()
        self.assertEqual(len(b["clues"]), 1)
        self.assertTrue(b["clues"]["K1"]["used"])
        self.assertEqual(len([e for e in b["evidence"] if e["candidate"] == "Brazil"]), 1)

    def test_broad_then_narrow_in_one_call(self):
        self.board("pattern", "sign-warning-diamond", "plate-mercosur")
        ev = [e for e in self.read()["evidence"] if e["candidate"] == "Brazil"]
        self.assertEqual(len(ev), 2)

    def test_category_cap(self):
        # Azerbaijani letters (x5) and Turkish letters (also: x2.2) both score Azerbaijan: script patterns together stay at x5
        self.board("pattern", "lat-azerbaijani", "lat-turkish")
        ev = [e["lr"] for e in self.read()["evidence"] if e["candidate"] == "Azerbaijan"]
        self.assertEqual(len(ev), 2)
        self.assertAlmostEqual(ev[0] * ev[1], 5.0, places=2)

    def test_category_cap_is_per_category(self):
        self.board("pattern", "lat-portuguese", "plate-mercosur")
        ev = [e["lr"] for e in self.read()["evidence"] if e["candidate"] == "Brazil"]
        self.assertAlmostEqual(ev[0] * ev[1], 15.0, places=2)

    def test_category_cap_counts_the_ingested_script_clue(self):
        # intake's "Thai script" clue and `pattern script-thai` are one observation of the writing: together at most x5
        self.board("add", "Thailand", "Laos", "Cambodia", "--level", "country")
        intake = Path(self.tmp.name) / "intake.json"
        intake.write_text(json.dumps({"clues": [{"id": "C1", "kind": "script", "status": "read", "text": "Thai script", "value": "Thai",
                                                 "countries": ["TH"], "lr": 3, "seed": True, "closed": True}]}), encoding="utf-8")
        self.board("ingest", str(intake))
        self.board("pattern", "script-thai", "--official")
        ev = self.read()["evidence"]
        self.assertAlmostEqual(math.prod(e["lr"] for e in ev if e["candidate"] == "Thailand"), 5.0, places=2)
        self.assertAlmostEqual(math.prod(e["lr"] for e in ev if e["candidate"] == "Laos"), 1 / 5, places=2)

    def test_category_cap_holds_when_the_pattern_comes_first(self):
        self.board("add", "Thailand", "Laos", "Cambodia", "--level", "country")
        self.board("pattern", "script-thai", "--official")
        intake = Path(self.tmp.name) / "intake.json"
        intake.write_text(json.dumps({"clues": [{"id": "C1", "kind": "script", "status": "read", "text": "Thai script", "value": "Thai",
                                                 "countries": ["TH"], "lr": 3, "seed": True, "closed": True}]}), encoding="utf-8")
        self.board("ingest", str(intake))
        ev = self.read()["evidence"]
        self.assertAlmostEqual(math.prod(e["lr"] for e in ev if e["candidate"] == "Thailand"), 5.0, places=2)
        self.assertAlmostEqual(math.prod(e["lr"] for e in ev if e["candidate"] == "Laos"), 1 / 5, places=2)

    def test_region_pack_name_is_in_the_closed_universe(self):
        self.board("add", "España", "--level", "country")
        self.board("pattern", "script-georgian", "--official")
        ev = {e["candidate"]: e["lr"] for e in self.read()["evidence"]}
        self.assertLess(ev["España"], 1)

    def test_also_candidates_are_created(self):
        self.board("pattern", "script-hebrew")
        b = self.read()
        self.assertEqual({k for k, c in b["candidates"].items() if c["level"] == "country"}, {"Israel", "Palestine"})
        ev = {e["candidate"]: e["lr"] for e in b["evidence"]}
        self.assertEqual(ev["Israel"], 5.0)
        self.assertAlmostEqual(ev["Palestine"], 5 ** 0.5, places=2)

    def test_repeated_ids_and_reruns_count_once(self):
        self.board("pattern", "script-hebrew", "script-hebrew")
        self.board("pattern", "script-hebrew")
        b = self.read()
        self.assertEqual(len(b["clues"]), 1)
        self.assertEqual(len([e for e in b["evidence"] if e["candidate"] == "Israel"]), 1)

    def test_script_without_official_is_open(self):
        self.board("add", "France", "--level", "country")
        r = self.board("pattern", "script-kana")
        self.assertIn("--official", r.stdout)
        self.assertNotIn("France", {e["candidate"] for e in self.read()["evidence"]})
        self.board("pattern", "script-kana", "--official")
        ev = {e["candidate"]: e["lr"] for e in self.read()["evidence"]}
        self.assertLess(ev["France"], 1)
        self.assertEqual(len(self.read()["clues"]), 1)

    def test_unknown_id_suggests(self):
        r = self.board("pattern", "bollard-orange", ok=False)
        self.assertIn("bollard-orange-front", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
