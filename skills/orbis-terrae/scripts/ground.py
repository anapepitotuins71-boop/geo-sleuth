#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Soils and surfaces: illustrative regional hints, never country exclusions.

  ground.py list
  ground.py show laterite
  board.py ground laterite --file ground_crop.jpg

Weights are editorial heuristics, not calibrated likelihoods. Common surfaces
are neutral. Missing countries always retain weight 1. Regions are not exhaustive.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import unicodedata

CATALOG = Path(__file__).resolve().parents[1] / "data" / "ground.json"
MAX_LR = 1.5


def catalog() -> dict:
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def _normalize(value: str) -> str:
    plain = "".join(c for c in unicodedata.normalize("NFKD", value.casefold()) if not unicodedata.combining(c))
    return "-".join(plain.split())


def get(surface: str) -> dict:
    query = _normalize(surface)
    for row in catalog()["surfaces"]:
        if query in {_normalize(x) for x in [row["id"], row["label"], *row["aliases"]]}:
            return row
    raise ValueError(f"Unknown ground surface {surface!r}; use ground.py list")


def weights(surface: str, countries: list[str]) -> dict[str, float]:
    """Positive hints only; no penalty outside the illustrative country list."""
    row = get(surface)
    typical = {cc for region in row["typical_regions"] for cc in region["countries"]}
    return {cc.upper(): min(MAX_LR, max(1.0, row["lr"])) if cc.upper() in typical else 1.0 for cc in countries}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list all surfaces and their strength")
    show = sub.add_parser("show", help="regions, counterexamples and sources for one surface")
    show.add_argument("surface")
    args = parser.parse_args()
    if args.command == "list":
        print(json.dumps(catalog(), ensure_ascii=False, indent=2))
    else:
        try:
            print(json.dumps(get(args.surface), ensure_ascii=False, indent=2))
        except ValueError as exc:
            parser.error(str(exc))


if __name__ == "__main__":
    main()
