"""Offline country hypotheses from explicitly observed street features."""
import json
import math
from collections import defaultdict

import patterns


def catalog():
    entries = {}
    for filename in ("vehicles", "architecture"):
        for key, row in json.loads((patterns.DATA / (filename + ".json")).read_text()).items():
            weights = dict.fromkeys(row.get("also", []), math.sqrt(row["weight"]))
            weights.update(dict.fromkeys(row["countries"], row["weight"]))
            entries[key] = (row["label"], row["group"], weights)
    for row in patterns.patterns():
        if row["category"] != "script":
            entries[row["id"]] = (row["look_for"], row["category"], patterns.weights(row))
    sides = json.loads((patterns.DATA / "driving_side.json").read_text())
    for side in ("left", "right"):
        weights = {}
        for name, row in sides.items():
            if row.get("side") == side and (code := patterns.country_code(name)):
                weights[code] = 1.25
        entries[side] = (f"Moving traffic keeps {side}", "traffic", weights)
    return entries


def rank(ids, entries):
    ids = sorted(set(ids))
    if {"left", "right"} <= set(ids):
        raise ValueError("Choose one observed traffic side or omit both")
    if unknown := set(ids) - entries.keys():
        raise ValueError("Unknown features: " + ", ".join(sorted(unknown)))
    countries = set(entries["left"][2]) | set(entries["right"][2])
    for key in ids:
        countries.update(entries[key][2])
    rows = []
    for code in sorted(countries):
        groups = defaultdict(lambda: 1.0)
        support = []
        for key in ids:
            label, group, weights = entries[key]
            weight = weights.get(code, 1)
            groups[group] *= weight
            if weight > 1:
                support.append(label)
        score = math.prod(min(3, max(1/3, value)) for value in groups.values())
        rows.append(dict(code=code, country=patterns.country_name(code), score=round(score, 4),
                         clues=support, groups=sum(value > 1 for value in groups.values())))
    rows.sort(key=lambda row: -row["score"])
    first, second = rows[:2]
    tied = sum(row["score"] == first["score"] for row in rows)
    confidence = "medium" if first["groups"] >= 3 and first["score"] >= 1.2 * second["score"] else "low"
    checks = [label for key, (label, _, weights) in entries.items()
              if key not in ids and weights.get(first["code"], 1) != weights.get(second["code"], 1)]
    return dict(ranking=rows[:3], confidence=confidence, tied_for_first=tied,
                observed=[entries[key][0] for key in ids],
                inspect_next=checks[:3] or ["Compare front and rear plates on several vehicles",
                                             "Inspect road markings and roadside posts"])


def command(args, _path):
    entries = catalog()
    if args.list:
        for key, (label, _, _) in sorted(entries.items()):
            print(f"{key}: {label}")
        return
    try:
        result = rank(args.features, entries)
    except ValueError as exc:
        raise SystemExit(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
