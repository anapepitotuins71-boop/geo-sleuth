#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Cross-pack overlap detector. Run: uv run skills/orbis-terrae/tests/test_pack_overlaps.py

Every positive case in a bundled pack's tests.json is looked up WITHOUT --country. Any other country that answers is a
format collision. Collisions that are real (a 5-digit postcode fits many countries, a bare 2-digit plate code too) are
listed in pack_overlaps.json; anything not listed fails, and so does a listed collision that no longer happens. A new
pack that starts matching values it shouldn't therefore fails here until its key_pattern is tightened or the overlap
is reviewed and added to the list with a reason."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import regions  # noqa: E402

ALLOW = Path(__file__).with_name("pack_overlaps.json")


def observed() -> dict[str, list[str]]:
    out = {}
    for f in sorted((SKILL / "regions").glob("*/tests.json")):
        cc = f.parent.name.upper()
        for case in json.loads(f.read_text(encoding="utf-8")):
            if not case["expect"]:
                continue
            d = regions.lookup(case["kind"], case["value"])
            others = sorted({m["country_code"] for m in d["matches"]} - {cc})
            if others:
                out[f"{cc} {case['kind']} {case['value']}"] = others
    return out


class PackOverlaps(unittest.TestCase):
    def test_only_reviewed_overlaps(self):
        allow = json.loads(ALLOW.read_text(encoding="utf-8"))["overlaps"]
        got = observed()
        new = {k: v for k, v in got.items() if allow.get(k) != v}
        gone = sorted(k for k in allow if k not in got)
        self.assertEqual(new, {}, "new or changed cross-country matches: tighten key_pattern or review and add to pack_overlaps.json")
        self.assertEqual(gone, [], "listed overlaps that no longer happen: remove them from pack_overlaps.json")


if __name__ == "__main__":
    unittest.main()
