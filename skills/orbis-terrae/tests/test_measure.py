#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif", "numpy", "opencv-python-headless"]
# ///
"""Offline measure.py regressions against closed-form geometry. Run: uv run skills/orbis-terrae/tests/test_measure.py"""
from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import measure

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "measure.py"
W, H, F = 1000, 800, 1000.0


def cam(h=1.6, v0=H / 2, curved=False) -> measure.Cam:
    return measure.Cam(W, H, F, h, v0, curved)


class GroundPlane(unittest.TestCase):
    def test_flat_row_to_distance(self):
        # camera 1.6 m, horizon at the centre row: a point `dy` px below it is at d = h·f/dy
        c = cam()
        for dy in (50, 100, 400):
            g = measure.ground_point(c, W / 2, H / 2 + dy)
            self.assertAlmostEqual(g["dist"], 1.6 * F / dy, delta=1e-6 * g["dist"] + 1e-9)
            self.assertAlmostEqual(g["lateral"], 0.0, places=6)

    def test_horizon_and_above_have_no_ground(self):
        c = cam()
        self.assertFalse(measure.ground_point(c, W / 2, H / 2)["ground"])
        self.assertFalse(measure.ground_point(c, W / 2, 100)["ground"])

    def test_pitched_camera_uses_the_horizon_row_not_the_centre(self):
        # camera looking 10° down: the level horizon is above the centre; depression of a row = angle below that horizon
        pitch = math.radians(-10)
        v0 = H / 2 + F * math.tan(pitch)
        c = cam(v0=v0)
        d = 25.0                                                      # the ground point 25 m ahead is 1.6 m below the eye
        depression = math.atan2(1.6, d)
        v = H / 2 + F * math.tan(depression + pitch)
        self.assertAlmostEqual(measure.ground_point(c, W / 2, v)["dist"], d, delta=1e-6 * d)

    def test_sideways_offset(self):
        c = cam()
        g = measure.ground_point(c, W / 2 + 200, H / 2 + 100)
        self.assertGreater(g["lateral"], 0)
        self.assertAlmostEqual(math.hypot(g["forward"], g["lateral"]), g["dist"], places=6)

    def test_curvature_pushes_far_ground_away_and_keeps_near_ones(self):
        flat, curved = cam(curved=False), cam(h=50, curved=True)
        near_row = H / 2 + 400
        self.assertAlmostEqual(measure.ground_point(cam(h=50), W / 2, near_row)["dist"],
                               measure.ground_point(curved, W / 2, near_row)["dist"], delta=0.01)
        # 3 px under the level horizon the sphere has already fallen away (50 m: visible horizon 3.7 px below): no ground at all
        self.assertTrue(measure.ground_point(cam(h=50), W / 2, H / 2 + 3)["ground"])
        self.assertFalse(measure.ground_point(curved, W / 2, H / 2 + 3)["ground"])
        # 10 px under it the flat plane says 5 km; the sphere falls away from the eye, so the same ray lands farther
        far_flat = measure.ground_point(cam(h=50), W / 2, H / 2 + 10)["dist"]
        far_curved = measure.ground_point(curved, W / 2, H / 2 + 10)["dist"]
        self.assertAlmostEqual(far_flat, 5000.0, places=3)
        self.assertGreater(far_curved, far_flat)

    def test_range_roundtrip_through_the_row(self):
        for h in (1.6, 40.0):
            for d in (10.0, 100.0, 1500.0):
                th = measure.theta_of_range(d, h, True)
                if math.isnan(th):
                    continue
                v = H / 2 + F * math.tan(th)
                got = measure.ground_point(cam(h=h, curved=True), W / 2, v)["dist"]
                self.assertAlmostEqual(got, d, delta=1e-3 * d, msg=f"h={h} d={d}")

    def test_uncertainty_grows_toward_the_horizon(self):
        c = cam()
        e = []
        for dy in (300, 100, 20):
            lo, hi = measure.uncertainty(c, W / 2, H / 2 + dy, 2.0, 3.0, 0.1)
            d = measure.ground_point(c, W / 2, H / 2 + dy)["dist"]
            self.assertLessEqual(lo, d)
            self.assertGreaterEqual(hi, d)
            e.append((hi - lo) / d)
        self.assertLess(e[0], e[1])
        self.assertLess(e[1], e[2])


class RollAndHorizonFind(unittest.TestCase):
    def _tilted_horizon(self, roll_deg: float, row: float = 300.0, w: int = 400, h: int = 500) -> np.ndarray:
        yy, xx = np.mgrid[0:h, 0:w]
        line = row + (xx - w / 2) * math.tan(math.radians(roll_deg))
        sky = 200 - 0.05 * yy + np.random.default_rng(1).normal(0, 2, (h, w))
        ground = 60 + 0.03 * yy + np.random.default_rng(2).normal(0, 2, (h, w))
        return np.where(yy < line, sky, ground)

    def test_find_horizon_recovers_row_and_roll(self):
        for roll in (0.0, 2.0, -3.0):
            r = measure.find_horizon(self._tilted_horizon(roll))
            self.assertTrue(r["found"])
            self.assertAlmostEqual(r["row_at_centre_px"], 300.0, delta=2.0)
            self.assertAlmostEqual(r["roll_deg"], roll, delta=0.4)
            self.assertGreater(r["inlier_fraction"], 0.8)

    def test_roll_leaves_the_centre_distance_alone_and_tilts_the_sides(self):
        c0, cr = cam(), measure.Cam(W, H, F, 1.6, H / 2, False, roll=math.radians(5))
        v = H / 2 + 200
        self.assertAlmostEqual(measure.ground_point(c0, W / 2, v)["dist"], measure.ground_point(cr, W / 2, v)["dist"], delta=0.05)
        # a point on the tilted horizon (right end lower by x·tan 5°) is at the horizon, so has no ground distance
        x = W / 2 + 300
        self.assertFalse(measure.ground_point(cr, x, H / 2 + 300 * math.tan(math.radians(5)))["ground"])
        # the same row on the right is nearer the (lower) horizon than on the left, so it is farther away
        row = H / 2 + 200
        self.assertGreater(measure.ground_point(cr, W / 2 + 300, row)["dist"], measure.ground_point(cr, W / 2 - 300, row)["dist"])

    def test_horizon_find_cli(self):
        with tempfile.TemporaryDirectory() as t:
            ph = Path(t) / "h.png"
            Image.fromarray(self._tilted_horizon(1.5, 300.0, 800, 600).astype(np.uint8)).save(ph)
            r = Cli().run_cmd.__func__(self, "horizon-find", "--image", str(ph))
            self.assertAlmostEqual(r["horizon_row"], 300.0, delta=4.0)
            self.assertAlmostEqual(r["roll_deg"], 1.5, delta=0.5)


def _project(P, f, W_, H_, yaw, pitch, roll=0.0, cam_h=1.6):
    """Pinhole projection of a world point (E, N, U) for a camera at the origin height cam_h, looking along `yaw` (deg from +N toward +E),
    pitched up by `pitch`, rolled clockwise by `roll`."""
    E, N, U = P[0], P[1], P[2] - cam_h
    y, p = math.radians(yaw), math.radians(pitch)
    fwd = (math.cos(p) * math.sin(y), math.cos(p) * math.cos(y), math.sin(p))
    right = (math.cos(y), -math.sin(y), 0.0)
    up = (-math.sin(p) * math.sin(y), -math.sin(p) * math.cos(y), math.cos(p))
    d = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
    v = (E, N, U)
    x, yy, z = d(v, right), d(v, up), d(v, fwd)
    u, w = f * x / z, -f * yy / z                              # image offsets from the centre, y down
    r = math.radians(roll)
    return W_ / 2 + u * math.cos(r) - w * math.sin(r), H_ / 2 + u * math.sin(r) + w * math.cos(r)


class VanishingAndBearing(unittest.TestCase):
    def _lines(self, direction, f, yaw, pitch, roll, offsets):
        out = []
        for off in offsets:
            n = (-direction[1], direction[0])                       # sideways offset of each parallel line
            a = (off * n[0] + direction[0] * 5, off * n[1] + direction[1] * 5, 0.0)
            b = (off * n[0] + direction[0] * 60, off * n[1] + direction[1] * 60, 0.0)
            pa, pb = _project(a, f, W, H, yaw, pitch, roll), _project(b, f, W, H, yaw, pitch, roll)
            out.append((*pa, *pb))
        return out

    def test_two_groups_recover_horizon_roll_and_focal(self):
        f, yaw, pitch, roll = 900.0, 30.0, -4.0, 2.0
        road = self._lines((math.sin(math.radians(35)), math.cos(math.radians(35))), f, yaw, pitch, roll, (-3, 3))
        facade = self._lines((math.cos(math.radians(35)), -math.sin(math.radians(35))), f, yaw, pitch, roll, (-4, 8, 20))
        v1, v2 = measure.vanishing_point(road), measure.vanishing_point(facade)
        h = measure.horizon_from_vps(v1["point"], v2["point"], W, H)
        true_row = _project((0, 1e7, 1.6), f, W, H, yaw, pitch, roll)[1]            # a point at the camera height, very far, straight ahead
        self.assertAlmostEqual(h["focal_px"], f, delta=0.01 * f)
        self.assertAlmostEqual(h["roll_deg"], roll, delta=0.1)
        horizon_at_centre = h["row_at_centre"]
        # the horizon line passes through the projection of a far level point (compare on the line, not at the centre column)
        x_far, y_far = _project((0, 1e7, 1.6), f, W, H, yaw, pitch, roll)
        on_line = horizon_at_centre + (x_far - W / 2) * math.tan(math.radians(h["roll_deg"]))
        self.assertAlmostEqual(on_line, y_far, delta=1.0)

    def test_one_group_gives_the_horizon_row(self):
        f = 1000.0
        road = self._lines((0.0, 1.0), f, 0.0, -3.0, 0.0, (-2, 2, 6))
        v = measure.vanishing_point(road)
        # pitched 3° down: the level horizon, where a horizontal road vanishes, is f·tan(3°) above the centre row
        self.assertAlmostEqual(v["point"][1], H / 2 + f * math.tan(math.radians(-3.0)), delta=1.0)

    def test_bearing_cli(self):
        r = Cli().run_cmd.__func__(self, "bearing", "--size", "1000x800", "--hfov", "60", "--heading", "90", "--point", "500,400",
                                   "--point", "1000,400")
        self.assertAlmostEqual(r["points"][0]["bearing_deg"], 90.0, places=2)
        self.assertAlmostEqual(r["points"][1]["relative_azimuth_deg"], 30.0, places=2)         # the frame edge is hfov/2 off the heading

    def test_distance_from_known_width(self):
        # a 10 m wide facade spanning 2·atan(5/50) = 11.4°: 50 m away
        f = (W / 2) / math.tan(math.radians(30))
        half = f * math.tan(math.atan(5 / 50))
        r = Cli().run_cmd.__func__(self, "bearing", "--size", f"{W}x{H}", "--hfov", "60", "--heading", "0", "--point", f"{W/2-half},400",
                                   "--point", f"{W/2+half},400", "--known-width", "10")
        self.assertAlmostEqual(r["distance_from_width"]["distance"]["m"], 50.0, delta=0.6)


class AutoVanishing(unittest.TestCase):
    """detect_vanishing finds the horizon from the straight lines of a street scene (kerbs, plinths, lane marks) without any manual points."""

    def _scene(self, f=900.0, yaw=25.0, pitch=-3.0, roll=0.0):
        from PIL import ImageDraw
        im = Image.new("L", (W, H), 235)
        d = ImageDraw.Draw(im)
        a = math.radians(35)
        along, across = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        lines = []
        for off in (-5, -2, 2, 5, 9):                              # road edges, kerbs, lane marks at ground level
            for z in (0.0, 0.12):
                lines.append([(off * across[0] + along[0] * t, off * across[1] + along[1] * t, z + 1.6 - 1.6) for t in (6, 90)])
        for off, z in ((-9, 0.0), (-9, 3.0), (-9, 6.0), (11, 0.0), (11, 3.0)):  # building plinths and sills parallel to the road
            lines.append([(off * across[0] + along[0] * t, off * across[1] + along[1] * t, z) for t in (4, 90)])
        for off in (-13, -6):                                      # facade lines in the perpendicular direction
            for z in (0.0, 3.0):
                lines.append([(off * across[0] + along[0] * 20 + across[0] * t, off * across[1] + along[1] * 20 + across[1] * t, z) for t in (-4, 6)])
        for (p1, p2) in lines:
            xy = [_project((q[0], q[1], q[2] + 1.6), f, W, H, yaw, pitch, roll) for q in (p1, p2)]
            d.line(xy, fill=20, width=3)
        true_row = _project((np.sin(a) * 1e6, np.cos(a) * 1e6, 1.6), f, W, H, yaw, pitch, roll)[1]
        return np.asarray(im), true_row

    def test_finds_the_horizon_row_within_a_few_pixels(self):
        g, true_row = self._scene()
        r = measure.detect_vanishing(g)
        self.assertTrue(r["found"], r)
        self.assertAlmostEqual(r["row"], true_row, delta=12)

    def test_a_blank_or_curved_scene_finds_nothing(self):
        r = measure.detect_vanishing(np.full((H, W), 128, np.uint8))
        self.assertFalse(r["found"])


class Survey(unittest.TestCase):
    """measure.py survey is the first step of every photo (intake.py runs it before anything else)."""

    def _photo(self, t: str, horizon: bool) -> Path:
        ph = Path(t) / "p.png"
        a = np.full((H, W, 3), 130, np.uint8)
        if horizon:                                  # open horizon: bright sky over dark ground, so horizon-find has a real edge
            a[:H // 2] = (200, 215, 235)
            a[H // 2:] = (70, 90, 60)
        im = Image.fromarray(a)
        if horizon:
            # Independent ground markings meeting at two points on this line.
            from PIL import ImageDraw
            draw = ImageDraw.Draw(im)
            for vx in (-0.3 * W, 1.3 * W):
                for x in (100, 300, 500, 700, 900):
                    draw.line((x, H, 0.45 * x + 0.55 * vx, 0.725 * H), fill=(38, 38, 38), width=3)
        im.save(ph)
        return ph

    def _run(self, t, *argv):
        r = subprocess.run([sys.executable, str(SCRIPT), "survey", "--image", str(self._photo(t, "--no-horizon" not in argv)), *[a for a in argv if a != "--no-horizon"],
                            "--out-dir", str(Path(t) / "m")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        return json.loads((Path(t) / "m" / "survey.json").read_text()), r.stdout

    def test_isolated_transition_is_not_level_evidence(self):
        for row in (240, H // 2):
            with self.subTest(row=row), tempfile.TemporaryDirectory() as t:
                a = np.empty((H, W, 3), np.uint8)
                a[:row] = (200, 215, 235)
                a[row:] = (70, 90, 60)
                ph = Path(t) / "edge.png"
                Image.fromarray(a).save(ph)
                proc = subprocess.run([sys.executable, str(SCRIPT), "survey", "--image", str(ph),
                                       "--source", "phone", "--out-dir", t], capture_output=True, text=True, check=True)
                m = json.loads((Path(t) / "survey.json").read_text())
                self.assertFalse(m["horizon"]["reliable"], m["ground_distances"])
                self.assertEqual(m["ground_distances"], [])
                self.assertIn("no_horizon", m["risks"])
                self.assertIsNone(m["horizon"]["row"])
                self.assertIsNone(m["horizon_distance"])
                self.assertIn("NOT computed", proc.stdout)
                self.assertNotIn("visible horizon from", proc.stdout)
                self.assertNotIn("ground at row", proc.stdout)

    def test_open_horizon_gives_a_table_in_every_unit_and_names_its_assumptions(self):
        with tempfile.TemporaryDirectory() as t:
            m, out = self._run(t, "--source", "phone")
            self.assertTrue(m["horizon"]["reliable"])
            self.assertAlmostEqual(m["horizon"]["row"], H / 2, delta=6)
            self.assertEqual(m["camera_height"]["m"], 1.4)
            self.assertTrue(m["ground_distances"])
            first = m["ground_distances"][-1]                      # the row nearest the camera
            for unit in ("m", "km", "ft", "mi"):
                self.assertIn(unit, first["low"])
            self.assertLess(first["low"]["m"], first["high"]["m"])           # a range, because the focal length is assumed
            self.assertTrue(any("focal length unknown" in a for a in m["assumptions"]))
            self.assertTrue(any("camera height" in a for a in m["assumptions"]))
            self.assertIn("FIRST MEASUREMENTS", out)
            self.assertTrue((Path(t) / "m" / "survey.png").exists())

    def test_distances_shrink_toward_the_camera(self):
        with tempfile.TemporaryDirectory() as t:
            m, _ = self._run(t, "--source", "streetview", "--hfov", "80")
            lows = [g["low"]["m"] for g in m["ground_distances"]]
            self.assertTrue(lows)
            self.assertEqual(lows, sorted(lows, reverse=True))              # rows go from the horizon down: nearer and nearer
            self.assertEqual(len(m["focal"]["hfov_deg"]), 1)                 # a given field of view is one number, not a range
            self.assertFalse(any("focal length unknown" in a for a in m["assumptions"]))

    def test_no_horizon_means_no_invented_distances(self):
        with tempfile.TemporaryDirectory() as t:
            m, out = self._run(t, "--no-horizon")
            self.assertFalse(m["horizon"]["reliable"])
            self.assertEqual(m["ground_distances"], [])
            self.assertTrue(any("NOT computed" in a for a in m["assumptions"]))

    def test_a_given_horizon_row_is_used(self):
        with tempfile.TemporaryDirectory() as t:
            m, _ = self._run(t, "--no-horizon", "--horizon-row", "300", "--height", "2", "--hfov", "70")
            self.assertEqual(m["horizon"]["row"], 300.0)
            self.assertEqual(m["camera_height"]["m"], 2.0)
            self.assertTrue(m["ground_distances"])
            self.assertFalse(any("camera height" in a for a in m["assumptions"]))           # a given height is not an assumption


class Horizon(unittest.TestCase):
    def test_geometric_horizon(self):
        # sqrt(2·R·h): 1.7 m → 4.65 km, no refraction
        self.assertAlmostEqual(measure.horizon_distance(1.7, 0.0) / 1000, 4.65, delta=0.02)
        self.assertAlmostEqual(measure.horizon_distance(100, 0.0) / 1000, 35.7, delta=0.1)

    def test_standard_refraction_extends_it_by_about_8_percent(self):
        ratio = measure.horizon_distance(1.7) / measure.horizon_distance(1.7, 0.0)
        self.assertAlmostEqual(ratio, 1 / math.sqrt(1 - measure.K_REF), places=3)

    def test_dip_matches_ground_range(self):
        c = cam(h=100.0, curved=True)
        arc = c.Re * c.dip                                            # the tangent point, as an arc length on the (effective) sphere
        self.assertAlmostEqual(measure.theta_of_range(arc * (1 - 1e-6), 100.0, True), c.dip, delta=1e-6)
        self.assertTrue(math.isnan(measure.theta_of_range(arc * 1.01, 100.0, True)))        # beyond the horizon
        self.assertAlmostEqual(measure.horizon_distance(100.0) / arc, 1.0, delta=1e-4)


class Units(unittest.TestCase):
    def test_length_parsing(self):
        self.assertAlmostEqual(measure.length("5ft"), 1.524)
        self.assertAlmostEqual(measure.length("2mi"), 3218.688)
        self.assertEqual(measure.length("1.6"), 1.6)
        self.assertEqual(measure.length("20km"), 20000.0)

    def test_units_block(self):
        u = measure.units(1609.344)
        self.assertEqual((u["km"], u["mi"]), (1.6093, 1.0))
        self.assertAlmostEqual(u["ft"], 5280.0, delta=0.1)


class Cli(unittest.TestCase):
    def run_cmd(self, *argv) -> dict:
        with tempfile.TemporaryDirectory() as t:
            out, js = Path(t) / "o.png", Path(t) / "o.json"
            r = subprocess.run([sys.executable, str(SCRIPT), *argv, "--out", str(out), "--json", str(js)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            with Image.open(out) as im:
                self.assertGreater(im.size[0], 100)
            return json.loads(js.read_text())

    def test_camheight_from_stature(self):
        r = self.run_cmd("camheight", "--person-height", "1.60", "--posture", "phone")
        self.assertAlmostEqual(r["camera_height"]["m"], 1.6 * 0.88, places=2)
        self.assertLess(r["low"]["m"], r["camera_height"]["m"])
        self.assertLess(r["camera_height"]["m"], r["high"]["m"])

    def test_camheight_from_object_in_frame(self):
        # 1.8 m object, camera 1.5 m up, horizon row 400: foot at 400+d, top at 400+d-(0.3/1.5)(d)... use projective relation
        h, Ho, v0, vb = 1.5, 1.8, 400.0, 700.0
        vt = vb - (vb - v0) * Ho / h
        r = self.run_cmd("camheight", "--object-height", "1.8", "--top", f"500,{vt}", "--bottom", f"500,{vb}", "--horizon-row", str(v0))
        self.assertAlmostEqual(r["camera_height"]["m"], h, places=2)

    def test_height_ground_plane_is_the_inverse_of_camheight(self):
        h, Ho, v0, vb = 1.5, 1.8, 400.0, 700.0
        vt = vb - (vb - v0) * Ho / h
        r = self.run_cmd("height", "--ground-plane", "--height", str(h), "--horizon-row", str(v0), "--top", f"500,{vt}",
                         "--bottom", f"500,{vb}", "--size", "1000x800")
        self.assertAlmostEqual(r["height"]["m"], Ho, places=2)

    def test_range_and_height_agree(self):
        d = self.run_cmd("range", "--object-height", "1.75", "--px-height", "70", "--focal-px", "1400", "--size", "4000x3000")
        self.assertAlmostEqual(d["distance"]["m"], 35.0, places=1)
        h = self.run_cmd("height", "--distance", "35", "--px-height", "70", "--focal-px", "1400", "--size", "4000x3000")
        self.assertAlmostEqual(h["height"]["m"], 1.75, places=2)

    def test_shadow_height(self):
        r = self.run_cmd("height", "--shadow-m", "10", "--sun-elev", "45")
        self.assertAlmostEqual(r["height"]["m"], 10.0, places=2)

    def test_horizon_cli(self):
        r = self.run_cmd("horizon", "--height", "1.7", "--target-height", "100", "--distance", "20km", "--flat")
        self.assertAlmostEqual(r["horizon_distance"]["km"], 4.65, delta=0.02)
        self.assertGreater(r["hidden_below_horizon"]["m"], 0)

    def test_scale(self):
        r = self.run_cmd("scale", "--size", "1000x800", "--ref", "100,100,300,100", "--ref-m", "5", "--measure", "100,200,500,200")
        self.assertAlmostEqual(r["measurements"][0]["length"]["m"], 10.0, places=2)

    def test_ground_rings_depth_on_a_synthetic_photo(self):
        with tempfile.TemporaryDirectory() as t:
            ph = Path(t) / "p.jpg"
            Image.fromarray(np.full((H, W, 3), 120, np.uint8)).save(ph)
            common = ["--image", str(ph), "--focal-px", str(F), "--height", "1.6", "--horizon-row", "400"]
            g = self.run_cmd("ground", *common, "--point", "500,500")
            self.assertAlmostEqual(g["points"][0]["distance"]["m"], 1.6 * F / 100, delta=0.05)
            rings = self.run_cmd("rings", *common, "--distances", "5,10,50")
            self.assertEqual([x["visible"] for x in rings["rings"]], [True, True, True])
            d = self.run_cmd("depth", *common)
            self.assertGreater(d["ground_fraction"], 0.4)

    def test_roundtrip_ground_to_rings(self):
        # every point of the ring at distance d must map back to ground distance d, rolled camera included
        for roll in (0.0, 4.0):
            c = measure.Cam(W, H, F, 1.6, H / 2 + 40, True, roll=math.radians(roll))
            for d in (5.0, 20.0, 300.0):
                segs = measure.ring_curve(c, d)
                self.assertTrue(segs)
                for sg in segs:
                    for x, y in sg[:: max(1, len(sg) // 6)]:
                        self.assertAlmostEqual(measure.ground_point(c, x, y)["dist"], d, delta=0.01 * d, msg=f"roll={roll} d={d}")

    def test_nice_distances_always_terminates(self):
        for n in (1, 2, 3, 8):
            for lo, hi in ((2.0, 4000.0), (11.0, 700.0), (1.0, 2.0)):
                sel = measure.nice_distances(lo, hi, n)
                self.assertLessEqual(len(sel), n)
        self.assertEqual(measure.nice_distances(2.0, 4000.0, 0) != [], True)



if __name__ == "__main__":
    unittest.main()
