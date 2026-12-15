#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy", "opencv-python-headless", "torch"]
# ///
"""Offline descriptor and geometric verification regressions; no model download."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import match


class RendererOverlayTests(unittest.TestCase):
    def test_each_renderer_owns_its_overlay_and_plain_images_have_none(self):
        import baidu_pano
        import gsv
        box = (.8, 0., 1., .1)
        self.assertIsNone(match._overlay(None))
        self.assertIsNone(match._overlay('gsv'))
        with patch.object(baidu_pano, 'LOGO_BOX', box):
            self.assertEqual(match._overlay('baidu'), box)
        with patch.object(gsv, 'LOGO_BOX', box, create=True):
            self.assertEqual(match._overlay('gsv'), box)


class CandidateLoadingTests(unittest.TestCase):
    def test_empty_items_file_is_a_clear_error_not_an_index_error(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "empty.index.json"
            f.write_text(json.dumps([]), encoding="utf-8")
            args = SimpleNamespace(images=None, items=str(f), panos=None, spread_headings=None, max_candidates=400,
                                   toward=None, render=None, proxy=None, cache=d)
            with self.assertRaises(SystemExit) as cm:
                match._load_candidates(args)
            self.assertIn("no candidates", str(cm.exception))

    def test_failed_renders_are_skipped_not_ranked_as_gray_placeholders(self):
        import baidu_pano
        import tempfile
        with tempfile.TemporaryDirectory() as d, patch.object(baidu_pano, "_get", side_effect=RuntimeError("curl exit 28")):
            got = match._render_items([{"id": "PID", "heading": 10}], "baidu", None, Path(d))
        self.assertEqual(got, [None])


class SiftTests(unittest.TestCase):
    def projected_matches(self, H, repeated=False):
        pa = np.float32([(x, y) for x in (20, 40, 60, 70) for y in (20, 40, 60)])
        pb = cv2.perspectiveTransform(pa[None], np.asarray(H, np.float64))[0]
        if repeated:
            pb = np.tile(pb[:3], (4, 1))
        descriptors = np.random.default_rng(1).random((len(pa), 128)).astype(np.float32)
        sift = SimpleNamespace(detectAndCompute=lambda *args: None)
        keypoints = lambda pts: [cv2.KeyPoint(float(x), float(y), 2) for x, y in pts]
        im = Image.new("RGB", (1024, 768))
        with patch.object(cv2, "SIFT_create", return_value=sift), patch.object(
            sift, "detectAndCompute", side_effect=[(keypoints(pa), descriptors), (keypoints(pb), descriptors)]
        ):
            if repeated:
                with patch.object(cv2, "findHomography", return_value=(np.eye(3), np.ones((len(pa), 1), np.uint8))):
                    return match.sift_inliers(im, im)
            return match.sift_inliers(im, im)

    def test_valid_perspective_with_negative_affine_minor_is_kept(self):
        self.assertEqual(self.projected_matches([[-1, 0, 300], [0, 1, 0], [-0.01, 0, 1]]), (12, 12))

    def test_mirrored_perspective_with_positive_affine_minor_is_rejected(self):
        self.assertEqual(self.projected_matches([[1, 0, 300], [0, 1, 0], [0.01, 0, 1]]), (0, 12))

    def test_affine_and_mirrored_matches(self):
        self.assertEqual(self.projected_matches([[1, 0, 25], [0, 1, 12], [0, 0, 1]]), (12, 12))
        self.assertEqual(self.projected_matches([[-1, 0, 300], [0, 1, 0], [0, 0, 1]]), (0, 12))

    def test_collapsed_matches_are_rejected(self):
        self.assertEqual(self.projected_matches(np.eye(3), repeated=True), (0, 12))

    def test_real_texture_survives_perspective(self):
        rng = np.random.default_rng(8)
        a = cv2.GaussianBlur(rng.integers(0, 256, (480, 640, 3), np.uint8), (3, 3), 0)
        b = cv2.warpPerspective(a, np.array([[.9, .06, 15], [-.04, .95, 20], [.0001, .0002, 1]]), (640, 480))
        self.assertGreater(match.sift_inliers(Image.fromarray(a), Image.fromarray(b))[0], 100)

    def test_logo_only_matches_do_not_verify_a_place(self):
        rng = np.random.default_rng(42)
        a = np.full((768, 1024), 128, np.uint8)
        a[718:768, :120] = cv2.resize(rng.integers(0, 256, (25, 60), np.uint8), (120, 50), interpolation=cv2.INTER_CUBIC)
        im = Image.fromarray(a)
        self.assertGreaterEqual(match.sift_inliers(im, im)[0], 15)
        self.assertEqual(match.sift_inliers(im, im, skip_b=match._overlay("baidu")), (0, 0))

    def test_blank_images_have_no_match(self):
        im = Image.new("RGB", (640, 480), "gray")
        self.assertEqual(match.sift_inliers(im, im), (0, 0))


class DescriptorTests(unittest.TestCase):
    def test_dino_halves_have_equal_weight_across_batches(self):
        emb = match.Embedder.__new__(match.Embedder)
        emb.method, emb.dev, emb.torch = "dino", "cpu", torch
        hidden = torch.tensor([[[3., 4.], [0., 2.], [0., 2.]]])
        emb.model = lambda pixel_values: SimpleNamespace(last_hidden_state=hidden.repeat(len(pixel_values), 1, 1))
        images = [Image.new("RGB", (80, 60)), Image.new("RGB", (100, 70))]
        features = emb.embed(images, multi=True, batch=3)
        self.assertEqual(features.shape, (2, 4, 4))
        np.testing.assert_allclose(np.linalg.norm(features, axis=-1), 1, atol=1e-6)
        np.testing.assert_allclose(features[0, 0], np.array([.6, .8, 0, 1]) / np.sqrt(2), atol=1e-6)
        np.testing.assert_allclose(features, np.broadcast_to(features[0, 0], features.shape))


class RecallTests(unittest.TestCase):
    def test_probes_are_distinct_panoramas_and_reproducible(self):
        items = [{"id": f"p{i % 4}", "heading": 90 * (i % 3)} for i in range(12)]
        a = match._pick_probes(items, 3, 1)
        self.assertEqual(len({p["id"] for p in a}), 3)
        self.assertEqual([p["id"] for p in a], [p["id"] for p in match._pick_probes(items, 3, 1)])
        self.assertEqual(len(match._pick_probes(items, 10, 1)), 4)

    def test_summary_counts_only_ranked_hits_within_k(self):
        res = match._recall_summary([{"id": "a", "rank": 1, "inliers": 281}, {"id": "b", "rank": 7, "inliers": 3},
                                     {"id": "c", "rank": None, "inliers": None}])
        self.assertEqual((res["top5"], res["n"]), (1, 3))


class ShiftedRecallTests(unittest.TestCase):
    """recall --shift-m renders the probe from another panorama D m away. On Limoges (opus5 t07) the plain probe style passes
    on whole-town indexes while the real photo's place, a panorama 15-23 m off, ranked 23rd of 528 with 0 inliers."""

    def test_the_query_comes_from_a_different_panorama_about_d_metres_away(self):
        item = {"id": "SELF", "wgs": [41.0, 2.0], "heading": 90}
        around = [("SELF", 41.0, 2.0, 0.0), ("NEAR", 41.00018, 2.0, 20.0), ("FAR", 41.0009, 2.0, 100.0)]
        with patch.object(match, "_panos_around", lambda la, lo, lo_d, hi_d, proxy, cache: [a for a in around if lo_d <= a[3] <= hi_d]):
            q = match._shift_query(item, 20, None, Path("."))
        self.assertEqual(q[0], "NEAR")

    def test_found_counts_a_hit_near_the_query_camera_not_the_probe_id(self):
        rows = [{"rank": 1, "wgs": [41.0009, 2.0]}, {"rank": 2, "wgs": [41.00005, 2.0]}]
        self.assertEqual(match._found_near(rows, (41.0, 2.0), 35), 2)
        self.assertIsNone(match._found_near(rows[:1], (41.0, 2.0), 35))


class RingTests(unittest.TestCase):
    """opus5 bench2 t04: the box around 'the Bulevar' ended ~800 m short of the mural; rings widen until a match or the last radius."""

    def run_rings(self, hit_ring, radii="300,600,1200"):
        import tempfile, json
        lat, lon = 44.11, 15.24
        m = 1 / 110574
        panos = [("A" * 22, lat + 100 * m, lon), ("B" * 22, lat + 450 * m, lon), ("C" * 22, lat + 900 * m, lon), ("D" * 22, lat + 5000 * m, lon)]
        ranked = []

        def rank(a):
            items = json.loads(Path(a.items).read_text())
            ranked.append(sorted({it["id"][0] for it in items}))
            ring = int(a.out.split(".ring")[1].split(".")[0])
            Path(a.out).write_text(json.dumps([{"id": it["id"], "wgs": it["wgs"], "heading": it["heading"],
                                                "inliers": 40 if ring == hit_ring else 3} for it in items]))

        with tempfile.TemporaryDirectory() as t, patch.object(match, "cmd_rank", rank), \
                patch("gsv.panos_in_bbox", lambda *a, **k: (panos, 0), create=True):
            import gsv  # noqa: F401
            args = SimpleNamespace(query="q.jpg", center=f"{lat},{lon}", radii=radii, spacing=25, headings="0,180", render="gsv",
                                   pitch=0, fov=100, max_candidates=400, keep=80, method="dino", refine_top=30, min_inliers=15,
                                   top=10, out=str(Path(t) / "rings.json"), proxy=None, cache=Path(t))
            match.cmd_rings(args)
            return ranked, json.loads(Path(args.out).read_text())

    def test_stops_at_the_first_ring_with_a_match(self):
        ranked, s = self.run_rings(hit_ring=2)
        self.assertEqual(ranked, [["A"], ["B"]])                 # ring 3 never ranked; each ring holds only its annulus
        self.assertEqual(s["found"]["ring"], 2)
        self.assertEqual(s["rings"][1]["views"], 2)

    def test_exhausts_the_radius_when_nothing_matches(self):
        ranked, s = self.run_rings(hit_ring=9)
        self.assertEqual(ranked, [["A"], ["B"], ["C"]])           # D at 5 km is outside the last radius
        self.assertIsNone(s["found"])


if __name__ == "__main__":
    unittest.main()
