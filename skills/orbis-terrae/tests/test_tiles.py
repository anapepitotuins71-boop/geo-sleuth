#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Offline tiles.py regressions: grid coverage, tile download integrity, antimeridian wrap. No network."""
from __future__ import annotations

import math
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import gazetteer  # noqa: E402
import tiles  # noqa: E402


class GridCoverage(unittest.TestCase):
    def cell_m(self, bbox, zoom=17, size=320):
        s, w, n, e = bbox
        mpp = 156543.03392 * math.cos(math.radians((s + n) / 2)) / 2 ** zoom
        return size * mpp * 0.9

    def test_bbox_smaller_than_one_cell_still_gets_a_cell(self):
        # the old center-based loop returned {} here, which crashed sat_scan.py on np.stack([])
        pts = tiles.grid_points("35.0000,139.0000,35.0005,139.0005", 17, 320, None)
        self.assertEqual(list(pts), ["r00c00"])
        lat, lon = pts["r00c00"]
        self.assertAlmostEqual(lat, 35.00025, places=5)
        self.assertAlmostEqual(lon, 139.00025, places=5)

    def test_remainder_strip_gets_its_own_row_and_column(self):
        step = self.cell_m((35.0, 139.0, 35.01, 139.01))
        dlat = step / 110574
        dlon = step / (111320 * math.cos(math.radians(35.005)))
        s, w = 35.0, 139.0
        n, e = s + 1.2 * dlat, w + 1.2 * dlon
        # recompute the cell size at this bbox's own mid latitude, as grid_points does
        pts = tiles.grid_points(f"{s},{w},{n},{e}", 17, 320, None)
        rows = {k[:3] for k in pts}
        cols = {k[3:] for k in pts}
        self.assertEqual((len(rows), len(cols)), (2, 2), pts)

    def test_every_point_of_the_bbox_is_inside_some_cell(self):
        for bbox in ("22.5000,113.9000,22.6100,114.0700", "-33.9000,151.1000,-33.8000,151.2300", "60.0,10.0,60.05,10.2"):
            s, w, n, e = (float(v) for v in bbox.split(","))
            pts = tiles.grid_points(bbox, 17, 320, None)
            half = self.cell_m((s, w, n, e)) / 0.9 / 2          # a cell covers size px = step / 0.9
            kx = 111320 * math.cos(math.radians((s + n) / 2))
            for fy in (0.0, 0.31, 0.77, 1.0):
                for fx in (0.0, 0.42, 0.93, 1.0):
                    lat, lon = s + (n - s) * fy, w + (e - w) * fx
                    self.assertTrue(any(abs(lat - p[0]) * 110574 <= half and abs(lon - p[1]) * kx <= half for p in pts.values()),
                                    (bbox, lat, lon))

    def test_cell_count_matches_gazetteer_cost(self):
        for bbox in ([22.5, 113.9, 22.61, 114.07], [-33.9, 151.1, -33.8, 151.23], [60.0, 10.0, 60.05, 10.2]):
            pts = tiles.grid_points(",".join(map(str, bbox)), 16, 320, None)
            self.assertEqual(len(pts), gazetteer.cost(bbox, 16, 320, 5)["cells"], bbox)

    def test_cells_run_north_to_south_and_west_to_east(self):
        pts = tiles.grid_points("35.0,139.0,35.02,139.03", 17, 320, None)
        self.assertGreater(pts["r00c00"][0], pts["r01c00"][0])
        self.assertLess(pts["r00c00"][1], pts["r00c01"][1])


class TileDownload(unittest.TestCase):
    def fake_curl(self, rc, size):
        def run(cmd, **kw):
            out = Path(cmd[cmd.index("-o") + 1])
            if size:
                out.write_bytes(b"x" * size)
            return SimpleNamespace(returncode=rc)
        return run

    def test_timed_out_download_leaves_no_cache_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.jpg"
            with patch.object(tiles.subprocess, "run", self.fake_curl(28, 5000)):      # curl exit 28: operation timed out, partial file written
                self.assertFalse(tiles._get("http://x/1", p, "direct"))
            self.assertFalse(p.exists())
            self.assertEqual(list(Path(d).iterdir()), [])
            with patch.object(tiles.subprocess, "run", self.fake_curl(0, 5000)):
                self.assertTrue(tiles._get("http://x/1", p, "direct"))
            self.assertTrue(p.exists())

    def test_http_error_is_requested_as_failure(self):
        seen = []
        with tempfile.TemporaryDirectory() as d, patch.object(tiles.subprocess, "run", lambda cmd, **kw: seen.append(cmd) or SimpleNamespace(returncode=22)):
            self.assertFalse(tiles._get("http://x/1", Path(d) / "t.jpg", "direct"))
        self.assertIn("-f", seen[0])


class AllTilesFailed(unittest.TestCase):
    def test_cli_fails_when_every_tile_fails(self):
        # u2 review: the CLI exited 0 with a one-colour JPEG when the network was down
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, str(SCRIPTS / "tiles.py"), "fetch", "40.4168,-3.7038", "--zoom", "17", "--radius", "0",
                                "--out", str(Path(tmp) / "a.jpg"), "--proxy", "http://127.0.0.1:9", "--cache", str(Path(tmp) / "c")],
                               capture_output=True, text=True, timeout=120)
            self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("blank placeholder", r.stderr)


class AntimeridianFetch(unittest.TestCase):
    def test_tile_columns_wrap_and_polar_rows_are_skipped(self):
        urls = []

        def fake_get(url, path, proxy):
            urls.append(url)
            Image.new("RGB", (256, 256), "red").save(path)
            return True

        with tempfile.TemporaryDirectory() as d, patch.object(tiles, "_get", fake_get):
            meta = tiles.fetch((0.0, 179.99), 3, 1, Path(d) / "m.jpg", "google", None, Path(d) / "c")
        xs = {int(u.split("x=")[1].split("&")[0]) for u in urls}
        self.assertEqual(xs, {6, 7, 0})
        self.assertEqual(meta["failed_tiles"], 0)
        self.assertEqual(meta["origin_tile"][0], 6)

    def test_rows_beyond_the_poles_are_not_requested(self):
        urls = []
        with tempfile.TemporaryDirectory() as d, patch.object(tiles, "_get", lambda url, p, pr: urls.append(url) or False):
            meta = tiles.fetch((84.9, 10.0), 2, 2, Path(d) / "m.jpg", "google", None, Path(d) / "c")
        self.assertTrue(all("y=-" not in u for u in urls))
        self.assertEqual(meta["failed_tiles"], len(urls))


class MalformedCoordinates(unittest.TestCase):
    """A coordinate argument without the comma ("40.1") or with a word in it ended in a ValueError traceback."""

    def _usage_error(self, *argv: str) -> str:
        import contextlib, io, os
        err = io.StringIO()
        with patch.dict(os.environ, {"GEO_PROXY": "http://127.0.0.1:9"}), patch.object(sys, "argv", ["tiles.py", *argv]), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            tiles.main()
        self.assertEqual(cm.exception.code, 2, err.getvalue())
        return err.getvalue()

    def test_each_malformed_value_names_its_argument(self):
        for argv, name in [(['fetch', '40.1', '--out', 'x.jpg'], 'center'), (['fetch', '40.1,east', '--out', 'x.jpg'], 'center'), (['px2ll', 'missing.jpg', '--px', '10'], '--px'), (['px2ll', 'missing.jpg', '--px', '1,2', '--crop', '5'], '--crop'), (['sheet', '--grid', '1,2,3', '--out', 'x.jpg'], '--grid'), (['sheet', '--grid', '1,2,3,north', '--out', 'x.jpg'], '--grid')]:
            with self.subTest(argv=" ".join(argv)):
                self.assertIn(name, self._usage_error(*argv))


if __name__ == "__main__":
    unittest.main()
