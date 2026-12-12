#!/usr/bin/env python3
"""Rank scene observations offline. Input is a JSON object mapping categories to feature lists."""

import argparse
from datetime import datetime
import json
from pathlib import Path

import board
import patterns
import regions
import scene_sun

CATEGORIES = "ground vegetation relief vehicles attire indoor sun architecture road infrastructure".split()
# Small additions to master's pattern library. Values are examples of compatibility,
# never exclusive distributions. Generic observations are recorded at neutral weight.
FEATURES = {
    "architecture": {"curved-clay": "ES PT IT FR GR MA", "brick-lime": "ES PT IT", "tile-facade": "PT BR"},
    "vehicles": {
        "eu-band": "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE",
        "global-cars": "",
    },
    "ground": {"slate": "ES GB FR PT DE", "gravel": ""},
    "relief": {
        "cloudy-ridge": "",
        "plateau": "ES TR IR MX ZA ET CN IN AR US AU",
        "jagged-ridge": "CH FR IT AT NP IN CL AR PE NZ CA US",
    },
    "road": {
        "w-beam": "",
        "cable-barrier": "",
        "broken-white-edge": "",
        "solid-white-edge": "",
        "double-yellow-centre": "US CA MX BR CO",
        "cattle-grid": "",
        "kilometre-marker": "",
    },
    "infrastructure": {
        "wind-farm": "",
        "solar-array": "",
        "wire-fence": "",
        "overhead-lines": "",
        "blank-direction-panel": "",
    },
    "vegetation": {"conifers": "", "ornamental-palms": ""},
    "indoor": {"private-room": ""},
    "attire": {"t-shirt": ""},
    "sun": {"daylight": "", "dusk": ""},
}
FEATURE_CHECKS = {
    "w-beam": "Compare the rail terminal, spacer and reflector mounts; the W profile is widely shared.",
    "cable-barrier": "Count cables and compare the cross-section of posts on the same road.",
    "wind-farm": "Compare the turbine row with the skyline and road alignment in each plateau candidate.",
    "solar-array": "Check array scale, panel orientation and surrounding terrain.",
    "kilometre-marker": "Compare marker outline, cap colour and reflector placement.",
    "cattle-grid": "Check grid construction and how the fence joins both sides of the road.",
    "overhead-lines": "Compare pole material, crossarm configuration and insulator layout.",
    "blank-direction-panel": "Check panel outline, backing colour and mounting hardware.",
}
CHECKS = {
    "road": "Compare reflector shape and edge/centre line pattern across several road segments.",
    "ground": "Check exposed bedrock nearby; loose gravel may have been transported.",
    "indoor": "Compare fixed sockets and window fittings at country scale.",
    "vehicles": "Compare front and rear plate colours on several local vehicles.",
    "relief": "Compare ridge shape, treeline and exposed strata across candidate zones.",
    "sun": "Measure a vertical object's height and shadow on level ground; seek a date or time.",
}


def catalog():
    result = {
        (k, v): (v.replace("-", " "), dict.fromkeys(codes.split(), 1.45))
        for k, entries in FEATURES.items()
        for v, codes in entries.items()
    }
    for p in patterns.patterns():
        category = board.PATTERN_FAMILIES.get(p["category"], p["category"])
        if category in CATEGORIES:
            result[category, p["id"]] = (p["look_for"], patterns.weights(p))
    sides = json.loads((patterns.DATA / "driving_side.json").read_text())
    for side in ("left", "right"):
        weights = {
            code: 1.3
            for name, row in sides.items()
            if row.get("side") == side and (code := patterns.country_code(name))
        }
        result["vehicles", side] = ("Traffic keeps " + side, weights)
    return result


def zones(features):
    relief = features.get("relief", [])
    if not relief:
        return []
    if "slate" in features.get("ground", []):
        return [
            "Sierra de la Demanda (Sistema Ibérico), compare exposed Palaeozoic slates and upland vegetation.",
            "Eryri, Wales: compare slate exposures and signs of persistent Atlantic moisture. A cloud bank alone gives no climatic normal.",
        ]
    if "plateau" in relief:
        return [
            "Iberian Meseta or Anatolian plateau: compare dry continental vegetation, escarpments and sedimentary cover."
        ]
    if "jagged-ridge" in relief:
        return ["Alps or Andes: compare glacial forms, rock type and climatic treeline."]
    return ["Compare upland profiles in the leading countries against bedrock and climatic treeline."]


def analyze(features, b, compare=()):
    if not isinstance(features, dict) or set(features) - set(CATEGORIES):
        raise ValueError("Expected a mapping of known categories to lists of observations")
    if any(
        not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v)
        for v in features.values()
    ):
        raise ValueError("Each category takes a list of non-empty strings")
    library = catalog()
    solar = scene_sun.constraints(features["sun"]) if features.get("sun") else None
    codes = set(patterns._names()["iso"]) | set(patterns.EXTRA_NAMES)
    compare = [patterns.country_code(x) for x in compare]
    if None in compare:
        raise ValueError("Unknown comparison country")
    current = {board._cand_code(k, c): k for k, c in b["candidates"].items() if c["level"] == "country"}
    for code in sorted(codes - current.keys()):
        current[code] = board._ensure(
            b, "country", patterns.country_name(code), None, code, None, "scene hypothesis"
        )
    # Replace our snapshot only. Keep stable clue IDs for manual evidence attached to a clue.
    owned = {(c["kind"], c["feature"]): k for k, c in b["clues"].items() if c.get("source") == "analyze"}
    b["evidence"] = [e for e in b["evidence"] if e.get("cmd") != "analyze"]
    supports = []
    observed = []
    for kind in sorted(features):
        for key in sorted(set(features[kind])):
            label, weights = library.get((kind, key), (key, {}))
            if kind == "sun" and key.startswith("ratio="):
                weights = {c: 0.8 for c, dates in solar["by_country"].items() if not dates}
            kid = owned.pop((kind, key), None) or board._next_clue_id(b)
            b["clues"][kid] = dict(
                text=label,
                kind=kind,
                feature=key,
                status="observed",
                source="analyze",
                used=bool(weights),
                file="",
            )
            observed.append(label)
            if eligible := {c for c, w in weights.items() if w > 1}:
                supports.append(eligible)
            for code, lr in weights.items():
                if code in current:
                    board._put_evidence(
                        b, dict(clue=kid, candidate=current[code], lr=lr, why=label, cmd="analyze", file="")
                    )
    attached = {e["clue"] for e in b["evidence"]}
    for kid in owned.values():
        if kid not in attached:
            del b["clues"][kid]
    indoor = features.get("indoor", [])
    if "private-room" in indoor or (indoor and "public-space" not in indoor):
        b["private_interior"] = True
    rows = [r for r in board._scores(b, "country", "none") if not r["excluded"]]
    rows.sort(key=lambda r: (-r["logit"], board._cand_code(r["name"], r["c"]) or r["name"]))

    def describe(r):
        code = board._cand_code(r["name"], r["c"])
        return dict(
            code=code,
            country=r["name"],
            clues=[e["why"] for e in r["ev"] if e["lr"] > 1],
            counterevidence=[e["why"] for e in r["ev"] if e["lr"] < 1],
        )

    top = rows[:3]
    conflict = bool(supports and not set.intersection(*supports))
    confidence = "low"
    if len(top) >= 2 and not conflict and top[0]["logit"] - top[1]["logit"] > 0.35:
        if len({b["clues"][e["clue"]]["kind"] for e in top[0]["ev"] if e["lr"] > 1}) >= 2:
            confidence = "medium"
    ranking = [describe(r) for r in top]
    result = dict(
        ranking=ranking,
        confidence=confidence,
        conflicting_support=conflict,
        tied_first=sum(r["logit"] == top[0]["logit"] for r in rows),
        tie_break="ISO code order among equal scores",
        observed=observed,
        comparison=[describe(r) for r in rows if board._cand_code(r["name"], r["c"]) in compare],
        zones=zones(features),
        inspect_next=[v for k, v in CHECKS.items() if k in features]
        or ["Inspect road markings, plate colours or fixed building fittings."],
    )
    details = [tip for key, tip in FEATURE_CHECKS.items() if any(key in v for v in features.values())]
    result["inspect_next"] = details + result["inspect_next"]
    if ranking and (pack := regions.resolve(ranking[0]["code"])):
        result["region_reference"] = "regions/" + pack["code"].lower() + "/clues.md"
    if solar:
        dates = solar.pop("by_country")
        solar["candidate_dates"] = {r["code"]: dates.get(r["code"], "unmapped") for r in ranking}
        result["solar"] = solar
    if b.get("private_interior"):
        result["privacy"] = "Private interior: maximum precision is city or neighbourhood."
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?")
    parser.add_argument("--board", type=Path, default=Path("board.json"))
    parser.add_argument("--compare", nargs="+", default=[])
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    if args.list:
        for (kind, key), (label, _) in sorted(catalog().items()):
            print(kind, key, label)
        return
    if not args.input:
        parser.error("Supply an observation JSON file")
    b = (
        board._load(args.board)
        if args.board.exists()
        else dict(
            case=args.input.stem,
            photo="",
            created=datetime.now().isoformat(timespec="seconds"),
            country=None,
            candidates={},
            clues={},
            evidence=[],
            falsify={},
            log=[],
        )
    )
    try:
        result = analyze(json.loads(args.input.read_text()), b, args.compare)
    except ValueError as exc:
        parser.error(str(exc))
    # This labelled snapshot remains distinct from subsequent manual board rankings.
    # A private report can safely print country names and feature families only.
    b["coarse_first_pass"] = dict(
        countries=[r["country"] for r in result["ranking"]],
        confidence=result["confidence"],
        tied_first=result["tied_first"],
        categories=sorted({c["kind"] for c in b["clues"].values() if c.get("source") == "analyze"}),
        inspect_next=result["inspect_next"],
    )
    board._save(args.board, b)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
