# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""signpost.py offline: a direction sign '<destination> <km>' gives a ring of settlements around each place of that name,
narrowed by the road number on the sign (opus6 tanda1 t03: '15 POUILLY-…' with a D 2x cartouche)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import signpost  # noqa: E402

KM = 1 / 110.574          # degrees of latitude per km


class Signpost(unittest.TestCase):
    def test_destinations_keep_regex_matches_only(self):
        rows = [{"name": "Pouilly-sur-Loire", "lat": "47.28", "lon": "2.95", "addresstype": "town"},
                {"name": "Pouilly", "lat": "49.05", "lon": "6.18", "addresstype": "village"},
                {"name": "Chéry-lès-Pouilly", "lat": "49.65", "lon": "3.60", "addresstype": "village"}]
        d = signpost.destinations("^Pouilly-", "FR", None, search=lambda q, c: rows)
        self.assertEqual([x["name"] for x in d], ["Pouilly-sur-Loire"])

    def test_both_geocoders_are_asked(self):
        # Nominatim alone missed Pouilly-sur-Loire (opus6 tanda1 t03); Photon had it
        nomi = [{"name": "Pouilly-en-Auxois", "lat": "47.26", "lon": "4.55", "addresstype": "village"}]
        phot = [{"name": "Pouilly-sur-Loire", "lat": 47.28, "lon": 2.96, "addresstype": "village"},
                {"name": "Pouilly-en-Auxois", "lat": 47.262, "lon": 4.556, "addresstype": "village"}]
        from unittest.mock import patch
        with patch.object(signpost, "photon", lambda q, c: phot), patch.object(signpost, "nominatim", lambda q, c: nomi):
            d = signpost.destinations("^Pouilly-", "FR", None)
        self.assertEqual(sorted(x["name"] for x in d), ["Pouilly-en-Auxois", "Pouilly-sur-Loire"])

    def test_one_failed_destination_does_not_drop_the_others(self):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        from unittest.mock import patch
        dests = [{"name": "A", "wgs": [47.0, 3.0]}, {"name": "B", "wgs": [46.0, 4.0]}]
        def run(ql):
            if "47.0," in ql:
                raise SystemExit("Overpass query failed on every mirror")
            return {"elements": [{"type": "node", "lat": 46.0 + 12 * KM, "lon": 4.0, "tags": {"name": "Kept", "place": "village"}}]}
        out = io.StringIO()
        with patch.object(signpost, "destinations", lambda *a, **k: dests), patch.object(signpost.osm, "run", lambda ql, p, c: run(ql)), \
                patch.object(sys, "argv", ["signpost.py", "--to", "x", "--km", "15"]), redirect_stdout(out), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as e:
                signpost.main()
        self.assertEqual(e.exception.code, 1)
        self.assertIn("Kept", out.getvalue())
        self.assertIn("NOT SEARCHED (Overpass failed): A", out.getvalue())

    def test_origins_in_the_ring_and_near_the_road(self):
        dest = {"name": "P", "wgs": [47.0, 3.0]}
        nodes = {"elements": [{"type": "node", "lat": 47.0 + 3 * KM, "lon": 3.0, "tags": {"name": "TooClose", "place": "village"}},
                              {"type": "node", "lat": 47.0 + 12 * KM, "lon": 3.0, "tags": {"name": "OnD24", "place": "village"}},
                              {"type": "node", "lat": 47.0 - 13 * KM, "lon": 3.0, "tags": {"name": "OffRoad", "place": "hamlet"}}]}
        road = {"elements": [{"type": "way", "tags": {"ref": "D 24"}, "geometry": [{"lat": 47.0 + 12 * KM, "lon": 3.002}]}]}
        cands = signpost.origins(dest, 15, 0.5, 1.05, "town,village,hamlet", lambda ql: nodes)
        self.assertEqual(sorted(c["name"] for c in cands), ["OffRoad", "OnD24"])        # 3 km is too close for a 15 km sign
        kept = signpost.near_road(cands, dest, 15, 1.05, "^D 2[0-9]$", 400, lambda ql: road)
        self.assertEqual([c["name"] for c in kept], ["OnD24"])
        self.assertEqual(kept[0]["road"], "D 24")


if __name__ == "__main__":
    unittest.main()
