"""Street first-pass regression cases, run offline."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import vehicles


class StreetTests(unittest.TestCase):
    def test_frozen_cases_via_board(self):
        hits = 0
        for case in json.loads((ROOT / "tests/street_cases.json").read_text()):
            raw = subprocess.check_output([sys.executable, ROOT / "scripts/board.py",
                                           "street", *case["features"]])
            result = json.loads(raw)
            codes = [row["code"] for row in result["ranking"]]
            hits += case["country"] in codes
            self.assertEqual(len(set(codes)), 3)
            self.assertTrue(result["inspect_next"])
            if case["country"] == "ES":
                self.assertEqual((codes[0], result["confidence"]), ("ES", "medium"))
        self.assertGreaterEqual(hits, 10)

    def test_neutral_repeat_and_family_cap(self):
        entries = vehicles.catalog()
        neutral = vehicles.rank(["sportage", "green-bin"], entries)
        self.assertEqual(neutral["confidence"], "low")
        self.assertGreater(neutral["tied_for_first"], 3)
        ids = ["eu-white", "eu-letter-e"]
        self.assertEqual(vehicles.rank(ids * 2, entries), vehicles.rank(ids, entries))
        self.assertEqual(vehicles.rank(ids, entries)["ranking"][0]["score"], 3)


if __name__ == "__main__":
    unittest.main()
