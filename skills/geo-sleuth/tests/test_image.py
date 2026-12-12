#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
"""Offline regressions for imgprep.py crop clamping and ocr.py pass merging (fake OCR backend)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import imgprep  # noqa: E402
import ocr  # noqa: E402


class CropClamping(unittest.TestCase):
    def test_box_beyond_the_image_is_clipped_not_padded_with_black(self):
        im = Image.new("RGB", (1000, 500), "white")
        out = imgprep.zoom(im, (900, 400, 1100, 600), 2)
        self.assertEqual(out.size, (200, 200))                       # 100x100 inside the photo, not 200x200 with black padding
        self.assertNotIn((0, 0, 0), {out.getpixel((x, y)) for x in (0, 100, 199) for y in (0, 100, 199)})

    def test_negative_corner_is_clipped(self):
        im = Image.new("RGB", (100, 100), "white")
        self.assertEqual(imgprep.zoom(im, (-50, -50, 50, 50), 1).size, (50, 50))

    def test_box_outside_the_image_is_a_clear_error(self):
        with self.assertRaises(SystemExit) as cm:
            imgprep.zoom(Image.new("RGB", (100, 100)), (200, 200, 300, 300), 2)
        self.assertIn("outside", str(cm.exception))

    def test_piers_cols_outside_the_image_is_a_clear_error(self):
        with self.assertRaises(SystemExit):
            imgprep.piers(Image.new("RGB", (100, 50), "gray"), (10, 20), (200, 300), 20, 12, 61, "auto")


class FakeBackend:
    name = "fake"

    def __init__(self, by_size):
        self.by_size = by_size

    def run(self, im):
        return list(self.by_size.get(im.size, []))


class OcrMerge(unittest.TestCase):
    def test_text_read_in_the_full_pass_stays_labelled_full_when_zoom_confirms_it(self):
        im = Image.new("RGB", (100, 100))
        be = FakeBackend({(100, 100): [{"text": "STOP", "conf": 0.5, "box": [10, 10, 50, 30]}],
                          (200, 200): [{"text": "STOP", "conf": 0.9, "box": [20, 20, 100, 60]}]})
        found = ocr.recognize(im, be, 2, (1, 1), 0.3)
        self.assertEqual([(f["text"], f["pass"], f["conf"]) for f in found], [("STOP", "full", 0.9)])

    def test_different_text_read_after_zooming_is_labelled_as_zoom_only(self):
        im = Image.new("RGB", (100, 100))
        be = FakeBackend({(100, 100): [{"text": "ST0P", "conf": 0.4, "box": [10, 10, 50, 30]}],
                          (200, 200): [{"text": "STOP", "conf": 0.9, "box": [20, 20, 100, 60]}]})
        found = ocr.recognize(im, be, 2, (1, 1), 0.3)
        self.assertEqual([(f["text"], f["pass"]) for f in found], [("STOP", "up")])

    def test_tile_boxes_are_mapped_back_to_the_original_frame(self):
        im = Image.new("RGB", (200, 100))
        # 2 tiles side by side, each upscaled x2: the right tile starts at x=90 (100 - 10% overlap)
        class Second(FakeBackend):
            calls = 0

            def run(self, img):
                self.calls += 1
                return [{"text": "EXIT", "conf": 0.8, "box": [20, 40, 100, 80]}] if self.calls == 3 else []   # full pass, left tile, right tile

        found = ocr.recognize(im, Second({}), 0, (1, 2), 0.3)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["box"], [100, 20, 140, 40])


if __name__ == "__main__":
    unittest.main()
