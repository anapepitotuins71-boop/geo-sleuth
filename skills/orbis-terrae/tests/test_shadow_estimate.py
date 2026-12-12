#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Offline inverse-solar and bounded-board regressions."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import board
import sun


def observations(lat=40, lon=-3, instant="2024-06-21T10:00", offsets=(0, 60, 120), bearing=True):
    start = sun._to_utc(instant, None)
    result = []
    for i, offset in enumerate(offsets):
        az, elevation = sun.sun_position(lat, lon, start + timedelta(minutes=offset))
        h = i + 1
        obs = {"height": h, "length": h * sun.shadow_ratio(elevation), "offset_minutes": offset}
        if bearing:
            obs.update(bearing=(az + 180) % 360, bearing_error=1)
        result.append(obs)
    return result


def estimate(obs=None, **kw):
    args = dict(dates=("2024-06-20", "2024-06-22"), latitude_range=(38, 42), time_range=(570, 630),
                longitude=-3, step_minutes=10, step_latitude=1, tolerance=0.1)
    args.update(kw)
    return sun.estimate_shadows(observations() if obs is None else obs, **args)


class ShadowEstimate(unittest.TestCase):
    def test_recovers_synthetic_truth_and_all_three_ranges(self):
        result = estimate()
        best = result["best_sample"]
        self.assertEqual((best["date"], best["time_hours"], best["latitude"]), ("2024-06-21", 10, 40))
        self.assertLess(best["max_normalized_residual"], 1e-8)
        self.assertEqual(result["time_basis"], "UTC")
        row = next(r for r in result["uncertainty"]["by_date"] if r["date"] == best["date"])
        self.assertTrue(any(a <= 10 <= b for a, b in row["time_ranges_hours"]))
        self.assertTrue(any(a <= 40 <= b for a, b in row["latitude_ranges"]))

    def test_southern_hemisphere_leap_day_and_midnight_offsets(self):
        obs = observations(-35, 150, "2024-02-29T23:00", (0, 60, 120))
        result = estimate(obs, dates=("2024-02-29", "2024-02-29"), latitude_range=(-36, -34),
                          time_range=(1370, 1390), longitude=150)
        self.assertEqual(result["best_sample"]["latitude"], -35)
        self.assertEqual(result["best_sample"]["time_hours"], 23)

    def test_relative_units_are_scale_invariant(self):
        obs = observations()
        scaled = [{**o, "height": o["height"] * 13, "length": o["length"] * 13} for o in obs]
        a, b = estimate(obs), estimate(scaled)
        self.assertEqual(a["uncertainty"], b["uncertainty"])
        self.assertEqual(a["solution_count"], b["solution_count"])

    def test_error_bounds_widen_compatible_set(self):
        obs = observations()
        wider = [{**o, "height_error": o["height"] * .1, "length_error": o["length"] * .1,
                  "bearing_error": 10} for o in obs]
        self.assertGreater(estimate(wider)["solution_count"], estimate(obs)["solution_count"])

    def test_simultaneous_duplicates_do_not_increase_precision(self):
        obs = observations(offsets=(0, 0), bearing=False)
        a, b = estimate(obs), estimate(obs * 3)
        self.assertEqual(a["uncertainty"], b["uncertainty"])
        self.assertEqual(a["solution_count"], b["solution_count"])
        self.assertTrue(any("underdetermined" in w for w in a["warnings"]))

    def test_unknown_longitude_reports_solar_not_civil_time(self):
        result = estimate(observations(lon=0), longitude=None)
        self.assertEqual(result["time_basis"], "local_mean_solar")
        self.assertTrue(any("civil/UTC" in w for w in result["warnings"]))
        self.assertEqual(result["best_sample"]["time_hours"], 10)

    def test_morning_and_afternoon_and_seasonal_modes_are_preserved(self):
        obs = observations(lon=0, offsets=(0, 0), bearing=False)
        result = estimate(obs, longitude=0, dates=("2024-01-01", "2024-12-31"),
                          latitude_range=(40, 40), time_range=(540, 900), step_minutes=5, tolerance=.6)
        row = next(r for r in result["uncertainty"]["by_date"] if r["date"] == "2024-06-21")
        self.assertGreaterEqual(len(row["time_ranges_hours"]), 2)
        self.assertGreater(len(result["uncertainty"]["by_date"]), 10)

    def test_inconsistent_simultaneous_shadows_have_no_solution(self):
        result = estimate([{"height": 1, "length": .1}, {"height": 1, "length": 10}])
        self.assertEqual(result["status"], "no_sampled_match")
        self.assertIsNone(result["best_sample"])
        self.assertEqual(result["uncertainty"]["latitude_ranges"], [])

    def test_circular_bearings_across_north(self):
        self.assertAlmostEqual(sun._ang_diff(359.9, .1), .2)
        obs = observations(-35, 0, "2024-06-21T12:00", (0, 1))
        result = estimate(obs, longitude=0, time_range=(720, 721), latitude_range=(-35, -35))
        self.assertGreater(result["solution_count"], 0)

    def test_bad_observations_and_unbounded_work_fail_fast(self):
        for obs in ([], [{}], [{}, {}], [{"height": 0, "length": 1}] * 2,
                    [{"height": 1, "length": float("nan")}] * 2,
                    [{"height": 1, "length": -1}] * 2,
                    [{"height": 1, "length": 1, "height_error": 1}] * 2,
                    [{"height": 1, "length": 1, "offset_minutes": 10}] * 2):
            with self.subTest(obs=obs), self.assertRaises(ValueError):
                estimate(obs)
        for kw in ({"step_minutes": 0}, {"step_days": -1}, {"step_latitude": float("nan")},
                   {"step_latitude": 1e-15}, {"longitude": 181}, {"tolerance": -1},
                   {"dates": ("2024-06-22", "2024-06-20")}, {"latitude_range": (42, 38)}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                estimate(**kw)

    def test_grid_includes_non_multiple_endpoints(self):
        self.assertEqual(sun._grid(0, 21, 10), [0, 10, 20, 21])


class ShadowBoard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "board.json"
        self.obs = self.root / "shadows.json"
        self.obs.write_text(json.dumps(observations()))
        self.run_board("init", "--photo", "photo.jpg")
        self.run_board("add", "Spain", "France", "--level", "country")
        self.args = ["sun", "--observations", str(self.obs), "--dates", "2024-06-21:2024-06-21",
                     "--longitude", "-3", "--latitude-range", "38,42", "--time-range", "570,630"]

    def run_board(self, *args, ok=True):
        r = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r

    def read(self):
        return json.loads(self.path.read_text())

    def test_command_persists_result_and_clamps_even_manual_evidence(self):
        self.run_board(*self.args)
        self.assertEqual(self.read()["clues"]["K1"]["estimate"]["schema"], "shadow-estimate-v1")
        self.run_board("evidence", "--clue", "K1", "--for", "Spain:50", "--against", "France:0.01")
        self.assertEqual([e["lr"] for e in self.read()["evidence"]], [2, .5])
        self.run_board("exclude", "Spain", "--clue", "K1", "--computed", str(self.obs), ok=False)

    def test_reimport_reuses_clue_and_invalidates_old_evidence(self):
        self.run_board(*self.args)
        self.run_board("evidence", "--clue", "K1", "--for", "Spain:2")
        self.run_board(*self.args)
        self.assertEqual(len(self.read()["clues"]), 1)
        self.assertEqual(self.read()["evidence"], [])

    def test_family_cap_and_computed_status_cannot_bypass_safety(self):
        for i in range(3):
            self.run_board("clue", "shadows", "--kind", "sun-estimate", "--status", "computed")
            self.run_board("evidence", "--clue", f"K{i+1}", "--for", "Spain:50")
        row = board._scores(self.read(), "country", "none")[0]
        self.assertAlmostEqual(math.exp(row["logit"]), 2)
        self.assertEqual(row["n_support"], 0)
        self.run_board("exclude", "Spain", "--clue", "K1", "--computed", str(self.obs), ok=False)

    def test_invalid_input_leaves_board_unchanged(self):
        before = self.path.read_bytes()
        self.obs.write_text("[]")
        self.run_board(*self.args, ok=False)
        self.assertEqual(self.path.read_bytes(), before)

    def test_sun_cli_writes_json(self):
        out = self.root / "estimate.json"
        r = subprocess.run([sys.executable, str(SCRIPTS / "sun.py"), "estimate", *self.args[1:], "--out", str(out)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(out.read_text()), json.loads(r.stdout))


if __name__ == "__main__":
    unittest.main()
