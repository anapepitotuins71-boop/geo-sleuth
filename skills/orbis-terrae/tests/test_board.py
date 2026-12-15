#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Offline board regressions. Run: uv run skills/orbis-terrae/tests/test_board.py"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import board  # noqa: E402


class CorridorPendingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "board.json"
        self.output = self.root / "scan.json"
        self.output.write_text('{"hits": []}', encoding="utf-8")
        self.run_board("init", "--photo", "photo.jpg")

    def run_board(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def read_board(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def clue(self, kind="infra", status="observed", *extra):
        self.run_board("clue", "A spatial observation or its computed test", "--kind", kind,
                       "--status", status, *extra)

    def pending(self):
        return board._corridor_pending(self.read_board())

    def test_alias_is_normalized_when_recorded(self):
        self.clue("infrastructure")
        self.assertEqual(self.read_board()["clues"]["K1"]["kind"], "infra")
        self.assertEqual(self.pending(), ["K1"])
        self.assertIn("infrastructure clue K1", self.run_board("next").stdout)

    def test_legacy_alias_is_detected_without_rewriting_board(self):
        self.clue()
        data = self.read_board()
        data["clues"]["K1"]["kind"] = "infrastructure"
        self.path.write_text(json.dumps(data), encoding="utf-8")
        before = self.path.read_bytes()
        self.assertEqual(self.pending(), ["K1"])
        self.assertIn("infrastructure clue K1", self.run_board("next").stdout)
        self.assertEqual(self.path.read_bytes(), before)

    def test_unlinked_computations_do_not_clear_infrastructure(self):
        self.clue()
        self.clue("infrastructure", "read")
        for kind in ("terrain", "corridor", "infra"):
            with self.subTest(kind=kind):
                self.clue(kind, "computed", "--file", str(self.output))
                self.assertEqual(self.pending(), ["K1", "K2"])

    def test_computation_clears_only_explicitly_linked_clues(self):
        self.clue()
        self.clue("infrastructure", "read")
        self.clue("terrain", "computed", "--file", str(self.output), "--resolves", "K1")
        self.assertEqual(self.pending(), ["K2"])
        self.assertIn("infrastructure clue K2", self.run_board("next").stdout)
        self.assertEqual(self.read_board()["clues"]["K3"]["resolves"], ["K1"])
        self.clue("corridor", "computed", "--file", str(self.output),
                  "--resolves", "K1", "--resolves", "K2")
        self.assertEqual(self.pending(), [])
        self.assertNotIn("infrastructure clue", self.run_board("next").stdout)
        # Recording a computation is separate from scoring candidate evidence.
        self.assertEqual(self.read_board()["evidence"], [])

    def test_unrelated_explicit_link_does_not_clear_infrastructure(self):
        self.clue()
        self.clue("terrain")
        self.clue("terrain", "computed", "--file", str(self.output), "--resolves", "K2")
        self.assertEqual(self.pending(), ["K1"])

    def test_invalid_completion_is_rejected_without_mutation(self):
        self.clue()
        before = self.path.read_bytes()
        cases = [
            ("--status", "observed", "--file", str(self.output), "--resolves", "K1"),
            ("--status", "computed", "--file", str(self.output), "--resolves", "K99"),
            ("--status", "computed", "--file", str(self.output), "--resolves", "K1", "--resolves", "K99"),
            ("--status", "computed", "--resolves", "K1"),
            ("--status", "computed", "--file", str(self.root / "missing.json"), "--resolves", "K1"),
            ("--status", "computed", "--file", str(self.root), "--resolves", "K1"),
        ]
        for args in cases:
            with self.subTest(args=args):
                self.run_board("clue", "An invalid completion", "--kind", "terrain", *args, ok=False)
                self.assertEqual(self.path.read_bytes(), before)

    def test_missing_output_no_longer_counts_as_completion(self):
        self.clue()
        self.clue("terrain", "computed", "--file", str(self.output), "--resolves", "K1")
        self.assertEqual(self.pending(), [])
        self.output.unlink()
        self.assertEqual(self.pending(), ["K1"])

    def test_relative_output_link_survives_a_different_working_directory(self):
        self.clue()
        self.clue("terrain", "computed", "--file", "scan.json", "--resolves", "K1")
        saved = self.read_board()["clues"]["K2"]["file"]
        self.assertEqual(Path(saved), self.output.resolve())
        self.assertEqual(self.pending(), [])
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), "next"],
            cwd=self.root.parent, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("infrastructure clue", result.stdout)


class TmGypjakWeightTests(unittest.TestCase):
    """Gypjak has been part of Ashgabat since 2013: its 12 33 6x numbers must not count against Ashgabat."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "board.json"
        self.run_board("init", "--photo", "photo.jpg", "--country", "tm")
        self.run_board("add", "Aşgabat", "Ahal", "--level", "admin1")

    def run_board(self, *args):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
            cwd=self.tmp.name, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def lr(self, clue):
        b = json.loads(self.path.read_text(encoding="utf-8"))
        return {e["candidate"]: e["lr"] for e in b["evidence"] if e["clue"] == clue}

    def test_gypjak_number_supports_ashgabat(self):
        self.run_board("apply", "--kind", "area-code", "--value", "+993 12 33 61 23")
        lr = self.lr("K1")
        self.assertGreater(lr["Aşgabat"], 1)
        self.assertLess(lr["Ahal"], 1)

    def test_old_gypjak_code_leaves_weights_alone(self):
        self.run_board("apply", "--kind", "area-code", "--value", "1392 12 34")
        self.assertEqual(self.lr("K1"), {})

    def test_arkadag_codes_leave_weights_alone(self):
        for kind, value in (("plate", "AK"), ("area-code", "+993 12 57 12 34")):
            with self.subTest(kind=kind, value=value):
                self.run_board("apply", "--kind", kind, "--value", value)
                b = json.loads(self.path.read_text(encoding="utf-8"))
                self.assertEqual(b["evidence"], [])


class LevelGapTests(unittest.TestCase):
    """A point added under the city instead of under its road: its evidence never reached the road ranking, and report named another road."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "board.json"
        (self.root / "match.jpg").write_bytes(b"x")
        (self.root / "evidence.jpg").write_bytes(b"x")
        run = CorridorPendingTests.run_board
        self.run_board = lambda *a, ok=True: run(self, *a, ok=ok)
        self.run_board("init", "--photo", "photo.jpg")
        self.run_board("add", "City", "--level", "district")
        self.run_board("add", "A ST 100", "--level", "road", "--parent", "City", "--bbox", "49.20,-123.20,49.201,-123.19")
        self.run_board("add", "B ST 200", "--level", "road", "--parent", "City", "--bbox", "49.21,-123.20,49.211,-123.19")
        self.run_board("clue", "street view matches", "--kind", "municipal", "--status", "computed", "--file", "match.jpg")
        self.run_board("evidence", "--clue", "K1", "--for", "A ST 100:2", "--why", "partial", "--file", "match.jpg")

    def add_point(self, *extra):
        out = self.run_board("add", "spot", "--level", "point", "--parent", "City", "--bbox", "49.2159,-123.1095,49.2162,-123.1091", *extra)
        self.run_board("evidence", "--clue", "K1", "--for", "spot:10", "--why", "invariant features", "--file", "match.jpg")
        return out

    def ranking(self):
        return [r["name"] for r in board._scores(json.loads(self.path.read_text(encoding="utf-8")), "road", "uniform")]

    def test_skipped_level_is_flagged_everywhere(self):
        self.assertIn("2 road candidates", self.add_point().stdout)
        check = self.run_board("check")
        self.assertIn("FAIL spot (point) sits directly under City", check.stdout)
        self.assertIn("leaves the answer out", check.stdout)
        result = self.root / "result.json"
        result.write_text(json.dumps({"lat": 49.216, "lon": -123.1093, "radius_m": 20}), encoding="utf-8")
        report = self.run_board("report", "--merge", str(result)).stdout
        self.assertIn("outside the board's main answer A ST 100", report)
        self.assertTrue(json.loads(result.read_text(encoding="utf-8"))["board"]["level_gaps"])

    def test_moving_under_its_road_carries_support_up(self):
        self.add_point()
        self.run_board("add", "W 60 AVE 100", "--level", "road", "--parent", "City", "--bbox", "49.2158,-123.1112,49.2164,-123.1075")
        self.assertIn("lies inside W 60 AVE 100", self.run_board("check", ok=True).stdout)
        self.run_board("move", "spot", "--parent", "W 60 AVE 100")
        check = self.run_board("check").stdout
        self.assertNotIn("FAIL", check)
        self.assertIn("main answer W 60 AVE 100", check)
        self.assertEqual(self.ranking()[0], "W 60 AVE 100")
        result = self.root / "result.json"
        result.write_text(json.dumps({"lat": 49.216, "lon": -123.1093}), encoding="utf-8")
        self.assertNotIn("WARN", self.run_board("report", "--merge", str(result)).stdout)

    def test_against_on_a_point_does_not_reach_its_road(self):
        self.run_board("add", "spot2", "--level", "point", "--parent", "B ST 200")
        before = self.ranking()
        self.run_board("evidence", "--clue", "K1", "--against", "spot2:0.1", "--why", "no match", "--file", "match.jpg")
        self.assertEqual(self.ranking(), before)
        b = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(board._inherited(b, "B ST 200", set()), [])

    def test_same_clue_counts_once(self):
        self.run_board("add", "spot3", "--level", "point", "--parent", "A ST 100")
        self.run_board("evidence", "--clue", "K1", "--for", "spot3:10", "--why", "same clue", "--file", "match.jpg")
        b = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(board._inherited(b, "A ST 100", {"K1"}), [])   # A ST 100 already has its own K1 evidence

    def test_recording_a_clue_again_replaces_instead_of_stacking(self):
        before = [e for e in json.loads(self.path.read_text(encoding="utf-8"))["evidence"] if e["candidate"] == "A ST 100"]
        out = self.run_board("evidence", "--clue", "K1", "--for", "A ST 100:2", "--why", "same comparison again", "--file", "match.jpg").stdout
        self.assertIn("replaced it instead of counting it twice", out)
        after = [e for e in json.loads(self.path.read_text(encoding="utf-8"))["evidence"] if e["candidate"] == "A ST 100"]
        self.assertEqual(len(after), len(before))
        self.run_board("evidence", "--clue", "K1", "--for", "A ST 100:1.5", "--file", "match.jpg")
        b = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual([e["lr"] for e in b["evidence"] if e["candidate"] == "A ST 100"], [1.5])
        self.assertEqual(len({e["id"] for e in b["evidence"]}), len(b["evidence"]))

    def test_revision_removes_legacy_duplicates_without_reusing_ids(self):
        b = json.loads(self.path.read_text(encoding="utf-8"))
        b["evidence"] += [{**b["evidence"][0], "id": "E2", "lr": 3},
                          {**b["evidence"][0], "id": "E3", "candidate": "B ST 200", "lr": 1}]
        self.path.write_text(json.dumps(b), encoding="utf-8")
        self.run_board("evidence", "--clue", "K1", "--against", "A ST 100:0.5", "--why", "corrected")
        b = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual([e["lr"] for e in b["evidence"] if e["candidate"] == "A ST 100"], [0.5])
        self.assertEqual(b["evidence"][0]["id"], "E1")
        self.run_board("clue", "Independent observation", "--kind", "municipal", "--status", "observed")
        self.run_board("evidence", "--clue", "K2", "--for", "B ST 200:2")
        b = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(len({e["id"] for e in b["evidence"]}), len(b["evidence"]))
        self.assertEqual(self.ranking()[0], "B ST 200")

    def test_independent_clues_still_accumulate_and_invalid_revision_is_atomic(self):
        self.run_board("clue", "Independent observation", "--kind", "municipal", "--status", "observed")
        self.run_board("evidence", "--clue", "K2", "--for", "A ST 100:3")
        b = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual([e["lr"] for e in b["evidence"]], [2, 3])
        before = self.path.read_bytes()
        self.run_board("evidence", "--clue", "K1", "--for", "A ST 100:4", "--for", "missing:2", ok=False)
        self.assertEqual(self.path.read_bytes(), before)

    def test_apply_can_revise_the_same_clue_and_handles_gaps_in_ids(self):
        b = json.loads(self.path.read_text(encoding="utf-8"))
        b["evidence"][0]["id"] = "E2"
        self.path.write_text(json.dumps(b), encoding="utf-8")
        self.run_board("clue", "Telephone prefix", "--kind", "calling-code", "--status", "read")
        args = ("apply", "--kind", "calling-code", "--value", "+33", "--clue", "K2")
        self.run_board(*args)
        before = json.loads(self.path.read_text(encoding="utf-8"))["evidence"]
        self.assertEqual(len({e["id"] for e in before}), len(before))
        self.run_board(*args)
        after = json.loads(self.path.read_text(encoding="utf-8"))["evidence"]
        self.assertEqual(after, before)

    def test_move_rejects_finer_parent(self):
        self.run_board("add", "spot4", "--level", "point", "--parent", "A ST 100")
        self.run_board("move", "A ST 100", "--parent", "spot4", ok=False)


class V22CriticalFixes(unittest.TestCase):
    """v2.2 audit: wrong main answers, unclamped or inverted likelihood ratios, crashes on common inputs, torn writes."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "board.json"
        self.out = self.root / "calc.json"
        self.out.write_text("{}", encoding="utf-8")
        run = CorridorPendingTests.run_board
        self.run_board = lambda *a, ok=True: run(self, *a, ok=ok)
        self.run_board("init", "--photo", "photo.jpg")

    def read_board(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def lr(self, clue):
        return {e["candidate"]: e["lr"] for e in self.read_board()["evidence"] if e["clue"] == clue}

    def report_main(self):
        out = self.root / "result.json"
        self.run_board("report", "--merge", str(out))
        return json.loads(out.read_text(encoding="utf-8"))["board"]["main"]

    def computed(self, text="computed result"):
        self.run_board("clue", text, "--kind", "terrain", "--status", "computed", "--file", str(self.out))
        return f"K{len(self.read_board()['clues'])}"

    def test_southern_hemisphere_coordinates_are_values_not_options(self):
        self.run_board("add", "Sydney", "--level", "district", "--bbox", "-33.95,151.10,-33.80,151.30")
        self.run_board("add", "Perth", "--level", "district", "--bbox", "-32.05,115.80,-31.90,115.95")
        self.assertEqual(self.read_board()["candidates"]["Sydney"]["bbox"], [-33.95, 151.10, -33.80, 151.30])
        self.run_board("scan-bbox", "Sydney", "--bbox", "-33.90,151.15,-33.85,151.25")
        k = self.computed()
        self.run_board("exclude", "Perth", "--clue", k, "--computed", str(self.out), "--covers", "-32.05,115.80:-31.90,115.95")
        self.assertEqual(self.read_board()["candidates"]["Perth"]["status"], "excluded")

    def test_main_answer_is_not_inside_a_lower_ranked_parent(self):
        self.run_board("add", "A", "B", "--level", "district")
        self.run_board("add", "b1", "b2", "--level", "area", "--parent", "B")
        k1 = self.computed("road network matches A")
        self.run_board("evidence", "--clue", k1, "--for", "A:40", "--file", str(self.out))
        k2 = self.computed("street view resembles b1")
        self.run_board("evidence", "--clue", k2, "--for", "b1:3", "--file", str(self.out))
        main = self.report_main()
        self.assertEqual((main["level"], main["name"]), ("district", "A"))
        self.assertIn("main answer A", self.run_board("check").stdout)

    def test_main_answer_is_not_inside_an_excluded_parent(self):
        self.run_board("add", "A", "--level", "district", "--bbox", "10.00,20.00,10.10,20.10")
        self.run_board("add", "B", "--level", "district", "--bbox", "10.20,20.00,10.30,20.10")
        self.run_board("add", "a1", "--level", "area", "--parent", "A")
        self.run_board("add", "b1", "--level", "area", "--parent", "B")
        k1 = self.computed("sight lines rule out B")
        self.run_board("exclude", "B", "--clue", k1, "--computed", str(self.out), "--covers", "10.20,20.00:10.30,20.10")
        k2 = self.computed("partial match")
        self.run_board("evidence", "--clue", k2, "--for", "b1:5", "--file", str(self.out))
        main = self.report_main()
        self.assertNotEqual(main["name"], "b1")
        self.assertIn(main["name"], ("A", "a1"))
        self.assertNotIn("b1", self.run_board("next").stdout.split("first", 1)[1].splitlines()[0])

    def test_children_of_the_leading_parent_still_give_the_finest_answer(self):
        self.run_board("add", "A", "B", "--level", "district")
        self.run_board("add", "a1", "a2", "--level", "area", "--parent", "A")
        self.run_board("add", "b1", "--level", "area", "--parent", "B")
        k = self.computed("satellite match")
        self.run_board("evidence", "--clue", k, "--for", "a2:20", "--file", str(self.out))
        main = self.report_main()
        self.assertEqual((main["level"], main["name"]), ("area", "a2"))

    def test_against_with_a_supporting_ratio_is_rejected(self):
        self.run_board("add", "A", "B", "--level", "district")
        self.run_board("clue", "bus livery", "--kind", "livery", "--status", "observed")
        before = self.path.read_bytes()
        r = self.run_board("evidence", "--clue", "K1", "--against", "A:4", ok=False)
        self.assertNotIn("Traceback", r.stderr)
        self.run_board("evidence", "--clue", "K1", "--for", "A:0.25", ok=False)
        self.assertEqual(self.path.read_bytes(), before)
        self.run_board("evidence", "--clue", "K1", "--against", "A:0.25", "--for", "B:1")
        self.assertEqual(self.lr("K1"), {"A": 0.25, "B": 1.0})

    def test_apply_clamps_to_the_clue_status(self):
        self.run_board("add", "France", "Japan", "--level", "country")
        self.run_board("clue", "blurry phone prefix", "--kind", "calling-code", "--status", "inferred")
        self.run_board("apply", "--kind", "calling-code", "--value", "+33", "--clue", "K1")
        self.assertEqual(self.lr("K1"), {"France": 3.0, "Japan": 1 / 3})
        self.run_board("apply", "--kind", "calling-code", "--value", "+33", "--lr", "500")
        self.assertEqual(self.lr("K2"), {"France": 50.0, "Japan": 1 / 50})

    def test_apply_rejects_a_ratio_that_is_not_support(self):
        self.run_board("add", "France", "Japan", "--level", "country")
        before = self.path.read_bytes()
        for lr in ("0", "-2", "0.5", "1"):
            with self.subTest(lr=lr):
                r = self.run_board("apply", "--kind", "calling-code", "--value", "+81", "--lr", lr, ok=False)
                self.assertNotIn("Traceback", r.stderr)
                self.assertEqual(self.path.read_bytes(), before)

    def test_applying_the_same_lookup_twice_counts_once(self):
        self.run_board("add", "France", "Japan", "--level", "country")
        self.run_board("apply", "--kind", "calling-code", "--value", "+33")
        once = board._scores(self.read_board(), "country", "none")
        self.run_board("apply", "--kind", "calling-code", "--value", "+33")
        twice = board._scores(self.read_board(), "country", "none")
        self.assertEqual([(r["name"], round(r["share"], 6)) for r in twice], [(r["name"], round(r["share"], 6)) for r in once])
        self.assertEqual(len(self.read_board()["clues"]), 1)

    def test_child_support_reaches_a_parent_written_without_its_suffix(self):
        self.run_board("add", "广州市", "深圳市", "--level", "admin2")
        self.run_board("add", "南山区", "--level", "district", "--parent", "深圳")
        self.assertEqual(self.read_board()["candidates"]["南山区"]["parent"], "深圳市")
        k = self.computed("street view match")
        self.run_board("evidence", "--clue", k, "--for", "南山区:10", "--file", str(self.out))
        self.assertEqual(board._scores(self.read_board(), "admin2", "none")[0]["name"], "深圳市")

    def test_legacy_parent_spelling_still_passes_support_up(self):
        self.run_board("add", "广州市", "深圳市", "--level", "admin2")
        self.run_board("add", "南山区", "--level", "district")
        b = self.read_board()
        b["candidates"]["南山区"]["parent"] = "深圳"      # boards written by v2.1 kept the parent as typed
        self.path.write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
        k = self.computed("street view match")
        self.run_board("evidence", "--clue", k, "--for", "南山区:10", "--file", str(self.out))
        self.assertEqual(board._scores(self.read_board(), "admin2", "none")[0]["name"], "深圳市")

    def test_covers_far_from_the_candidate_is_not_coverage(self):
        self.run_board("add", "Short Rd", "--level", "road", "--bbox", "40.0000,-3.7000,40.0010,-3.6990")
        k = self.computed()
        before = self.path.read_bytes()
        r = self.run_board("exclude", "Short Rd", "--clue", k, "--computed", str(self.out),
                           "--covers", "41.0000,-3.7000:41.0100,-3.6900", ok=False)
        self.assertIn("covers only", r.stderr)
        self.assertEqual(self.path.read_bytes(), before)
        self.run_board("exclude", "Short Rd", "--clue", k, "--computed", str(self.out), "--covers", "40.0000,-3.7000:40.0010,-3.6990")

    def test_a_failed_write_leaves_the_previous_board(self):
        from unittest.mock import patch
        before = self.path.read_bytes()
        real = Path.write_text

        def torn(self_, data, *a, **k):
            real(self_, data[: len(data) // 2], *a, **k)
            raise OSError("disk full")
        b = self.read_board()
        b["candidates"]["X"] = {"level": "city", "parent": None, "status": "open"}
        with patch.object(Path, "write_text", torn), self.assertRaises(OSError):
            board._save(self.path, b)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual([f.name for f in self.root.iterdir() if f.name.startswith(".board")], [])

    def test_add_from_keeps_admin_areas_without_geometry(self):
        src = self.root / "kids.json"
        src.write_text(json.dumps({"Alpha": {"bbox": [1, 2, 3, 4], "center": [2, 3]},
                                   "Beta": {"osm_id": None, "bbox": None, "center": None, "note": "only in the local admin table"}}),
                       encoding="utf-8")
        self.run_board("add", "--from", str(src), "--level", "district")
        self.assertEqual(sorted(self.read_board()["candidates"]), ["Alpha", "Beta"])

    def test_main_answer_needs_verified_support_not_just_verified_opposition(self):
        self.run_board("add", "A", "B", "--level", "district")
        k = self.computed("shadow azimuth")
        self.run_board("evidence", "--clue", k, "--against", "A:0.5", "--against", "B:0.1", "--file", str(self.out))
        self.assertIn("FAIL main answer A", self.run_board("check").stdout)


class CrossReviewFixes(unittest.TestCase):
    """v2.2 cross-review: orphan candidates outside the coarse-to-fine ranking, stale lookup evidence, duplicate countries."""

    setUp = V22CriticalFixes.setUp
    read_board = V22CriticalFixes.read_board
    lr = V22CriticalFixes.lr
    report_main = V22CriticalFixes.report_main
    computed = V22CriticalFixes.computed

    def districts(self, parent, code, names=("Centro", "Retiro")):
        b = self.read_board()
        for n in names:
            b["candidates"][n] = {"level": "district", "parent": parent, "bbox": None, "scan_bbox": None, "prior": 1.0,
                                  "status": "open", "note": "from lookup", "country": code, "cid": None}
        self.path.write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")

    def test_a_parent_missing_from_the_board_falls_back_to_the_country(self):
        self.run_board("add", "Spain", "Portugal", "--level", "country")
        k = self.computed("coastline")
        self.run_board("evidence", "--clue", k, "--for", "Portugal:20", "--file", str(self.out))
        self.districts("Madrid", "ES")
        self.assertEqual(board._parents(self.read_board())["Centro"], "Spain")
        main = self.report_main()
        self.assertEqual((main["level"], main["name"]), ("country", "Portugal"))

    def test_rows_of_a_country_that_is_not_leading_are_not_the_main_answer(self):
        self.run_board("add", "Portugal", "France", "--level", "country")
        k = self.computed("coastline")
        self.run_board("evidence", "--clue", k, "--for", "Portugal:20", "--file", str(self.out))
        self.districts("Madrid", "ES")          # Spain itself is not on the board
        self.assertNotIn(self.report_main()["name"], ("Centro", "Retiro"))

    def test_apply_gives_admin_rows_their_country_when_countries_are_compared(self):
        self.run_board("add", "Ukraine", "Russia", "--level", "country")
        k = self.computed("road markings")
        self.run_board("evidence", "--clue", k, "--for", "Ukraine:10", "--file", str(self.out))
        self.run_board("apply", "--kind", "plate", "--value", "AK1234BC")
        b = self.read_board()
        pl = board._country_cand(b, "PL")
        self.assertIsNotNone(pl)
        self.assertEqual(b["candidates"][pl]["country"], "PL")
        self.assertEqual(board._parents(b)["województwo mazowieckie"], pl)
        self.assertNotIn(self.report_main()["name"], ("województwo mazowieckie", "Warszawa", "Республика Крым"))
        check = self.run_board("check").stdout
        self.assertNotIn("under None", check)
        self.assertNotIn("'None'", check)

    def test_reapplying_a_lookup_drops_places_it_no_longer_names(self):
        self.run_board("add", "Ukraine", "Russia", "--level", "country")
        self.run_board("apply", "--kind", "plate", "--value", "AK1234BC")
        self.assertEqual(self.lr("K1")["województwo mazowieckie"], 20)
        self.run_board("country", "ua")
        self.run_board("apply", "--kind", "plate", "--value", "AK1234BC")
        lr = self.lr("K1")
        for gone in ("województwo mazowieckie", "Warszawa", board._country_cand(self.read_board(), "PL")):
            self.assertNotIn(gone, lr)
        self.assertEqual(lr["Ukraine"], 20)
        self.assertEqual(len(self.read_board()["clues"]), 1)

    def test_calling_code_finds_a_hand_added_country_by_its_code(self):
        self.run_board("add", "España", "Portugal", "--level", "country")
        self.run_board("apply", "--kind", "calling-code", "--value", "+34")
        b = self.read_board()
        self.assertNotIn("Spain", b["candidates"])
        self.assertEqual(self.lr("K1"), {"España": 20.0, "Portugal": 1 / 20})

    def test_level_gap_of_a_parentless_row_names_no_none_parent(self):
        self.run_board("add", "Spain", "Portugal", "--level", "country")
        self.run_board("add", "Comunidad de Madrid", "--level", "admin1")
        hint = board._skip_hint(self.read_board(), "Comunidad de Madrid") or ""
        self.assertNotIn("None", hint)


class JudgmentRuleTests(unittest.TestCase):
    """Rules learnt on the u1-u3 cases (informes/opus-metodo.md)."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "board.json"
        (self.root / "out.json").write_text("{}", encoding="utf-8")
        self.sh("init", "--photo", "photo.jpg")
        self.sh("add", "A", "B", "--level", "city")

    def sh(self, *args, ok=True):
        r = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
                           cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r

    def shares(self):
        return {r["name"]: r["share"] for r in board._scores(json.loads(self.path.read_text(encoding="utf-8")), "city", "none")}

    def test_clues_of_one_group_count_once(self):
        self.sh("clue", "dry winter sky", "--kind", "vegetation", "--status", "inferred", "--group", "climate")
        self.sh("clue", "no green fields", "--kind", "vegetation", "--status", "inferred", "--group", "climate")
        self.sh("evidence", "--clue", "K1", "--for", "A:3")
        self.sh("evidence", "--clue", "K2", "--for", "A:2")
        self.assertAlmostEqual(self.shares()["A"], 0.75, places=3)       # 3:1, not 6:1
        self.assertIn("counted once", self.sh("check").stdout)

    def test_ungrouped_clues_still_multiply(self):
        self.sh("clue", "x", "--kind", "infra", "--status", "inferred")
        self.sh("clue", "y", "--kind", "infra", "--status", "inferred")
        self.sh("evidence", "--clue", "K1", "--for", "A:3")
        self.sh("evidence", "--clue", "K2", "--for", "A:2")
        self.assertAlmostEqual(self.shares()["A"], 6 / 7, places=3)

    def test_depends_caps_a_computed_clue_at_its_weakest_link(self):
        self.sh("clue", "bare pollarded tree", "--kind", "vegetation", "--status", "observed")
        self.sh("clue", "B has no winter capture", "--kind", "season", "--status", "computed", "--file", "out.json", "--depends", "K1")
        out = self.sh("evidence", "--clue", "K2", "--against", "B:0.05").stdout
        self.assertIn("depends on observed K1", out)
        ev = json.loads(self.path.read_text(encoding="utf-8"))["evidence"]
        self.assertAlmostEqual(ev[0]["lr"], 0.2)
        self.sh("exclude", "B", "--clue", "K2", "--computed", "out.json", ok=False)
        self.sh("clue", "z", "--kind", "season", "--status", "computed", "--depends", "K9", ok=False)

    def test_falsification_written_after_support_is_flagged(self):
        self.sh("clue", "sign", "--kind", "text", "--status", "read", "--file", "out.json")
        self.sh("evidence", "--clue", "K1", "--for", "A:5")
        out = self.sh("check").stdout
        self.assertIn("A (top 2) has no falsification condition", out)
        self.sh("falsify", "A", "--text", "give up if the road bends left")
        out = self.sh("check").stdout
        self.assertIn("written after looking", out)
        self.assertIn("give up if the road bends left", out)
        self.sh("falsify", "B", "--text", "give up if no river")
        self.assertNotIn("B: its first falsification", self.sh("check").stdout)

    def test_negative_ranking_needs_a_recall_probe(self):
        self.sh("clue", "match.py found nothing in B", "--kind", "streetview", "--status", "computed", "--file", "out.json")
        self.sh("evidence", "--clue", "K1", "--against", "B:0.3", "--file", "b_rank.json")
        self.assertIn("recall probe", self.sh("check").stdout)
        self.sh("clue", "recall 3/3 in top 5", "--kind", "recall", "--status", "computed", "--file", "out.json")
        self.assertNotIn("recall probe", self.sh("check").stdout)


class RangeCoverageTests(unittest.TestCase):
    """A blocked answer's search_bbox must cover every live alternative with share >= 15% (opus5 t02: the range held only the
    leader, Mexico 35%, with Spain also at 35%; the photo was in Murcia)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "board.json"
        self.run_board("init", "--photo", "photo.jpg")
        self.run_board("add", "Mexico", "--level", "country", "--bbox", "14.5,-118,32.7,-86.7")
        self.run_board("add", "Spain", "--level", "country", "--bbox", "36,-9.3,43.8,3.3")
        self.run_board("add", "Morocco", "--level", "country")

    def run_board(self, *args):
        r = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
                           cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def report(self, bbox):
        res = self.root / "result.json"
        res.write_text(json.dumps({"lat": 19.9, "lon": -103.5, "radius_m": 200000, "confidence": "baja", "search_bbox": bbox}))
        out = self.run_board("report", "--merge", str(res)).stdout
        return out, json.loads(res.read_text())

    def test_a_range_that_misses_an_alternative_is_flagged(self):
        out, res = self.report([18, -104.5, 22, -97])
        self.assertIn("search_bbox misses Spain", out)
        self.assertIn("Spain", " ".join(res["board"]["range_gaps"]))
        self.assertIn("Morocco", " ".join(res["board"]["range_gaps"]))      # no bbox: can't be checked, said so

    def test_a_range_covering_every_alternative_is_quiet(self):
        self.run_board("add", "Morocco2", "--level", "country", "--bbox", "27.6,-13.2,35.9,-1")
        b = json.loads(self.path.read_text())
        del b["candidates"]["Morocco"]
        self.path.write_text(json.dumps(b))
        out, res = self.report([10, -120, 45, 4])
        self.assertNotIn("search_bbox misses", out)
        self.assertEqual(res["board"]["range_gaps"], [])


class CityReleaseTests(unittest.TestCase):
    """opus6: 23 of 24 blind answers came out as ranges because any coordinate needed a street match. A city point is allowed
    (at most 'media') when text read in the photo fixes the city and nothing else is left: opus5 bench2 t04 (Zadar, read
    'ZADAR' on a mural) would have been 517 m off inside a 6 km radius. 'alta' keeps the street-level rule."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "board.json"
        (self.root / "zoom.jpg").write_bytes(b"x" * 64)
        self.sh("init", "--photo", "photo.jpg")
        self.sh("add", "Croatia", "--level", "country")
        self.sh("add", "Zadar", "--level", "city", "--parent", "Croatia", "--bbox", "44.08,15.18,44.15,15.30")
        self.sh("add", "Split", "--level", "city", "--parent", "Croatia", "--bbox", "43.49,16.38,43.54,16.50")
        self.sh("falsify", "Zadar", "--text", "no Zadar-registered plates and no Croatian signage")

    def sh(self, *args, ok=True):
        r = subprocess.run([sys.executable, str(SCRIPTS / "board.py"), "--board", str(self.path), *args],
                           cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def read_text(self, lr="Zadar:30"):
        self.sh("clue", "mural reads ZADAR", "--kind", "text", "--status", "read", "--file", "zoom.jpg")
        self.sh("evidence", "--clue", "K1", "--for", lr, "--file", "zoom.jpg")

    def merge(self, **base):
        res = self.root / "result.json"
        res.write_text(json.dumps(base or {"lat": 44.11, "lon": 15.24, "radius_m": 4000, "confidence": "alta"}))
        out = self.sh("report", "--merge", str(res)).stdout
        return out, json.loads(res.read_text())

    def test_read_text_fixing_the_city_releases_a_city_point(self):
        self.read_text()
        out = self.sh("check").stdout
        self.assertIn("COORDINATES BLOCKED", out)
        self.assertIn("CITY POINT ALLOWED: Zadar", out)
        _, res = self.merge()
        self.assertAlmostEqual(res["lat"], 44.115, places=3)
        self.assertAlmostEqual(res["lon"], 15.24, places=3)
        self.assertGreater(res["radius_m"], 4000)                     # the city's extent, not the solver's guess
        self.assertEqual(res["confidence"], "media")                  # 'alta' asked for, capped
        self.assertEqual(res["board"]["release"]["level"], "city")

    def test_an_alternative_at_15_percent_keeps_it_blocked(self):
        self.read_text(lr="Zadar:3")                                  # weak: Split keeps >= 15%
        self.assertNotIn("CITY POINT ALLOWED", self.sh("check").stdout)
        _, res = self.merge()
        self.assertIsNone(res["lat"])

    def test_observations_alone_keep_it_blocked(self):
        self.sh("clue", "Dalmatian stone houses", "--kind", "architecture", "--status", "observed")
        self.sh("evidence", "--clue", "K1", "--for", "Zadar:30")
        self.assertNotIn("CITY POINT ALLOWED", self.sh("check").stdout)
        _, res = self.merge()
        self.assertIsNone(res["lat"])

    def test_no_counter_test_keeps_it_blocked(self):
        b = json.loads(self.path.read_text(encoding="utf-8"))
        b["falsify"] = {}
        self.path.write_text(json.dumps(b), encoding="utf-8")
        self.read_text()
        self.assertNotIn("CITY POINT ALLOWED", self.sh("check").stdout)

    def test_country_level_text_is_not_a_city_point(self):
        self.sh("clue", "Croatian plate", "--kind", "text", "--status", "read", "--file", "zoom.jpg")
        self.sh("evidence", "--clue", "K1", "--for", "Croatia:30", "--file", "zoom.jpg")
        self.assertNotIn("CITY POINT ALLOWED", self.sh("check").stdout)

    def test_a_huge_city_box_is_not_a_point(self):
        self.sh("add", "Big", "--level", "city", "--parent", "Croatia", "--bbox", "42,13,46,19")
        self.sh("falsify", "Big", "--text", "x")
        self.sh("clue", "reads BIG", "--kind", "text", "--status", "read", "--file", "zoom.jpg")
        self.sh("evidence", "--clue", "K1", "--for", "Big:60", "--file", "zoom.jpg")
        self.assertNotIn("CITY POINT ALLOWED", self.sh("check").stdout)

    def test_baja_stays_baja(self):
        self.read_text()
        _, res = self.merge(lat=44.11, lon=15.24, radius_m=4000, confidence="baja")
        self.assertEqual(res["confidence"], "baja")


if __name__ == "__main__":
    unittest.main()
