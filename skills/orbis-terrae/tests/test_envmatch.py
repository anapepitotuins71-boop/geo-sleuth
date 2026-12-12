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

    def test_lru_eviction_offline_mode_and_partial_timeout_not_cached(self):
        calls = []

        def fake_post(ep, ql, proxy, timeout):
            calls.append(ql)
            return {"elements": [{"type": "node", "id": len(calls)}]}, ""

        client = envmatch.OverpassCache(self.cache_dir, max_requests=10, max_cache_entries=2, min_interval=0.0)
        q1, q2, q3 = "[out:json];node(1);out;", "[out:json];node(2);out;", "[out:json];node(3);out;"
        with patch.object(osm, "_post", side_effect=fake_post):
            client.query(q1)
            time.sleep(0.02)
            client.query(q2)
            time.sleep(0.02)
            # Refresh q1 so q2 becomes least-recently-used
            _, hit1 = client.query(q1)
            self.assertTrue(hit1)
            time.sleep(0.02)
            client.query(q3)

        self.assertTrue(client._key_path(q1).exists())
        self.assertFalse(client._key_path(q2).exists())
        self.assertTrue(client._key_path(q3).exists())
        self.assertGreaterEqual(client.evicted_entries, 1)

        # Offline mode serves cached q1 and blocks uncached q2 without touching network
        offline = envmatch.OverpassCache(self.cache_dir, max_requests=10, offline=True, min_interval=0.0)
        with patch.object(osm, "_post", side_effect=AssertionError("network must not be called in offline mode")):
            d_off, h_off = offline.query(q1)
            self.assertTrue(h_off)
            self.assertEqual(d_off["elements"][0]["id"], 1)
            with self.assertRaises(envmatch.RequestLimitError):
                offline.query(q2)

        # Truncated timeout partial response must NOT be persisted to disk cache
        q_timeout = "[out:json];node(999);out;"
        partial = {"remark": "runtime error: Query timed out in \"query\" at line 1.", "elements": [{"type": "node", "id": 999}]}
        c_part = envmatch.OverpassCache(self.cache_dir, max_requests=10, rounds=1, min_interval=0.0)
        with patch.object(osm, "_post", return_value=(partial, "")):
            d_part, h_part = c_part.query(q_timeout)
            self.assertFalse(h_part)
            self.assertEqual(len(d_part["elements"]), 1)
        self.assertFalse(c_part._key_path(q_timeout).exists())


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

    def test_strict_shop_matching_rejects_prefix_collision_and_discounts_roads(self):
        q_exact, _ = envmatch._score_shop_name("Café de Flore", {"amenity": "cafe", "name": "Café de Flore"})
        q_false_prefix, _ = envmatch._score_shop_name("Café de Flore", {"office": "lawyer", "name": "Florence Lefebvre"})
        q_road_only, _ = envmatch._score_shop_name("Café de Flore", {"highway": "residential", "name": "Café de Flore"})
        self.assertEqual(q_exact, 1.0)
        self.assertEqual(q_false_prefix, 0.0)
        self.assertLess(q_road_only, 0.75)

    def test_s_curve_switchbacks_and_directional_left_right_curves(self):
        # Zig-zag S-curve where net heading change is ~0 deg (left then right then left)
        scurve_pts = [
            (0, 0), (15, 0), (28, 12), (28, 28), (15, 40), (15, 56), (28, 68), (45, 68),
        ]
        # Pure right turn (North -> East = +90 deg clockwise)
        right_pts = [(220, 0), (220, 25), (224, 48), (236, 65), (256, 75), (280, 77)]
        # Pure left turn (North -> West = -90 deg counter-clockwise)
        left_pts = [(-220, 0), (-220, 25), (-224, 48), (-236, 65), (-256, 75), (-280, 77)]
        elements = [
            way(401, {"highway": "residential", "name": "Switchback Hill"}, scurve_pts),
            way(402, {"highway": "secondary", "name": "Right Bend Rd"}, right_pts),
            way(403, {"highway": "secondary", "name": "Left Bend Rd"}, left_pts),
        ]
        res_s = envmatch.match_environment(LAT0, LON0, 500.0, {"curve": "s_curve"}, {"elements": elements}, top=5)
        self.assertTrue(res_s["candidates"])
        self.assertLess(osm._dist(ll_offset(22, 34), (res_s["candidates"][0]["lat"], res_s["candidates"][0]["lon"])), 65.0)

        res_r = envmatch.match_environment(LAT0, LON0, 500.0, {"curve": "right"}, {"elements": elements}, top=5)
        self.assertTrue(res_r["candidates"])
        self.assertLess(osm._dist(ll_offset(240, 62), (res_r["candidates"][0]["lat"], res_r["candidates"][0]["lon"])), 70.0)
        self.assertTrue(all(osm._dist(ll_offset(-240, 62), (c["lat"], c["lon"])) > 120.0 for c in res_r["candidates"]))

        res_l = envmatch.match_environment(LAT0, LON0, 500.0, {"curve": "left"}, {"elements": elements}, top=5)
        self.assertTrue(res_l["candidates"])
        self.assertLess(osm._dist(ll_offset(-240, 62), (res_l["candidates"][0]["lat"], res_l["candidates"][0]["lon"])), 70.0)
        self.assertTrue(all(osm._dist(ll_offset(240, 62), (c["lat"], c["lon"])) > 120.0 for c in res_l["candidates"]))

    def test_road_bearing_matching_and_spanish_aliases(self):
        elements = [
            # North-South avenue at (150, 0)
            way(501, {"highway": "primary", "lanes": "4", "name": "Av Norte-Sur"}, [(150, -100), (150, 100)]),
            node(502, {"building": "church", "name": "Iglesia NS"}, 170, 10),
            # East-West avenue at (-150, 0)
            way(503, {"highway": "primary", "lanes": "4", "name": "Av Este-Oeste"}, [(-250, 0), (-50, 0)]),
            node(504, {"building": "church", "name": "Iglesia EO"}, -150, 20),
        ]
        f = envmatch.normalize_features({
            "road_type": "avenida", "lanes": "4", "road_bearing": "norte-sur", "building_type": ["iglesia"],
        })
        self.assertEqual(f["road_bearing"], "0±22")
        res = envmatch.match_environment(LAT0, LON0, 500.0, f, {"elements": elements}, top=5)
        top1 = res["candidates"][0]
        self.assertEqual(top1["matched_count"], 4)
        self.assertLess(osm._dist(ll_offset(150, 0), (top1["lat"], top1["lon"])), 50.0)

    def test_water_relation_inherits_river_name_and_excludes_swimming_pools(self):
        elements = [
            # Untagged outer bank way belonging to River Thames relation
            way(601, {}, [(-120, 120), (120, 120)]),
            {"type": "relation", "id": 602, "tags": {"natural": "water", "water": "river", "name": "River Thames"},
             "members": [{"type": "way", "ref": 601, "role": "outer"}]},
            # Swimming pool near (-200, -200) must NOT match river
            way(603, {"natural": "water", "water": "swimming_pool", "name": "City Pool"}, [(-210, -210), (-190, -210), (-190, -190), (-210, -210)]),
            # Unrelated untagged building outer way must NOT match river
            way(604, {}, [(-250, 200), (-220, 200), (-220, 230), (-250, 200)]),
        ]
        res = envmatch.match_environment(LAT0, LON0, 500.0, {"river": "Thames"}, {"elements": elements}, top=5)
        self.assertGreaterEqual(len(res["candidates"]), 1)
        for cand in res["candidates"]:
            self.assertIn("Thames", cand["matched_features"][0]["detail"])
            # Neither the swimming pool (-200, -200) nor the unrelated untagged way (-235, 215) should match
            self.assertGreater(osm._dist(ll_offset(-200, -200), (cand["lat"], cand["lon"])), 180.0)
            self.assertGreater(osm._dist(ll_offset(-235, 215), (cand["lat"], cand["lon"])), 120.0)

    def test_road_bridge_outranks_pure_railway_viaduct_and_exports_schematic(self):
        elements = [
            # Spot A at (180, 120): true primary road bridge + tram + church
            way(701, {"highway": "primary", "bridge": "yes", "lanes": "4", "name": "Road Bridge"}, [(180, 60), (180, 180)]),
            way(702, {"railway": "tram", "name": "T1"}, [(184, 60), (184, 180)]),
            node(703, {"amenity": "place_of_worship", "name": "Mosque A"}, 185, 195),
            # Spot B at (-180, -120): primary road near a pure subway viaduct bridge (no highway tag on bridge!)
            way(711, {"highway": "primary", "lanes": "4", "name": "Shore Road"}, [(-250, -120), (-110, -120)]),
            way(712, {"railway": "subway", "bridge": "yes", "name": "Metro Viaduct"}, [(-180, -180), (-180, -60)]),
            way(713, {"railway": "tram", "name": "T5"}, [(-250, -115), (-110, -115)]),
            node(714, {"amenity": "place_of_worship", "name": "Mosque B"}, -175, -105),
        ]
        res = envmatch.match_environment(
            LAT0, LON0, 600.0,
            {"road_type": "primary", "lanes": ">=4", "railway": "tram", "building_type": ["bridge", "church"]},
            {"elements": elements},
            top=5,
            include_schematic=True,
        )
        top1 = res["candidates"][0]
        self.assertIn("Road Bridge", top1["name"])
        self.assertIn("ambiguity", res)
        self.assertIn("schematic", res)
        self.assertTrue(res["schematic"]["roads_major"])
        self.assertTrue(res["schematic"]["top_feature_pins"])

        res_no_schem = envmatch.match_environment(
            LAT0, LON0, 600.0, {"road_type": "primary"}, {"elements": elements}, include_schematic=False
        )
        self.assertNotIn("schematic", res_no_schem)

    def test_holdout_benchmark_cases_schema(self):
        holdout = TESTS_DIR / "envmatch_holdout_cases.json"
        self.assertTrue(holdout.is_file(), "envmatch_holdout_cases.json must exist")
        suite = json.loads(holdout.read_text(encoding="utf-8"))
        self.assertEqual(len(suite["cases"]), 5)
        for c in suite["cases"]:
            self.assertEqual(len(c["truth"]), 2)
            self.assertGreater(c["search"]["radius_m"], 0)
            f = envmatch.normalize_features(c["features"])
            self.assertGreaterEqual(len(f), 4)
            self.assertNotIn("shops", f)  # holdout suite is purely structural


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
        # Even when status is computed, envmatch never counts as verified evidence for conclusion checks
        rows = {r["name"]: r for r in board._scores(b, "point", "none")}
        self.assertEqual(rows["Zone A"]["n_verified"], 0)
        self.assertEqual(rows["Zone A"]["n_support"], 0)

    def test_multiple_envmatch_passes_respect_combined_category_cap_and_ambiguity_damping(self):
        env_a = self.root / "env_a.json"
        env_b = self.root / "env_b.json"
        env_high_amb = self.root / "env_amb.json"
        payload_low = {
            "query": {"lat": LAT0, "lon": LON0, "radius_m": 800, "features": {"road_type": "primary"}},
            "feature_count": 1,
            "ambiguity": {"level": "low", "specificity": 1.0, "full_match_clusters": 1, "near_top_clusters": 1, "top1_margin": 0.2},
            "candidates": [{"rank": 1, "name": "Spot Alpha", "lat": LAT0, "lon": LON0, "score": 0.95, "matched_count": 1, "total_features": 1, "matched_features": [], "unmatched_features": []}],
        }
        payload_high = {
            **payload_low,
            "ambiguity": {"level": "high", "specificity": 0.25, "full_match_clusters": 15, "near_top_clusters": 10, "top1_margin": 0.002},
        }
        env_a.write_text(json.dumps(payload_low), encoding="utf-8")
        env_b.write_text(json.dumps(payload_low), encoding="utf-8")
        env_high_amb.write_text(json.dumps(payload_high), encoding="utf-8")

        # Two separate envmatch passes on the same spot must NOT multiply past ENVMATCH_LR_CAP (3.0)
        self.run_board("envmatch", str(env_a))
        self.run_board("envmatch", str(env_b))
        b = self.read_board()
        lrs = [e["lr"] for e in b["evidence"] if e["candidate"] == "Spot Alpha"]
        self.assertEqual(len(lrs), 2)
        self.assertLessEqual(math.prod(lrs), board.ENVMATCH_LR_CAP + 1e-4)

        # High ambiguity dampens single-pass LR relative to low ambiguity
        b_high_path = self.root / "board_amb.json"
        subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(b_high_path), "init", "--photo", "p.jpg"], check=True, capture_output=True)
        subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(b_high_path), "envmatch", str(env_high_amb)], check=True, capture_output=True)
        b_high = json.loads(b_high_path.read_text(encoding="utf-8"))
        lr_low = [e["lr"] for e in b["evidence"] if e["clue"] == "K1"][0]
        lr_high = b_high["evidence"][0]["lr"]
        self.assertLess(lr_high, lr_low)

        # board.py check must catch any hand-corrupted envmatch exclusion
        b["candidates"]["Spot Alpha"]["status"] = "excluded"
        b["candidates"]["Spot Alpha"]["excluded_by"] = {"clue": "K1", "computed": str(env_a), "why": "tampered", "covers": ""}
        self.board_path.write_text(json.dumps(b), encoding="utf-8")
        chk = self.run_board("check").stdout
        self.assertIn("FAIL", chk)
        self.assertIn("envmatch clue K1", chk)


if __name__ == "__main__":
    unittest.main()
