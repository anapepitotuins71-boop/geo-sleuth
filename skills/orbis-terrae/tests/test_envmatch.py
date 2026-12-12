#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Offline tests for envmatch.py (mocked Overpass, cache with request cap, all 10 features) and board.py envmatch integration.

Run: uv run skills/orbis-terrae/tests/test_envmatch.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS = TESTS_DIR.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import board  # noqa: E402
import envmatch  # noqa: E402
import osm  # noqa: E402


LAT0, LON0 = 48.8540, 2.3325


def ll_offset(dx_m: float, dy_m: float, lat0: float = LAT0, lon0: float = LON0) -> tuple[float, float]:
    ky = 110574.0
    kx = 111320.0 * math.cos(math.radians(lat0))
    return (round(lat0 + dy_m / ky, 6), round(lon0 + dx_m / kx, 6))


def way(eid: int, tags: dict, xy_pts: list[tuple[float, float]], nodes: list[int] | None = None) -> dict:
    geom = [{"lat": a, "lon": b} for a, b in (ll_offset(x, y) for x, y in xy_pts)]
    el = {"type": "way", "id": eid, "tags": tags, "geometry": geom}
    if nodes is not None:
        el["nodes"] = nodes
    return el


def node(eid: int, tags: dict, x: float, y: float) -> dict:
    lat, lon = ll_offset(x, y)
    return {"type": "node", "id": eid, "lat": lat, "lon": lon, "tags": tags}


class OverpassCacheAndBudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache_dir = Path(self.tmp.name) / "cache"

    def test_cache_hit_does_not_consume_request_budget(self):
        calls = []

        def fake_post(ep, ql, proxy, timeout):
            calls.append((ep, ql))
            return {"elements": [{"type": "node", "id": len(calls), "lat": LAT0, "lon": LON0, "tags": {"name": "Shop"}}]}, ""

        client = envmatch.OverpassCache(self.cache_dir, max_requests=1, min_interval=0.0)
        with patch.object(osm, "_post", side_effect=fake_post):
            d1, hit1 = client.query("[out:json];node(1);out;")
            d2, hit2 = client.query("[out:json];node(1);out;")
            self.assertFalse(hit1)
            self.assertTrue(hit2)
            self.assertEqual(d1, d2)
            self.assertEqual(len(calls), 1)
            self.assertEqual(client.requests_in_window(), 1)
            self.assertEqual(client.remaining_requests(), 0)
            # An uncached query must be rejected by the cap, while cached queries keep working
            with self.assertRaises(envmatch.RequestLimitError):
                client.query("[out:json];node(2);out;")
            d3, hit3 = client.query("[out:json];node(1);out;")
            self.assertTrue(hit3)
            self.assertEqual(d3, d1)

    def test_budget_persists_across_instances_and_recovers_corrupt_cache(self):
        def fake_post(ep, ql, proxy, timeout):
            return {"elements": [{"type": "node", "id": 99}]}, ""

        c1 = envmatch.OverpassCache(self.cache_dir, max_requests=2, min_interval=0.0)
        with patch.object(osm, "_post", side_effect=fake_post):
            c1.query("[out:json];node(10);out;")
            c1.query("[out:json];node(11);out;")

        # New process/instance pointing to same cache sees 2/2 already consumed
        c2 = envmatch.OverpassCache(self.cache_dir, max_requests=2, min_interval=0.0)
        with patch.object(osm, "_post", side_effect=fake_post):
            with self.assertRaises(envmatch.RequestLimitError):
                c2.query("[out:json];node(12);out;")

        # Corrupt cache file is safely ignored and refetched when budget allows
        c3 = envmatch.OverpassCache(self.cache_dir, max_requests=5, min_interval=0.0)
        ql = "[out:json];node(10);out;"
        c3._key_path(ql).write_text('{"data": {"elements": [{"bad', encoding="utf-8")
        with patch.object(osm, "_post", side_effect=fake_post) as post:
            data, hit = c3.query(ql)
            self.assertFalse(hit)
            self.assertEqual(data["elements"][0]["id"], 99)
            self.assertEqual(post.call_count, 1)

    def test_mirror_failover_and_error_not_cached(self):
        calls = []

        def fake_post(ep, ql, proxy, timeout):
            calls.append(ep)
            if ep == osm.ENDPOINTS[0]:
                return None, "HTTP 504: busy"
            return {"elements": [{"type": "node", "id": 7}]}, ""

        client = envmatch.OverpassCache(self.cache_dir, max_requests=3, min_interval=0.0)
        with patch.object(osm, "_post", side_effect=fake_post):
            data, hit = client.query("[out:json];node(7);out;")
            self.assertFalse(hit)
            self.assertEqual(data["elements"][0]["id"], 7)
            self.assertEqual(calls, osm.ENDPOINTS[:2])
            self.assertEqual(client.requests_in_window(), 1)

    def test_ttl_expiry_triggers_refetch(self):
        client = envmatch.OverpassCache(self.cache_dir, max_requests=4, ttl_seconds=10, min_interval=0.0)
        ql = "[out:json];node(55);out;"
        path = client._key_path(ql)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"_cached_at": time.time() - 60, "data": {"elements": [{"id": 1}]}}), encoding="utf-8")
        with patch.object(osm, "_post", return_value=({"elements": [{"id": 2}]}, "")):
            data, hit = client.query(ql)
            self.assertFalse(hit)
            self.assertEqual(data["elements"][0]["id"], 2)


class FeatureMatchingTests(unittest.TestCase):
    def test_cooccurrence_ranking_t_junction_dual_carriageway_church_and_shop(self):
        # Target at (200, 150): 4-lane dual-carriageway primary + T-junction + church + Café de Flore (accent-insensitive)
        # Distractor at (-300, -200): primary + T-junction + church, but NO shop and only 2 lanes
        elements = [
            # Dual carriageway (2+2 = 4 lanes) running E-W at y=150
            way(1, {"highway": "primary", "lanes": "2", "oneway": "yes", "name": "Bd Saint-Germain"}, [(50, 145), (200, 145), (350, 145)]),
            way(2, {"highway": "primary", "lanes": "2", "oneway": "yes", "name": "Bd Saint-Germain"}, [(350, 160), (200, 160), (50, 160)]),
            # Side street forming a clean T-junction at (200, 160)
            way(3, {"highway": "residential", "name": "Rue Saint-Benoît"}, [(200, 160), (200, 240)]),
            node(4, {"building": "church", "name": "Église Saint-Germain"}, 225, 195),
            node(5, {"amenity": "cafe", "name": "Café de Flore"}, 192, 168),
            # Distractor site at (-300, -200)
            way(10, {"highway": "primary", "lanes": "2", "name": "Rue Distractor"}, [(-450, -200), (-300, -200), (-150, -200)]),
            way(11, {"highway": "residential", "name": "Side Alley"}, [(-300, -200), (-300, -120)]),
            node(12, {"amenity": "place_of_worship", "name": "Other Church"}, -280, -170),
        ]
        res = envmatch.match_environment(
            LAT0, LON0, 800.0,
            {"road_type": "primary", "lanes": "4", "junction": "T", "building_type": ["church"], "shops": ["Cafe de Flore"]},
            {"elements": elements},
            top=5,
        )
        self.assertGreaterEqual(len(res["candidates"]), 2)
        top1 = res["candidates"][0]
        target_ll = ll_offset(200, 155)
        self.assertLess(osm._dist(target_ll, (top1["lat"], top1["lon"])), 40.0)
        self.assertEqual(top1["matched_count"], 5)
        self.assertEqual(top1["total_features"], 5)
        self.assertGreater(top1["score"], res["candidates"][1]["score"])

    def test_y_junction_sharp_curve_coastline_and_surface_vs_underground_railway(self):
        # Target at (100, 100): Y-fork + sharp curve + coastline + surface tram railway
        # Underground subway at (-250, -250) must NOT match surface railway!
        curve_pts = [
            (30, 80), (55, 80), (80, 82), (98, 92), (108, 112), (108, 138), (100, 165), (85, 190),
        ]
        elements = [
            way(20, {"highway": "secondary", "name": "Coastal Drive"}, curve_pts),
            # Y-fork branching off at (108, 112) at ~38° angle
            way(21, {"highway": "secondary", "name": "Harbour Fork"}, [(108, 112), (145, 145), (185, 180)]),
            way(22, {"natural": "coastline", "name": "Bay Coast"}, [(150, 40), (155, 110), (160, 180)]),
            way(23, {"railway": "tram", "name": "Coast Tram"}, [(60, 60), (95, 95), (125, 135)]),
            # Distractor with underground subway tunnel (must be ignored!)
            way(30, {"highway": "secondary", "name": "Inland Rd"}, [(-320, -250), (-250, -250), (-200, -210), (-190, -160)]),
            way(31, {"highway": "secondary", "name": "Inland Fork"}, [(-250, -250), (-210, -230), (-170, -210)]),
            way(32, {"railway": "subway", "tunnel": "yes", "layer": "-2", "name": "Deep Metro"}, [(-300, -260), (-200, -240)]),
        ]
        res = envmatch.match_environment(
            LAT0, LON0, 700.0,
            {"road_type": "secondary", "junction": "Y", "curve": "sharp", "coastline": True, "railway": True},
            {"elements": elements},
            top=5,
        )
        top1 = res["candidates"][0]
        self.assertLess(osm._dist(ll_offset(105, 110), (top1["lat"], top1["lon"])), 60.0)
        self.assertEqual(top1["matched_count"], 5)

        # Verify underground subway alone produces 0 railway matches at (-250, -250)
        sub_res = envmatch.match_environment(
            LAT0, LON0, 700.0,
            {"railway": True},
            {"elements": [elements[-1]]},
            top=5,
        )
        self.assertEqual(sub_res["candidates"], [])

    def test_signalized_traffic_circle_detected_while_city_block_rejected(self):
        # 1. Circular 12-vertex oneway=yes traffic plaza (NO junction=roundabout tag!) centered at (180, 120), r=32 m
        ring_pts = [(180 + 32 * math.cos(2 * math.pi * k / 12), 120 + 32 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
        ring_pts.append(ring_pts[0])
        # Split into 4 one-way arcs + 4 radial primary roads entering the plaza
        elements = [
            way(100, {"highway": "primary", "oneway": "yes", "lanes": "5", "name": "Plaza Circular"}, ring_pts[0:4]),
            way(101, {"highway": "primary", "oneway": "yes", "lanes": "5", "name": "Plaza Circular"}, ring_pts[3:7]),
            way(102, {"highway": "primary", "oneway": "yes", "lanes": "5", "name": "Plaza Circular"}, ring_pts[6:10]),
            way(103, {"highway": "primary", "oneway": "yes", "lanes": "5", "name": "Plaza Circular"}, ring_pts[9:13]),
            way(104, {"highway": "primary", "name": "North Ave"}, [(180, 152), (180, 260)]),
            way(105, {"highway": "primary", "name": "South Ave"}, [(180, 88), (180, -20)]),
            way(106, {"highway": "primary", "name": "East Ave"}, [(212, 120), (320, 120)]),
            way(107, {"highway": "primary", "name": "West Ave"}, [(148, 120), (40, 120)]),
            # 2. Rectangular one-way city block centered at (-250, -200), 100m x 90m (must NOT be detected as roundabout!)
            way(200, {"highway": "primary", "oneway": "yes", "lanes": "4", "name": "Block N"}, [(-300, -155), (-200, -155)]),
            way(201, {"highway": "primary", "oneway": "yes", "lanes": "4", "name": "Block E"}, [(-200, -155), (-200, -245)]),
            way(202, {"highway": "primary", "oneway": "yes", "lanes": "4", "name": "Block S"}, [(-200, -245), (-300, -245)]),
            way(203, {"highway": "primary", "oneway": "yes", "lanes": "4", "name": "Block W"}, [(-300, -245), (-300, -155)]),
            # Add radial stubs to the city block too
            way(204, {"highway": "primary", "name": "Ext1"}, [(-300, -155), (-380, -155)]),
            way(205, {"highway": "primary", "name": "Ext2"}, [(-200, -155), (-200, -80)]),
            way(206, {"highway": "primary", "name": "Ext3"}, [(-200, -245), (-120, -245)]),
        ]
        proj = envmatch.LocalProj(LAT0, LON0)
        circles = envmatch._detect_traffic_circles(elements, proj)
        self.assertEqual(len(circles), 1)
        self.assertEqual(circles[0]["name"], "Plaza Circular")
        self.assertLess(math.hypot(circles[0]["center"][0] - 180, circles[0]["center"][1] - 120), 8.0)

        res = envmatch.match_environment(
            LAT0, LON0, 800.0,
            {"road_type": "primary", "lanes": ">=4", "roundabout": True},
            {"elements": elements},
            top=5,
        )
        top1 = res["candidates"][0]
        self.assertLess(osm._dist(ll_offset(180, 120), (top1["lat"], top1["lon"])), 45.0)
        self.assertEqual(top1["matched_count"], 3)
        # Every candidate near the rectangular city block must NOT match roundabout
        block_ll = ll_offset(-250, -200)
        block_cands = [c for c in res["candidates"] if osm._dist(block_ll, (c["lat"], c["lon"])) < 200.0]
        self.assertTrue(block_cands)
        for bc in block_cands:
            self.assertLess(bc["matched_count"], 3)
            self.assertIn("roundabout", [u["feature"] for u in bc["unmatched_features"]])

    def test_wide_river_bank_polygon_and_bridge_matching(self):
        # River polygon 180 m wide (centerline is 90 m away, bank is 10 m from pedestrian bridge!)
        river_bank = [(-200, 0), (200, 0), (200, -180), (-200, -180), (-200, 0)]
        elements = [
            way(300, {"natural": "water", "water": "river", "name": "Arno"}, river_bank),
            way(301, {"highway": "pedestrian", "bridge": "yes", "name": "Ponte Vecchio"}, [(0, 20), (0, -190)]),
            node(302, {"tourism": "museum", "name": "Uffizi Gallery"}, 35, 35),
        ]
        res = envmatch.match_environment(
            LAT0, LON0, 600.0,
            {"road_type": "pedestrian", "river": "Arno", "building_type": ["bridge", "civic"]},
            {"elements": elements},
            top=5,
        )
        top1 = res["candidates"][0]
        self.assertEqual(top1["matched_count"], 4)
        self.assertLess(osm._dist(ll_offset(0, 10), (top1["lat"], top1["lon"])), 60.0)

    def test_build_query_targets_requested_layers_only(self):
        ql_shop_only = envmatch.build_query(LAT0, LON0, 500, envmatch.normalize_features({"shops": ["Café de Flore"]}))
        self.assertIn('fl[o', ql_shop_only)  # accent-tolerant regex for distinctive token 'flore'
        self.assertNotIn('way["highway"', ql_shop_only)
        self.assertNotIn("waterway", ql_shop_only)

        ql_full = envmatch.build_query(
            LAT0, LON0, 800,
            envmatch.normalize_features({"road_type": "primary", "river": True, "coastline": True, "railway": True, "roundabout": True}),
        )
        self.assertIn('way["highway"', ql_full)
        self.assertIn('way["waterway"', ql_full)
        self.assertIn('way["natural"~"^(coastline', ql_full)
        self.assertIn('way["railway"', ql_full)
        self.assertIn('way["junction"~"^(roundabout|circular)$"]', ql_full)

    def test_real_benchmark_cases_file_schema_and_coverage(self):
        cases_path = TESTS_DIR / "envmatch_cases.json"
        self.assertTrue(cases_path.is_file(), "envmatch_cases.json must exist")
        suite = json.loads(cases_path.read_text(encoding="utf-8"))
        cases = suite["cases"]
        self.assertEqual(len(cases), 10)
        seen_keys: set[str] = set()
        seen_junctions: set[str] = set()
        for c in cases:
            self.assertEqual(len(c["truth"]), 2)
            self.assertGreater(c["search"]["radius_m"], 0)
            self.assertTrue(c["photo_description"])
            f = envmatch.normalize_features(c["features"])
            seen_keys.update(f.keys())
            if "junction" in f:
                seen_junctions.add(f["junction"])
        # All 10 requested feature types must be covered across the 10 real-world cases
        expected = {"road_type", "lanes", "junction", "curve", "coastline", "railway", "river", "roundabout", "building_type", "shops"}
        self.assertEqual(seen_keys, expected)
        self.assertEqual(seen_junctions, {"T", "Y"})


class BoardEnvmatchIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.board_path = self.root / "board.json"
        self.env_path = self.root / "env.json"
        self.env_path.write_text(json.dumps({
            "query": {"lat": LAT0, "lon": LON0, "radius_m": 800, "features": {"road_type": "primary", "shops": ["Café de Flore"]}},
            "feature_count": 2,
            "candidates": [
                {
                    "rank": 1, "name": "Spot Alpha", "lat": LAT0, "lon": LON0, "dist_from_center_m": 10.0,
                    "score": 0.95, "matched_count": 2, "total_features": 2,
                    "matched_features": [{"feature": "shop:Café de Flore", "kind": "shop", "matched": True, "quality": 1.0, "dist_m": 5.0, "detail": "Café de Flore (5 m)"}],
                    "unmatched_features": [],
                },
                {
                    "rank": 2, "name": "Spot Beta", "lat": LAT0 + 0.004, "lon": LON0 + 0.004, "dist_from_center_m": 520.0,
                    "score": 0.55, "matched_count": 1, "total_features": 2,
                    "matched_features": [], "unmatched_features": [],
                },
            ],
        }), encoding="utf-8")
        self.run_board("init", "--photo", "photo.jpg")

    def run_board(self, *args, ok=True):
        res = subprocess.run(
            [sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.board_path), *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
        )
        if ok:
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        else:
            self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
        return res

    def read_board(self) -> dict:
        return json.loads(self.board_path.read_text(encoding="utf-8"))

    def test_envmatch_has_bounded_weight_and_never_excludes_zones(self):
        # Add an existing candidate zone outside envmatch hits
        self.run_board("add", "Unmatched Zone", "--level", "point", "--bbox", "48.860,2.340,48.862,2.342")
        # Request an excessive --max-lr 25 -> must be clamped to ENVMATCH_LR_CAP (3.0)
        out = self.run_board("envmatch", str(self.env_path), "--max-lr", "25").stdout
        self.assertIn("capped at 3", out)

        b = self.read_board()
        self.assertEqual(b["clues"]["K1"]["kind"], "envmatch")
        self.assertEqual(b["clues"]["K1"]["status"], "observed")
        # All envmatch LRs are bounded <= 3.0 and >= 1.0
        evs = {e["candidate"]: e["lr"] for e in b["evidence"] if e["clue"] == "K1"}
        self.assertIn("Spot Alpha", evs)
        self.assertIn("Spot Beta", evs)
        self.assertLessEqual(evs["Spot Alpha"], board.ENVMATCH_LR_CAP)
        self.assertGreater(evs["Spot Alpha"], evs["Spot Beta"])
        # Existing unmatched zone is untouched and NOT excluded or downweighted
        self.assertEqual(b["candidates"]["Unmatched Zone"]["status"], "open")
        self.assertNotIn("Unmatched Zone", evs)

        # Re-running envmatch with the same file updates K1 idempotently (no double-counting!)
        self.run_board("envmatch", str(self.env_path))
        b2 = self.read_board()
        self.assertEqual(len(b2["clues"]), 1)
        self.assertEqual(len(b2["evidence"]), 2)

        # Attempting to exclude using K1 is rejected
        self.run_board("exclude", "Unmatched Zone", "--clue", "K1", "--computed", str(self.env_path), ok=False)

    def test_manual_computed_envmatch_clue_still_bounded_and_cannot_exclude(self):
        self.run_board("add", "Zone A", "Zone B", "--level", "point")
        self.run_board("clue", "Manual env match", "--kind", "envmatch", "--status", "computed", "--file", str(self.env_path))
        # Evidence LR is clamped to ENVMATCH_LR_CAP (3.0) even with status=computed
        self.run_board("evidence", "--clue", "K1", "--for", "Zone A:30", "--against", "Zone B:0.05")
        b = self.read_board()
        lrs = {e["candidate"]: e["lr"] for e in b["evidence"]}
        self.assertAlmostEqual(lrs["Zone A"], board.ENVMATCH_LR_CAP, places=5)
        self.assertAlmostEqual(lrs["Zone B"], 1.0 / board.ENVMATCH_LR_CAP, places=5)
        # Exclusion is STILL refused even though status is computed and file exists
        res = self.run_board("exclude", "Zone B", "--clue", "K1", "--computed", str(self.env_path), ok=False)
        self.assertIn("never exclude", (res.stdout + res.stderr).lower())


if __name__ == "__main__":
    unittest.main()
