#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Offline regressions for the network-facing scripts (gsv, baidu_pano, poi, _net): bad replies must not poison the cache
or swallow candidates. No network: every HTTP call is mocked."""
from __future__ import annotations

import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import _net  # noqa: E402
import baidu_pano  # noqa: E402
import gsv  # noqa: E402
import poi  # noqa: E402


def jpeg(color="red", size=(64, 48)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="JPEG")
    return buf.getvalue()


def padded_png(size=(200, 200)) -> bytes:
    buf = io.BytesIO()
    import random
    rnd = random.Random(1)
    im = Image.new("RGB", size)
    im.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)) for _ in range(size[0] * size[1])])
    im.save(buf, format="PNG")
    return buf.getvalue()


class GsvRenderCache(unittest.TestCase):
    def fake_curl(self, payloads):
        calls = []

        def curl(url, proxy, out=None, data=None):
            calls.append(url)
            body = payloads[min(len(calls) - 1, len(payloads) - 1)]
            if out:
                Path(out).write_bytes(body)
            return b""
        return curl, calls

    def test_error_page_is_not_cached_and_is_retried(self):
        good = padded_png()
        curl, calls = self.fake_curl([b"<html>" + b"x" * 5000 + b"</html>", good])
        with tempfile.TemporaryDirectory() as d, patch.object(gsv, "_curl", curl):
            im = gsv.render("A" * 22, 90, 0, 90, 64, 48, None, Path(d))
            self.assertEqual(im.getpixel((5, 5)), (128, 128, 128))          # gray placeholder
            self.assertEqual([p.name for p in Path(d).iterdir()], [])        # nothing left behind
            im2 = gsv.render("A" * 22, 90, 0, 90, 64, 48, None, Path(d))     # the second call asks again and gets the picture
            self.assertEqual(len(calls), 2)
            self.assertNotEqual(im2.getpixel((5, 5)), (128, 128, 128))

    def test_strict_render_raises_instead_of_returning_a_placeholder(self):
        curl, _ = self.fake_curl([b""])
        with tempfile.TemporaryDirectory() as d, patch.object(gsv, "_curl", curl):
            with self.assertRaises(RuntimeError):
                gsv.render("A" * 22, 90, 0, 90, 64, 48, None, Path(d), strict=True)

    def test_bad_file_cached_by_an_older_release_is_refetched(self):
        good = padded_png()
        curl, calls = self.fake_curl([good])
        with tempfile.TemporaryDirectory() as d, patch.object(gsv, "_curl", curl):
            bad = Path(d) / f"{'A' * 22}_90_0_90_64x48.jpg"
            bad.write_bytes(b"<html>" + b"x" * 5000)
            im = gsv.render("A" * 22, 90, 0, 90, 64, 48, None, Path(d))
            self.assertEqual(len(calls), 1)
            self.assertEqual(im.size, (200, 200))


class BaiduRenderCache(unittest.TestCase):
    def test_non_image_reply_is_not_cached(self):
        with tempfile.TemporaryDirectory() as d, patch.object(baidu_pano, "_get", lambda *a, **k: b'{"error":"rate limited"}'):
            im = baidu_pano.render("PID", 10, cache=Path(d), w=64, h=48)
            self.assertEqual(im.size, (64, 48))
            self.assertEqual(list(Path(d).iterdir()), [])                    # a later call must not trip over a bad cached file
            with self.assertRaises(RuntimeError):
                baidu_pano.render("PID", 10, cache=Path(d), w=64, h=48, strict=True)

    def test_corrupt_cached_file_is_refetched(self):
        good = padded_png()
        with tempfile.TemporaryDirectory() as d, patch.object(baidu_pano, "_get", lambda *a, **k: good):
            (Path(d) / "PID_10_10_80_64x48.jpg").write_bytes(b"{garbage")
            im = baidu_pano.render("PID", 10, cache=Path(d), w=64, h=48)
            self.assertEqual(im.size, (200, 200))


class PoiDedupe(unittest.TestCase):
    def test_unnamed_result_does_not_swallow_a_named_neighbour(self):
        rows = [{"name": "", "wgs": [30.0, 120.0]}, {"name": "Garden", "wgs": [30.0001, 120.0001]}]
        self.assertEqual([r["name"] for r in poi.dedupe(rows)], ["", "Garden"])
        rows.reverse()
        self.assertEqual(len(poi.dedupe(rows)), 2)

    def test_same_place_from_two_sources_is_merged_and_far_namesakes_are_kept(self):
        rows = [{"name": "Rose Garden", "wgs": [30.0, 120.0]}, {"name": "Rose Garden Phase 2", "wgs": [30.0003, 120.0]},
                {"name": "Rose Garden", "wgs": [31.0, 120.0]}]
        self.assertEqual([r["wgs"][0] for r in poi.dedupe(rows)], [30.0, 31.0])

    def test_error_objects_instead_of_lists_do_not_crash(self):
        with patch.object(poi, "_curl", lambda *a, **k: '{"error": "rate limited"}'):
            self.assertEqual(poi.search_osm("x", None, 5, None, ""), [])
        with patch.object(poi, "_curl", lambda *a, **k: '[1, 2]'):
            self.assertEqual(poi.search_so("x", None, 5, None), ([], []))


class Proxy(unittest.TestCase):
    def test_direct_and_explicit_proxy_arguments(self):
        self.assertEqual(_net.curl_args("direct"), ["--noproxy", "*"])
        self.assertEqual(_net.curl_args("http://p:8080"), ["--proxy", "http://p:8080", "--noproxy", ""])
        self.assertIsNone(_net.resolve_proxy(" Direct "))


if __name__ == "__main__":
    unittest.main()
