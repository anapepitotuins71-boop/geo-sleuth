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
import math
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


class ClockChangeDays(unittest.TestCase):
    """when/street stepped the local wall clock: on a spring-forward day 02:xx and 03:xx were the same instant, on a
    fall-back day one real hour was never scanned (KNOWN_LIMITS §3.5)."""

    def _instants(self, fn, day: str, step: int = 30) -> list:
        seen = []

        def fake(lat, lon, t, *a, **k):
            seen.append(t)
            return 180.0, 45.0
        with unittest.mock.patch.object(sun, "sun_position", fake), contextlib.redirect_stdout(io.StringIO()):
            fn(day, step)
        return seen

    def _scan(self, day, step):
        from datetime import date
        from zoneinfo import ZoneInfo
        sun._scan_day(40.4, -3.7, date.fromisoformat(day), ZoneInfo("Europe/Madrid"), None, 3.0, None, 10.0, step)

    def _street(self, day, step):
        sun.cmd_street(argparse.Namespace(at=(40.4, -3.7), tz="Europe/Madrid", date=day, shadow_rel=90.0, both=False,
                                          elev=None, ratio=None, tol=3.0, step_min=step))

    def test_every_instant_is_scanned_once(self):
        from datetime import timedelta
        for fn in (self._scan, self._street):
            for day, hours in (("2025-03-30", 23), ("2025-10-26", 25), ("2025-06-15", 24)):
                with self.subTest(fn=fn.__name__, day=day):
                    ts = self._instants(fn, day)
                    self.assertEqual(len(ts), len(set(ts)), "the same instant scanned twice")
                    self.assertTrue(all(b - a == timedelta(minutes=30) for a, b in zip(ts, ts[1:])), "an hour skipped or repeated")
                    self.assertEqual(len(ts), hours * 2)

    def test_labels_are_the_real_local_time(self):
        from datetime import date
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Madrid")
        with unittest.mock.patch.object(sun, "sun_position", lambda *a, **k: (180.0, 45.0)):
            (s, e, _, _), = sun._scan_day(40.4, -3.7, date(2025, 3, 30), tz, None, 3.0, None, 10.0, 60)
        self.assertEqual((s.strftime("%H:%M"), e.strftime("%H:%M")), ("00:00", "23:00"))
        self.assertEqual(s.utcoffset().total_seconds(), 3600)
        self.assertEqual(e.utcoffset().total_seconds(), 7200)


class CompassScalarArgs(unittest.TestCase):
    def test_single_hfov_is_a_fixed_field_of_view(self):
        self.assertEqual(_compass(hfov="60"), _compass(hfov="60:60"))

    def test_single_elev_says_it_needs_a_range(self):
        with self.assertRaises(SystemExit) as cm:
            _compass(elev="10")
        self.assertIn("lo:hi", str(cm.exception.code))

    def test_time_with_utc_offset_is_accepted(self):
        out = _compass(at=(40.4, -3.7), tz=None, dates="2025-03-10:2025-03-20", time="2025-03-14T18:30+01:00")
        self.assertIn("camera heading", out)


class ExifTimeInput(unittest.TestCase):
    def test_exif_datetime_with_colons_in_the_date_is_accepted(self):
        # exif.py prints DateTimeOriginal as "2024:06:06 15:39:00"; its docstring says it can be fed to sun.py
        self.assertEqual(sun._to_utc("2024:06:06 15:39:00", "Asia/Shanghai"), sun._to_utc("2024-06-06T15:39:00", "Asia/Shanghai"))
        self.assertEqual(sun._to_utc("2024:06:06 15:39:00", None), sun._to_utc("2024-06-06 15:39:00", None))

    def test_iso_forms_are_unchanged(self):
        self.assertEqual(sun._to_utc("2024-06-06T15:39+08:00", None).hour, 7)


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


class BadInputIsAUsageError(unittest.TestCase):
    """A malformed --dates/--date/--time/--tz/--bbox ended in a traceback (ValueError, ZoneInfoNotFoundError)."""

    def _usage_error(self, *argv: str) -> str:
        err = io.StringIO()
        with unittest.mock.patch.object(sys, "argv", ["sun.py", *argv]), contextlib.redirect_stderr(err), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            sun.main()
        self.assertEqual(cm.exception.code, 2, err.getvalue())
        return err.getvalue()

    def test_each_malformed_value_names_its_option(self):
        cases = [
            (["when", "--at", "40,-3", "--elev", "30", "--dates", "2025-03-01"], "--dates"),
            (["when", "--at", "40,-3", "--elev", "30", "--dates", "2025-13-01:2025-03-02"], "--dates"),
            (["when", "--at", "40,-3", "--elev", "30", "--date", "2025-03-01", "--tz", "Europe/Madird"], "--tz"),
            (["compass", "--at", "40,-3", "--dates", "2025-03-01", "--sun-x", "1", "--width", "10"], "--dates"),
            (["compass", "--at", "40,-3", "--time", "7h40", "--sun-x", "1", "--width", "10"], "--time"),
            (["street", "--at", "40,-3", "--date", "2025/03/01", "--shadow-rel", "90"], "--date"),
            (["facing", "--at", "40,-3", "--time", "25:00", "--lit", "left"], "--time"),
            (["locate", "--time", "2025-03-01T12:00", "--elev", "30", "--bbox", "1,2,3"], "--bbox"),
        ]
        for argv, opt in cases:
            with self.subTest(argv=" ".join(argv)):
                self.assertIn(opt, self._usage_error(*argv))

    def test_valid_forms_still_pass(self):
        argv = ["sun.py", "compass", "--at", "40.4,-3.7", "--time", "18:30", "--dates", "2025-03-10:2025-03-12",
                "--tz", "Europe/Madrid", "--sun-x", "500", "--width", "1000", "--hfov", "70"]
        buf = io.StringIO()
        with unittest.mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
            sun.main()
        self.assertIn("camera heading", buf.getvalue())


class PanelAndGlare(unittest.TestCase):
    def test_panel_hemisphere_follows_the_equator(self):
        self.assertEqual(sun.panel_hemisphere(180.0)[0], "N")
        self.assertEqual(sun.panel_hemisphere(0.0)[0], "S")
        self.assertEqual(sun.panel_hemisphere(90.0)[0], "?")                  # east-west layout says nothing
        self.assertEqual(sun.panel_hemisphere(215.0)[0], "N")

    def test_panel_latitude_band_contains_the_rule(self):
        best, lo, hi = sun.panel_latitude(0.76 * 40 + 3.1)
        self.assertAlmostEqual(best, 40.0, places=6)
        self.assertLess(lo, best)
        self.assertGreater(hi, best)

    def test_facing_mirror_reflects_the_sun_back_at_the_viewer(self):
        # sun straight behind the viewer, mirror facing the viewer: the image appears straight ahead (looking back along the normal)
        self.assertAlmostEqual(sun.glare_bearing(90.0, 90.0), 270.0)
        self.assertAlmostEqual(sun.glare_bearing(250.0, 250.0), 70.0)

    def test_glare_and_wall_normal_invert_each_other(self):
        for n in (10.0, 135.0, 250.0, 330.0):
            seen = sun.glare_bearing(200.0, n)
            self.assertTrue(any(abs((m - n + 180) % 360 - 180) < 1e-9 for m in sun.normal_from_glare(200.0, seen)))

    def test_panel_steeper_than_any_latitude_rule_is_refused(self):
        r = __import__("subprocess").run([sys.executable, str(Path(sun.__file__)), "panel", "--facing", "0", "--tilt", "90"],
                                         capture_output=True, text=True)
        self.assertIn("says nothing about latitude", r.stdout)
        self.assertNotIn("114", r.stdout)

    def test_glare_along_the_sun_azimuth_is_not_a_wall(self):
        sp = __import__("subprocess")
        base = [sys.executable, str(Path(sun.__file__)), "reflect", "--at", "40,0", "--time", "2025-03-20T12:00"]
        from datetime import datetime, timezone
        az, _ = sun.sun_position(40.0, 0.0, datetime(2025, 3, 20, 12, 0, tzinfo=timezone.utc))
        out = sp.run(base + ["--glare-seen", f"{az:.3f}"], capture_output=True, text=True).stdout
        self.assertIn("Degenerate", out)

    def test_overlay_path_starts_at_local_midnight(self):
        import re as _re
        src = Path(sun.__file__).read_text()
        self.assertIn("astimezone(timezone.utc)", src)            # local midnight built from the zone, not from the UTC date

    def test_sun_projection_geometry(self):
        # heading on the sun, level camera: the sun sits at the centre column, f·tan(elevation) above the centre row
        W_, H_ = 1000.0, 800.0
        f = (W_ / 2) / math.tan(math.radians(33))
        x, y, front = sun.project_direction(120.0, 30.0, 120.0, 0.0, W_, H_, 66.0)
        self.assertTrue(front)
        self.assertAlmostEqual(x, W_ / 2, places=6)
        self.assertAlmostEqual(y, H_ / 2 - f * math.tan(math.radians(30)), places=6)
        # 20° to the right of the heading at the horizon: x = cx + f·tan(20°)
        x, y, front = sun.project_direction(140.0, 0.0, 120.0, 0.0, W_, H_, 66.0)
        self.assertAlmostEqual(x, W_ / 2 + f * math.tan(math.radians(20)), places=6)
        self.assertAlmostEqual(y, H_ / 2, places=6)
        # behind the camera is never drawn
        self.assertFalse(sun.project_direction(300.0, 10.0, 120.0, 0.0, W_, H_, 66.0)[2])
        # horizon_row pins the pitch: the level horizon lands on that row
        x, y, front = sun.project_direction(120.0, 0.0, 120.0, 0.0, W_, H_, 66.0, horizon_row=300.0)
        self.assertAlmostEqual(y, 300.0, places=6)


if __name__ == "__main__":
    unittest.main()
