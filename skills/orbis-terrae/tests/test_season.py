#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Offline season.py regressions: sun-derived dates and temperate cues. Run: uv run skills/orbis-terrae/tests/test_season.py"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import season


def ns(**kw) -> argparse.Namespace:
    a = dict(at=(41.6, -1.9), noon_elev=None, noon_shadow=None, sunrise_az=None, sunset_az=None, day_length=None)
    a.update(kw)
    return argparse.Namespace(**a)


class SunGeometry(unittest.TestCase):
    def test_solstice_noon_elevation(self):
        decl, _ = season.decl_on(date(2025, 6, 21))
        self.assertAlmostEqual(decl, 23.44, delta=0.05)
        self.assertAlmostEqual(season.noon_elev(41.6, decl), 90 - (41.6 - 23.44), delta=0.05)

    def test_equinox_sunrise_is_due_east_and_day_is_12h_at_the_equator(self):
        self.assertAlmostEqual(season.sunrise_az(41.6, 0.0), 90.0, places=6)
        self.assertAlmostEqual(season.day_length(0.0, 0.0), 12.1, delta=0.1)          # + the refraction and disc allowance

    def test_polar_day_and_night(self):
        self.assertEqual(season.day_length(80.0, 20.0), 24.0)
        self.assertEqual(season.day_length(80.0, -20.0), 0.0)

    def test_noon_elevation_gives_two_windows_around_the_solstice(self):
        cands = season.declination_candidates(ns(noon_elev=50.0))        # 41.6° N, 50° at noon: declination 41.6-(90-50) = +1.6°
        decls = [round(d, 1) for d, _ in cands]
        self.assertIn(1.6, decls)
        ws = season.windows(1.6, 1.0, 2025)
        self.assertEqual(len(ws), 2)
        self.assertEqual({w[0].month for w in ws}, {3, 9})                # spring and autumn equinox weeks

    def test_sunrise_azimuth_and_shadow_agree(self):
        d1 = season.declination_candidates(ns(sunrise_az=100.0))[0][0]
        self.assertAlmostEqual(season.sunrise_az(41.6, d1), 100.0, delta=1e-6)
        d2 = season.declination_candidates(ns(noon_shadow=1.0))             # a 45° noon sun
        self.assertTrue(any(abs(d - (41.6 - 45)) < 1e-6 for d, _ in d2))

    def test_impossible_measurement_has_no_candidate(self):
        self.assertEqual(season.declination_candidates(ns(noon_elev=89.0)), [])             # sun overhead at 41.6° N: never


class Review(unittest.TestCase):
    """Cases found by the independent review (Codex, Antigravity)."""

    def run_cli(self, *argv):
        return subprocess.run([sys.executable, str(SCRIPTS / "season.py"), *argv], capture_output=True, text=True)

    def test_polar_day_length_lists_every_matching_date(self):
        ws = season.day_length_windows(80.0, 24.0, 0.1, 2025)
        self.assertEqual(len(ws), 1)
        self.assertTrue(any(season.date(2025, 6, 21) >= a and season.date(2025, 6, 21) <= b for a, b in ws))   # includes the solstice

    def test_equal_day_lengths_come_twice(self):
        self.assertEqual(len(season.day_length_windows(41.6, 14.0, 0.1, 2025)), 2)          # before and after the solstice

    def test_impossible_measurements_are_refused(self):
        for argv in (["date", "--at", "0,0", "--noon-elev", "95"], ["date", "--at", "40,0", "--sunrise-az", "270"],
                     ["date", "--at", "40,0", "--sunset-az", "90"]):
            r = self.run_cli(*argv)
            self.assertNotEqual(r.returncode, 0, argv)
            self.assertIn("error", r.stderr + r.stdout)

    def test_cues_with_no_power_say_so(self):
        r = self.run_cli("check", "--at", "0,0", "--cue", "snow")
        self.assertIn("no power", r.stdout)

    def test_boreal_and_polar_are_not_temperate(self):
        self.assertEqual(season.cue_fit("snow", 60.0, 5), "possible")        # May snow in the boreal belt
        self.assertEqual(season.cue_fit("snow", 45.0, 5), "unlikely")
        self.assertEqual(season.cue_fit("harvest", 80.0, 7), "uninformative")
        self.assertEqual(season.cue_fit("bare-trees", 45.0, 4), "possible")

    def test_no_negative_shadow_in_the_polar_night(self):
        r = self.run_cli("table", "--at", "-80,0")
        self.assertNotIn("-4.22", r.stdout)
        self.assertIn("no sun", r.stdout)


class Cues(unittest.TestCase):
    def test_southern_hemisphere_is_six_months_out_of_step(self):
        self.assertEqual(season.cue_fit("snow", 45.0, 1), "likely")
        self.assertEqual(season.cue_fit("snow", -45.0, 7), "likely")
        self.assertEqual(season.cue_fit("snow", -45.0, 1), "unlikely")
        self.assertEqual(season.season_name(-45.0, 1), "summer")

    def test_tropics_say_nothing(self):
        for cue in season.CUES:
            self.assertEqual(season.cue_fit(cue, 5.0, 7), "uninformative")

    def test_cues_separate_spring_from_autumn(self):
        spring, autumn = season.windows(1.6, 1.0, 2025)
        s_score = season.window_score(spring, 41.6, ["blossom", "leaf-out"])
        a_score = season.window_score(autumn, 41.6, ["blossom", "leaf-out"])
        self.assertGreater(s_score, a_score)

    def test_mediterranean_winter_is_green_and_its_summer_dry(self):
        # u3: dormant orchard with green shoots in dry grass scored as a summer month under the temperate table
        self.assertEqual(season.cue_fit("dry-grass", 41.9, 1), "unlikely")
        self.assertEqual(season.cue_fit("dry-grass", 41.9, 1, "mediterranean"), "unlikely")
        self.assertEqual(season.cue_fit("dry-grass", 41.9, 9, "mediterranean"), "likely")
        self.assertEqual(season.cue_fit("green-grass", 41.9, 1, "mediterranean"), "likely")
        self.assertEqual(season.cue_fit("green-grass", 41.9, 8, "mediterranean"), "unlikely")
        self.assertEqual(season.cue_fit("green-shoots-in-dry-grass", 41.9, 12, "mediterranean"), "likely")
        self.assertEqual(season.cue_fit("bare-trees", 41.9, 1, "mediterranean"), season.cue_fit("bare-trees", 41.9, 1))
        self.assertEqual(season.cue_fit("green-grass", -33.9, 7, "mediterranean"), "likely")   # Cape Town winter

    def test_regime_leaves_the_temperate_default_alone(self):
        for cue in season.CUES:
            for m in range(1, 13):
                if cue not in season.MEDITERRANEAN:
                    self.assertEqual(season.cue_fit(cue, 41.9, m, "mediterranean"), season.cue_fit(cue, 41.9, m))


class Cli(unittest.TestCase):
    def test_cli_runs(self):
        for argv in (["table", "--at", "41.6,-1.9"], ["date", "--at", "-33.9,18.4", "--sunrise-az", "100"],
                     ["check", "--at", "41.6,-1.9", "--cue", "snow", "--month", "1"],
                     ["check", "--at", "41.9,3.0", "--cue", "bare-trees", "--cue", "green-shoots-in-dry-grass", "--regime", "mediterranean"]):
            r = subprocess.run([sys.executable, str(SCRIPTS / "season.py"), *argv], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(r.stdout.strip())


if __name__ == "__main__":
    unittest.main()
