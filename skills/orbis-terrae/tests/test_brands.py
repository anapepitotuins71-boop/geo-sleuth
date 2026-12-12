#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Brands/models/uniforms catalog, mocked Overpass narrowing, and board integration.
Run: uv run skills/orbis-terrae/tests/test_brands.py
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import board  # noqa: E402
import brands  # noqa: E402
import osm  # noqa: E402
import patterns  # noqa: E402

ENTRY_FIELDS = {
    "id", "category", "name", "aliases", "models", "look_for", "countries", "also",
    "within", "strength", "unverified", "unverified_reason", "osm", "counterexamples", "sources",
}


class CatalogTests(unittest.TestCase):
    def test_entries_are_complete_unique_and_valid(self):
        cat = brands.catalog()
        meta = cat["_meta"]
        items = brands.brands()
        cats = set(meta["categories"])
        ids = [b["id"] for b in items]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(meta["count"], len(items))
        self.assertIn("Never identify people", meta["privacy_rule"])
        self.assertIn("faces", meta["privacy_rule"].lower())
        self.assertEqual(cats, {b["category"] for b in items}, "every declared category has entries")
        self.assertTrue(any(b["unverified"] for b in items), "catalog marks genuinely unverified items")
        self.assertTrue(any(not b["unverified"] for b in items), "catalog has verified items")

        for b in items:
            with self.subTest(b["id"]):
                self.assertEqual(set(b), ENTRY_FIELDS)
                self.assertIn(b["category"], cats)
                self.assertIn(b["strength"], brands.LR_FOR)
                self.assertTrue(b["look_for"].strip())
                self.assertTrue(b["counterexamples"].strip())
                self.assertTrue(b["sources"])
                self.assertIsInstance(b["osm"], dict)
                self.assertTrue(b["osm"].get("brand_names"))
                self.assertIsInstance(b["osm"].get("tags"), list)
                for s in b["sources"]:
                    self.assertTrue(s.startswith("https://"), s)

    def test_country_codes_are_known_and_non_overlapping(self):
        for b in brands.brands():
            with self.subTest(b["id"]):
                self.assertFalse(set(b["countries"]) & set(b["also"]))
                for code in b["countries"] + b["also"]:
                    self.assertEqual(patterns.country_code(code), code)
                    self.assertNotEqual(patterns.country_name(code), code)
                for mod in b["models"]:
                    for code in mod.get("countries", []) + mod.get("also", []):
                        self.assertEqual(patterns.country_code(code), code)
                        self.assertNotEqual(patterns.country_name(code), code)

    def test_honest_strength_and_unverified_invariants(self):
        for b in brands.brands():
            with self.subTest(b["id"]):
                if not b["category"].startswith("uniform-"):
                    self.assertNotEqual(b["strength"], "strong", "consumer apparel/footwear must never be strong")
                if b["unverified"]:
                    self.assertTrue(b["unverified_reason"].strip())
                    self.assertNotEqual(b["strength"], "strong", "unverified entries must not be strong")
                if b["strength"] == "strong":
                    self.assertFalse(b["unverified"])
                    self.assertGreaterEqual(len(b["sources"]), 2, "strong uniform entries need >=2 sources")

        for global_id in ("nike", "adidas", "uniqlo", "zara", "mcdonalds-uniform"):
            entry, _ = brands.get(global_id)
            self.assertEqual(entry["strength"], "minimal", global_id)
            self.assertEqual(entry["countries"], [], global_id)


class ScoringAndLookupTests(unittest.TestCase):
    def test_resolution_supports_ids_aliases_scripts_and_models(self):
        cases = [
            ("mercadona-uniform", "mercadona-uniform", None),
            ("Mercadona", "mercadona-uniform", None),
            ("Zabka", "zabka-uniform", None),
            ("美团外卖", "meituan-uniform", "Meituan Waimai (美团外卖)"),
            ("KeeTa", "meituan-uniform", "KeeTa"),
            ("ワークマン", "workman", None),
            ("FieldCore", "workman", "FieldCore"),
            ("Panam 084", "panam", "Panam 084 Campeón"),
            ("Corre 4", "olympikus", "Olympikus Corre 4"),
            ("Penneys", "primark-penneys", "Penneys"),
            ("Lieferando", "just-eat-takeaway-uniform", "Lieferando"),
            ("Thuisbezorgd.nl", "just-eat-takeaway-uniform", "Thuisbezorgd.nl"),
            ("Pyszne.pl", "just-eat-takeaway-uniform", "Pyszne.pl"),
            ("SkipTheDishes", "just-eat-takeaway-uniform", "SkipTheDishes"),
            ("Нова пошта", "nova-poshta-uniform", None),
        ]
        for query, want_id, want_model in cases:
            with self.subTest(query=query):
                hit = brands.resolve(query)
                self.assertIsNotNone(hit)
                b, m = hit
                self.assertEqual(b["id"], want_id)
                self.assertEqual(m["name"] if m else None, want_model)

    def test_model_and_sub_banner_override_broader_parent_markets(self):
        penneys = brands.match(["Penneys"])
        self.assertEqual([r["code"] for r in penneys["ranking"]], ["IE"])
        self.assertEqual(penneys["ranking"][0]["lr"], 1.8)

        lieferando = brands.match(["Lieferando"])
        self.assertEqual({r["code"] for r in lieferando["ranking"]}, {"DE", "AT"})
        self.assertEqual(lieferando["ranking"][0]["lr"], 2.5)

        keeta = brands.match(["KeeTa"])
        self.assertEqual({r["code"] for r in keeta["ranking"]}, {"HK", "SA", "BR"})
        self.assertNotIn("CN", {r["code"] for r in keeta["ranking"]})

    def test_global_brands_do_not_boost_any_country(self):
        res = brands.match(["Nike Air Force 1", "Adidas Samba", "Zara", "McDonald's"])
        self.assertEqual(res["ranking"], [])
        self.assertEqual(len(res["observed"]), 4)
        self.assertEqual(res["others_lr"], 1.0)

    def test_unverified_entries_are_downgraded_and_explained(self):
        res = brands.match(["Ventela"])
        self.assertEqual(res["ranking"][0]["code"], "ID")
        self.assertLessEqual(res["ranking"][0]["lr"], brands.UNVERIFIED_MAX_LR)
        self.assertIn("unverified", res["ranking"][0]["explanation"])

    def test_combined_score_is_capped_and_open_list(self):
        res = brands.match(["Mercadona", "Correos", "Munich"])
        spain = next(r for r in res["ranking"] if r["code"] == "ES")
        self.assertGreater(spain["raw_lr"], brands.BRAND_CAP)
        self.assertEqual(spain["lr"], brands.BRAND_CAP)
        self.assertIn("capped", spain["explanation"])
        self.assertTrue(all(r["lr"] >= 1.0 for r in res["ranking"]))
        self.assertEqual(res["others_lr"], 1.0)

    def test_duplicates_counted_once_and_unmatched_reported(self):
        res = brands.match(["Mercadona", "mercadona-uniform", "Unknown Local Shop"])
        self.assertEqual(len(res["observed"]), 1)
        self.assertEqual(res["duplicates"], ["mercadona-uniform"])
        self.assertEqual(res["unmatched"], ["Unknown Local Shop"])

    def test_homonyms_and_false_origins(self):
        munich = brands.match(["Munich"])
        self.assertEqual(munich["ranking"][0]["code"], "ES")
        self.assertNotIn("DE", {r["code"] for r in munich["ranking"]})

        woolies_za = brands.match(["Woolworths ZA"])
        self.assertEqual(woolies_za["ranking"][0]["code"], "ZA")
        self.assertNotIn("AU", {r["code"] for r in woolies_za["ranking"]})

        woolies_au = brands.match(["Woolworths AU"])
        self.assertEqual({r["code"] for r in woolies_au["ranking"]}, {"AU", "NZ"})

        eiger = brands.match(["Eiger Adventure"])
        self.assertEqual(eiger["ranking"][0]["code"], "ID")

    def test_search_finds_uniform_and_brand_descriptions(self):
        self.assertEqual(brands.search("green apron")[0]["id"], "bunnings-uniform")
        self.assertEqual(brands.search("ladybug")[0]["id"], "biedronka-uniform")
        self.assertIn("meituan-uniform", [b["id"] for b in brands.search("kangaroo")])

    def test_cli_outputs_privacy_rule_and_limits(self):
        for cmd in (["match", "Mercadona"], ["show", "mercadona-uniform"], ["checklist", "--category", "footwear"], ["country", "ES"]):
            with self.subTest(cmd=cmd):
                r = subprocess.run([sys.executable, str(SCRIPTS / "brands.py"), *cmd],
                                   capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("Never identify people", r.stdout)


class OverpassMockTests(unittest.TestCase):
    def test_query_builder_anchors_short_names_and_includes_office(self):
        ql = brands.build_overpass_query(["CU", "씨유"], ["shop=convenience"], "(around:2000,37.56,126.97)")
        self.assertIn('["brand"~"^(CU|씨유)$",i]', ql)
        self.assertIn('["operator"~"^(CU|씨유)$",i]', ql)
        self.assertIn('["name"~"^(CU)$|(씨유)",i]["shop"="convenience"]', ql)
        self.assertIn('["office"](around:2000,37.56,126.97)', ql)

    def test_nearby_overpass_sorts_deduplicates_and_narrows_bbox(self):
        mock_reply = {
            "elements": [
                {
                    "type": "way", "id": 200,
                    "center": {"lat": 39.4850, "lon": -0.3760},
                    "tags": {"name": "Mercadona HQ", "office": "company", "addr:city": "València"},
                },
                {
                    "type": "node", "id": 100,
                    "lat": 39.4705, "lon": -0.3762,
                    "tags": {"name": "Mercadona", "brand": "Mercadona", "shop": "supermarket",
                             "addr:street": "Calle Colón", "addr:housenumber": "12"},
                },
                # Duplicate node from overlapping union clauses
                {
                    "type": "node", "id": 100,
                    "lat": 39.4705, "lon": -0.3762,
                    "tags": {"name": "Mercadona", "brand": "Mercadona", "shop": "supermarket"},
                },
            ]
        }
        with tempfile.TemporaryDirectory() as td, patch.object(osm, "run", return_value=mock_reply) as run_mock:
            res = brands.nearby_overpass(
                ["Mercadona"], at=(39.4699, -0.3763), radius=3000, cache=Path(td)
            )
            self.assertEqual(run_mock.call_count, 1)
            ql = run_mock.call_args.args[0]
            self.assertIn("(around:3000,39.469900,-0.376300)", ql)
            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["count"], 2)
            self.assertEqual(res["places"][0]["osm_id"], "node/100")
            self.assertEqual(res["places"][0]["kind"], "shop:supermarket")
            self.assertEqual(res["places"][0]["address"], "Calle Colón, 12")
            self.assertEqual(res["places"][1]["osm_id"], "way/200")
            self.assertEqual(res["places"][1]["kind"], "office:company")
            self.assertLess(res["places"][0]["distance_m"], res["places"][1]["distance_m"])
            self.assertIsNotNone(res["narrowed_bbox"])
            s, w, n, e = res["narrowed_bbox"]
            self.assertLess(s, 39.4705)
            self.assertGreater(n, 39.4850)
            self.assertIn("NEVER exclude", res["note"])

    def test_match_cli_with_coords_and_out_file(self):
        mock_reply = {
            "elements": [
                {
                    "type": "node", "id": 42,
                    "lat": -33.8650, "lon": 151.2090,
                    "tags": {"name": "Bunnings Sydney", "brand": "Bunnings Warehouse", "shop": "doityourself"},
                }
            ]
        }
        with tempfile.TemporaryDirectory() as td:
            out_file = Path(td) / "bunnings.json"
            argv = [
                "brands.py", "match", "Bunnings",
                "--at", "-33.8688,151.2093", "--radius", "4000",
                "--out", str(out_file), "--cache", td, "--json",
            ]
            buf = io.StringIO()
            with patch.object(osm, "run", return_value=mock_reply), \
                    patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
                brands.main()
            payload = json.loads(buf.getvalue())
            self.assertEqual([r["code"] for r in payload["ranking"]], ["AU", "NZ"])
            self.assertEqual(payload["overpass"]["status"], "ok")
            self.assertEqual(payload["overpass"]["count"], 1)
            self.assertTrue(out_file.exists())
            pois = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(len(pois), 1)
            coords = next(iter(pois.values()))
            self.assertEqual(coords, [-33.865, 151.209])

    def test_match_with_board_queries_open_coordinate_candidates_only(self):
        mock_reply = {
            "elements": [
                {
                    "type": "node", "id": 9,
                    "lat": 39.471, "lon": -0.375,
                    "tags": {"name": "Mercadona Centro", "shop": "supermarket"},
                }
            ]
        }
        with tempfile.TemporaryDirectory() as td:
            bp = Path(td) / "board.json"
            bp.write_text(json.dumps({
                "candidates": {
                    "Spain": {"level": "country", "status": "open", "bbox": None, "scan_bbox": None},
                    "Valencia": {"level": "city", "status": "open", "center": [39.47, -0.376],
                                 "bbox": [39.44, -0.41, 39.50, -0.34], "scan_bbox": None},
                    "ExcludedTown": {"level": "city", "status": "excluded", "center": [40.4, -3.7],
                                     "bbox": [40.3, -3.8, 40.5, -3.6], "scan_bbox": None},
                }
            }), encoding="utf-8")
            with patch.object(osm, "run", return_value=mock_reply) as run_mock:
                blocks = brands.narrow_board_candidates(["Mercadona"], bp, cache=Path(td))
            self.assertEqual(run_mock.call_count, 1)
            self.assertEqual(len(blocks), 1)
            self.assertEqual(blocks[0]["candidate"], "Valencia")
            self.assertEqual(blocks[0]["count"], 1)

    def test_overpass_failure_keeps_offline_country_ranking(self):
        with tempfile.TemporaryDirectory() as td:
            argv = [
                "brands.py", "match", "Mercadona",
                "--at", "39.47,-0.37", "--cache", td, "--json",
            ]
            buf = io.StringIO()
            with patch.object(osm, "run", side_effect=SystemExit("Overpass query failed on every mirror")), \
                    patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
                brands.main()
            payload = json.loads(buf.getvalue())
            self.assertEqual([r["code"] for r in payload["ranking"]], ["ES", "PT"])
            self.assertEqual(payload["overpass"]["status"], "error")
            self.assertIn("Overpass query failed", payload["overpass"]["error"])

    def test_unlisted_brand_still_works_with_nearby_overpass(self):
        mock_reply = {
            "elements": [
                {"type": "node", "id": 77, "lat": 39.4701, "lon": -0.3765,
                 "tags": {"name": "Supermercados Consum", "shop": "supermarket"}}
            ]
        }
        with tempfile.TemporaryDirectory() as td, patch.object(osm, "run", return_value=mock_reply):
            res = brands.nearby_overpass(["Supermercados Consum"], at=(39.47, -0.376), radius=1000, cache=Path(td))
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["places"][0]["name"], "Supermercados Consum")


class BoardIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "board.json"
        self.board("init", "--photo", "photo.jpg")

    def board(self, *args, ok=True):
        r = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
                           cwd=self.tmp.name, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_brand_adds_observed_clue_and_never_downweights_other_countries(self):
        self.board("add", "France", "--level", "country")
        r = self.board("brand", "Mercadona", "--file", "logo_crop.png")
        self.assertIn("Never identify people", r.stdout)
        b = self.read()
        self.assertEqual(b["clues"]["K1"]["kind"], "brand")
        self.assertEqual(b["clues"]["K1"]["status"], "observed")
        self.assertTrue(b["clues"]["K1"]["used"])
        self.assertEqual({k for k, c in b["candidates"].items() if c["level"] == "country"},
                         {"France", "Spain", "Portugal"})
        ev = {e["candidate"]: e["lr"] for e in b["evidence"]}
        self.assertEqual(ev["Spain"], 2.5)
        self.assertEqual(ev["Portugal"], 2.5)
        self.assertNotIn("France", ev)
        self.assertEqual(b["candidates"]["France"]["status"], "open")

    def test_combined_brand_clues_stay_capped_at_3(self):
        self.board("brand", "Mercadona", "Correos", "Munich")
        b = self.read()
        spain_lrs = [e["lr"] for e in b["evidence"] if e["candidate"] == "Spain"]
        self.assertEqual(len(spain_lrs), 3)
        self.assertAlmostEqual(math.prod(spain_lrs), board.BRAND_LR_CAP, places=2)
        self.assertTrue(all(x >= 1.0 for x in spain_lrs))

    def test_rerun_updates_instead_of_duplicating(self):
        self.board("brand", "Panam 084")
        self.board("brand", "Panam 084")
        b = self.read()
        self.assertEqual(len(b["clues"]), 1)
        self.assertEqual(len([e for e in b["evidence"] if e["candidate"] == "Mexico"]), 1)

    def test_broad_brand_does_not_flood_empty_board(self):
        r = self.board("brand", "glovo-uniform")
        self.assertEqual(self.read()["candidates"], {})
        self.assertIn("none added", r.stdout)

    def test_global_minimal_brand_records_clue_without_boosting_countries(self):
        self.board("add", "United States", "Germany", "--level", "country")
        r = self.board("brand", "Nike")
        self.assertIn("Global/minimal brand", r.stdout)
        b = self.read()
        self.assertEqual(len(b["clues"]), 1)
        self.assertEqual(b["evidence"], [])

    def test_unverified_brand_is_capped_and_warned(self):
        r = self.board("brand", "Ventela")
        self.assertIn("Unverified:", r.stdout)
        ev = {e["candidate"]: e["lr"] for e in self.read()["evidence"]}
        self.assertLessEqual(ev["Indonesia"], brands.UNVERIFIED_MAX_LR)

    def test_manual_brand_clue_cannot_exceed_cap_or_downweight_or_exclude_countries(self):
        self.board("add", "Spain", "France", "--level", "country")
        self.board("clue", "Mercadona logo text on vest", "--kind", "brand", "--status", "read")
        self.board("clue", "Correos emblem on jacket", "--kind", "brand", "--status", "read")
        # Even with status=read, brand evidence is clamped to <=3.0 individually and combined
        self.board("evidence", "--clue", "K1", "--for", "Spain:20")
        self.board("evidence", "--clue", "K2", "--for", "Spain:5")
        spain_lrs = [e["lr"] for e in self.read()["evidence"] if e["candidate"] == "Spain"]
        self.assertAlmostEqual(math.prod(spain_lrs), board.BRAND_LR_CAP, places=2)

        # Down-weighting a country via a brand clue is rejected
        r_against = self.board("evidence", "--clue", "K1", "--against", "France:0.3", ok=False)
        self.assertIn("can never down-weight or exclude countries", r_against.stdout + r_against.stderr)

        # Excluding a country via a brand clue is rejected even with status=read and an existing computed file
        comp = Path(self.tmp.name) / "frame.json"
        comp.write_text("{}", encoding="utf-8")
        r_excl = self.board("exclude", "France", "--clue", "K1", "--computed", str(comp), ok=False)
        self.assertIn("can never exclude", r_excl.stdout + r_excl.stderr)
        self.assertEqual(self.read()["candidates"]["France"]["status"], "open")

        # Brand clues alone cannot pass board.py check as verified support
        r_check = self.board("check")
        self.assertIn("FAIL main answer Spain has no read/computed evidence supporting it", r_check.stdout)

    def test_board_brand_nearby_uses_mocked_overpass_without_excluding(self):
        self.board("add", "Valencia", "--level", "city", "--bbox", "39.44,-0.41,39.50,-0.34")
        mock_reply = {
            "elements": [
                {"type": "node", "id": 501, "lat": 39.4702, "lon": -0.3761,
                 "tags": {"name": "Mercadona", "brand": "Mercadona", "shop": "supermarket"}}
            ]
        }
        ns = argparse.Namespace(
            items=["Mercadona"], file="vest.png", source="vest", add_max=8,
            nearby=True, candidate=None, radius=3000.0, nearby_limit=5,
            proxy=None, cache=Path(self.tmp.name),
        )
        buf = io.StringIO()
        with patch.object(osm, "run", return_value=mock_reply), contextlib.redirect_stdout(buf):
            board.cmd_brand(ns, self.path)
        out = buf.getvalue()
        self.assertIn("Overpass nearby around candidate Valencia", out)
        self.assertIn("Mercadona (shop:supermarket)", out)
        self.assertIn("Narrowed bbox around matches", out)
        self.assertEqual(self.read()["candidates"]["Valencia"]["status"], "open")


if __name__ == "__main__":
    unittest.main()

