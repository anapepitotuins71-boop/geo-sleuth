# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy", "tzdata"]
# ///
"""Extreme geometries and time conventions. Offline."""
import contextlib
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
import numpy as np
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import _timeclues
import board
import pose
import gazetteer
import geo
import osm
import terrain
import sun
import tiles


class Wrap(unittest.TestCase):
    def test_grid_and_cost(self):
        for lat in (0, 45, 75, -65):
            box = [lat, 179.99, lat + .01, -179.99]
            ref = [lat, -.01, lat + .01, .01]
            expected = gazetteer.cost(ref, 17, 320, 5)
            cost = gazetteer.cost(box, 17, 320, 5)
            cells = tiles.grid_points(",".join(map(str, box)), 17, 320, None)
            self.assertTrue(all(179.98 < abs(lon) <= 180 for _, lon in cells.values()), cells)
            self.assertTrue(any(lon < 0 for _, lon in cells.values()))
            self.assertTrue(any(lon > 0 for _, lon in cells.values()))
            self.assertEqual(len(cells), expected["cells"])
            for name in ("cells", "pages", "km2"):
                self.assertEqual(cost[name], expected[name])

    def test_relation_crossing(self):
        element = dict(type="relation", id=10, bounds=dict(minlat=0, maxlat=.01, minlon=179.99, maxlon=-179.99))
        row, = gazetteer._rel_rows({"elements": [element]})
        self.assertAlmostEqual(abs(row["center"][1]), 180)
        self.assertEqual(row["bbox_km2"], 2.5)

    def test_seat_near_date_line(self):
        seat = dict(type="node", id=1, lat=.5, lon=179.999, tags=dict(place="city", population="20000"))
        parent = dict(name="Test", osm_id=2, bbox=[0, 179, 1, -179], bbox_km2=24600)
        for west in ([], [179.994, 179.996, -179.999]):
            boxes = [dict(bounds=dict(minlat=.49, minlon=w, maxlat=.51, maxlon=w+.0007)) for w in west]
            with self.subTest(west=west), patch.object(gazetteer, "find_relation", return_value=[parent]), \
                    patch.object(osm, "run", side_effect=[{"elements": boxes}, {"elements": [seat]}]):
                result = gazetteer.urban("Test", None, Path("."), None)
                s, w, n, e = result["urban_bbox"]
                self.assertGreater(w, 179.9)
                self.assertLess(e, -179.9)
                self.assertGreater(result["urban_bbox_km2"], 0)
                self.assertLess(result["urban_bbox_km2"], 20)
                if west:
                    self.assertEqual(result["blocks"], 1)

    def test_reversed_local_box(self):
        for bbox in ("1,3,1.01,2.99", "2,3,1.99,3.01", "89,3,89.01,3.01"):
            with self.subTest(bbox=bbox), self.assertRaises((ValueError, SystemExit)):
                tiles.grid_points(bbox, 4, 256, None)

    def test_mosaic_crosses_both_ways(self):
        for x0, lon, x in [(6, -179.99, 512), (-1, 179.99, 256)]:
            with self.subTest(lon=lon), tempfile.TemporaryDirectory() as d:
                p = Path(d)/"map.jpg"
                p.with_suffix(".json").write_text(json.dumps(dict(zoom=3, origin_tile=[x0, 3], size=[768, 768])))
                m = tiles.Mosaic(p)
                u, v = m.to_px(0, lon)
                self.assertAlmostEqual(u, x, delta=.06)
                self.assertAlmostEqual(m.to_ll(x + (.05 if lon < 0 else -.05), v)[1], lon, delta=.002)
                self.assertAlmostEqual(m.to_ll(u, v)[1], lon, places=7)

    def test_sheet_wrap(self):
        seen = []
        def get(url, path, proxy):
            seen.append(int(path.stem.split("_")[2]))
            Image.new("RGB", (256, 256), "red").save(path)
            return True
        with tempfile.TemporaryDirectory() as d, patch.object(tiles, "_get", get):
            tiles.sheet({"x": [0, 179.99]}, 3, 240, 1, Path(d)/"x.jpg", "google", None, Path(d))
        self.assertEqual(set(seen), {7, 0})

    def test_long_sight_lines(self):
        target = (75, 179.5)
        points = [geo.dest(target, heading, 600000) for heading in (15, 110)]
        hit = geo.intersect_rays(*[(p, geo.bearing(p, target)) for p in points])
        self.assertLess(geo.distance(hit[0], target), .01)
        self.assertAlmostEqual(hit[1], 85, places=5)


class Sampling(unittest.TestCase):
    def setUp(self):
        self.way = dict(type="way", id=1, geometry=[dict(lat=0, lon=x) for x in (179.999, -179.999)])
        self.gj = {"features": [{"geometry": {"type": "LineString", "coordinates": [[179.999, 0], [-179.999, 0]]}}]}

    def test_osm_short_route(self):
        rows = osm._sample([self.way], 50)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(179.998 <= abs(x) <= 180 for y, x in rows), rows)

    def test_osm_cluster_at_date_line(self):
        cluster, = osm._cluster([("a", [0, 179.999], {}), ("b", [0, -179.999], {})], 300)
        self.assertAlmostEqual(abs(cluster["center"][1]), 180)

    def test_osm_along(self):
        a = SimpleNamespace(step=50, area="Test", bbox=None, line="[highway]", proxy=None, cache=None, side="north", offset=15)
        with patch.object(osm, "run", return_value={"elements": [self.way]}), contextlib.redirect_stdout(io.StringIO()):
            rows = osm.cmd_along(a)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(179.998 <= abs(x) <= 180 and 14 < y * 110574 < 16 for y, x in rows.values()), rows)

    def test_step_must_advance(self):
        # The old loops did not terminate. Interrupt after 12 calls, even on regression.
        for mode, step in (("route", "0"), ("along", "-1"), ("route", "nan")):
            args = ["osm", mode, "--bbox", "0,0,1,1", "--step", step]
            if mode == "along":
                args.extend(["--line", "[highway]"])
            with self.subTest(mode=mode, step=step), patch.object(sys, "argv", args), \
                    patch.object(osm, "run", return_value={"elements": [self.way]}) as request, \
                    patch.object(osm, "round", side_effect=[1]*12+[AssertionError("non-advancing loop")], create=True), \
                    contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    osm.main()
                self.assertNotEqual(exc.exception.code, 0)
                request.assert_not_called()

    def test_terrain_short_route(self):
        pts = terrain._line_points(self.gj, 50, [], None)
        self.assertEqual(len(pts), 4)
        self.assertTrue(all(179.998 <= abs(x) <= 180 for y, x, _ in pts), pts)

    def test_dem_does_not_extrapolate(self):
        for cls, missing in ((terrain.DEM, np.nan), (terrain._Mosaic, terrain._Mosaic.MISSING)):
            dem = cls.__new__(cls)
            dem.z, dem.tx0, dem.ty0 = 4, 15, 7
            dem.h = np.tile(np.arange(512, dtype=np.float32), (512, 1))
            p = geo.px2ll(4, 40.5, 2048.5)
            with self.subTest(cls=cls):
                values = dem.sample(np.array([p[0], 0]), np.array([p[1], 0]))
                self.assertAlmostEqual(values[0], 296)
                np.testing.assert_equal(values[1], missing)

    def test_xyz_fetch_wrap(self):
        def fake(z, x, y, cache, proxy):
            return x
        with patch.object(terrain, "_fetch", fake):
            result = dict(terrain._fetch_all([(-1, 0), (16, 0)], 4, Path("."), None, 1))
        self.assertEqual(result, {(-1, 0): 15, (16, 0): 0})

    def test_unsupported_terrain_box_rejected(self):
        with patch.object(sys, "argv", ["terrain", "scan", "--bbox", "-1,179,1,-179", "--lines", "unread", "--out", "unused"]), \
                patch.object(Path, "read_text", side_effect=AssertionError("box was silently reversed")):
            with self.assertRaisesRegex(SystemExit, "split"):
                terrain.main()


class BoardAndPose(unittest.TestCase):
    def test_board_crossing_extent(self):
        box = [0, 179.99, .01, -179.99]
        c = dict(bbox=box)
        self.assertAlmostEqual(abs(board._center_of(c)[1]), 180)
        self.assertTrue(board._inside(c, .005, -179.995))
        self.assertFalse(board._inside(c, .005, 0))
        self.assertAlmostEqual(board._bbox_km2(box), 2.462, delta=.01)
        self.assertEqual(board._pages(box, 17, 320, 5), gazetteer.cost(box, 17, 320, 5)["pages"])

    def test_coverage_cannot_exclude_other_hemisphere(self):
        c = dict(bbox=[0, 179.99, .001, -179.99])
        self.assertEqual(board._covers_ratio(c, [(0, -.01), (0, .01)])[0], 0)
        self.assertGreater(board._covers_ratio(c, [(0, 179.99), (.001, -179.99)])[0], .99)
        other = dict(bbox=[0, -.01, .001, .01])
        self.assertEqual(board._covers_ratio(other, [(0, 179.99), (.001, -179.99)])[0], 0)

    def test_import_date_line(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"pts.json"
            p.write_text(json.dumps({"type":"FeatureCollection","features":[
                {"geometry":{"type":"LineString","coordinates":[[179.99,0],[-179.99,.01]]}}]}))
            (_, v), = board._read_from(p, 100)
            self.assertAlmostEqual(abs(v["center"][1]), 180)
            self.assertGreater(v["bbox"][1], v["bbox"][3])
            bb = board._bbox_around(0, 179.9999, 100)
            self.assertTrue(-180 <= bb[3] < -179)

    @staticmethod
    def spec():
        kx, ky = pose._frame(40)
        pts = np.array([[-60,220,0],[40,260,25],[90,180,5],[-20,140,15],[10,320,40],[-90,300,8]],float)
        uv, _ = pose.project([0,0,12,0,0,8,800],pts,1000,750)
        return dict(image_size=[1000,750], fix=["hfov","roll"], init=dict(at=[40,-3], height=12,
            roll=8, hfov=float(np.degrees(2*np.arctan(500/800)))),
            points=[dict(name=str(i),ll=[40+n/ky,-3+e/kx],h=h,px=xy.tolist()) for i,((e,n,h),xy) in enumerate(zip(pts,uv))])

    def test_nonzero_fixed_roll(self):
        spec = self.spec()
        for result in (pose.solve(spec, 0, 1), pose.check(spec, {"exact": [40,-3]}, 2)["exact"]):
            with self.subTest(result=result["roll"]):
                self.assertEqual(result["roll"], 8)
                self.assertLess(result["rms_px"], .01)

    def test_duplicate_names_do_not_overwrite_diagnostics(self):
        spec = self.spec()
        spec["points"][1]["name"] = "0"
        for fn, args in [(pose.solve, (0,1)), (pose.check, ({"exact":[40,-3]},2))]:
            with self.subTest(fn=fn.__name__), self.assertRaisesRegex(SystemExit, "unique"):
                fn(spec,*args)

    def test_no_robust_exclusion_without_redundancy(self):
        spec = self.spec()
        spec["points"] = spec["points"][:2]
        result = pose.check(spec, {"exact": [40, -3], "other": [40.0008, -3.0005]}, 2)
        row = result["other"]
        self.assertGreater(row["delta_chi2"], 9)
        self.assertIsNone(row["robust_delta_chi2"], row)
        self.assertIn("redundancy", row["warning"])

    def test_invalid_candidate_does_not_get_a_robust_score(self):
        spec = self.spec()
        pt = spec["points"][0]
        bad = [*pt["ll"], pt["h"]]
        result = pose.check(spec, {"exact": [40, -3], "at_control": bad}, 2)
        self.assertLess(result["exact"]["rms_px"], .01)
        self.assertIsNone(result["at_control"]["robust_delta_chi2"], result["at_control"])
        self.assertIn("warning", result["at_control"])
        json.dumps(result, allow_nan=False)

    def test_noise_requires_physical_units(self):
        spec = self.spec()
        with self.assertRaises((ValueError, SystemExit)):
            pose.solve(spec, 0, 1, pt_sigma=-5)
        with self.assertRaises((ValueError, SystemExit)):
            pose.check(spec, {"a": [40,-3]}, float("nan"))

    def test_check_discloses_shared_control_bias(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            spec = self.spec()
            for pt in spec["points"]:
                pt["ll"][1] += 30 / pose._frame(40)[0]
            (root / "spec.json").write_text(json.dumps(spec))
            (root / "c.json").write_text(json.dumps({"true": [40, -3], "shifted": [40, -3+30/pose._frame(40)[0]]}))
            args = ["pose.py", "check", str(root / "spec.json"), "--cands", str(root / "c.json"), "--save", str(root / "result.json")]
            with patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()) as out:
                pose.main()
            result = json.loads((root / "result.json").read_text())
            self.assertGreater(result["true"]["robust_delta_chi2"], 9)
            self.assertLess(result["shifted"]["rms_px"], .01)
            self.assertIn("shared", out.getvalue().lower())

    def test_swapped_controls_warning_in_saved_solution(self):
        spec = self.spec()
        a,b = spec["points"][:2]
        a["px"],b["px"] = b["px"],a["px"]
        result = pose.solve(spec,0,1)
        self.assertGreater(result["rms_px"], 15)
        self.assertIn("radius", result.get("warning", ""))


def solar(*args):
    with patch.object(sys, "argv", ["sun", *args]), contextlib.redirect_stdout(io.StringIO()) as output:
        sun.main()
        return output.getvalue()


class Clock(unittest.TestCase):
    def test_compass_offsets_and_seconds(self):
        for t in ("2026-03-20T14:00:00+02:00", "2026-03-20T12:00:00+00:00",
                  "2026-03-20T12:00:51+00:00", "2026-03-20T12:00Z"):
            with self.subTest(t=t):
                expected = sun.sun_position(40, -3, sun._to_utc(t.replace("Z", "+00:00"), None))[0]
                out = solar("compass", "--at", "40,-3", "--time", t, "--width", "900", "--sun-x", "450")
                self.assertIn(f"sun azimuth {expected:.1f}°", out)

    def test_zenith_compass_abstains(self):
        utc = datetime(2026, 6, 20, 12, tzinfo=timezone.utc)
        lat, lon = sun.subsolar_point(utc)
        args = ["--at", f"{lat},{lon}", "--time", utc.isoformat()]
        result = solar("compass", *args, "--width", "900", "--sun-x", "450")
        self.assertNotIn("camera heading about", result)
        self.assertIn("zenith", result.lower())

    def test_near_zenith_direction_methods(self):
        utc = datetime(2026, 6, 20, 12, tzinfo=timezone.utc)
        lat, lon = sun.subsolar_point(utc)
        args = ["--at", f"{lat},{lon}", "--time", "2026-06-20T12:00:01"]
        for cmd, extra in (("facing", ["--lit", "left"]), ("reflect", ["--water"])):
            with self.subTest(cmd=cmd):
                result = solar(cmd, *args, *extra)
                self.assertIn("zenith", result.lower())
                self.assertNotIn("camera heading", result)
        self.assertIsNone(_timeclues.sun_table(lat, lon, utc.date(), 0, [12])[0]["shadow_bearing"])

    def test_shadow_bearings(self):
        utc = datetime(2026, 6, 20, 12, tzinfo=timezone.utc)
        for lat, lon in (sun.subsolar_point(utc), (0, 180), (40, -3)):
            with self.subTest(lat=lat):
                data = json.loads(solar("pos", "--at", f"{lat},{lon}", "--time", utc.isoformat()))
                info = _timeclues.sun_check(lat, lon, utc)
                if lat == 40:
                    self.assertAlmostEqual(data["shadow_bearing"], (data["sun_azimuth"]+180)%360, delta=.06)
                else:
                    self.assertIsNone(data["shadow_bearing"])
                    self.assertIsNone(info.get("shadow_bearing"))
                    if lat != 0:
                        self.assertIsNone(data["sun_azimuth"])
                        self.assertIsNone(info["sun_azimuth"])

    def test_overlay_tracks_a_local_day(self):
        for stamp, zone, count, start in (("2026-03-29T12:00", "Europe/Madrid", 138, "2026-03-28T23:00"),
                                          ("2026-10-25T12:00", "Europe/Madrid", 150, "2026-10-24T22:00"),
                                          ("2026-01-01T04:30:00+09:00", None, 144, "2025-12-31T15:00")):
            with self.subTest(stamp=stamp), tempfile.TemporaryDirectory() as d:
                path = Path(d)/"input.jpg"
                Image.new("RGB", (480, 320)).save(path)
                with patch.object(sun, "sun_position", wraps=sun.sun_position) as pos:
                    solar("overlay", "--image", str(path), "--at", "40,-3", "--heading", "170", "--hfov", "80",
                          "--time", stamp, "--out", str(Path(d)/"out.jpg"), *(["--tz", zone] if zone else []))
                calls = [c.args[2] for c in pos.call_args_list]
                self.assertEqual(calls[0], datetime.fromisoformat(start).replace(tzinfo=timezone.utc))
                self.assertEqual(len(calls[:-1]), count)
                self.assertEqual(calls[-1], sun._to_utc(stamp, zone))

    def test_pos_timestamp_not_truncated(self):
        data = json.loads(solar("pos", "--at", "40,-3", "--time", "2026-03-20T12:00:51.5+00:00"))
        self.assertEqual(datetime.fromisoformat(data["utc"]).second, 51)
        self.assertEqual(datetime.fromisoformat(data["utc"]).microsecond, 500000)


if __name__ == "__main__":
    unittest.main()
