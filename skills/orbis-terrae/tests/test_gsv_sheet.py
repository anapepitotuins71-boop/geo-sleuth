#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""gsv.py sheet keeps the panorama index even when the contact sheet fails. Run: uv run skills/orbis-terrae/tests/test_gsv_sheet.py"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import gsv


class SheetIndex(unittest.TestCase):
    def test_a_sheet_page_always_fits_a_jpeg(self):
        self.assertLess(gsv.MAX_SHEET_CELLS // 3 * 360, 65500)

    def test_index_is_written_before_the_sheet_and_big_limits_are_paged(self):
        # a 2000-cell sheet crashed with "broken data stream" after a 20-minute lookup, and the index it never wrote was lost with it
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "town.jpg"
            ids = ",".join(f"ID{n:04d}" for n in range(900))
            pages: list[int] = []

            def fake_sheet(page, o, *a, **k):
                pages.append(len(page))
                if len(pages) == 2:
                    raise OSError("broken data stream when writing image file")

            argv = ["gsv.py", "sheet", "--ids", ids, "--heading", "0", "--limit", "5000", "--out", str(out)]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(gsv, "sheet", fake_sheet), self.assertRaises(OSError):
                gsv.main()
            index = json.loads(out.with_suffix(".index.json").read_text())
            self.assertEqual(len(index), 900)                                  # survived the crash of page 2
            self.assertEqual(pages[0], gsv.MAX_SHEET_CELLS)                    # --limit 5000 was clamped to one sheet's capacity


class Cover(unittest.TestCase):
    """gsv.py cover lists every panorama of a box from the coverage layer, so a street OSM doesn't tag still gets ranked (u1, u2)."""

    def fake_tiles(self, fail=()):
        # three panoramas 5 m apart in one tile, one far away, one outside the box; a failing tile raises like a 429 page
        rows = {(0, 0): [("AAAAAAAAAAAAAAAAAAAAAA", 41.0000, 2.0000), ("BBBBBBBBBBBBBBBBBBBBBB", 41.00004, 2.0000),
                         ("CCCCCCCCCCCCCCCCCCCCCC", 41.0000, 2.00006)],
                (0, 1): [("DDDDDDDDDDDDDDDDDDDDDD", 41.0010, 2.0010), ("EEEEEEEEEEEEEEEEEEEEEE", 41.0500, 2.0010)]}

        def tile_panos(x, y, proxy, cache):
            if (x, y) in fail:
                raise gsv.ServiceError("429")
            return rows.get((x, y), [])
        return tile_panos

    def run_cover(self, fake, spacing="25"):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "town.index.json"
            argv = ["gsv.py", "cover", "--bbox", "40.999,1.999,41.002,2.002", "--spacing", spacing, "--headings", "0,180", "--out", str(out)]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(gsv, "tile_panos", fake), \
                    mock.patch.object(gsv.geo, "ll2px", side_effect=[(0, 0), (255, 511)]):
                try:
                    gsv.main()
                    code = 0
                except SystemExit as e:
                    code = e.code
            return json.loads(out.read_text()), code

    def test_every_panorama_in_the_box_thinned_by_spacing(self):
        items, code = self.run_cover(self.fake_tiles())
        self.assertEqual(code, 0)
        ids = sorted({i["id"][0] for i in items})
        self.assertEqual(ids, ["A", "D"])                       # B and C are within 25 m of A; E is outside the box
        self.assertEqual(len(items), 4)                          # two headings each
        self.assertEqual({i["heading"] for i in items}, {0.0, 180.0})

    def test_no_thinning_keeps_all(self):
        items, _ = self.run_cover(self.fake_tiles(), spacing="0")
        self.assertEqual(len({i["id"] for i in items}), 4)

    def test_a_failed_tile_is_reported_not_silently_empty(self):
        items, code = self.run_cover(self.fake_tiles(fail={(0, 1)}))
        self.assertNotEqual(code, 0)
        self.assertIn("1 tiles", str(code))
        self.assertEqual(sorted({i["id"][0] for i in items}), ["A"])


class CoverHistory(unittest.TestCase):
    """cover --history adds each panorama's historical captures: u1 is a winter photo and the current captures of its towns
    (all ranked, recall 5/5) don't show it."""

    def test_historical_captures_join_the_index_with_their_dates(self):
        rows = [("AAAAAAAAAAAAAAAAAAAAAA", 41.0, 2.0), ("DDDDDDDDDDDDDDDDDDDDDD", 41.001, 2.001)]

        def near(lat, lon, radius, proxy):
            if lat == 41.0:
                return {"id": "AAAAAAAAAAAAAAAAAAAAAA", "date": "2024-05",
                        "history": [{"id": "HHHHHHHHHHHHHHHHHHHHHH", "wgs": [41.0, 2.0], "date": "2019-01"},
                                    {"id": "DDDDDDDDDDDDDDDDDDDDDD", "wgs": [41.001, 2.001], "date": "2024-05"}]}
            return {"id": "DDDDDDDDDDDDDDDDDDDDDD", "date": "2024-05", "history": []}

        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "town.index.json"
            argv = ["gsv.py", "cover", "--bbox", "40.999,1.999,41.002,2.002", "--spacing", "0", "--headings", "0", "--history", "--out", str(out)]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(gsv, "tile_panos", lambda x, y, p, c: rows), \
                    mock.patch.object(gsv, "near", near), mock.patch.object(gsv.geo, "ll2px", side_effect=[(0, 0), (255, 255)]):
                gsv.main()
            items = json.loads(out.read_text())
        dates = {i["id"][0]: i["date"] for i in items}
        self.assertEqual(dates, {"A": "2024-05", "D": "2024-05", "H": "2019-01"})   # D is not added twice


class MalformedCoordinates(unittest.TestCase):
    """A coordinate argument without the comma ("40.1") or with a word in it ended in a ValueError traceback."""

    def _usage_error(self, *argv: str) -> str:
        import contextlib, io, os
        err = io.StringIO()
        with patch.dict(os.environ, {"GEO_PROXY": "http://127.0.0.1:9"}), patch.object(sys, "argv", ["gsv.py", *argv]), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            gsv.main()
        self.assertEqual(cm.exception.code, 2, err.getvalue())
        return err.getvalue()

    def test_each_malformed_value_names_its_argument(self):
        for argv, name in [(['near', '40.1'], 'latlon')]:
            with self.subTest(argv=" ".join(argv)):
                self.assertIn(name, self._usage_error(*argv))


if __name__ == "__main__":
    unittest.main()
