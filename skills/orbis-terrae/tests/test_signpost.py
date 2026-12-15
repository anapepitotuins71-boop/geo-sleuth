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
