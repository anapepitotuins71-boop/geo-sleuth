# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif", "tzdata"]
# ///
"""Offline evidence integrity, metadata checks and bounded OCR searches."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import board
import exif
import osm
import _timeclues as tc


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.p = self.root / "board.json"

    def cli(self, module, *args):
        with patch.object(sys, "argv", [module.__name__, *map(str, args)]), contextlib.redirect_stdout(io.StringIO()) as out:
            module.main()
            return out.getvalue()


class Provenance(Case):
    def run_board(self, *args):
        return self.cli(board, "--board", self.p, *args)

    def setUp(self):
        super().setUp()
        self.run_board("init", "--photo", "test.jpg")
        self.run_board("add", "A", "B", "--level", "city")

    def clue(self, index, content, *args):
        path = self.root / str(index)
        path.write_bytes(content)
        self.run_board("clue", f"crop {index}", "--kind", "text", "--status", "read", "--file", path, *args)
        self.run_board("evidence", "--clue", f"K{index}", "--for", "A:3")
        return path

    def top(self):
        return board._scores(json.loads(self.p.read_text()), "city", "none")[0]

    def test_copies_and_origins_transitive(self):
        self.clue(1, b"one")
        self.clue(2, b"one", "--origin", "shop sign")
        self.clue(3, b"two", "--origin", "SHOP  SIGN")
        self.clue(4, b"three")
        audit = json.loads(self.run_board("provenance", "--json"))
        self.assertEqual(audit["shared"], [["K1", "K2", "K3"]])
        self.assertIn("shared content", self.run_board("check"))
        self.assertEqual(self.top()["n_support"], 2)
        self.assertAlmostEqual(self.top()["share"], .9, places=3)

    def test_miss_is_coverage_only(self):
        for i, kind in enumerate(("search-miss", "search-failed"), 1):
            self.run_board("clue", "No hits within Sol", "--kind", kind, "--status", "inferred")
            with self.subTest(kind=kind), self.assertRaisesRegex(SystemExit, "coverage"):
                self.run_board("evidence", "--clue", f"K{i}", "--against", "A:0.2")
        data = json.loads(self.p.read_text())
        self.assertEqual(data["evidence"], [])
        data["evidence"] = [{"clue": "K1", "candidate": "A", "lr": .1}]
        self.p.write_text(json.dumps(data))
        self.assertIn("FAIL K1", self.run_board("check"))
        self.assertAlmostEqual(self.top()["share"], .5)

    def test_empty_file_never_releases_city(self):
        self.clue(1, b"")
        data = json.loads(self.p.read_text())
        data["candidates"]["A"]["bbox"] = [42, -4, 42.01, -3.99]
        row = dict(name="A", ev=data["evidence"])
        self.assertIsNone(board._city_release(data, [row], [row], ["no road or point match"]))

    def test_replaced_file(self):
        path = self.clue(1, b"before")
        self.assertEqual(json.loads(self.p.read_text())["clues"]["K1"]["sha256"], hashlib.sha256(b"before").hexdigest())
        path.write_bytes(b"after!")
        self.assertEqual(json.loads(self.run_board("provenance", "--json"))["changed"], ["K1"])
        self.assertEqual(self.top()["n_support"], 0)

    def test_old_board_and_attached_copies(self):
        a = self.clue(1, b"x")
        b = self.clue(2, b"y")
        data = json.loads(self.p.read_text())
        for c in data["clues"].values():
            c.pop("sha256")
        self.p.write_text(json.dumps(data))
        self.assertEqual(self.top()["n_support"], 2)
        b.write_bytes(a.read_bytes())
        self.assertEqual(self.top()["n_support"], 1)


class Consistency(Case):
    def test_no_metadata_is_not_validated(self):
        image = self.root / "plain.jpg"
        Image.new("RGB", (240, 150)).save(image)
        report = json.loads(self.cli(exif, image, "--check"))
        self.assertIn("clocks", report["skipped"])
        self.assertIn("gps_offset", report["skipped"])
        self.assertFalse(report["checked"])
        self.assertIn("Skipped", self.cli(exif, image, "--text"))
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            self.cli(exif, self.root / "missing", "--check")

    def test_bad_date_and_editing(self):
        image = self.root / "edited.jpg"
        tags = Image.Exif()
        tags[305] = "GIMP"
        tags[0x8769] = {36867: "2025:02:29 21:00:00", 36881: "+01:99"}
        Image.new("RGB", (240, 150)).save(image, exif=tags)
        report = json.loads(self.cli(exif, image, "--check"))
        self.assertTrue({"editing", "original", "offset_original"} <= {r["check"] for r in report["issues"]}, report)
        self.assertIn("time", json.loads(self.cli(exif, image)))

    def test_zone_and_shadow(self):
        data = {"gps_wgs84": [40.4168, -3.7038], "time": {"original": "2026:07:04 14:00:00", "offset_original": "+02:00"}}
        good = exif.consistency(data, 0)
        self.assertIn("gps_offset", good["checked"])
        self.assertIn("shadow", good["checked"])
        self.assertFalse(good["issues"], good)
        data["time"]["offset_original"] = "-10:00"
        bad = exif.consistency(data, 0)
        self.assertEqual({r["check"] for r in bad["issues"]}, {"gps_offset", "shadow"})
        del data["time"]["offset_original"]
        self.assertIn("shadow", exif.consistency(data, 55)["skipped"])

    def test_preview_equal_aspect_but_different_pixels(self):
        raw = io.BytesIO()
        Image.new("RGB", (30, 20), "white").save(raw, "JPEG")
        data = raw.getvalue()
        class Tags:
            def get_ifd(self, key):
                return {0x0201: 2, 0x0202: len(data)}
        for color, expected in (("black", True), ("white", False)):
            image = Image.new("RGB", (300, 200), color)
            image.info["exif"] = b"XX" + data
            th = exif.thumbnail(image, Tags(), self.p, None)
            self.assertFalse(th["aspect_differs"])
            self.assertEqual(bool(exif.consistency({"thumbnail": th})["issues"]), expected)

    def test_impossible_gps_time(self):
        self.assertIsNone(tc.gps_utc("2026:03:21", [42, 91, 0]))
        self.assertIsNotNone(tc.gps_utc("2026:03:21", [12, 59, 59.4]))

    def test_bad_offset_minutes(self):
        self.assertIsNone(tc.parse_offset("+01:99"))
        self.assertEqual(tc.parse_offset("+01:45"), 105)


class OCR(Case):
    def setUp(self):
        super().setUp()
        self.candidate = {"bbox": [40, -4, 41, -3], "scan_bbox": [40.4159, -3.7055, 40.4178, -3.7023]}
        self.intake = self.root / "intake.json"
        self.intake.write_text(json.dumps({"ocr": [{"text": "Puerta del Sol"}]}))
        self.args = ["ocr", self.intake, "--candidate", "Sol", "--board", self.p]

    def search(self, *args):
        self.p.write_text(json.dumps({"candidates": {"Sol": self.candidate}}))
        return self.cli(osm, *self.args, *args)

    def test_recorded_search_and_no_result(self):
        reply = json.loads((Path(__file__).parent / "data/overpass-sol.json").read_text())
        with patch.object(osm, "run", return_value=reply) as service:
            result = json.loads(self.search("--json"))
            self.assertEqual(result["hits"][0]["osm"], "node/510141904")
            self.assertEqual(result["hits"][0]["center"], [40.4166278, -3.7047732])
            self.assertIn("addr:street", result["hits"][0]["tags"])
            self.assertIn("40.4159,-3.7055,40.4178,-3.7023", service.call_args.args[0])
            service.return_value = {"elements": []}
            self.assertIn("cannot exclude", self.search())
            service.return_value = {"remark": "timeout", "elements": []}
            with self.assertRaises(SystemExit):
                self.search()

    def test_no_query_on_bad_input(self):
        with patch.object(osm, "run", side_effect=AssertionError("unexpected network")):
            for bb in (None, [10, 4, 9, 8], [-40, -50, 40, 50], [0, 0, 1, float("nan")]):
                self.candidate = {"bbox": bb}
                with self.subTest(box=bb), self.assertRaises(SystemExit):
                    self.search()
            self.candidate = {"bbox": [0, 0, 1, 1]}
            self.intake.write_text('{"ocr":[]}')
            with self.assertRaises(SystemExit):
                self.search()

    def test_language_variants_and_escaping(self):
        for phrase in ("Praza Maior", "Praça Maior", "Plaça Maior"):
            self.assertEqual(osm._ocr_pattern(phrase), osm._ocr_pattern("Plaza Maior"))
        self.assertEqual(osm._ocr_pattern("Carrer Alba"), osm._ocr_pattern("Alba kalea"))
        self.assertEqual(osm._ocr_pattern("Café"), osm._ocr_pattern("cafe"))
        self.assertNotIn(";", osm._ocr_pattern('x"];out;node(123);'))
        self.candidate = {"bbox": [0, 179.99, .01, -179.99]}
        with patch.object(osm, "run", side_effect=AssertionError("unexpected network")):
            result = json.loads(self.search("--json", "--dry-run"))
        self.assertEqual(result["query"].count("nwr["), 2)
        self.assertNotIn("hits", result)
        self.assertEqual(result["status"], "planned")


if __name__ == "__main__":
    unittest.main()
