#!/usr/bin/env python3
"""Conservative, offline garment-only country hints. Usage: attire.py kimono hanbok [--json]."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "attire.json"
MAX_LR = 5.0


def catalog() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def score(observed: list[str]) -> dict:
    cat = catalog()
    items = {x["id"]: x for x in cat["items"]}
    unknown = sorted(set(observed) - items.keys())
    if unknown:
        raise ValueError(f"Unknown garment ids: {', '.join(unknown)}. Use --list to see valid ids.")
    chosen = [items[x] for x in dict.fromkeys(observed)]
    scores: dict[str, float] = {}
    reasons: dict[str, list[str]] = {}
    for item in chosen:
        lr = cat["strength_lr"][item["strength"]]
        if lr <= 1:
            continue
        for country in item["countries"]:
            scores[country] = min(MAX_LR, scores.get(country, 1.0) * lr)
            reasons.setdefault(country, []).append(item["id"])
    ranked = [{"country": code, "score": round(value, 3), "garments": reasons[code]}
              for code, value in sorted(scores.items(), key=lambda p: (-p[1], p[0]))]
    return {"candidates": ranked, "look_for": cat["look_for"],
            "observed": [x["id"] for x in chosen], "limits": cat["policy"],
            "misleads": {x["id"]: x["misleads"] for x in chosen}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("garments", nargs="*", help="garment ids from --list")
    parser.add_argument("--list", action="store_true", help="list garment ids")
    args = parser.parse_args()
    if args.list:
        for item in catalog()["items"]:
            print(f"{item['id']}: {item['name']} [{item['strength']}]")
        return
    if not args.garments:
        parser.error("give at least one garment id, or --list")
    try:
        result = score(args.garments)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
