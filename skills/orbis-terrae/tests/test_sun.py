#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["tzdata"]
# ///
"""Offline sun.py regressions. Run: uv run skills/orbis-terrae/tests/test_sun.py"""
from __future__ import annotations

import argparse
import contextlib
import io
from pathlib import Path
import re
import sys
import unittest
import unittest.mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sun


def _compass(**kw) -> str:
    a = dict(at=(64.84, -147.72), tz="America/Anchorage", dates="2024-12-10:2024-12-20", time=None, step_days=3,
             elev=None, elev_max=12.0, sun_x=2000.0, width=4000.0, hfov="60:60", x=None)
    a.update(kw)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sun.cmd_compass(argparse.Namespace(**a))
    return buf.getvalue()


def _group(out: str, name: str) -> tuple[float, float]:
    m = re.search(name + r"[^:]*: sun azimuth ([\d.]+)°–([\d.]+)°", out)
    return float(m.group(1)), float(m.group(2))


class CompassGroups(unittest.TestCase):
    def test_groups_split_at_solar_noon_not_clock_noon(self):
        # Fairbanks in December: solar noon is about 12:45 local, so the sun is still east of south after 12:00
        out = _compass()
        self.assertLessEqual(_group(out, "morning")[1], 180)
        self.assertGreaterEqual(_group(out, "evening")[0], 180)

    def test_far_west_of_time_zone_meridian(self):
        # Kashgar on Beijing time: a late-morning sun at 12:30 is still south-east
        out = _compass(at=(39.47, 75.99), tz="Asia/Shanghai", elev="5:20")
        self.assertLessEqual(_group(out, "morning")[1], 180)
        self.assertGreaterEqual(_group(out, "evening")[0], 180)


class CompassAcrossNorth(unittest.TestCase):
    """A range that crosses north is printed clockwise (358°–1°), not as its complement (0°–360°)."""

    @staticmethod
    def _span(lo: float, hi: float) -> float:
        return (hi - lo) % 360

    def test_sun_azimuth_range_crossing_north(self):
        # Sydney at noon in June–July: the sun sits just either side of due north
        out = _compass(at=(-33.87, 151.21), tz="Australia/Sydney", dates="2024-06-01:2024-07-30", time="12:00",
                       hfov="60:70")
        lo, hi = _group(out, "12:00")
        self.assertLess(self._span(lo, hi), 10, out)
        self.assertGreater(lo, hi, out)

    def test_camera_heading_range_crossing_north(self):
        # Fairbanks in June: the morning sun is north-east, so the camera can face just west of north
        out = _compass(dates="2024-06-15:2024-06-25", sun_x=3000.0, hfov="60:70")
        m = re.search(r"morning[^\n]*camera heading about (\d+)°–(\d+)°", out)
        lo, hi = float(m.group(1)), float(m.group(2))
        self.assertLess(self._span(lo, hi), 90, out)
        self.assertGreater(lo, hi, out)


class StreetHalves(unittest.TestCase):
    def test_morning_label_follows_the_sun_side(self):
        a = argparse.Namespace(at=(39.47, 75.99), tz="Asia/Shanghai", date="2024-06-21", shadow_rel=90.0, both=False,
                               elev=None, ratio=None, tol=3.0, step_min=10)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sun.cmd_street(a)
        rows = re.findall(r"^\d\d:\d\d (morning|afternoon)  sun\s+([\d.]+)°", buf.getvalue(), re.M)
        self.assertTrue(rows)
        for half, az in rows:
            self.assertEqual(half, "morning" if float(az) < 180 else "afternoon", (half, az))


class ExifTimeInput(unittest.TestCase):
    def test_exif_datetime_with_colons_in_the_date_is_accepted(self):
        # exif.py prints DateTimeOriginal as "2024:06:06 15:39:00"; its docstring says it can be fed to sun.py
        self.assertEqual(sun._to_utc("2024:06:06 15:39:00", "Asia/Shanghai"), sun._to_utc("2024-06-06T15:39:00", "Asia/Shanghai"))
        self.assertEqual(sun._to_utc("2024:06:06 15:39:00", None), sun._to_utc("2024-06-06 15:39:00", None))

    def test_iso_forms_are_unchanged(self):
        self.assertEqual(sun._to_utc("2024-06-06T15:39+08:00", None).hour, 7)


class SolarCorrections(unittest.TestCase):
    def test_equation_of_time_seasonal_extrema(self):
        # Independent approximate almanac values, in minutes, apparent minus mean.
        for day, expected in (("2024-02-11", -14.2), ("2024-11-03", 16.5)):
            self.assertAlmostEqual(sun.equation_of_time(sun._to_utc(day + "T12:00", None)), expected, delta=0.3)

    def test_noaa_refraction_reference_values(self):
        for elevation, expected in ((0, 0.48194), (5, 0.15962), (45, 0.01612), (86, 0)):
            self.assertAlmostEqual(sun.atmospheric_refraction(elevation), expected, delta=0.00002)
        for bad in (float("nan"), float("inf"), -91, 91):
            with self.assertRaises(ValueError):
                sun.atmospheric_refraction(bad)

    def test_offset_datetime_is_the_same_instant(self):
        from datetime import datetime
        a = datetime.fromisoformat("2024-06-21T12:00+02:00")
        b = datetime.fromisoformat("2024-06-21T10:00+00:00")
        self.assertEqual(sun.sun_position(40, -3, a), sun.sun_position(40, -3, b))
        self.assertEqual(sun.subsolar_point(a), sun.subsolar_point(b))
        self.assertEqual(sun.equation_of_time(a), sun.equation_of_time(b))
        with self.assertRaises(ValueError):
            sun.sun_position(40, -3, a.replace(tzinfo=None))

    def test_refraction_changes_elevation_only(self):
        t = sun._to_utc("2024-03-20T08:00", None)
        az, h = sun.sun_position(40, 0, t, refraction=False)
        apparent_az, apparent_h = sun.sun_position(40, 0, t)
        self.assertEqual(az, apparent_az)
        self.assertAlmostEqual(apparent_h - h, sun.atmospheric_refraction(h))


class SolarGeometry(unittest.TestCase):
    def test_equinox_noon_elevation_is_90_minus_latitude(self):
        from datetime import datetime, timedelta, timezone
        t0 = datetime(2024, 3, 20, 10, 0, tzinfo=timezone.utc)
        for lat in (0.0, 23.4, 40.0, -35.0, 60.0):
            az, el = max((sun.sun_position(lat, 0.0, t0 + timedelta(minutes=i), refraction=False) for i in range(240)),
                         key=lambda t: t[1])
            self.assertAlmostEqual(el, 90 - abs(lat), delta=0.6, msg=lat)
            if lat > 1:
                self.assertAlmostEqual(az, 180, delta=1.0)
            elif lat < -1:
                self.assertLess(min(az, 360 - az), 1.0)

    def test_sun_is_overhead_at_the_subsolar_point(self):
        from datetime import datetime, timezone
        t = datetime(2024, 6, 21, 3, 17, tzinfo=timezone.utc)
        lat, lon = sun.subsolar_point(t)
        self.assertGreater(sun.sun_position(lat, lon, t, refraction=False)[1], 89.9)

    def test_zero_shadow_ratio_means_overhead_sun(self):
        self.assertEqual(sun.elev_from_ratio(0), 90.0)


class LocateTimeTolerance(unittest.TestCase):
    def test_short_tolerance_reaches_its_ends(self):
        from datetime import datetime, timedelta, timezone
        t0 = datetime(2024, 6, 1, 8, 0, tzinfo=timezone.utc)
        ts = sun._tol_times(t0, 3)
        self.assertEqual((min(ts), max(ts)), (t0 - timedelta(minutes=3), t0 + timedelta(minutes=3)))
        ts = sun._tol_times(t0, 12)
        self.assertEqual((min(ts), max(ts)), (t0 - timedelta(minutes=12), t0 + timedelta(minutes=12)))
        self.assertLessEqual(max(b - a for a, b in zip(ts, ts[1:])), timedelta(minutes=5))
        self.assertEqual(sun._tol_times(t0, 0), [t0])


class NegativeValueCli(unittest.TestCase):
    def test_negative_elevation_range(self):
        argv = ["sun.py", "compass", "--at", "-33.9,151.2", "--tz", "Australia/Sydney", "--dates", "2024-06-01:2024-06-03",
                "--sun-x", "100", "--width", "1000", "--elev", "-2:5"]
        buf = io.StringIO()
        with unittest.mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
            sun.main()
        self.assertIn("sun azimuth", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
