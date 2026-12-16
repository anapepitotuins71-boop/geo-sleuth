# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""poi.py offline: a free-text search must not hand back a place that isn't named what was searched (opus5 t05: 'Bella Italia'
Manchester → a Wingstop), and two names read in one photo narrow branches to the place where both are (opus5 bench2 t03)."""
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import poi  # noqa: E402

WINGSTOP = {"src": "osm", "name": "Wingstop", "city": "", "area": "", "address": "Burton Road, West Didsbury", "type": "amenity/restaurant",
            "wgs": [53.4237, -2.2397]}
BELLA = {"src": "osm", "name": "Bella Italia", "city": "", "area": "", "address": "Deansgate, Manchester", "type": "amenity/restaurant",
         "wgs": [53.4821, -2.2475]}


def row(name, lat, lon):
    return {"src": "osm", "name": name, "city": "", "area": "", "address": "", "type": "amenity/bar", "wgs": [lat, lon]}


class NameCheck(unittest.TestCase):
    def test_the_searched_name_must_be_in_the_result(self):
        self.assertFalse(poi.names_it("Bella Italia", WINGSTOP))
        self.assertTrue(poi.names_it("Bella Italia", BELLA))
        self.assertTrue(poi.names_it("bella italia", {"name": "Bella Itália Deansgate"}))      # case and accents fold
        self.assertFalse(poi.names_it("Luxx", {"name": "Luxembourg House"}))                  # word start, not any substring
        self.assertTrue(poi.names_it("万达广场", {"name": "x"}))                                 # non-Latin keywords: not checked

    def run_cli(self, *argv, results):
        def fake(kw, city, n, proxy, country):
            return results.get(kw, [])
        buf = io.StringIO()
        with patch.object(poi, "search_osm", fake), patch.object(sys, "argv", ["poi.py", *argv]), redirect_stdout(buf):
            poi.main()
        return buf.getvalue()

    def test_cli_drops_unnamed_results_unless_asked(self):
        out = self.run_cli("Bella Italia", "--sources", "osm", results={"Bella Italia": [WINGSTOP]})
        self.assertIn("Not named 'Bella Italia'", out)
        self.assertIn("0 candidates", out)
        out = self.run_cli("Bella Italia", "--sources", "osm", "--any-name", results={"Bella Italia": [WINGSTOP]})
        self.assertIn("1 candidates", out)

    def test_two_names_keep_only_the_place_where_both_are(self):
        res = {"Luxx": [row("Luxx", 52.4769, -1.9105), row("Luxx", 53.5228, -1.1335)],
               "Sibella": [row("Sibella Shisha Lounge", 53.5231, -1.1331)]}
        out = self.run_cli("Luxx", "--sources", "osm", "--with", "Sibella", results=res)
        self.assertIn("1/2 of 'Luxx'", out)
        self.assertIn("53.5228,-1.1335", out)
        self.assertNotIn("52.4769", out.split("candidates with coordinates")[1])


if __name__ == "__main__":
    unittest.main()
