#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Offline tests for scripts/render_reasoning.py and `board.py render`.

Run: uv run skills/orbis-terrae/tests/test_render_reasoning.py
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import render_reasoning  # noqa: E402


class RenderReasoningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.board_path = self.root / "board.json"
        self.env_path = self.root / "env.json"
        self.sun_path = self.root / "sun.json"
        self.frame_path = self.root / "frame.json"
        self.frame_path.write_text('{"ok": false}', encoding="utf-8")
        self.sun_path.write_text(json.dumps({
            "utc": "2024-06-15T14:20:00+00:00",
            "sun_azimuth": 242.4,
            "sun_elevation": 51.3,
            "shadow_bearing": 62.4,
            "shadow_ratio": 0.80,
        }), encoding="utf-8")
        self.env_path.write_text(json.dumps({
            "query": {"lat": 48.854, "lon": 2.333, "radius_m": 900, "features": {"road_type": "primary", "shops": ["Café de Flore"]}},
            "feature_count": 2,
            "candidates": [
                {
                    "rank": 1, "name": "Café de Flore", "lat": 48.85403, "lon": 2.33255, "dist_from_center_m": 35.0,
                    "score": 0.94, "matched_count": 2, "total_features": 2,
                    "matched_features": [
                        {"feature": "shop:Café de Flore", "kind": "shop", "matched": True, "quality": 1.0, "dist_m": 4.0, "detail": "Café de Flore (4 m)"},
                        {"feature": "road_type:primary", "kind": "road_type", "matched": True, "quality": 0.95, "dist_m": 10.0, "detail": "primary 'Bd Saint-Germain' (10 m)"},
                    ],
                    "unmatched_features": [],
                },
                {
                    "rank": 2, "name": "Carrefour Odéon", "lat": 48.8519, "lon": 2.3389, "dist_from_center_m": 480.0,
                    "score": 0.62, "matched_count": 1, "total_features": 2,
                    "matched_features": [], "unmatched_features": [],
                },
                {
                    "rank": 3, "name": "Rue de Rennes", "lat": 48.8495, "lon": 2.3290, "dist_from_center_m": 580.0,
                    "score": 0.51, "matched_count": 1, "total_features": 2,
                    "matched_features": [], "unmatched_features": [],
                },
            ],
        }), encoding="utf-8")

    def run_board(self, *args):
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.board_path), *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def _populate_full_board(self):
        self.run_board("init", "--photo", "street.jpg", "--case", "Render Test", "--country", "fr")
        self.run_board("envmatch", str(self.env_path), "--level", "point", "--top", "3")
        self.run_board("clue", "Awning says Café de Flore", "--kind", "text", "--status", "read", "--file", str(self.env_path))
        self.run_board("evidence", "--clue", "K2", "--for", "Café de Flore:10", "--why", "Text confirmed")
        self.run_board("clue", "Sun az 242.4° elev 51.3°, shadows toward 62.4°, ratio 0.80", "--kind", "sun", "--status", "computed", "--file", str(self.sun_path))
        self.run_board("evidence", "--clue", "K3", "--for", "Café de Flore:3", "--why", "Shadow matches")
        self.run_board("clue", "Frame mismatch", "--kind", "terrain", "--status", "computed", "--file", str(self.frame_path))
        self.run_board("exclude", "Rue de Rennes", "--clue", "K4", "--computed", str(self.frame_path), "--why", "Tower absent")
        self.run_board("falsify", "Café de Flore", "--text", "Give up if no church tower opposite")

    def test_board_render_svg_and_png_with_full_board(self):
        self._populate_full_board()
        svg_out = self.root / "out.svg"
        png_out = self.root / "out.png"
        self.run_board("render", "--out", str(svg_out))
        self.run_board("render", "--out", str(png_out))

        # Verify valid XML/SVG containing all required sections
        svg_text = svg_out.read_text(encoding="utf-8")
        root = ET.fromstring(svg_text)
        self.assertTrue(root.tag.endswith("svg"))
        for expected in (
            "Render Test",
            "Café de Flore",
            "Rue de Rennes",
            "EXCLUDED",
            "Sun &amp; Shadow Geometry",
            "242.4°",
            "62.4°",
            "shop:Café de Flore",
            "envmatch",
            "K1", "K2", "K3", "K4",
        ):
            self.assertIn(expected, svg_text)

        # Verify PNG is valid, readable, non-trivial raster image at requested width
        self.assertTrue(png_out.is_file())
        with Image.open(png_out) as im:
            self.assertEqual(im.format, "PNG")
            self.assertEqual(im.width, 1400)
            self.assertGreater(im.height, 700)
            # Confirm image has real rendered contrast, not blank
            extrema = im.getextrema()
            self.assertTrue(any(hi - lo > 100 for lo, hi in extrema))

    def test_render_gracefully_handles_minimal_board_without_coords_sun_or_envmatch(self):
        self.run_board("init", "--photo", "minimal.jpg", "--case", "Minimal Board")
        self.run_board("add", "Spain", "France", "--level", "country")
        self.run_board("clue", "Observed yellow bollard", "--kind", "pattern", "--status", "observed")
        self.run_board("evidence", "--clue", "K1", "--for", "France:3", "--why", "French bollard")

        svg_out = self.root / "minimal.svg"
        png_out = self.root / "minimal.png"
        self.run_board("render", "--out", str(svg_out))
        self.run_board("render", "--out", str(png_out))

        svg_text = svg_out.read_text(encoding="utf-8")
        ET.fromstring(svg_text)
        self.assertIn("France", svg_text)
        self.assertNotIn("Sun &amp; Shadow Geometry", svg_text)
        self.assertIn("No candidate coordinates", svg_text)
        with Image.open(png_out) as im:
            self.assertEqual(im.format, "PNG")

    def test_sun_extraction_from_text_and_cli_override(self):
        b = {
            "case": "Sun text",
            "photo": "p.jpg",
            "candidates": {"Spot": {"level": "point", "status": "open", "center": [40.4, -3.7]}},
            "clues": {"K1": {"kind": "sun", "status": "computed", "text": "sun azimuth 185°, elevation 45°, shadow toward 5°", "used": True}},
            "evidence": [{"id": "E1", "clue": "K1", "candidate": "Spot", "lr": 4.0, "why": "shadow"}],
            "falsify": {},
        }
        view = render_reasoning.extract_board_view(b)
        self.assertIsNotNone(view["sun"])
        self.assertAlmostEqual(view["sun"]["sun_azimuth"], 185.0)
        self.assertAlmostEqual(view["sun"]["shadow_bearing"], 5.0)
        self.assertAlmostEqual(view["sun"]["shadow_ratio"], 1.0, places=2)

        # CLI override
        view2 = render_reasoning.extract_board_view(b, sun_override={"sun_azimuth": 120.0})
        self.assertAlmostEqual(view2["sun"]["sun_azimuth"], 120.0)

    def test_sun_extraction_native_sun_py_pos_locate_and_spanish_text(self):
        # Native sun.py pos output uses shadow_len_per_1m
        pos_file = self.root / "sun_pos.json"
        pos_file.write_text(json.dumps({
            "utc": "2024-06-15T14:20+00:00",
            "sun_azimuth": 242.4,
            "sun_elevation": 51.2,
            "shadow_len_per_1m": 0.804,
            "shadow_bearing": 62.4,
        }), encoding="utf-8")
        b_pos = {
            "case": "Sun pos", "photo": "p.jpg",
            "candidates": {"S": {"level": "point", "status": "open", "center": [48.85, 2.33]}},
            "clues": {"K1": {"kind": "sun", "status": "computed", "text": "solar check", "file": str(pos_file), "used": True}},
            "evidence": [], "falsify": {},
        }
        v_pos = render_reasoning.extract_board_view(b_pos, board_dir=self.root)
        self.assertAlmostEqual(v_pos["sun"]["shadow_ratio"], 0.804, places=3)

        # Native sun.py locate output uses target_sun_azimuth & target_elev
        loc_file = self.root / "sun_loc.json"
        loc_file.write_text(json.dumps({"target_sun_azimuth": 150.0, "target_elev": 45.0}), encoding="utf-8")
        b_loc = {
            "case": "Sun loc", "photo": "p.jpg",
            "candidates": {"S": {"level": "point", "status": "open", "center": [40.4, -3.7]}},
            "clues": {"K1": {"kind": "sun", "status": "computed", "text": "locate", "file": str(loc_file), "used": True}},
            "evidence": [], "falsify": {},
        }
        v_loc = render_reasoning.extract_board_view(b_loc, board_dir=self.root)
        self.assertAlmostEqual(v_loc["sun"]["sun_azimuth"], 150.0)
        self.assertAlmostEqual(v_loc["sun"]["shadow_bearing"], 330.0)
        self.assertAlmostEqual(v_loc["sun"]["shadow_ratio"], 1.0, places=2)

        # Spanish ratio 1:X text fallback
        b_es = {
            "case": "Sol ES", "photo": "p.jpg",
            "candidates": {"S": {"level": "point", "status": "open", "center": [40.4, -3.7]}},
            "clues": {"K1": {"kind": "sun", "status": "computed", "text": "azimut solar 210°, elevación 35°, sombra hacia 30°, relación 1:1.43", "used": True}},
            "evidence": [], "falsify": {},
        }
        v_es = render_reasoning.extract_board_view(b_es)
        self.assertAlmostEqual(v_es["sun"]["sun_azimuth"], 210.0)
        self.assertAlmostEqual(v_es["sun"]["shadow_ratio"], 1.43, places=2)

    def test_scale_bar_pixel_width_matches_labeled_distance_exactly(self):
        for m_per_px in (0.4, 1.2, 4.5, 14.0, 48.0, 220.0):
            dist_m, px = render_reasoning._choose_scale_bar(m_per_px)
            self.assertAlmostEqual(px * m_per_px, dist_m, places=5)
            self.assertGreaterEqual(px, 30.0)
            self.assertLessEqual(px, 160.0)

    def test_render_schematic_vector_basemap_elevation_profile_and_dark_theme(self):
        # Enrich env.json with schematic vector layers and ambiguity
        raw = json.loads(self.env_path.read_text(encoding="utf-8"))
        raw["ambiguity"] = {"level": "low", "specificity": 0.92}
        raw["schematic"] = {
            "roads_major": [[[48.8535, 2.3310], [48.8545, 2.3340]]],
            "water": [[[48.8560, 2.3300], [48.8565, 2.3360]]],
            "top_feature_pins": [{"feature": "shop:Café de Flore", "kind": "shop", "label": "Café de Flore", "lat": 48.8541, "lon": 2.3327, "dist_m": 12.0}],
        }
        self.env_path.write_text(json.dumps(raw), encoding="utf-8")
        self._populate_full_board()

        svg_light = self.root / "vec_light.svg"
        svg_dark = self.root / "vec_dark.svg"
        png_dark = self.root / "vec_dark.png"
        svg_nobase = self.root / "nobase.svg"
        self.run_board("render", "--out", str(svg_light), "--theme", "light")
        self.run_board("render", "--out", str(svg_dark), "--theme", "dark")
        self.run_board("render", "--out", str(png_dark), "--theme", "dark")
        self.run_board("render", "--out", str(svg_nobase), "--no-basemap")

        txt_l = svg_light.read_text(encoding="utf-8")
        ET.fromstring(txt_l)
        self.assertIn("<polyline", txt_l)
        self.assertIn("Vector OSM schematic (pure Python)", txt_l)
        self.assertIn("ELEVATION PROFILE", txt_l)
        self.assertIn("low ambiguity", txt_l)
        self.assertIn("EXCLUDED (K4)", txt_l)

        txt_nb = svg_nobase.read_text(encoding="utf-8")
        self.assertNotIn("<polyline", txt_nb)

        txt_d = svg_dark.read_text(encoding="utf-8")
        self.assertIn("#0B1120", txt_d)
        with Image.open(png_dark) as im:
            self.assertEqual(im.format, "PNG")
            # Dark theme background should have low corner luminance
            r, g, b = im.getpixel((10, im.height - 10))[:3]
            self.assertLess((r + g + b) / 3.0, 50.0)


if __name__ == "__main__":
    unittest.main()
