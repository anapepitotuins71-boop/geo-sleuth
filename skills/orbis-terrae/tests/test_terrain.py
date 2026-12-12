#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
"""Offline terrain.py fit regressions on synthetic terrain. Run: uv run skills/orbis-terrae/tests/test_terrain.py"""
from __future__ import annotations

import contextlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import terrain

LAT0, LON0 = 38.0, 106.0
W, H, HROW = 2000, 1125, 600.0


class FakeDEM:
    """Flat plain; a low near range 6 km west that ends 1 km north of the camera; a high far range 20 km west."""

    def __init__(self, *a, **k):
        pass

    def sample(self, lat, lon):
        y = (np.asarray(lat) - LAT0) * 110540
        x = (np.asarray(lon) - LON0) * 111320 * math.cos(math.radians(LAT0))
        crest = 1500 + 500 * np.sin(y / 2500) + 300 * np.cos(y / 1300)
        far = crest * np.exp(-((x + 20000) / 2500) ** 2)
        near = (350 + 120 * np.sin(y / 700)) * np.exp(-((x + 6000) / 400) ** 2) * (y < 1000) * (y > -4000)
        return np.maximum(far, near)


def synth_ridge(path: Path, f35: float, heading: float, two_layer: bool) -> None:
    """Project the fake terrain through a pinhole at f35 / heading, write ridge.json with an assumed 26 mm focal."""
    f = f35 / 43.2666 * math.hypot(W, H)
    xs = np.arange(40, W - 40, 80, dtype=float)
    az = (heading + np.degrees(np.arctan((xs - W / 2) / f))) % 360
    ang, dist = terrain.cast(FakeDEM(), (LAT0, LON0), 1.6, az, 30000, near=150, n=600)
    row = lambda a: HROW - f * np.tan(np.radians(a))
    far = row(ang.max(axis=1))
    near_ang = ang[:, dist <= 9000].max(axis=1)
    near = row(near_ang)
    ridge = {"photo": "", "image_size": [W, H], "cx": W / 2, "ridge": [[int(x), int(round(y))] for x, y in zip(xs, far)],
             "flat": None, "hrow": HROW, "f0": 26 / 43.2666 * math.hypot(W, H), "f0_source": "assumed", "f35_equiv": 26.0,
             "near": [], "near_clear": []}
    if two_layer:
        stand = near_ang > 0.3                                       # columns where the near range stands up
        ridge["near"] = [[int(x), int(round(y))] for x, y, s in zip(xs, near, stand) if s]
        clear = xs[~stand & (xs > W / 2)]
        ridge["near_clear"] = [[int(clear.min()), int(clear.max()), float(row(0.25))]]
    path.write_text(json.dumps(ridge))


def fit(ridge: Path, out: Path, *extra: str, dem=None) -> tuple[dict, str]:
    argv = ["terrain.py", "fit", "--at", f"{LAT0},{LON0}", "--radius", "0", "--ridge", str(ridge), "--out", str(out),
            "--range", "30000", "--min-peak", "2", "--nsamp", "400", *extra]
    err = io.StringIO()
    with patch.object(terrain, "DEM", dem or FakeDEM), patch.object(sys, "argv", argv), contextlib.redirect_stderr(err):
        terrain.main()
    return json.loads(out.read_text(encoding="utf-8")), err.getvalue()


class FocalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_separation_and_consensus_before_keep(self):
        rows = [dict(hit=i, rms_px=px, total=px/10, cam=[41.826,-1.723+i*.01], H=h, f=1200+i)
                for i,px,h in [(0,1,359),(1,3,2),(2,10,40)]]
        report = terrain.fit_summary(rows,3,.3)
        self.assertFalse(report["discriminating"])
        self.assertEqual(report["clusters_within_margin"],2)
        c = report["consensus"]
        self.assertEqual(c["members"],rows[:2])
        self.assertEqual(c["heading_arc_deg"],[359,2])
        self.assertGreater(c["radius90_m"],400)
        self.assertEqual(c["focal_px"],[1200,1201])
        self.assertTrue(terrain.fit_summary(rows,1,.1)["discriminating"])
        self.assertFalse(terrain.fit_summary(rows[:1],1,.1)["discriminating"])

    def test_sparse_free_focal_and_nearby_hill(self):
        synth_ridge(self.d/"ridge.json",26,270,False)
        ridge=json.loads((self.d/"ridge.json").read_text())
        ridge["ridge"]=ridge["ridge"][::3]
        (self.d/"ridge.json").write_text(json.dumps(ridge))
        stdout=io.StringIO()
        with contextlib.redirect_stdout(stdout):
            result,_=fit(self.d/"ridge.json",self.d/"fit.json","--keep","0")
            terrain.nearby_warning(np.array([[2,1,-1.0]]), np.array([69,180,1200]))
        self.assertIn("free focal",stdout.getvalue())
        self.assertIn("SKYLINE CANNOT SEPARATE",stdout.getvalue())
        self.assertIn("terrain at 69 m",stdout.getvalue())
        self.assertTrue(result["consensus"]["members"])
        self.assertFalse(result["cams"])

    def test_view_hill_lift_through_cli(self):
        class Hill(FakeDEM):
            def sample(self, lat, lon):
                # Raised rim 70 m south of a hilltop platform, then open ground.
                metres = (41.826 - np.asarray(lat)) * 110540
                return 730 + 8*np.exp(-((metres-70)/15)**2)

        argv = ["terrain.py","view","--at","41.826,-1.723","--heading","180","--hfov","25",
                "--range","2000","--width","100","--out",str(self.d/"view.png")]
        for lift, expected in [(0,True),(25,False)]:
            out=io.StringIO()
            with patch.object(terrain,"DEM",Hill), patch.object(sys,"argv",argv+["--lift",str(lift)]), contextlib.redirect_stdout(out):
                terrain.main()
            self.assertEqual("WARNING: camera is below nearby DEM cells" in out.getvalue(),expected)
            self.assertTrue((self.d/"view.png").exists())

    def test_assumed_focal_searches_wide_and_finds_telephoto(self):
        synth_ridge(self.d / "r.json", 60, 270, two_layer=False)
        res, _ = fit(self.d / "r.json", self.d / "f.json")
        best = res["cams"][0]
        self.assertGreater(len(res["params"]["f35_ladder"]), 10)
        self.assertLess(abs(math.log(best["f35"] / 60)), math.log(1.2))
        self.assertLess(abs((best["H"] - 270 + 180) % 360 - 180), 1.0)
        self.assertIsNone(res["focal_edge"])

    def test_main_camera_only_hits_long_edge_and_warns(self):
        synth_ridge(self.d / "r.json", 60, 270, two_layer=False)
        res, err = fit(self.d / "r.json", self.d / "f.json", "--focal-scales", "0.9,1,1.12")
        self.assertEqual(res["focal_edge"]["top1"], "long")
        self.assertIn("--f35-range", err)

    def test_widened_range_clears_the_edge(self):
        synth_ridge(self.d / "r.json", 60, 270, two_layer=False)
        res, _ = fit(self.d / "r.json", self.d / "f.json", "--f35-range", "20:40")
        self.assertEqual(res["focal_edge"]["top1"], "long")
        res, _ = fit(self.d / "r.json", self.d / "f.json", "--f35-range", "24:80")
        self.assertIsNone(res["focal_edge"])

    def test_short_edge_also_suggests_a_longer_ladder(self):
        synth_ridge(self.d / "r.json", 13, 270, two_layer=False)
        res, err = fit(self.d / "r.json", self.d / "f.json", "--f35-range", "16:40")
        self.assertEqual(res["focal_edge"]["top1"], "short")
        self.assertIn("--f35-range 8:27", err)
        self.assertIn("--f35-range 24:40", err)

    def test_short_edge_hint_on_a_narrow_ladder_stays_valid(self):
        synth_ridge(self.d / "r.json", 13, 270, two_layer=False)
        res, err = fit(self.d / "r.json", self.d / "f.json", "--f35-range", "16:18")
        self.assertEqual(res["focal_edge"]["top1"], "short")
        self.assertIn("--f35-range 24:48", err)
        self.assertNotIn("--f35-range 24:18", err)

    def test_two_layer_scores_near_points(self):
        synth_ridge(self.d / "r.json", 60, 270, two_layer=True)
        ridge = json.loads((self.d / "r.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(ridge["near"]), 3)
        res, _ = fit(self.d / "r.json", self.d / "f.json")
        best = res["cams"][0]
        self.assertIn("D1", best)
        self.assertLess(best["rms_near_px"], 6)
        self.assertLess(abs((best["H"] - 270 + 180) % 360 - 180), 1.0)

    def test_perp_line_restricts_heading(self):
        synth_ridge(self.d / "r.json", 60, 270, two_layer=False)
        line = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {},
                "geometry": {"type": "LineString", "coordinates": [[LON0 + 0.003, LAT0 - 0.02], [LON0 + 0.003, LAT0 + 0.02]]}}]}
        (self.d / "l.geojson").write_text(json.dumps(line))
        res, _ = fit(self.d / "r.json", self.d / "f.json", "--perp-line", str(self.d / "l.geojson"), "--perp-tol", "10")
        self.assertLess(abs((res["cams"][0]["H"] - 270 + 180) % 360 - 180), 10.5)
        self.assertEqual(res["cams"][0]["line_brg"], 0.0)

    def _lines(self, parts):
        p = self.d / "l.geojson"
        p.write_text(json.dumps({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {}, "geometry": {"type": "LineString", "coordinates": c}} for c in parts]}))
        return str(p)

    def test_perp_line_distance_ignores_vertex_density(self):
        synth_ridge(self.d / "r.json", 60, 270, two_layer=False)
        lon = LON0 + 0.0005
        a, _ = fit(self.d / "r.json", self.d / "a.json", "--perp-line", self._lines([[[lon, LAT0 - 0.002], [lon, LAT0 + 0.04]]]))
        b, _ = fit(self.d / "r.json", self.d / "b.json", "--perp-line", self._lines([[[lon, LAT0 - 0.002], [lon, LAT0], [lon, LAT0 + 0.04]]]))
        self.assertEqual(a["n_cams"], 1)
        self.assertEqual(b["n_cams"], 1)

    def test_perp_line_picks_nearest_segment_not_nearest_midpoint(self):
        synth_ridge(self.d / "r.json", 60, 270, two_layer=False)
        lon = LON0 + 0.0005
        p = self._lines([[[lon, LAT0 - 0.0001], [lon, LAT0 + 0.005]], [[LON0 - 0.002, LAT0 + 0.001], [LON0 + 0.002, LAT0 + 0.001]]])
        res, _ = fit(self.d / "r.json", self.d / "f.json", "--perp-line", p, "--perp-tol", "10")
        self.assertEqual(res["cams"][0]["line_brg"], 0.0)

    def test_near_dist_within_sight_line_start_is_dropped_not_crash(self):
        synth_ridge(self.d / "r.json", 60, 270, two_layer=True)
        res, err = fit(self.d / "r.json", self.d / "f.json", "--near", "4000")
        self.assertEqual(res["n_cams"], 1)
        self.assertIn("dropped", err)
        with self.assertRaises(SystemExit):
            fit(self.d / "r.json", self.d / "f.json", "--near", "4000", "--near-dist", "3000")

    def test_every_rung_recovers_heading(self):
        for f35 in (13, 20, 26, 40, 90, 135):
            with self.subTest(f35=f35):
                synth_ridge(self.d / "r.json", f35, 270, two_layer=False)
                res, _ = fit(self.d / "r.json", self.d / "f.json")
                self.assertLess(abs((res["cams"][0]["H"] - 270 + 180) % 360 - 180), 2)



class SlopeDEM(FakeDEM):
    """FakeDEM on a hillside: about 90 m of relief within 300 m of the camera, so no point is flat by the default --cam-flat."""

    def sample(self, lat, lon):
        x = (np.asarray(lon) - LON0) * 111320 * math.cos(math.radians(LAT0))
        return super().sample(lat, lon) + 60 * np.tanh(x / 300)


class BumpDEM(FakeDEM):
    """FakeDEM with a 50 m knoll 450 m east of the camera: only the grid points whose flat-test rings reach it fail --cam-flat."""

    def sample(self, lat, lon):
        y = (np.asarray(lat) - LAT0) * 110540
        x = (np.asarray(lon) - LON0) * 111320 * math.cos(math.radians(LAT0))
        return super().sample(lat, lon) + 50 * np.exp(-((x - 450) ** 2 + y ** 2) / 20 ** 2)


class FlatFilterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        synth_ridge(self.d / "r.json", 40, 270, two_layer=False)

    def tearDown(self):
        self.tmp.cleanup()

    def _fit(self, *extra):
        return fit(self.d / "r.json", self.d / "f.json", *extra, dem=SlopeDEM)

    def test_cluster_without_flat_point_scores_its_flattest(self):
        res, err = self._fit("--radius", "300", "--grid", "150")
        self.assertGreater(res["n_cams"], 0)
        self.assertEqual(res["flat_relaxed_clusters"], [0])
        self.assertTrue(all("flat_relaxed" in c for c in res["cams"]))
        self.assertIn("flat_relaxed", err)

    def test_flat_cluster_is_unchanged(self):
        res, _ = fit(self.d / "r.json", self.d / "f.json", "--radius", "300", "--grid", "150")
        self.assertEqual(res["flat_relaxed_clusters"], [])
        self.assertFalse(any("flat_relaxed" in c for c in res["cams"]))

    def test_flat_warning_counts_positions_dropped_later(self):
        # every grid point is then dropped by --min-peak; the warning must compare against all points that reached the flat test
        res, err = fit(self.d / "r.json", self.d / "f.json", "--radius", "300", "--grid", "150", "--min-peak", "89", dem=BumpDEM)
        self.assertEqual(res["n_cams"], 0)
        self.assertGreater(res["n_skipped"]["not_flat"], 0)
        self.assertGreater(res["n_skipped"]["no_peak"], res["n_skipped"]["not_flat"])
        self.assertNotIn("larger --cam-flat", err)

    def test_single_point_keeps_filter_and_warns(self):
        res, err = self._fit()
        self.assertEqual(res["n_cams"], 0)
        self.assertEqual(res["n_skipped"]["not_flat"], 1)
        self.assertIn("larger --cam-flat", err)


class ClusterCoverageTests(unittest.TestCase):
    def test_cluster_records_farthest_member(self):
        hits = [{"lat": LAT0, "lon": LON0, "max_ang": 9.0}, {"lat": LAT0 + 0.02, "lon": LON0, "max_ang": 5.0},
                {"lat": LAT0 + 0.2, "lon": LON0, "max_ang": 4.0}]
        cl = terrain._cluster(hits, 3.5)
        self.assertEqual([c["n"] for c in cl], [2, 1])
        self.assertAlmostEqual(cl[0]["extent_m"], 2224, delta=2)
        self.assertEqual(cl[1]["extent_m"], 0)

    def test_fit_warns_when_cluster_is_wider_than_grid(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            synth_ridge(d / "r.json", 40, 270, two_layer=False)
            (d / "h.json").write_text(json.dumps([{"lat": LAT0, "lon": LON0, "extent_m": 5000}]))
            argv = ["terrain.py", "fit", "--hits", str(d / "h.json"), "--radius", "0", "--ridge", str(d / "r.json"), "--out", str(d / "f.json"),
                    "--range", "30000", "--min-peak", "2"]
            err = io.StringIO()
            with patch.object(terrain, "DEM", FakeDEM), patch.object(sys, "argv", argv), contextlib.redirect_stderr(err):
                terrain.main()
            self.assertIn("spread wider than --radius", err.getvalue())
            self.assertEqual(json.loads((d / "f.json").read_text(encoding="utf-8"))["n_cams"], 1)


class RidgeTests(unittest.TestCase):
    def test_points_and_near_layer_written(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "p.jpg"
            Image.new("RGB", (400, 300), (120, 160, 200)).save(p)
            out = Path(t) / "r.json"
            with patch.object(sys, "argv", ["terrain.py", "ridge", str(p), "--points", "10,100;200,90;390,110",
                                            "--near", "10,140;100,150;180,160", "--near-clear", "250:390@170", "--out", str(out)]), \
                    contextlib.redirect_stdout(io.StringIO()):
                terrain.main()
            r = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(r["ridge_source"], "points")
            self.assertEqual(r["ridge"], [[10, 100], [200, 90], [390, 110]])
            self.assertEqual(len(r["near"]), 3)
            self.assertEqual(r["near_clear"], [[250, 390, 170.0]])


class DemGeometryTests(unittest.TestCase):
    @staticmethod
    def _ramp_dem(z: int = 12, lat: float = 35.0, lon: float = 138.0):
        """A DEM whose cell (row, col) holds col + 1000·row, laid over the tiles around lat, lon without downloading anything."""
        dem = terrain.DEM.__new__(terrain.DEM)
        dem.z = z
        cx, cy = terrain.geo.ll2px(z, lat, lon)
        dem.tx0, dem.ty0 = int(cx // 256) - 1, int(cy // 256) - 1
        rows, cols = np.mgrid[0:768, 0:768]
        dem.h = (cols + 1000.0 * rows).astype(np.float32)
        return dem

    def test_sample_at_a_cell_centre_returns_that_cell(self):
        # Terrarium tiles are pixel-is-area like _Mosaic.sample assumes: cell (r, c) covers [c, c+1) x [r, r+1) and its value
        # belongs at the centre (c+0.5, r+0.5). Interpolating as if values sat on cell corners shifted the whole DEM half a cell.
        dem = self._ramp_dem()
        for r, c in ((300, 300), (401, 517)):
            x, y = dem.tx0 * 256 + c + 0.5, dem.ty0 * 256 + r + 0.5
            lat, lon = terrain.geo.px2ll(dem.z, x, y)
            got = float(dem.sample(np.array([lat]), np.array([lon]))[0])
            self.assertAlmostEqual(got, c + 1000.0 * r, delta=1e-2)

    def test_cast_uses_curvature_and_refraction(self):
        class Flat:
            def sample(self, lat, lon):
                return np.zeros(np.shape(lat))
        ang, dist = terrain.cast(Flat(), (35.0, 138.0), 0.0, np.array([0.0]), 20000, near=1000, n=2)
        drop = 20000 ** 2 / (2 * terrain.R_EARTH) * (1 - terrain.K_REFRACTION)          # ~27 m at 20 km
        self.assertAlmostEqual(float(ang[0, -1]), math.degrees(math.atan2(-drop, 20000)), places=6)

    def test_dest_np_matches_geo_dest(self):
        la, lo = terrain._dest_np(-33.9, 151.2, np.array([237.0]), np.array([25000.0]))
        ref = terrain.geo.dest((-33.9, 151.2), 237.0, 25000)
        self.assertAlmostEqual(float(la[0, 0]), ref[0], places=9)
        self.assertAlmostEqual(float(lo[0, 0]), ref[1], places=9)


if __name__ == "__main__":
    unittest.main()
