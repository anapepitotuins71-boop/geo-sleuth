#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif", "numpy"]
# ///
"""Offline pose.py regressions: horizon/pitch self-check and candidate scoring. Run: uv run skills/orbis-terrae/tests/test_pose.py"""
from __future__ import annotations

import math
from pathlib import Path
import re
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pose

W = H = 1000
F = 1000.0
LAT0, LON0 = 30.0, 120.0


def _pose(h_cam: float, pitch: float) -> dict:
    return {"_params": [0.0, 0.0, h_cam, 0.0, pitch, 0.0, F],
            "_frame": {"lat0": LAT0, "lon0": LON0, "image_size": [W, H], "frame": "stored"}}


def _row_of_level_point(pitch: float) -> float:
    """Row where project() puts a far point at the camera's own height (the true horizontal)."""
    uv, _ = pose.project(np.array([0.0, 0.0, 0.0, 0.0, pitch, 0.0, F]), np.array([[0.0, 1e6, 0.0]]), W, H)
    return float(uv[0, 1])


class HorizonSelfCheck(unittest.TestCase):
    """pitch is positive looking up (project): looking down puts the horizon ABOVE the frame centre (smaller row)."""

    def test_predicted_horizon_row_matches_projection(self):
        for pitch in (-8.0, 5.0):
            line = pose.sanity(_pose(0.0, pitch), [])[0]
            row = float(re.search(r"fall on row (-?\d+)", line).group(1))
            self.assertAlmostEqual(row, _row_of_level_point(pitch), delta=1.0, msg=line)

    def test_horizon_row_gives_back_the_pitch(self):
        row = _row_of_level_point(-8.0)
        out = "\n".join(pose.sanity(_pose(0.0, -8.0), [], horizon_row=row))
        self.assertIn("pitch should be -8.0°", out)
        self.assertNotIn("!!", out)

    def test_sea_horizon_dip_from_a_high_camera(self):
        # From 500 m the sea horizon is ~0.67° below the horizontal (dip with standard refraction): at pitch 0 it sits below centre
        dip = math.degrees(math.sqrt(2 * 500 * (1 - 0.13) / 6371008.8))
        row = H / 2 + F * math.tan(math.radians(dip))
        out = "\n".join(pose.sanity(_pose(500.0, 0.0), [], horizon_row=row))
        self.assertRegex(out, r"pitch should be -?0\.0°")
        self.assertNotIn("!!", out)


class CheckHonoursFix(unittest.TestCase):
    def test_fixed_roll_stays_zero(self):
        kx, ky = pose._frame(LAT0)
        truth = np.array([0.0, 0.0, 12.0, 20.0, -2.0, 0.0, 800.0])
        enu = np.array([[-60, 220, 0], [40, 260, 25], [90, 180, 5], [-20, 140, 15], [10, 320, 40], [-90, 300, 8]], float)
        uv, _ = pose.project(truth, enu, 1000, 750)
        spec = {"image_size": [1000, 750], "fix": ["roll", "hfov"],
                "init": {"at": [LAT0, LON0], "height": 12, "pitch": 0, "hfov": 2 * math.degrees(math.atan(500 / 800))},
                "points": [{"name": f"P{i}", "ll": [LAT0 + n / ky, LON0 + e / kx], "h": u, "px": [float(x), float(y)]}
                           for i, ((e, n, u), (x, y)) in enumerate(zip(enu, uv))]}
        off = (LAT0 + 25 / ky, LON0 + 30 / kx)                         # a wrong place: a free roll would soak up the misfit
        res = pose.check(spec, {"truth": [LAT0, LON0], "off": list(off)}, 5.0)
        for name in res:
            self.assertEqual(res[name]["roll"], 0.0, name)
        self.assertLess(res["truth"]["rms_px"], 0.5)


if __name__ == "__main__":
    unittest.main()
