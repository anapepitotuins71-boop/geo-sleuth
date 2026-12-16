#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Offline geo.py regressions: datum conversion, great-circle math, sight lines, CLI parsing. Run: uv run skills/orbis-terrae/tests/test_geo.py"""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import geo


def _cli(*argv: str) -> str:
    buf = io.StringIO()
    with patch.object(sys, "argv", ["geo.py", *argv]), contextlib.redirect_stdout(buf):
        geo.main()
    return buf.getvalue()


class Datums(unittest.TestCase):
    def test_beijing_gcj_offset(self):
        # GCJ-02 shifts central Beijing by roughly +0.0014° lat / +0.0062° lon (~150 m north, ~530 m east)
        lat, lon = 39.9042, 116.4074
        g = geo.wgs2gcj(lat, lon)
        self.assertAlmostEqual(g[0] - lat, 0.0014, delta=0.0003)
        self.assertAlmostEqual(g[1] - lon, 0.0062, delta=0.0004)

    def test_round_trips_are_sub_metre(self):
        p = (39.9042, 116.4074)
        for dst in ("gcj", "bd", "bdmc"):
            q = geo.convert(*p, "wgs", dst)
            back = geo.convert(*q, dst, "wgs")
            self.assertLess(geo.distance(p, back), 0.5, dst)

    def test_outside_china_is_untouched(self):
        self.assertEqual(geo.wgs2gcj(48.8584, 2.2945), (48.8584, 2.2945))
        self.assertEqual(geo.gcj2wgs(-33.8568, 151.2153), (-33.8568, 151.2153))

    def test_bdmc_docstring_example_is_shenzhen(self):
        lat, lon = geo.convert(12697689.83, 2568072.49, "bdmc", "wgs")
        self.assertAlmostEqual(lat, 22.605, delta=0.01)
        self.assertAlmostEqual(lon, 114.052, delta=0.01)


class GreatCircle(unittest.TestCase):
    def test_one_degree_of_latitude(self):
        self.assertAlmostEqual(geo.distance((0, 0), (1, 0)), 111195, delta=5)

    def test_dest_bearing_round_trip_southern_hemisphere(self):
        p = (-33.8568, 151.2153)
        q = geo.dest(p, 237.0, 25000)
        self.assertAlmostEqual(geo.distance(p, q), 25000, delta=0.5)
        self.assertAlmostEqual(geo.bearing(p, q), 237.0, delta=1e-6)


class SightLines(unittest.TestCase):
    def test_alignment_line_stays_on_the_near_far_great_circle(self):
        # Near object in front of a far mountain 40 km to the east at 50°N: every point on the line must still see
        # near and far on the same bearing. Using the far end's bearing instead of the back-bearing at near swings
        # the line by the meridian convergence (~0.4° here), ~15 m off after 2 km.
        near = (50.0, 8.0)
        far = geo.dest(near, 85.0, 40000)
        origin, brg = geo.ray_from_alignment(near, far)
        p = geo.dest(origin, brg, 2000)
        self.assertAlmostEqual(geo.bearing(p, near), geo.bearing(p, far), delta=0.01)

    def test_intersect_two_sightings(self):
        cam = (22.6045, 114.0520)
        a, b = geo.dest(cam, 30, 800), geo.dest(cam, 120, 600)
        r = geo.intersect_with_error(geo.ray_from_sighting(a, 30), geo.ray_from_sighting(b, 120), 1.0)
        self.assertLess(geo.distance(tuple(r["point"]), cam), 6)          # local-plane approximation: well under 1% of range
        self.assertAlmostEqual(r["crossing_angle_deg"], 90, delta=0.5)


class NegativeCoordinateCli(unittest.TestCase):
    """South/west coordinates start with '-': argparse took them for options unless they were plain 'a,b' pairs."""

    def test_sight_with_bearing(self):
        # camera at -1.45,-48.55: one landmark due east of it, one due north
        res = json.loads(_cli("intersect", "--sight1", "-1.45,-48.50@90", "--sight2", "-1.40,-48.55@0").splitlines()[0])
        self.assertAlmostEqual(res["point"][0], -1.45, delta=1e-3)
        self.assertAlmostEqual(res["point"][1], -48.55, delta=1e-3)

    def test_alignment_pairs(self):
        near1, far1 = (-1.40, -48.50), (-1.41, -48.51)
        near2, far2 = (-1.40, -48.47), (-1.41, -48.46)
        out = _cli("intersect", "--align1", f"{near1[0]},{near1[1]}:{far1[0]},{far1[1]}",
                   "--align2", f"{near2[0]},{near2[1]}:{far2[0]},{far2[1]}")
        res = json.loads(out.splitlines()[0])
        self.assertGreater(res["point"][0], -1.40)

    def test_ring(self):
        out = _cli("frame", "--ring", "-1.4,-48.5:100:100:100:90", "--heading", "0", "--width", "1000",
                   "--pt", "A:-1.39,-48.5")
        self.assertIn("R100m@0", out)

    def test_plain_pair_still_works(self):
        self.assertIn("bearing=", _cli("bearing", "-1.4,-48.5", "-1.5,-48.6"))


class AnchorWithoutPixel(unittest.TestCase):
    """`frame --anchor A:lat,lon` without :px= ended in KeyError: 'px' (KNOWN_LIMITS §3.5)."""

    def _err(self, *argv: str) -> str:
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            _cli(*argv)
        self.assertEqual(cm.exception.code, 2)
        return err.getvalue()

    def test_missing_px_is_a_usage_error_that_names_px(self):
        msg = self._err("frame", "--at", "22.60,114.10", "--anchor", "A:22.61,114.05", "--width", "1080", "--hfov", "60",
                        "--pt", "B:22.62,114.06")
        self.assertIn("px=", msg)

    def test_malformed_anchor_field_is_a_usage_error(self):
        msg = self._err("frame", "--at", "22.60,114.10", "--anchor", "A:22.61,114.05:1000", "--width", "1080", "--hfov", "60",
                        "--pt", "B:22.62,114.06")
        self.assertIn("--anchor", msg)

    def test_anchor_with_px_still_works(self):
        out = _cli("frame", "--at", "22.60,114.10", "--anchor", "A:22.61,114.05:px=540", "--width", "1080", "--hfov", "60",
                   "--pt", "B:22.62,114.06")
        self.assertIn("P1", out)


class MalformedCliValues(unittest.TestCase):
    """--pt without coordinates, --hfov a:b:c, --range 100, --align without ':' and --sight without '@' ended in tracebacks."""

    def test_each_malformed_value_names_its_option(self):
        cases = [
            (["frame", "--at", "1,2", "--heading", "0", "--width", "100", "--pt", "A"], "--pt"),
            (["frame", "--at", "1,2", "--heading", "0", "--width", "100", "--hfov", "12:70:5", "--pt", "A:1.1,2"], "--hfov"),
            (["frame", "--at", "1,2", "--heading", "0", "--width", "100", "--hfov", "wide", "--pt", "A:1.1,2"], "--hfov"),
            (["line", "--near", "1,2", "--far", "1.1,2", "--range", "100"], "--range"),
            (["intersect", "--align1", "1,2", "--sight2", "1,3@0"], "--align1"),
            (["intersect", "--sight1", "1,2", "--sight2", "1,3@0"], "--sight1"),
            (["intersect", "--sight1", "1,2@north", "--sight2", "1,3@0"], "--sight1"),
        ]
        for argv, opt in cases:
            with self.subTest(argv=" ".join(argv)):
                err = io.StringIO()
                with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
                    _cli(*argv)
                self.assertEqual(cm.exception.code, 2, err.getvalue())
                self.assertIn(opt, err.getvalue())

    def test_valid_forms_still_work(self):
        self.assertIn("P1", _cli("frame", "--at", "1,2", "--heading", "0", "--width", "100", "--hfov", "12:70", "--pt", "A:1.1,2"))
        self.assertTrue(_cli("line", "--near", "1,2", "--far", "1.1,2", "--range", "0:500"))
        self.assertIn("point", _cli("intersect", "--sight1", "1,2.01@90", "--sight2", "1.01,2@0"))


if __name__ == "__main__":
    unittest.main()
