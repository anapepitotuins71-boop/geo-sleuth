#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Offline ground catalogue and country non-exclusion regressions."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import board
import ground


class GroundCatalogue(unittest.TestCase):
    def test_all_ten_surfaces_have_regions_strength_and_false_positives(self):
        rows = ground.catalog()["surfaces"]
        self.assertEqual({r["id"] for r in rows}, {"asphalt", "red-earth", "laterite", "sand", "snow",
                         "cobblestone", "concrete", "grass", "loess", "volcanic-gravel"})
        self.assertEqual(len(rows), 10)
        codes = board._iso_names()
        for row in rows:
            self.assertFalse(row["closed"])
            self.assertTrue(row["typical_regions"])
            self.assertTrue(row["false_positives"])
            self.assertIn(row["strength"], ("negligible", "weak"))
            self.assertTrue(1 <= row["lr"] <= 1.5)
            for region in row["typical_regions"]:
                self.assertTrue(region["name"])
                for cc in region["countries"]:
                    self.assertIn(cc, codes)

    def test_spanish_and_accented_aliases(self):
        for query, expected in (("tierra roja", "red-earth"), ("césped", "grass"), ("HORMIGÓN", "concrete"),
                                ("grava volcánica", "volcanic-gravel"), ("adoquín", "cobblestone")):
            self.assertEqual(ground.get(query)["id"], expected)
        with self.assertRaises(ValueError):
            ground.get("unlisted material")

    def test_catalogue_is_open_and_common_surfaces_are_neutral(self):
        for row in ground.catalog()["surfaces"]:
            values = ground.weights(row["id"], list(board._iso_names()))
            self.assertTrue(all(1 <= lr <= 1.5 for lr in values.values()))
            self.assertEqual(ground.weights(row["id"], ["ZZ"]), {"ZZ": 1})
        for sid in ("asphalt", "sand", "cobblestone", "concrete", "grass"):
            self.assertTrue(all(lr == 1 for lr in ground.weights(sid, list(board._iso_names())).values()))
        self.assertEqual(ground.weights("laterite", ["br", "IS"]), {"BR": 1.5, "IS": 1})

    def test_cli_show_and_list(self):
        for args in (("show", "loess"), ("list",)):
            r = subprocess.run([sys.executable, str(SCRIPTS / "ground.py"), *args], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIsInstance(json.loads(r.stdout), dict)


class GroundBoard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "board.json"
        self.run_board("init", "--photo", "p.jpg")
        self.run_board("add", "Brazil", "Iceland", "--level", "country")

    def run_board(self, *args, ok=True):
        r = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r

    def read(self):
        return json.loads(self.path.read_text())

    def test_supports_typical_country_and_preserves_every_other_country(self):
        self.run_board("ground", "laterita")
        data = self.read()
        self.assertEqual(set(data["candidates"]), {"Brazil", "Iceland"})
        self.assertTrue(all(c["status"] == "open" for c in data["candidates"].values()))
        self.assertEqual([(e["candidate"], e["lr"]) for e in data["evidence"]], [("Brazil", 1.5)])
        self.assertEqual(data["clues"]["K1"]["ground_id"], "laterite")

    def test_correlated_surfaces_and_repeated_command_cannot_stack(self):
        self.run_board("ground", "red-earth", "laterite")
        first = self.read()
        self.run_board("ground", "red-earth", "laterite", "laterita")
        self.assertEqual(first["evidence"], self.read()["evidence"])
        self.assertEqual(len(self.read()["clues"]), 2)
        row = board._scores(self.read(), "country", "none")[0]
        self.assertAlmostEqual(math.exp(row["logit"]), 1.5)
        self.assertEqual(row["n_support"], 0)

    def test_exclusion_is_blocked_even_for_manually_computed_ground(self):
        self.run_board("clue", "soil analysis", "--kind", "ground", "--status", "computed")
        self.run_board("exclude", "Iceland", "--clue", "K1", "--computed", str(self.path), ok=False)
        self.run_board("evidence", "--clue", "K1", "--for", "Brazil:50", "--against", "Iceland:0.01")
        self.assertEqual([e["lr"] for e in self.read()["evidence"]], [1.5, 1/1.5])
        self.assertEqual(self.read()["candidates"]["Iceland"]["status"], "open")

    def test_unknown_material_is_atomic_and_does_not_add_valid_prefix(self):
        before = self.path.read_bytes()
        self.run_board("ground", "laterite", "unlisted", ok=False)
        self.assertEqual(self.path.read_bytes(), before)

    def test_rerun_scores_new_candidates_and_never_resurrects_excluded_ones(self):
        self.run_board("ground", "laterite")
        self.run_board("add", "India", "--level", "country")
        data = self.read()
        data["candidates"]["Brazil"]["status"] = "excluded"
        self.path.write_text(json.dumps(data))
        self.run_board("ground", "laterite")
        data = self.read()
        self.assertEqual(data["candidates"]["Brazil"]["status"], "excluded")
        self.assertEqual([e["candidate"] for e in data["evidence"]], ["India"])

    def test_ubiquitous_surfaces_record_clues_without_changing_ranks(self):
        self.run_board("ground", "asphalt", "sand", "concrete", "grass", "cobblestone")
        self.assertEqual(len(self.read()["clues"]), 5)
        self.assertEqual(self.read()["evidence"], [])

    def test_family_cap_applies_to_inherited_support(self):
        data = self.read()
        for i in range(3):
            name = f"Site {i}"
            data["candidates"][name] = {"level": "point", "parent": "Brazil", "status": "open"}
            data["clues"][f"K{i}"] = {"kind": "ground", "status": "computed"}
            data["evidence"].append({"id": f"E{i}", "clue": f"K{i}", "candidate": name, "lr": 1.5})
        row = board._scores(data, "country", "none")[0]
        self.assertAlmostEqual(math.exp(row["logit"]), 1.5)
        self.assertEqual(row["n_support"], 0)


if __name__ == "__main__":
    unittest.main()
