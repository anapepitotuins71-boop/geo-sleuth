# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Offline checks for the blind benchmark: no place list in the code, no leaks in names or metadata, incomplete samples fail.
Network calls are replaced by recorded replies (an Overpass answer, a Street View lookup) and synthetic renders."""
import ast
import json
import random
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image

import make_blind_benchmark as benchmark

SRC = Path(benchmark.__file__)

# Recorded replies, trimmed: one Overpass answer with two place nodes, one Street View lookup per call
OVERPASS_REPLY = {"elements": [{"type": "node", "id": 101, "lat": 40.1, "lon": -3.2}, {"type": "node", "id": 102, "lat": 40.3, "lon": -3.4}]}


def street(path, w=640, h=480, narrow=True, seed=0):
    """Synthetic render: dark textured walls at both sides, a sky strip in the middle (narrow) or a jagged ridge (mountain)."""
    r = np.random.default_rng(seed)
    a = np.zeros((h, w, 3), np.uint8)
    a[:] = (150, 190, 235)                                        # sky
    if narrow:
        tex = r.integers(40, 120, (h, w, 1), dtype=np.uint8)
        a[:, : int(0.35 * w)] = tex[:, : int(0.35 * w)]
        a[:, int(0.65 * w):] = tex[:, int(0.65 * w):]
        a[int(0.55 * h):] = tex[int(0.55 * h):]
    else:
        ridge = (0.35 * h + 0.12 * h * np.sin(np.linspace(0, 9, w)) + r.normal(0, 4, w)).astype(int)
        for x in range(w):
            a[ridge[x]:, x] = r.integers(30, 110, (h - ridge[x], 3))
    Image.fromarray(a).save(path)


class NoPlaceList(unittest.TestCase):
    def test_no_place_list_in_the_code(self):
        tree = ast.parse(SRC.read_text())
        names = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
        self.assertNotIn("POOL", names)
        # place coordinates carry decimals; the broad regions are whole degrees
        fine = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, float)
                and abs(n.value) > 1 and round(n.value, 1) != n.value]
        self.assertEqual(fine, [], "coordinates with decimals found in the generator")

    def test_no_region_list_by_default(self):
        # opus5 kept 12 broad regions in the code; a solver who read them knew each photo was in one of them
        self.assertFalse(hasattr(benchmark, "REGIONS"))
        tree = ast.parse(SRC.read_text())
        boxes = [n for n in ast.walk(tree) if isinstance(n, ast.Dict) and n.values and all(
            isinstance(v, (ast.List, ast.Tuple)) and len(v.elts) == 4 for v in n.values)]
        self.assertEqual(boxes, [], "a dict of [s, w, n, e] boxes is a region list")


class World(unittest.TestCase):
    def test_world_points_cover_the_globe_by_area(self):
        rng = random.Random(5)
        pts = [benchmark.world_point(rng) for _ in range(20000)]
        lo, hi = benchmark.WORLD
        self.assertTrue(all(lo <= la <= hi and -180 <= ln <= 180 for la, ln in pts))
        quad = {(la > 0, ln > 0) for la, ln in pts}
        self.assertEqual(len(quad), 4)                        # every hemisphere pair is drawn
        import math
        want = (math.sin(math.radians(30)) * 2) / (math.sin(math.radians(hi)) - math.sin(math.radians(lo)))
        got = sum(abs(la) < 30 for la, _ in pts) / len(pts)
        self.assertAlmostEqual(got, want, delta=0.02)          # area-weighted, not uniform in latitude

    def test_a_sea_draw_costs_no_lookup(self):
        calls = []
        with patch.object(benchmark, "on_land", lambda lat, lon: False), \
                patch.object(benchmark, "near", lambda *a, **k: calls.append(a)):
            args = SimpleNamespace(min_relief=300.0, world_snap=50.0)
            self.assertIsNone(benchmark.seed_point("city", random.Random(1), None, args, Path(".")))
        self.assertEqual(calls, [])

    def test_sea_points_are_redrawn_within_one_draw(self):
        # opus6 tanda 4: 136 of 150 narrow draws died at the seed, most of them at sea
        land = iter([False] * 5 + [True])
        calls = []
        with patch.object(benchmark, "on_land", lambda lat, lon: next(land)), \
                patch.object(benchmark, "near", lambda lat, lon, work, radii=None: calls.append(1) or {"id": "S" * 22, "wgs": [lat, lon]}), \
                patch.object(benchmark, "relief", lambda lat, lon, **k: 900.0):
            args = SimpleNamespace(min_relief=300.0, world_snap=50.0)
            self.assertIsNotNone(benchmark.seed_point("mountain", random.Random(1), None, args, Path(".")))
        self.assertEqual(len(calls), 1)

    def test_land_without_coverage_is_redrawn_within_one_draw(self):
        answers = iter([None, None, {"id": "C" * 22, "wgs": [10.0, 20.0]}])
        with patch.object(benchmark, "on_land", lambda lat, lon: True), \
                patch.object(benchmark, "near", lambda lat, lon, work, radii=None: next(answers)), \
                patch.object(benchmark, "relief", lambda lat, lon, **k: 900.0):
            args = SimpleNamespace(min_relief=300.0, world_snap=50.0)
            sp = benchmark.seed_point("mountain", random.Random(1), None, args, Path("."))
        self.assertEqual(sp[:2], (10.0, 20.0))

    def test_world_draw_snaps_to_coverage_then_to_a_place(self):
        seen = {}

        def near(lat, lon, work, radii=None):
            seen["radii"] = radii
            return {"id": "P" * 22, "wgs": [lat + 0.1, lon + 0.1]}

        def overpass(ql, timeout=90):
            seen["ql"] = ql
            return {"elements": [{"type": "node", "id": 7, "lat": 1.0, "lon": 2.0, "tags": {"place": "town"}},
                                 {"type": "node", "id": 8, "lat": 1.5, "lon": 2.5, "tags": {"place": "city"}}]}

        with patch.object(benchmark, "on_land", lambda lat, lon: True), patch.object(benchmark, "near", near), \
                patch.object(benchmark, "overpass", overpass):
            args = SimpleNamespace(min_relief=300.0, world_snap=50.0)
            sp = benchmark.seed_point("city", random.Random(2), None, args, Path("."))
        self.assertEqual(seen["radii"], (50000.0,))
        self.assertEqual(sp[2], "world")
        self.assertEqual(sp[3]["osm_node"], 8)                 # a city is preferred over a town
        self.assertLess(benchmark.dist_m(sp[:2], (1.5, 2.5)), 700)
        self.assertIn("city|town", seen["ql"])

    def test_world_mountain_needs_relief_at_the_panorama(self):
        with patch.object(benchmark, "on_land", lambda lat, lon: True), \
                patch.object(benchmark, "near", lambda lat, lon, work, radii=None: {"id": "Q" * 22, "wgs": [10.0, 20.0]}), \
                patch.object(benchmark, "relief", lambda lat, lon, **k: 120.0 if lat == 10.0 else 900.0):
            args = SimpleNamespace(min_relief=300.0, world_snap=50.0)
            self.assertIsNone(benchmark.seed_point("mountain", random.Random(3), None, args, Path(".")))

    def test_regions_file_inside_the_repo_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            args = SimpleNamespace(seed=1, out=str(Path(t) / "o"), key=str(Path(t) / "k.json"), per_kind=1,
                                   regions=str(benchmark.REPO / "regions.json"))
            with self.assertRaises(SystemExit) as exc:
                benchmark.make(args)
            self.assertIn("--regions", str(exc.exception.code))


class ClassCheck(unittest.TestCase):
    def test_narrow_street_and_mountain_are_told_apart(self):
        with tempfile.TemporaryDirectory() as t:
            st, mo = Path(t) / "a.png", Path(t) / "b.png"
            street(st, narrow=True)
            street(mo, narrow=False)
            self.assertTrue(benchmark.looks_like(st, "narrow")[0])
            self.assertFalse(benchmark.looks_like(st, "mountain")[0])
            self.assertTrue(benchmark.looks_like(mo, "mountain")[0])
            self.assertFalse(benchmark.looks_like(mo, "narrow")[0])

    def test_trees_are_not_walls(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "trees.png"
            street(p, narrow=True)
            a = np.asarray(Image.open(p)).copy()
            sides = np.r_[0:200, 440:640]
            a[:, sides] = (a[:, sides] * [0.4, 1.0, 0.3]).astype(np.uint8) + np.array([0, 60, 0], np.uint8)   # walls -> foliage
            Image.fromarray(a).save(p)
            self.assertFalse(benchmark.looks_like(p, "narrow")[0])
            self.assertFalse(benchmark.looks_like(p, "city")[0])

    def test_empty_sky_is_neither(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "sky.png"
            Image.new("RGB", (640, 480), (150, 190, 235)).save(p)
            for kind in benchmark.KINDS:
                self.assertFalse(benchmark.looks_like(p, kind)[0], kind)


class Build(unittest.TestCase):
    def fake_net(self, t, seen=None):
        """Patches: Overpass and DEM answer from the recording, each lookup returns a new panorama, renders are synthetic.
        `seen` lists which panorama ids the lookups hand out (repeat one to test duplicates)."""
        ids = iter(seen or [f"PANO{i:018d}" for i in range(200)])
        state = {"n": 0}

        def near(lat, lon, work, radii=None):
            state["n"] += 1
            return {"id": next(ids), "wgs": [lat + 0.0001, lon], "date": "2023-05", "pano_heading": 10.0}

        def render(pid, heading, path, work, w=1600, h=1200, pitch=0, fov=80):
            mountain = pitch == 4
            street(path, w, h, narrow=not mountain, seed=int(pid[-6:]) if pid[-6:].isdigit() else 0)
            im = Image.open(path)
            exif = Image.Exif()
            exif[0x010E] = f"pano {pid}"                       # renders may carry metadata: the generator must strip it
            im.save(path, exif=exif)
            return True

        return [patch.object(benchmark, "overpass", lambda ql, timeout=90: OVERPASS_REPLY),
                patch.object(benchmark, "relief", lambda lat, lon, **k: 800.0),
                patch.object(benchmark, "near", near), patch.object(benchmark, "render", render),
                patch.object(benchmark, "around", lambda lat, lon, work, **k: []),
                patch.object(benchmark, "on_land", lambda lat, lon: True),
                patch.object(benchmark, "horizon", lambda lat, lon, heading, **k: 10.0),
                patch.object(benchmark, "walls", lambda lat, lon, heading, **k: True)]

    def args(self, t, **kw):
        a = dict(seed=3, out=str(Path(t) / "out"), key=str(Path(t) / "key.json"), per_kind=2, max_snap=70.0, min_gap_km=0.0,
                 min_relief=300.0, max_tries=20, regions=None)
        a.update(kw)
        return SimpleNamespace(**a)

    def run_make(self, t, **kw):
        ps = self.fake_net(t, kw.pop("seen", None))
        for p in ps:
            p.start()
        try:
            benchmark.make(self.args(t, **kw))
        finally:
            for p in ps:
                p.stop()

    def test_no_leaks_in_names_or_metadata(self):
        with tempfile.TemporaryDirectory() as t, patch.object(benchmark, "REPO", Path("/nonexistent-repo")):
            # mountain renders differ by seed, so dHash keeps them; streets share a layout, so let only one of each through
            with patch.object(benchmark, "dhash", side_effect=lambda f: random.getrandbits(64)):
                self.run_make(t)
            out = Path(t) / "out"
            files = sorted(f.name for f in out.iterdir())
            self.assertEqual(files, [f"t{i:02d}.jpg" for i in range(1, 7)])
            for f in out.iterdir():
                with Image.open(f) as im:
                    self.assertEqual(len(im.getexif()), 0, f.name)
                self.assertNotIn(b"PANO", f.read_bytes())
            key = json.loads((Path(t) / "key.json").read_text())
            self.assertEqual(key["_meta"]["seed"], 3)
            self.assertEqual(sorted(k for k in key if k != "_meta"), [f"t{i:02d}" for i in range(1, 7)])
            self.assertFalse((Path(t) / "key_work").exists(), "work folder must be deleted")
            self.assertEqual(benchmark.leaks(out, {k: v for k, v in key.items() if k != "_meta"}), [])

    def test_leak_check_finds_metadata_and_stray_files(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t)
            im = Image.new("RGB", (32, 32))
            exif = Image.Exif()
            exif[0x010E] = "PANOXXXXXXXXXXXXXXXXXX"
            im.save(out / "t01.jpg", exif=exif)
            (out / "village_name.jpg").write_bytes(b"x")
            bad = benchmark.leaks(out, {"t01": {"pano": "PANOXXXXXXXXXXXXXXXXXX"}})
            self.assertTrue(any("metadata" in b for b in bad))
            self.assertTrue(any("PANOXXXXXXXXXXXXXXXXXX" in b for b in bad))
            self.assertTrue(any("village_name" in b for b in bad))

    def test_duplicate_images_are_rejected(self):
        with tempfile.TemporaryDirectory() as t, patch.object(benchmark, "REPO", Path("/nonexistent-repo")):
            with patch.object(benchmark, "dhash", return_value=0):            # every render looks the same
                with self.assertRaises(SystemExit) as exc:
                    self.run_make(t, per_kind=2)
            self.assertNotEqual(exc.exception.code, 0)
            self.assertIn("Incomplete", str(exc.exception.code))
            self.assertEqual(len(list((Path(t) / "out").iterdir())), 1)

    def test_same_panorama_is_not_used_twice(self):
        with tempfile.TemporaryDirectory() as t, patch.object(benchmark, "REPO", Path("/nonexistent-repo")):
            with patch.object(benchmark, "dhash", side_effect=lambda f: random.getrandbits(64)):
                with self.assertRaises(SystemExit):
                    self.run_make(t, per_kind=2, seen=["PANO000000000000000001"] * 400)
            key = json.loads((Path(t) / "key.json").read_text())
            self.assertEqual(len([k for k in key if k != "_meta"]), 1)

    def test_a_narrow_draw_tries_the_panoramas_around_the_centre(self):
        # the first panorama shows an open road; the third one around the centre is a closed street
        def render(pid, heading, path, work, w=1600, h=1200, pitch=0, fov=80):
            street(path, w, h, narrow=pid == "AROUND2")
            if pid != "AROUND2":
                Image.fromarray(np.full((h, w, 3), (150, 190, 235), np.uint8)).save(path)
            return True

        with tempfile.TemporaryDirectory() as t, \
                patch.object(benchmark, "overpass", lambda ql, timeout=90: OVERPASS_REPLY), \
                patch.object(benchmark, "near", lambda lat, lon, *a, **k: {"id": "FIRST", "wgs": [lat, lon], "date": "2023-05", "pano_heading": 0}), \
                patch.object(benchmark, "around", lambda lat, lon, work, **k: [(f"AROUND{i}", 40.1 + i / 1e4, -3.2) for i in range(4)]), \
                patch.object(benchmark, "render", render), patch.object(benchmark, "on_land", lambda lat, lon: True), \
                patch.object(benchmark, "walls", lambda lat, lon, heading, **k: True):
            args = self.args(t)
            args.regions_map = None
            b = benchmark.build("narrow", random.Random(1), Path(t), args, {"panos": set(), "points": []})
        self.assertIsNotNone(b)
        self.assertEqual(b["pano"], "AROUND2")

    def test_a_panorama_that_only_renders_small_is_kept(self):
        ps = self.fake_net("unused")
        small = ps[3].new                                      # the synthetic renderer, refusing anything wider than 1024 px

        def render(pid, heading, path, work, w=1600, h=1200, pitch=0, fov=80):
            return w <= 1024 and small(pid, heading, path, work, w, h, pitch, fov)

        ps[3] = patch.object(benchmark, "render", render)
        with tempfile.TemporaryDirectory() as t, patch.object(benchmark, "REPO", Path("/nonexistent-repo")), \
                patch.object(benchmark, "dhash", side_effect=lambda f: random.getrandbits(64)):
            for q in ps:
                q.start()
            try:
                benchmark.make(self.args(t, per_kind=1))
            finally:
                for q in ps:
                    q.stop()
            sizes = {Image.open(f).size for f in (Path(t) / "out").iterdir()}
        self.assertEqual(sizes, {(1024, 768)})

    def test_earlier_keys_are_avoided(self):
        with tempfile.TemporaryDirectory() as t, patch.object(benchmark, "REPO", Path("/nonexistent-repo")), \
                patch.object(benchmark, "dhash", side_effect=lambda f: random.getrandbits(64)):
            old = Path(t) / "old.json"
            # every lookup hands out a panorama next to the old test: nothing can be drawn
            old.write_text(json.dumps({"_meta": {}, "t01": {"pano": "X" * 22, "wgs": [40.0, -3.0]}}))
            ps = self.fake_net(t)
            ps[2] = patch.object(benchmark, "near", lambda lat, lon, work, radii=None: {"id": "N" + str(random.random())[2:12].ljust(21, "0"),
                                                                                       "wgs": [40.0001, -3.0], "pano_heading": 0})
            for q in ps:
                q.start()
            try:
                with self.assertRaises(SystemExit):
                    benchmark.make(self.args(t, per_kind=1, min_gap_km=2.0, max_tries=5, avoid=[str(old)]))
            finally:
                for q in ps:
                    q.stop()
            key = json.loads((Path(t) / "key.json").read_text())
            self.assertEqual([k for k in key if k != "_meta"], [])

    def test_kinds_subset(self):
        with tempfile.TemporaryDirectory() as t, patch.object(benchmark, "REPO", Path("/nonexistent-repo")), \
                patch.object(benchmark, "dhash", side_effect=lambda f: random.getrandbits(64)):
            self.run_make(t, per_kind=1, kinds="city,mountain")
            key = json.loads((Path(t) / "key.json").read_text())
        self.assertEqual(sorted(v["kind"] for k, v in key.items() if k != "_meta"), ["city", "mountain"])

    def test_key_inside_the_repo_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            args = self.args(t, key=str(benchmark.REPO / "casos" / "key.json"))
            with self.assertRaises(SystemExit) as exc:
                benchmark.make(args)
            self.assertIn("inside the repository", str(exc.exception.code))

    def test_empty_sample(self):
        with tempfile.TemporaryDirectory() as t, patch.object(benchmark, "build", return_value=None), \
                patch.object(benchmark, "REPO", Path("/nonexistent-repo")):
            args = SimpleNamespace(seed=1, out=t, key=Path(t) / "dummy", per_kind=1, max_snap=70)
            with self.assertRaises(SystemExit) as exc:
                benchmark.make(args)
            self.assertNotEqual(exc.exception.code, 0)

    def test_relative_destination(self):
        def fake_run(*args, cwd):
            path = Path(cwd) / args[-1]
            if path.parent.exists():
                Image.new("RGB", (16, 16)).save(path)
                return SimpleNamespace(returncode=0)
            return SimpleNamespace(returncode=1)

        with tempfile.TemporaryDirectory(dir=".") as t, patch.object(benchmark, "run", fake_run):
            root = Path(t).relative_to(Path.cwd()) if Path(t).is_absolute() else Path(t)
            work = root / ".work"
            work.mkdir()
            self.assertTrue(benchmark.render("example", 0, root / "test.jpg", work))


class PhysicalClass(unittest.TestCase):
    """opus5 control set: 5 of 8 'mountains' and 6 of 7 'narrow streets' were not of the class; pixels alone can't tell an orchard
    from a slope or a facade from a lane, so the generator also asks the DEM and OpenStreetMap."""

    def one_draw(self, kind, **patches):
        def render(pid, heading, path, work, w=1600, h=1200, pitch=0, fov=80):
            street(path, w, h, narrow=kind == "narrow")
            return True
        ps = [patch.object(benchmark, "on_land", lambda lat, lon: True), patch.object(benchmark, "render", render),
              patch.object(benchmark, "near", lambda lat, lon, *a, **k: {"id": "R" * 22, "wgs": [lat, lon], "pano_heading": 0}),
              patch.object(benchmark, "relief", lambda lat, lon, **k: 800.0), patch.object(benchmark, "around", lambda *a, **k: []),
              patch.object(benchmark, "overpass", lambda ql, timeout=90: OVERPASS_REPLY)]
        ps += [patch.object(benchmark, k, v) for k, v in patches.items()]
        with tempfile.TemporaryDirectory() as t:
            for q in ps:
                q.start()
            try:
                args = SimpleNamespace(min_relief=300.0, world_snap=50.0, max_snap=70.0, min_gap_km=0.0, min_horizon=4.0, regions_map=None)
                return benchmark.build(kind, random.Random(4), Path(t), args, {"panos": set(), "points": []})
            finally:
                for q in ps:
                    q.stop()

    def test_mountain_needs_terrain_rising_in_the_view(self):
        self.assertIsNone(self.one_draw("mountain", horizon=lambda *a, **k: 2.5))       # a greenhouse with far hills
        b = self.one_draw("mountain", horizon=lambda *a, **k: 9.0)
        self.assertEqual(b["class_check"]["horizon_deg"], 9.0)

    def test_narrow_needs_buildings_on_both_sides(self):
        self.assertIsNone(self.one_draw("narrow", walls=lambda *a, **k: False))
        self.assertIsNone(self.one_draw("narrow", walls=lambda *a, **k: None))           # Overpass failed: not verified, rejected
        self.assertIsNotNone(self.one_draw("narrow", walls=lambda *a, **k: True))

    def test_walls_reads_both_sides_from_osm(self):
        lat, lon = 40.0, -3.0
        dx = 10 / (111320 * np.cos(np.radians(lat)))
        east = {"elements": [{"type": "way", "geometry": [{"lat": lat, "lon": lon + dx}]}]}
        both = {"elements": [{"type": "way", "geometry": [{"lat": lat, "lon": lon + dx}]},
                             {"type": "way", "geometry": [{"lat": lat, "lon": lon - dx}]}]}
        with patch.object(benchmark, "overpass", lambda ql, timeout=30: east):
            self.assertFalse(benchmark.walls(lat, lon, 0))                                  # looking north: only the right side
        with patch.object(benchmark, "overpass", lambda ql, timeout=30: both):
            self.assertTrue(benchmark.walls(lat, lon, 0))
            self.assertFalse(benchmark.walls(lat, lon, 90))                                 # looking east: both are ahead/behind

    def test_horizon_from_a_synthetic_slope(self):
        def dem(lat, lon, z):                     # terrain rising 0.2 m per metre northwards, flat elsewhere
            e = np.full((256, 256), 100.0 + max(0.0, (lat - 40.0) * 110540 * 0.2))
            return e, (0, 0), 30.0
        with patch.object(benchmark, "dem", dem):
            north, south = benchmark.horizon(40.0, -3.0, 0, span=0), benchmark.horizon(40.0, -3.0, 180, span=0)
        self.assertAlmostEqual(north, 11.3, delta=0.6)                                       # atan(0.2)
        self.assertLess(south, 0.5)


class Overpass(unittest.TestCase):
    def test_the_endpoint_that_answered_is_tried_first_next_time(self):
        calls = []

        class Reply:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b'{"elements": []}'

        def urlopen(req, timeout):
            calls.append(req.full_url)
            if "busy" in req.full_url:
                raise TimeoutError("504 after a minute")
            return Reply()

        with patch.object(benchmark, "OVERPASS", ["https://busy/api", "https://ok/api"]), \
                patch.object(benchmark.urllib.request, "urlopen", urlopen):
            self.assertEqual(benchmark.overpass("q"), {"elements": []})
            self.assertEqual(benchmark.overpass("q"), {"elements": []})
        self.assertEqual(calls, ["https://busy/api", "https://ok/api", "https://ok/api"])


class Grade(unittest.TestCase):
    def test_grade_skips_meta_and_counts_wrong_high(self):
        with tempfile.TemporaryDirectory() as t:
            k, a = Path(t) / "k.json", Path(t) / "a.json"
            k.write_text(json.dumps({"_meta": {"seed": 1}, "t01": {"kind": "city", "wgs": [40, -3]}, "t02": {"kind": "city", "wgs": [41, -3]}}))
            a.write_text(json.dumps({"t01": {"lat": 40.0003, "lon": -3, "confidence": "alta"}, "t02": {"lat": 45, "lon": -3, "confidence": "alta"}}))
            from io import StringIO
            from contextlib import redirect_stdout
            buf = StringIO()
            with redirect_stdout(buf):
                benchmark.grade(SimpleNamespace(key=k, grade=a))
            self.assertIn("alta: 1/2", buf.getvalue())
            self.assertIn("confidently wrong ('alta' and wrong): 1", buf.getvalue())


class GradeRanges(unittest.TestCase):
    def test_range_and_blocked_answers_are_graded_apart(self):
        with tempfile.TemporaryDirectory() as t:
            k, a = Path(t) / "k.json", Path(t) / "a.json"
            k.write_text(json.dumps({"t01": {"kind": "city", "wgs": [40, -3]}, "t02": {"kind": "city", "wgs": [41, -3]}}))
            a.write_text(json.dumps({
                "t01": {"lat": None, "search_bbox": [39, -4, 41, -2], "range_confidence": "media", "blocked_point": [40.0005, -3, 50, "alta"]},
                "t02": {"lat": None, "search_bbox": [30, -4, 31, -2], "range_confidence": "media", "blocked_point": [35, -3, 1000, "baja"]}}))
            from io import StringIO
            from contextlib import redirect_stdout
            buf = StringIO()
            with redirect_stdout(buf):
                benchmark.grade(SimpleNamespace(key=k, grade=a))
            out = buf.getvalue()
            self.assertIn("t01\tcity\trange-hit", out)
            self.assertIn("t02\tcity\trange-MISS", out)
            self.assertIn("media: 1/2", out)
            self.assertIn("t01\t55\thit\talta", out)
            self.assertIn("miss\tbaja", out)

    def test_released_city_points_are_listed_apart(self):
        with tempfile.TemporaryDirectory() as t:
            k, a = Path(t) / "k.json", Path(t) / "a.json"
            k.write_text(json.dumps({"t01": {"kind": "city", "wgs": [40, -3]}, "t02": {"kind": "city", "wgs": [41, -3]}}))
            a.write_text(json.dumps({"t01": {"lat": 40.01, "lon": -3, "radius_m": 5000, "confidence": "media", "released": True},
                                     "t02": {"lat": 41.2, "lon": -3, "radius_m": 5000, "confidence": "media", "released": True}}))
            from io import StringIO
            from contextlib import redirect_stdout
            buf = StringIO()
            with redirect_stdout(buf):
                benchmark.grade(SimpleNamespace(key=k, grade=a))
            out = buf.getvalue()
            self.assertIn("city points released", out)
            self.assertIn("released and wrong: 1", out)


def landscape(path, w=640, h=480, seed=0):
    """Synthetic open rural view: sky over the top ~40 %, a low uneven treeline, then fields and a road."""
    r = np.random.default_rng(seed)
    a = np.zeros((h, w, 3), np.uint8)
    a[:] = (150, 190, 235)
    line = (0.40 * h + 0.03 * h * np.sin(np.linspace(0, 5, w)) + r.normal(0, 3, w)).astype(int)
    for x in range(w):
        a[line[x]:, x] = (110, 120, 70) + r.integers(-25, 25, (h - line[x], 3))
    a[int(0.75 * h):, int(0.35 * w):int(0.65 * w)] = (90, 90, 95)                  # the road
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path)


class Rural(unittest.TestCase):
    """The 'rural' class: roads, hamlets and village streets with an open view and no town around (pueblos-2026-12-17)."""

    def test_rural_is_a_kind_but_not_a_default_one(self):
        self.assertIn("rural", benchmark.KINDS)
        self.assertNotIn("rural", benchmark.DEFAULT_KINDS)        # earlier commands keep building the same three classes

    def test_open_landscape_is_rural_and_a_closed_street_is_not(self):
        with tempfile.TemporaryDirectory() as t:
            land, st = Path(t) / "a.png", Path(t) / "b.png"
            landscape(land)
            street(st, narrow=True)
            self.assertTrue(benchmark.looks_like(land, "rural")[0])
            self.assertFalse(benchmark.looks_like(st, "rural")[0])

    def test_rural_draw_keeps_the_road_panorama_when_no_town_is_near(self):
        calls = []
        rng = random.Random(5)

        def settlement(lat, lon, **k):
            calls.append((lat, lon))
            return {"towns": 0, "buildings": 3}

        with patch.object(benchmark, "on_land", lambda lat, lon: True), \
                patch.object(benchmark, "near", lambda lat, lon, work, radii=None: {"id": "S" * 22, "wgs": [10.0, 20.0]}), \
                patch.object(benchmark, "settlement", settlement), patch.object(rng, "random", lambda: 0.9):
            args = SimpleNamespace(world_snap=50.0)
            sp = benchmark.seed_point("rural", rng, None, args, Path("."))
        self.assertEqual(sp[:3], (10.0, 20.0, "world"))
        self.assertEqual(sp[3]["rural_sub"], "road")
        self.assertEqual(calls, [(10.0, 20.0)])

    def test_rural_draw_rejects_a_town_and_an_unknown_answer(self):
        for reply in ({"towns": 1, "buildings": 3}, {"towns": 0, "buildings": 400}, None):
            with patch.object(benchmark, "on_land", lambda lat, lon: True), \
                    patch.object(benchmark, "near", lambda lat, lon, work, radii=None: {"id": "S" * 22, "wgs": [10.0, 20.0]}), \
                    patch.object(benchmark, "settlement", lambda lat, lon, **k: reply):
                sp = benchmark.seed_point("rural", random.Random(5), None, SimpleNamespace(world_snap=50.0), Path("."))
            self.assertIsNone(sp, reply)

    def test_rural_village_draw_goes_to_a_village_or_hamlet_node(self):
        seen = {}

        def overpass(ql, timeout=90):
            seen["ql"] = ql
            return {"elements": [{"type": "node", "id": 9, "lat": 10.2, "lon": 20.2, "tags": {"place": "hamlet"}}]}

        rng = random.Random(6)
        with patch.object(benchmark, "on_land", lambda lat, lon: True), \
                patch.object(benchmark, "near", lambda lat, lon, work, radii=None: {"id": "S" * 22, "wgs": [10.0, 20.0]}), \
                patch.object(benchmark, "settlement", lambda lat, lon, **k: {"towns": 0, "buildings": 12}), \
                patch.object(benchmark, "overpass", overpass), patch.object(rng, "random", lambda: 0.1):
            sp = benchmark.seed_point("rural", rng, None, SimpleNamespace(world_snap=50.0), Path("."))
        self.assertIn("village|hamlet", seen["ql"])
        self.assertEqual(sp[3]["rural_sub"], "village")
        self.assertEqual(sp[3]["osm_node"], 9)
        self.assertLess(benchmark.dist_m(sp[:2], (10.2, 20.2)), 200)

    def test_settlement_counts_towns_and_buildings(self):
        reply = {"elements": [{"type": "count", "tags": {"nodes": "1", "total": "1"}},
                              {"type": "count", "tags": {"ways": "17", "total": "17"}}]}
        with patch.object(benchmark, "overpass", lambda ql, timeout=30: reply):
            self.assertEqual(benchmark.settlement(10.0, 20.0), {"towns": 1, "buildings": 17})
        with patch.object(benchmark, "overpass", lambda ql, timeout=30: None):
            self.assertIsNone(benchmark.settlement(10.0, 20.0))


class GradeRadii(unittest.TestCase):
    """Rural answers give a point and radii for 50/80/95 %: grade accuracy at fixed distances and whether each radius holds the
    true spot about as often as it claims."""

    def test_distance_bands_and_radius_coverage(self):
        with tempfile.TemporaryDirectory() as t:
            k, a = Path(t) / "k.json", Path(t) / "a.json"
            k.write_text(json.dumps({"t01": {"kind": "rural", "wgs": [40, -3]}, "t02": {"kind": "rural", "wgs": [41, -3]},
                                     "t03": {"kind": "rural", "wgs": [50, 10]}, "t04": {"kind": "rural", "wgs": [0, 0]}}))
            a.write_text(json.dumps({
                "t01": {"point": [40.001, -3], "radii_km": {"50": 5, "80": 20, "95": 100}, "confidence": "media"},       # 0.1 km
                "t02": {"point": [41.1, -3], "radii_km": {"50": 5, "80": 20, "95": 100}, "confidence": "media"},        # ~11 km
                "t03": {"point": [51, 10], "radii_km": {"50": 50, "80": 300, "95": 900}, "confidence": "baja"},         # ~111 km
                "t04": {"point": [10, 0], "radii_km": {"50": 50, "80": 300, "95": 900}, "confidence": "baja"}}))      # ~1105 km
            from io import StringIO
            from contextlib import redirect_stdout
            buf = StringIO()
            with redirect_stdout(buf):
                benchmark.grade(SimpleNamespace(key=k, grade=a))
            out = buf.getvalue()
        self.assertIn("within 1 km: 1/4", out)
        self.assertIn("within 25 km: 2/4", out)
        self.assertIn("within 200 km: 3/4", out)
        self.assertIn("within 750 km: 3/4", out)
        self.assertIn("r50 holds the spot: 1/4", out)
        self.assertIn("r80 holds the spot: 3/4", out)
        self.assertIn("r95 holds the spot: 3/4", out)

    def test_long_errors_are_great_circle(self):
        # the flat formula gave 18,876 km for Colorado -> eastern Mongolia (more than half the globe); the real one is ~9,370 km
        self.assertAlmostEqual(benchmark.gc_km((40.5, -104.0), (47.41, 118.81)), 9366, delta=30)
        self.assertAlmostEqual(benchmark.gc_km((0.0, 179.5), (0.0, -179.5)), 111, delta=2)          # across the date line


if __name__ == "__main__":
    unittest.main()
