# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy", "pillow-heif"]
# ///
"""Service errors must stay distinguishable from genuine empty results."""
import asyncio
import contextlib
import errno
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import baidu_pano
import gsv
import doctor
import osm
import poi
import refresh
import revimg
import terrain
import tiles


def image(size=(256, 256)):
    buf = io.BytesIO()
    Image.effect_noise(size, 30).save(buf, "PNG")
    return buf.getvalue()


class Integrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_doctor_checks_mirrors_after_status_failure(self):
        failed = subprocess.CompletedProcess([], 7, "000")
        good = {"elements": [{"type": "count", "tags": {"total": "1"}}]}
        for answer, expected in [(good, "WARN"), (None, "FAIL"), ({"elements": []}, "FAIL"),
                                 ({"elements": [{"type": "count", "tags": {"total": "0"}}]}, "FAIL"),
                                 ({"elements": [{"type": "count", "tags": "quota"}]}, "FAIL"),
                                 (dict(good, remark="timeout"), "FAIL")]:
            with self.subTest(answer=answer), patch.object(subprocess, "run", return_value=failed), \
                    patch.object(osm, "_post", return_value=(answer, "offline")) as post:
                result = doctor.probe(("Overpass", doctor.SERVICES["Overpass"]), "direct")
                self.assertEqual(result["status"], expected)
                self.assertIn("curl exit 7", result["detail"])
                self.assertTrue(post.called)
                self.assertEqual(post.call_args.args[2], "direct")
                if expected == "WARN":
                    self.assertIn("mirror", result["detail"])

    def test_overpass_http_and_schema(self):
        for body, status in [('{"elements":[]}', 429), ('{}', 200), ('{"elements":null}', 200),
                             ('{"error":"quota","elements":[]}', 200)]:
            with self.subTest(body=body, status=status):
                reply = subprocess.CompletedProcess([], 0, f"{body}\n{status}")
                with patch.object(subprocess, "run", return_value=reply):
                    data, why = osm._post("https://example.org", "node(1);out;", None, 10)
                self.assertIsNone(data)
                self.assertIn(str(status), why)
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, '{"elements":[]}\n200')):
            self.assertEqual(osm._post("https://example.org", "query", None, 10), ({"elements": []}, ""))

    def test_overpass_bad_cache(self):
        with patch.object(osm, "_post", return_value=({"elements": []}, "")) as call:
            osm.run("q", None, self.root)
            cache = next(self.root.glob("*.json"))
            cache.write_text('{"error":"rate limit"}')
            self.assertEqual(osm.run("q", None, self.root), {"elements": []})
            self.assertEqual(call.call_count, 2)

    def test_overpass_partial_not_reused_silently(self):
        part = dict(remark="timeout", elements=[dict(type="node", id=1)])
        with patch.object(osm, "_post", side_effect=[(part, ""), ({"elements": []}, "")]), contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(osm.run("q", None, self.root), part)
            self.assertIn("incomplete", err.getvalue())
            self.assertEqual(osm.run("q", None, self.root), {"elements": []})

    def test_lookup_services_missing_schema(self):
        for src, valid in (("so", '{"poi":[]}'), ("sug", '{"s":[]}')):
            with self.subTest(src=src), patch.object(sys, "argv", ["poi", "Shop", "--sources", src]), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                with patch.object(poi, "_curl", return_value=valid):
                    poi.main()
                with patch.object(poi, "_curl", return_value="{}"), self.assertRaises(RuntimeError):
                    poi.main()

    def test_unknown_poi_source(self):
        with patch.object(sys, "argv", ["poi", "Shop", "--sources", "osmm"]), \
                contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaises(SystemExit) as exc:
            poi.main()
        self.assertNotEqual(exc.exception.code, 0)

    def test_refresh_preserves_previous_table(self):
        cn = self.root / "cn"
        cn.mkdir()
        (cn / "admin.json").write_text('{"items":[]}')
        with patch.multiple(refresh, HERE=self.root/"scripts", DATA=self.root, CN=cn):
            for name in refresh.SOURCES:
                with self.subTest(name=name):
                    out = self.root / (name + ".json")
                    saved = '{"items":[],"old":true}'
                    out.write_text(saved)
                    raw = "[]" if name == "cn/admin" else "<html>service unavailable</html>" * 80
                    with self.assertRaises(SystemExit):
                        refresh.refresh(name, raw)
                    self.assertEqual(out.read_text(), saved)

    def test_refresh_truncated_document_with_parsed_rows(self):
        saved = self.root / "calling_codes.json"
        saved.write_text("original")
        partial = "<!doctype html><html lang='en'><body><table><tr><td>+34</td></tr></table>"
        with patch.multiple(refresh, HERE=self.root / "scripts", DATA=self.root), \
                patch.object(refresh, "parse_calling_codes", return_value={"34": [{"country": "Spain"}]}):
            with self.assertRaisesRegex(SystemExit, "Incomplete"):
                refresh.refresh("calling_codes", partial)
            self.assertEqual(saved.read_text(), "original")
            refresh.refresh("calling_codes", partial + "</body></html>")
            self.assertEqual(json.loads(saved.read_text())["34"], [{"country": "Spain"}])

    def test_refresh_failed_replace(self):
        path = self.root / "old.json"
        path.write_text("original")
        with patch.object(refresh, "HERE", self.root / "scripts"), \
                patch.object(os, "replace", side_effect=OSError(errno.ENOSPC, "disk full")):
            with self.assertRaises(OSError):
                refresh._write(path, {"_meta": {"count": 1}, "A": [1]})
        self.assertEqual(path.read_text(), "original")
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_stale_cache_warns(self):
        with patch.object(osm, "_post", return_value=({"elements": []}, "")):
            osm.run("q", None, self.root)
        for path in self.root.iterdir():
            os.utime(path, (1, 1))
        with patch.object(osm, "_post", side_effect=AssertionError("unexpected network")), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(osm.run("q", None, self.root), {"elements": []})
        self.assertIn("stale", err.getvalue().lower())

    def test_gsv_curl_error_even_with_body(self):
        for code in (22, 28):
            with self.subTest(code=code), patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], code, b'[[5, "generic", "Search returned no images."]]')), self.assertRaises(gsv.ServiceError):
                gsv.near(40, -3, 50, None)

    def test_gsv_corrupt_success_body(self):
        for body in (b"[[0],[]]", b"[[5],[]]", b"[[0],[null,[0,1]]]"):
            with self.subTest(body=body), patch.object(gsv, "_curl", return_value=body), self.assertRaises(gsv.ServiceError):
                gsv.near(40, -3, 50, None)

    def test_coverage_corrupt_row_not_cached(self):
        body = b")]}'\n[null,[null,[[1]]]]"
        with patch.object(gsv, "_curl", return_value=body), self.assertRaises(gsv.ServiceError):
            gsv.tile_panos(0, 0, None, self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_bad_coordinates_or_malformed_list(self):
        for src, body in (("osm", '[{"lat":"110","lon":"10"}]'), ("osm", '[{"lat":"NaN","lon":"5"}]'),
                          ("so", '{"poi":[{}]}'), ("sug", '{"s":["??"]}')):
            with self.subTest(src=src, body=body), patch.object(sys, "argv", ["poi", "Shop", "--sources", src]), \
                    patch.object(poi, "_curl", return_value=body), contextlib.redirect_stdout(io.StringIO()), \
                    self.assertRaises(RuntimeError):
                poi.main()

    def test_baidu_error_despite_null_payload(self):
        with patch.object(baidu_pano, "_get", return_value=b'{"error":"quota","content":null}'), self.assertRaises(RuntimeError):
            baidu_pano.near_bdmc(1,2)

    def test_transparent_tile_and_panorama(self):
        im = Image.new("RGBA", (256, 256), (128, 3, 200, 255))
        im.putpixel((50, 50), (255, 255, 255, 0))
        buf = io.BytesIO()
        im.save(buf, format="PNG", compress_level=0)
        data = buf.getvalue()
        p = self.root / "tile.png"
        p.write_bytes(data)
        with self.subTest(service="terrain"):
            self.assertIsNone(terrain._decode(p))
        def get(url, path, proxy):
            path.write_bytes(data)
            return True
        with self.subTest(service="tiles"), patch.object(tiles, "_get", get):
            self.assertEqual(tiles.fetch((40,-3), 10, 0, self.root/"a.jpg","google",None,self.root)["failed_tiles"],1)
        def curl(url, proxy, out):
            out.write_bytes(data)
        with patch.object(gsv, "_curl", curl), patch.object(baidu_pano, "_get", return_value=data):
            for service in (gsv, baidu_pano):
                with self.subTest(service=service.__name__), self.assertRaises(RuntimeError):
                    service.render("id", 0, w=256, h=256, pitch=0, fov=90, proxy=None,
                                   cache=self.root/service.__name__, strict=True)

    def test_wrong_size_render(self):
        payload = image((128, 128))
        def curl(url, proxy, out):
            out.write_bytes(payload)
        with patch.object(gsv, "_curl", curl), patch.object(baidu_pano, "_get", return_value=payload):
            for service in (gsv, baidu_pano):
                with self.subTest(service=service.__name__), self.assertRaises(RuntimeError):
                    service.render("id", 0, w=256, h=256, pitch=0, fov=90, proxy=None,
                                   cache=self.root/service.__name__, strict=True)

    def test_wrong_size_tile(self):
        def get(url, path, proxy):
            path.write_bytes(image((128, 128)))
            return True
        with patch.object(tiles, "_get", get):
            r = tiles.fetch((40, -3), 10, 0, self.root/"a.jpg", "google", None, self.root)
            self.assertEqual(r["failed_tiles"], 1)
            with self.assertRaises(RuntimeError):
                tiles.sheet({"x": [40, -3]}, 10, 200, 1, self.root/"b.jpg", "google", None, self.root)

    def test_render_cache_preserves_tenths(self):
        for module in (gsv, baidu_pano):
            urls = []
            def lookup(url, *args):
                urls.append(url)
                data = image()
                if module == gsv:
                    args[1].write_bytes(data)
                return data

            with self.subTest(module=module.__name__), patch.object(module, "_curl" if module == gsv else "_get", lookup):
                for yaw, pitch in [(1.1, 2), (1.3, 2), (1.3, 2.4), (1.3, 2.4)]:
                    module.render("pid", yaw, pitch, 70, 256, 256, cache=self.root / module.__name__,
                                  proxy=None, strict=True)
                self.assertEqual(len(set(urls)), 3)
                self.assertEqual(len(urls), 3)

    def test_no_blank_polar_fetch(self):
        with patch.object(tiles, "_get", return_value=False) as get, self.assertRaises((ValueError, SystemExit)):
            tiles.fetch((89, 15), 14, 0, self.root / "pole.jpg", "google", None, self.root)
        get.assert_not_called()
        self.assertFalse((self.root / "pole.jpg").exists())

    def test_polar_padding_separate_from_failures(self):
        def fake(url, path, proxy):
            path.write_bytes(image())
            return True

        with patch.object(tiles, "_get", fake), contextlib.redirect_stderr(io.StringIO()) as err:
            data = tiles.fetch((84.9, 15), 3, 1, self.root / "m.jpg", "google", None, self.root)
        self.assertEqual(data["failed_tiles"], 0)
        self.assertEqual(data.get("outside_tiles"), 3)
        self.assertIn("outside", err.getvalue().lower())

    def test_cover_spacing_is_in_metres(self):
        # 0.0007 degrees of longitude is about 13.5 metres at 80 N.
        pts = [("a", 80, 10.0001), ("b", 80, 10.0008), ("c", 80, 10.0018)]
        with patch.object(gsv, "tile_panos", side_effect=lambda *a: next(responses, [])):
            responses = iter([pts])
            result, failed = gsv.panos_in_bbox(79.9999, 10, 80.0001, 10.002, 25, None, self.root)
        self.assertEqual(failed, 0)
        self.assertEqual([x[0] for x in result], ["a", "c"])

    def test_incomplete_sheet(self):
        def get(url, path, proxy):
            if path.name.endswith("_511_511.jpg"):
                path.write_bytes(image())
                return True
            return False
        with patch.object(tiles, "_get", get), contextlib.redirect_stderr(io.StringIO()) as err:
            paths = tiles.sheet({"x": [0, 0]}, 10, 200, 1, self.root/"b.jpg", "google", None, self.root)
        self.assertTrue(paths[0].exists())
        self.assertIn("3", err.getvalue())
        self.assertIn("warning", err.getvalue().lower())

    def test_intake_reused_output_isolated(self):
        import intake
        photo = self.root / "sample.jpg"
        Image.new("RGB", (240, 180)).save(photo)
        out = self.root / "out"
        for folder in ("rev", "variants", "measure"):
            (out / folder).mkdir(parents=True)
        other = out / "variants" / "box1_old.jpg"
        other.write_bytes(photo.read_bytes())
        (out / "rev" / "sample_yandex.json").write_text('{"guess":["Spain"]}')
        (out / "ocr.json").write_text('{"items":[{"text":"Barcelona","pass":"tile","box":[0,0,50,20],"conf":0.9}]}')
        previous = dict(horizon=dict(reliable=False), camera_height=dict(m=9, sigma_m=1, source="old camera"),
                        focal=dict(hfov_deg=[45], source="guess"))
        (out / "measure" / "survey.json").write_text(json.dumps(previous))
        sent = []

        def fake(cmd, **kwargs):
            if "revimg.py" in str(cmd):
                sent.extend(cmd)
                return 1, "", "offline"
            if "measure.py" in str(cmd):
                return 1, "", "measurement failed"
            return 0, "", ""

        args = ["intake.py", str(photo), "--out-dir", str(out), "--no-ocr", "--engines", "yandex"]
        with patch.object(intake, "_run", fake), patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()):
            intake.main()
        record = json.loads((out / "intake.json").read_text())
        self.assertIn(str(photo), sent)
        for key in ("ocr", "measure", "rev", "clues"):
            with self.subTest(key=key):
                self.assertFalse(record[key], record[key])
        self.assertNotIn(str(other), sent)
        self.assertTrue(other.exists())  # respect old output
        self.assertNotIn("old camera", (out / "intake.md").read_text())

    def test_revimg_does_not_claim_previous_screenshot(self):
        manager = AsyncMock()
        manager.__aenter__.return_value = object()
        fake = SimpleNamespace(async_playwright=lambda: manager)
        browser = SimpleNamespace(new_context=AsyncMock(), close=AsyncMock())
        shot = self.root / "q01_bing.png"
        shot.write_bytes(image())
        with patch.dict(sys.modules, {"playwright.async_api": fake}), \
                patch.object(revimg, "launch_browser", AsyncMock(return_value=(browser, "test"))), \
                patch.object(revimg, "_text", AsyncMock(side_effect=TimeoutError("timeout"))):
            row, = asyncio.run(revimg.run([], [], self.root, "direct", ["Madrid"], ["bing"]))
        self.assertIn("timeout", row["error"])
        self.assertFalse(row.get("screenshot"))
        self.assertTrue(shot.is_file())

    def test_error_page_cannot_supply_keyword_links(self):
        import intake
        (self.root / "q01_bing.json").write_text('{"engine":"bing","error":"quota","links":[{"url":"x"}]}')
        row, = intake._collect_text(self.root)
        self.assertEqual(row["error"], "quota")
        self.assertFalse(row["links"])
        self.assertFalse(row["shot"])

    def test_board_ingest_failure_is_reported(self):
        import intake
        photo = self.root / "photo.jpg"
        Image.new("RGB", (200, 200)).save(photo)
        def fake(cmd, **kw):
            return (1, "", "storage unavailable") if "board.py" in str(cmd) else (0, "", "")

        args = ["intake.py", str(photo), "--out-dir", str(self.root), "--no-rev", "--no-ocr",
                "--board", str(self.root / "board.json")]
        with patch.object(intake, "_run", fake), patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()):
            intake.main()
        md = (self.root / "intake.md").read_text()
        self.assertNotIn("were recorded", md)
        self.assertIn("storage unavailable", md)
        record = json.loads((self.root / "intake.json").read_text())
        self.assertEqual(record["result"], "partial")
        self.assertIn("storage unavailable", record["status"]["board"])

    def test_failed_search_never_votes(self):
        import intake
        path = self.root / "photo_yandex.json"
        payload = {"guess": ["Image appears to contain: Spain"], "links": [{"url": "https://local.es/"}]}
        for failure in ({"error": "quota"}, {"refused": True}, {}):
            with self.subTest(failure=failure):
                path.write_text(json.dumps({**payload, **failure}))
                entries, votes = intake._collect_rev(self.root)
                self.assertEqual(len(entries), 1)
                self.assertEqual(bool(votes["country"]), not failure)
                self.assertEqual(bool(votes["link_tld"]), not failure)

    def test_revimg_unusable_page(self):
        async def read(status, text, rows):
            page = SimpleNamespace(url="https://example.org", goto=AsyncMock(return_value=SimpleNamespace(status=status)),
                                   wait_for_timeout=AsyncMock(), screenshot=AsyncMock(), close=AsyncMock(),
                                   evaluate=AsyncMock(side_effect=[text, rows]))
            return await revimg._text(SimpleNamespace(new_page=AsyncMock(return_value=page)), "bingintl", "city", self.root/"a.png")
        results = [dict(t="Shop", h="https://example.org/shop", site="example.org", s="info")]
        for status, body, rows in [(200, "", []), (429, "Quota", results), (200, "Bad gateway", [])]:
            with self.subTest(status=status, body=body):
                self.assertIn("error", asyncio.run(read(status, body, rows)))
        self.assertEqual(asyncio.run(read(200, "Shop", results))["links"][0]["title"], "Shop")


if __name__ == "__main__":
    unittest.main()
