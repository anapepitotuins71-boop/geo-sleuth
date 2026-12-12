"""Offline regression and evidence-boundary tests for categorized scenes."""

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze
import board
import scene_sun


def empty():
    return dict(candidates={}, clues={}, evidence=[])


class AnalysisTests(unittest.TestCase):
    def test_conflict_and_removal(self):
        features = dict(vehicles=["plate-japan"], infrastructure=["mirror-orange-pole"])
        clean = analyze.analyze(features, empty())
        self.assertEqual(clean["confidence"], "medium")
        features["road"] = ["bollard-france"]
        result = analyze.analyze(features, empty(), ["FR", "JP"])
        self.assertTrue(result["conflicting_support"])
        self.assertEqual(result["confidence"], "low")
        self.assertEqual({r["code"] for r in result["comparison"]}, {"JP", "FR"})
        for omit in features:
            subset = {k: v for k, v in features.items() if k != omit}
            score = {"low": 0, "medium": 1, "high": 2}
            self.assertLessEqual(
                score[analyze.analyze(subset, empty())["confidence"]], score[result["confidence"]] + 1
            )

    def test_category_total_caps_and_verified_weight(self):
        b = empty()
        for i, k in enumerate(["road", "road", "vehicles", "architecture"]):
            b["clues"][i] = dict(kind=k, status="observed")
            b["evidence"].append(dict(clue=i, lr=5))
        self.assertAlmostEqual(math.exp(board.evidence_log_weight(b, b["evidence"][:2])), 5)
        self.assertAlmostEqual(math.exp(board.evidence_log_weight(b, b["evidence"])), 12)
        b["clues"][3]["status"] = "read"
        self.assertAlmostEqual(math.exp(board.evidence_log_weight(b, b["evidence"])), 60)

    def test_repeat_revision_tie_and_disputed_rows(self):
        b = empty()
        f = {"road": ["bollard-swiss"]}
        r = analyze.analyze(f, b, ["CH", "LI"])
        n = len(b["evidence"])
        self.assertEqual(analyze.analyze(f, b, ["CH", "LI"]), r)
        self.assertEqual(n, len(b["evidence"]))
        self.assertEqual(len(r["comparison"]), 2)
        r = analyze.analyze({}, b, ["RS", "XK"])
        self.assertGreater(r["tied_first"], 100)
        self.assertEqual(len(r["comparison"]), 2)
        self.assertFalse(b["evidence"])
        self.assertTrue(all(c["status"] != "excluded" for c in b["candidates"].values()))

    def test_duplicate_entry_points(self):
        b = empty()
        b["clues"] = {
            "K1": dict(kind="pattern", text="pattern bollard-orange-front: wedge", status="observed"),
            "K2": dict(kind="road", feature="bollard-orange-front", status="observed"),
        }
        evidence = [dict(clue=k, lr=3) for k in b["clues"]]
        self.assertAlmostEqual(math.exp(board.evidence_log_weight(b, evidence)), 3)

    def test_fixed_corpus_outputs(self):
        cases = json.loads((ROOT / "tests/integration_cases.json").read_text())
        self.assertEqual(len(cases), 30)
        for case in cases:
            with self.subTest(case=case["id"]):
                result = analyze.analyze(case["features"], empty())
                self.assertEqual(len({r["code"] for r in result["ranking"]}), 3)
                self.assertTrue(result["observed"])
                self.assertTrue(result["inspect_next"])
                if case["id"] == 2:
                    self.assertTrue(any("Sistema Ibérico" in zone for zone in result["zones"]))
                if result["tied_first"] > 1:
                    self.assertEqual(result["confidence"], "low")

    def test_solar_and_privacy_through_commands(self):
        solar = scene_sun.constraints(["ratio=0"])
        self.assertLess(solar["latitude"][1], 27)
        self.assertEqual(solar["by_country"]["FI"], [])
        self.assertTrue(solar["by_country"]["BR"])
        with tempfile.TemporaryDirectory() as d:
            inp, path = Path(d) / "input.json", Path(d) / "board.json"
            inp.write_text(json.dumps({"indoor": ["private-room"]}))
            args = [sys.executable, ROOT / "scripts/analyze.py", inp, "--board", path]
            self.assertIn("privacy", json.loads(subprocess.check_output(args)))
            cmd = [sys.executable, ROOT / "scripts/board.py", "--board", path]
            subprocess.run(
                [*cmd, "add", "Private address", "--level", "point"], check=True, capture_output=True
            )
            out = subprocess.check_output([*cmd, "report"]).decode()
            self.assertIn("maximum precision", out)
            self.assertNotIn("Private address", out)


if __name__ == "__main__":
    unittest.main()
