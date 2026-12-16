#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Offline regressions for the global lookup tables (calling codes, driving side, territories). Run: uv run skills/orbis-terrae/tests/test_clues.py"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import clues  # noqa: E402


def names(res: dict) -> set[str]:
    return {m["country"] for m in res["matches"]}


class CallingCodes(unittest.TestCase):
    def test_written_forms_of_an_international_number(self):
        for value in ("+44 20 7946 0000", "0044 20 7946 0000", "+44 (0)20 7946 0000", "44"):
            with self.subTest(value=value):
                self.assertEqual(names(clues.lookup_calling_code(value)), {"United Kingdom"})

    def test_a_code_listed_only_with_sub_prefixes_alone_names_all_of_them(self):
        # a sign that shows only "+599" must not come back empty: Curaçao and the Caribbean Netherlands share it
        got = names(clues.lookup_calling_code("+599"))
        self.assertIn("Curaçao", got)
        self.assertIn("Saba", got)
        self.assertEqual(names(clues.lookup_calling_code("+599 9 736 1234")), {"Curaçao"})


class DrivingSide(unittest.TestCase):
    def test_side_words_in_other_languages(self):
        for value in ("left", "L", "LHT", "左", "izquierda", "gauche"):
            with self.subTest(value=value):
                r = clues.lookup_driving_side(value, None)
                self.assertEqual(r["value"], "left")
                self.assertIn("Japan", names(r))
                self.assertNotIn("France", names(r))
        for value in ("right", "derecha", "右"):
            with self.subTest(value=value):
                self.assertIn("France", names(clues.lookup_driving_side(value, None)))

    def test_a_value_that_is_not_a_side_is_not_read_as_right(self):
        # "driving-side Japan" used to return the ~170 right-hand countries, and board.py apply put all of them on the board
        for value in ("Japan", "xyz", ""):
            with self.subTest(value=value):
                r = clues.lookup_driving_side(value, None)
                self.assertEqual(r["matches"], [])
                self.assertEqual(r["status"], "not_applicable")
                self.assertIn("--country", r["note"])

    def test_country_form_is_unchanged(self):
        self.assertEqual(clues.lookup_driving_side(None, "Japan")["matches"][0]["side"], "left")


class Territories(unittest.TestCase):
    def test_north_america_includes_the_caribbean_and_northern_america(self):
        got = names(clues.lookup_territories("France", "North America"))
        self.assertTrue({"Saint Pierre and Miquelon", "Guadeloupe", "Martinique"} <= got, got)
        self.assertNotIn("French Guiana", got)
        us = names(clues.lookup_territories("United States", "North America"))
        self.assertTrue({"Puerto Rico", "Alaska"} <= us, us)
        self.assertNotIn("Hawaii", us)

    def test_continent_names_in_spanish_and_chinese(self):
        for c in ("South America", "Sudamérica", "América del Sur", "南美洲"):
            with self.subTest(continent=c):
                self.assertEqual(names(clues.lookup_territories("France", c)), {"French Guiana"})
        self.assertIn("Guadeloupe", names(clues.lookup_territories("France", "北美洲")))
        self.assertIn("Réunion", names(clues.lookup_territories("France", "África")))

    def test_subregion_still_filters(self):
        got = names(clues.lookup_territories("France", "Caribbean"))
        self.assertIn("Guadeloupe", got)
        self.assertNotIn("Saint Pierre and Miquelon", got)


class CountryCodes(unittest.TestCase):
    """An ISO 3166 code used to match by substring: "us" → Australia (left), "de" → Bangladesh, "NL" → Åland (Finland)."""

    def test_iso_code_names_its_own_country_for_driving_side(self):
        for code, country, side in (("us", "United States", "right"), ("DE", "Germany", "right"), ("jp", "Japan", "left"),
                                    ("GB", "United Kingdom", "left"), ("es", "Spain", "right"), ("IN", "India", "left"),
                                    ("ca", "Canada", "right"), ("it", "Italy", "right"), ("pt", "Portugal", "right"),
                                    ("fr", "France", "right")):
            with self.subTest(code=code):
                m = clues.lookup_driving_side(None, code)["matches"]
                self.assertEqual([(x["country"], x["side"]) for x in m], [(country, side)])

    def test_iso_code_names_its_own_country_for_territories(self):
        self.assertTrue(names(clues.lookup_territories("NL", None)))
        self.assertNotIn("Åland", names(clues.lookup_territories("NL", None)))
        self.assertTrue(names(clues.lookup_territories("dk", None)))
        self.assertEqual(names(clues.lookup_territories("fr", None)), names(clues.lookup_territories("France", None)))

    def test_short_unknown_name_is_not_matched_by_substring(self):
        # "ri" is no country code: it must not land on "Puerto Rico"/"Central African Republic" by substring
        self.assertEqual(clues.lookup_driving_side(None, "ri")["matches"], [])
        self.assertEqual(clues.lookup_territories("ri", None)["matches"], [])

    def test_long_partial_name_still_matches(self):
        self.assertIn("Netherlands", {m["country"] for m in clues.lookup_driving_side(None, "netherlands")["matches"]})


class Cli(unittest.TestCase):
    def test_json_contract_for_a_bad_driving_side_value(self):
        r = subprocess.run([sys.executable, str(SCRIPTS / "clues.py"), "lookup", "driving-side", "Japan", "--json"],
                           capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["status"], "not_applicable")


if __name__ == "__main__":
    unittest.main(verbosity=2)
