#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Provenance of region-table rows. Run: uv run skills/orbis-terrae/tests/test_row_sources.py

Every table names an http(s) source and a license; no row in `entries` may carry `unverified` (doubtful rows live in
`_meta.unverified_rows`); a row that was confirmed after being in doubt names its sources, and the keys listed in
`_meta.row_sources_required` must keep at least one row with a URL list. The synthetic cases prove each rule fails."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import regions  # noqa: E402

TABLE = {"_meta": {"kind": "area-code", "source": ["https://example.org/codes"], "fetched": "2026-12-12", "license": "CC0",
                   "normalize": {"digits_only": True}, "count": 2},
         "entries": {"111": [{"admin1": "North"}], "222": [{"admin1": "South", "sources": ["https://example.org/222"]}]}}


def lint_table(table: dict) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "data").mkdir()
        (d / "data" / "t.json").write_text(json.dumps(table), encoding="utf-8")
        errs: list[str] = []
        regions._lint_table({"dir": d}, "area-code", {"file": "data/t.json"}, errs, [])
        return errs


class RealTables(unittest.TestCase):
    def tables(self):
        for f in sorted((SKILL / "regions").glob("*/data/*.json")):
            t = json.loads(f.read_text(encoding="utf-8"))
            if "entries" in t:
                yield f, t

    def test_every_table_has_a_url_source_and_a_license(self):
        for f, t in self.tables():
            m = t["_meta"]
            src = [m["source"]] if isinstance(m.get("source"), str) else m.get("source") or []
            self.assertTrue(any(str(s).startswith("http") for s in src), f"{f}: _meta.source has no URL")
            self.assertTrue(str(m.get("license", "")).strip(), f"{f}: no license")

    def test_no_unverified_row_in_entries(self):
        for f, t in self.tables():
            for k, rows in t["entries"].items():
                self.assertFalse(any(r.get("unverified") for r in rows), f"{f}: '{k}' is unverified but in entries")

    def test_unverified_rows_say_why(self):
        for f, t in self.tables():
            for k, rows in (t["_meta"].get("unverified_rows") or {}).items():
                for r in rows:
                    self.assertIs(r.get("unverified"), True, f"{f}: {k}")
                    self.assertTrue(r.get("note"), f"{f}: {k} has no reason")

    def test_required_keys_keep_their_sources(self):
        n = 0
        for f, t in self.tables():
            for k in t["_meta"].get("row_sources_required") or []:
                rows = t["entries"][k]
                self.assertTrue(any(r.get("sources") for r in rows), f"{f}: {k}")
                for r in rows:
                    for u in r.get("sources") or []:
                        self.assertRegex(u, r"^https?://\S+$", f"{f}: {k}")
                n += 1
        self.assertGreaterEqual(n, 76)   # keys confirmed in the 2026-12-12 pass

    def test_region_lint_is_clean(self):
        for code, p in sorted(regions.packs(reload=True).items()):
            errs, _ = regions.lint(p)
            self.assertEqual(errs, [], code)


class RulesFail(unittest.TestCase):
    def test_clean_table_passes(self):
        self.assertEqual(lint_table(TABLE), [])

    def test_unverified_row_in_entries_fails(self):
        t = copy.deepcopy(TABLE)
        t["entries"]["111"][0]["unverified"] = True
        self.assertIn("unverified", " ".join(lint_table(t)))

    def test_required_key_without_sources_fails(self):
        t = copy.deepcopy(TABLE)
        t["_meta"]["row_sources_required"] = ["111"]
        self.assertIn("row_sources_required", " ".join(lint_table(t)))

    def test_required_key_that_does_not_exist_fails(self):
        t = copy.deepcopy(TABLE)
        t["_meta"]["row_sources_required"] = ["999"]
        self.assertIn("999", " ".join(lint_table(t)))

    def test_sources_must_be_urls(self):
        for bad in ([], ["not a url"], "https://example.org"):
            t = copy.deepcopy(TABLE)
            t["entries"]["222"][0]["sources"] = bad
            self.assertIn("sources", " ".join(lint_table(t)), bad)

    def test_source_without_any_url_fails(self):
        t = copy.deepcopy(TABLE)
        t["_meta"]["source"] = ["a book"]
        self.assertIn("http", " ".join(lint_table(t)))

    def test_unverified_rows_need_flag_and_reason(self):
        t = copy.deepcopy(TABLE)
        t["_meta"]["unverified_rows"] = {"333": [{"admin1": "East"}]}
        self.assertIn("unverified_rows", " ".join(lint_table(t)))


if __name__ == "__main__":
    unittest.main()
