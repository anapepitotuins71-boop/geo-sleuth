#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Indoor mode: photos taken inside a home, room, shop or other closed space, and views out of a window.

Indoor clues are WEAK. A socket, a switch, a radiator or a brand on a shelf says "this is probably one of these countries";
it never says "not that one". So this module only ranks, with small likelihood ratios and hard caps, and never excludes.
The ladder it supports is: mode → country → city → neighbourhood, and it stops there for a private interior.

PRIVACY (also enforced in board.py): for a private interior (home, apartment, room, hotel room) or a window view out of one,
the answer stops at city or neighbourhood level. No street address, building, floor or flat; no resident is identified.

  classify --space S --outside O   which mode the photo is in (private / window / public / street) and what it may output
  checklist [--category c]         what to look for in an indoor photo, grouped by category
  list [--category c]              one line per clue: id, strength, countries
  search <words>                   find clue ids from a description ("three flat pins", "bayonet bulb")
  show <id>                        full entry
  match <id> [<id> ...]            combine observed clues into a country ranking (capped)
  country <cc|name>                what the catalog expects to see indoors in a country (for falsification conditions)
  window-plan                      the workflow for a view out of a window: country → city → neighbourhood, with the tools

Recording on the board: `board.py indoor --mode <mode>` sets the mode (and with it the privacy limit);
`board.py indoor <id> [<id> ...] --file crop.png` adds one clue per id and country-level evidence.

Scoring: listed countries ×1.3 (weak) / ×1.8 (medium) / ×2.5 (strong); 'also' countries the square root of that; 'against' countries 1/√.
Per country the clues of one category together stay within ×3, and all indoor clues together within ×4 (and ÷3 at the low end).
Compare with `patterns.py` (observed clues of the street: up to ×5) and with read text (up to ×50): indoor clues never decide alone.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import patterns as _pat

DATA = Path(__file__).parent.parent / "data"
LR_FOR = {"weak": 1.3, "medium": 1.8, "strong": 2.5}
CATEGORY_CAP = 3.0       # all clues of one category together, per country
TOTAL_CAP = 4.0          # all indoor clues together, per country: below the observed cap of 5 used by patterns
FLOOR = 1 / 3            # indoor clues never push a country below this: they cannot exclude

MODES = {
    "private": "inside a home, apartment, room or hotel room",
    "window": "a view out of a window, balcony or door of a private interior",
    "public": "inside a shop, café, station, church, museum or other open-to-all building",
    "street": "outdoors: not an indoor photo",
}
PRIVATE_MODES = ("private", "window")
PRIVATE_CAP_LEVEL = "district"           # finest level a private interior may reach (a neighbourhood)
PRIVATE_MIN_RADIUS_M = 800               # the radius reported can't be tighter than a neighbourhood
PRIVATE_COORD_DECIMALS = 2               # ~1.1 km
WARNING = ("PRIVACY: private interior or window view. The result stops at city or neighbourhood level. "
           "No home address, building, floor or flat is given, and no resident is identified.")

CATEGORY_HELP = {
    "electrical": "sockets, plugs, switches", "lighting": "bulbs and fittings",
    "regulation": "labels, certification marks, packaging, barcodes", "language-paper": "paper size, calendars, emergency numbers",
    "heating": "heating, cooling, water heaters", "window-door": "windows, doors, shutters, security grilles",
    "building": "balconies, building style", "floor-wall": "floors, walls, ceilings",
    "bathroom-kitchen": "toilets, bidets, kitchen fixtures and appliances", "brands": "appliance and product brands, store labels",
    "view": "what shows through the window",
}

_CAT: dict | None = None


def catalog() -> dict:
    global _CAT
    if _CAT is None:
        f = DATA / "indoor.json"
        if not f.exists():
            sys.exit(f"{f} not found: reinstall the skill folder")
        _CAT = json.loads(f.read_text(encoding="utf-8"))
    return _CAT


def clues() -> list[dict]:
    return catalog()["clues"]


def get_or_none(cid: str) -> dict | None:
    return next((c for c in clues() if c["id"] == cid), None)


def get(cid: str) -> dict:
    c = get_or_none(cid)
    if c:
        return c
    close = [x["id"] for x in search(cid.replace("-", " "))][:5]
    sys.exit(f"No indoor clue '{cid}'." + (f" Did you mean: {', '.join(close)}?" if close else " `indoor.py search <words>` finds ids."))


def search(text: str) -> list[dict]:
    words = [w for w in text.lower().split() if w.strip()]
    scored = []
    for c in clues():
        raw = " ".join([c["id"], c["name"], c["look_for"], c["category"], c.get("compare", "")]).lower()
        hits = sum(1 for w in words if w in raw)
        if hits:
            scored.append((hits, c))
    scored.sort(key=lambda t: -t[0])
    return [c for _, c in scored]


def classify(space: str = "unknown", outside: str = "none") -> dict:
    """Which mode is the photo in? Unknown or ambiguous spaces are treated as private: the safe side."""
    space, outside = (space or "unknown").lower(), (outside or "none").lower()
    if space not in ("home", "hotel", "shop", "public", "outdoor", "unknown"):
        sys.exit("--space is one of home, hotel, shop, public, outdoor, unknown")
    if outside not in ("none", "window", "door", "street"):
        sys.exit("--outside is one of none, window, door, street")
    if space == "outdoor":
        mode = "street"
    elif space in ("shop", "public"):
        mode = "public"
    else:
        mode = "window" if outside in ("window", "door") else "private"
    private = mode in PRIVATE_MODES
    return {"mode": mode, "private": private, "meaning": MODES[mode],
            "finest_level": PRIVATE_CAP_LEVEL if private else None,
            "may_output": ("city, or neighbourhood when the window looks out on a street or skyline you can match; never an address"
                           if private else "as fine as the evidence allows (a public venue may be named); still no residents"),
            "warning": WARNING if private else None,
            "why": ("space unknown: treated as private" if space == "unknown" else None)}


def weights(c: dict) -> dict[str, float]:
    """Likelihood ratio per country code for one observed clue."""
    lr = LR_FOR[c["strength"]]
    w: dict[str, float] = {}
    for k in c.get("countries", []):
        w[k] = lr
    for k in c.get("also", []):
        w[k] = math.sqrt(lr)
    for k in c.get("against", []):
        w[k] = 1 / math.sqrt(lr)
    return w


def cap_total(lr_by_cat: dict[str, float]) -> float:
    """Combine per-category products into one country factor: each category within ×3 (÷3), the whole within ×4 (÷3)."""
    total = 1.0
    for v in lr_by_cat.values():
        total *= min(max(v, FLOOR), CATEGORY_CAP)
    return min(max(total, FLOOR), TOTAL_CAP)


def match(ids: list[str]) -> dict:
    cs = [get(i) for i in dict.fromkeys(ids)]   # one observation counts once
    universe = {k for c in cs for k in c["countries"] + c["also"] + c["against"]}
    per: dict[str, dict[str, float]] = {k: {} for k in universe}
    support: dict[str, list[str]] = {k: [] for k in universe}
    oppose: dict[str, list[str]] = {k: [] for k in universe}
    for c in cs:
        for k, lr in weights(c).items():
            per[k][c["category"]] = per[k].get(c["category"], 1.0) * lr
            (support if lr > 1 else oppose)[k].append(c["id"])
    score = {k: cap_total(per[k]) for k in universe}
    ranking = sorted(universe, key=lambda k: (-score[k], k))
    return {"clues": [{"id": c["id"], "name": c["name"], "strength": c["strength"]} for c in cs],
            "ranking": [{"code": k, "name": _pat.country_name(k), "lr": round(score[k], 3), "support": support[k], "oppose": oppose[k]}
                        for k in ranking]}


def coarsen(lat: float, lon: float, radius_m: float | None) -> tuple[float, float, float]:
    """Round a coordinate to neighbourhood size and make the radius at least a neighbourhood."""
    return (round(float(lat), PRIVATE_COORD_DECIMALS), round(float(lon), PRIVATE_COORD_DECIMALS),
            max(float(radius_m or 0), float(PRIVATE_MIN_RADIUS_M)))


def _fmt(c: dict) -> str:
    out = ", ".join(c.get("countries", []))
    if c.get("also"):
        out += (" | " if out else "") + "also " + ", ".join(c["also"])
    if c.get("against"):
        out += (" | " if out else "") + "against " + ", ".join(c["against"])
    return out or "—"


def cmd_classify(args) -> None:
    r = classify(args.space, args.outside)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return
    print(f"Mode: {r['mode']} ({r['meaning']})" + (f"  [{r['why']}]" if r["why"] else ""))
    print(f"Finest level the result may reach: {r['finest_level'] or 'no limit from this rule'}")
    print(f"May output: {r['may_output']}")
    if r["warning"]:
        print(r["warning"])
    print(f"Record it: board.py indoor --mode {r['mode']}")


def cmd_checklist(args) -> None:
    print("INDOOR CHECKLIST: look at each item in the photo. These clues are weak; they rank, they never exclude.\n")
    for cat, desc in CATEGORY_HELP.items():
        if args.category and cat != args.category:
            continue
        rows = [c for c in clues() if c["category"] == cat]
        if not rows:
            continue
        print(f"## {cat}: {desc}")
        for c in rows:
            print(f"- [{c['id']}] {c['name']}: {c['look_for']}")
        print()
    print("Record each clue you clearly see: `board.py indoor <id> --file <zoomed crop>`. Text on labels and packaging "
          "is read text: let intake.py/ocr.py read it and use `board.py ingest` / `board.py apply` instead.")


def cmd_list(args) -> None:
    for c in clues():
        if args.category and c["category"] != args.category:
            continue
        print(f"{c['id']:30} {c['strength']:7} {_fmt(c)}")


def cmd_search(args) -> None:
    hits = search(" ".join(args.words))
    if not hits:
        print("No indoor clue matches; describe the object with `board.py clue --status observed` instead.")
    for c in hits[: args.limit]:
        print(f"{c['id']:30} {c['name']}  →  {_fmt(c)}")


def cmd_show(args) -> None:
    c = get(args.id)
    if args.json:
        print(json.dumps(c, ensure_ascii=False, indent=1))
        return
    print(f"{c['id']}  [{c['category']}, {c['strength']}]  {c['name']}")
    print(f"  Look for: {c['look_for']}")
    print(f"  Points to: {', '.join(f'{k} {_pat.country_name(k)}' for k in c['countries']) or '—'}")
    for key, label in (("also", "Also (square-root weight)"), ("against", "Against (mild)")):
        if c.get(key):
            print(f"  {label}: {', '.join(f'{k} {_pat.country_name(k)}' for k in c[key])}")
    print(f"  Counterexamples: {c['counterexamples']}")
    if c.get("compare"):
        print(f"  Compare: image search \"{c['compare']}\" and put the result next to your crop before recording")
    print(f"  Sources: {'; '.join(c.get('sources', []))}")


def cmd_match(args) -> None:
    if len(set(args.ids)) < len(args.ids):
        print("Repeated ids counted once: one observation is one piece of evidence.")
    r = match(args.ids)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return
    print(f"{len(r['clues'])} clues: " + ", ".join(f"{c['id']} ({c['strength']})" for c in r["clues"]))
    others_shown = False
    for row in r["ranking"][: args.limit]:
        if not others_shown and row["lr"] < 1:
            print("  -- every country not listed here ×1 --")
            others_shown = True
        line = f"  {row['code']} {row['name']:28} ×{row['lr']:<6g} for: {', '.join(row['support']) or '—'}"
        if row["oppose"]:
            line += f"  against: {', '.join(row['oppose'])}"
        print(line)
    if not others_shown:
        print("  -- every country not listed here ×1 --")
    print(f"Caps: ×{CATEGORY_CAP:g} per category, ×{TOTAL_CAP:g} in all, never below ÷{1 / FLOOR:g}. Indoor clues rank countries; they never exclude one.")


def cmd_country(args) -> None:
    code = _pat.country_code(args.name)
    if not code:
        sys.exit(f"Unknown country '{args.name}': use the ISO code (ES, JP) or the English name")
    print(f"{code} {_pat.country_name(code)}")
    for key, label in (("countries", "expected"), ("also", "possible"), ("against", "unexpected")):
        rows = [c for c in clues() if code in c.get(key, [])]
        if rows:
            print(f"  {label}:")
            for c in rows:
                print(f"    [{c['id']}] {c['name']} ({c['strength']})")


WINDOW_PLAN = """\
WINDOW VIEW / INDOOR LOCATION PLAN  (mode: window or private; the result stops at neighbourhood)

0. Mode.  board.py indoor --mode window          (or private for a room with no view out)
   The privacy limit applies from now on: nothing finer than a neighbourhood is added to the board or the report.

1. Country (indoor clues are weak: collect several, in different categories).
   - indoor.py checklist → record each clear item: board.py indoor <id> [<id> ...] --file crop.png
   - Read every label, packaging, calendar and screen with intake.py / ocr.py; board.py ingest applies calling codes, scripts and domains.
   - Look at the outside too: patterns.py checklist (poles, plates, bollards, road lines, signs, roofs) → board.py pattern <id>.
   - indoor.py match <ids> before the board has anything; indoor.py country <cc> to write the falsification condition.

2. City.  Country known (even only probable): board.py country <cc>, board.py children <country or province> to list every city, then rank:
   - big structures you can name: sea or lake, river, ridge, a tower, a stadium, a bridge (a landmark in view is a real anchor)
   - skyline and hills: terrain.py ridge on the skyline, terrain.py fit against candidate cities; references/skyline-fallback.md when the ridge misses
   - climate: trees, snow, palms, season (a weak clue) against the capture date in the EXIF
   - the sun: sun.py pos / sun.py locate with the capture time give a latitude band when a shadow can be measured
   - city-level lookups: board.py apply for text read (area code, postal prefix, plate), gazetteer.py for names read on signs

3. Neighbourhood (only for a street or skyline you can match; stop here).
   - Which way does the window face?  sun.py facing (which walls are lit), sun.py compass (sun in frame → heading), sun.py street (shadow angle → street orientation).
   - Candidate viewpoints: tall residential areas of each candidate city (osm.py geom for building heights/footprints, tiles.py fetch for satellite).
   - Landmarks in view → geo.py bearings from each candidate area (bearing, angular width, distance of every outline); geo.py frame before excluding anything.
   - Ground-level check: match.py / gsv.py street-view sheets of the best 1–3 areas against the street, roofs and trees in the window.
   - If scripts/envmatch.py exists in this checkout, use it to compare the window view with the candidate areas (see its --help).
   - Report the neighbourhood (a district-sized area, ±1–3 km), NOT a building: stop when the area is one neighbourhood.

4. Confidence (say it honestly).
   - Country from indoor clues alone: low. Two or more categories agreeing with a read label or the outside view: medium.
   - City: medium only with a named landmark, a matched skyline or read text; otherwise report a short list of cities.
   - Neighbourhood: lower than the city; two independent constraints (window direction + skyline) are needed to call it likely.
   - Never exclude on indoor clues: they only down-weight (board.py caps them at ÷3).

5. Report.  board.py report --merge result.json  writes the privacy line and coarsens coordinates; keep it in the final answer:
   "{warning}"
"""


def cmd_window_plan(args) -> None:
    print(WINDOW_PLAN.replace("{warning}", WARNING))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    cl = sub.add_parser("classify", help="indoor / window / public / street, and the privacy limit")
    cl.add_argument("--space", default="unknown", help="home, hotel, shop, public, outdoor, unknown (default unknown: treated as private)")
    cl.add_argument("--outside", default="none", help="what the photo shows beyond the walls: none, window, door, street")
    cl.add_argument("--json", action="store_true")
    ck = sub.add_parser("checklist")
    ck.add_argument("--category")
    ls = sub.add_parser("list")
    ls.add_argument("--category")
    s = sub.add_parser("search")
    s.add_argument("words", nargs="+")
    s.add_argument("--limit", type=int, default=12)
    sh = sub.add_parser("show")
    sh.add_argument("id")
    sh.add_argument("--json", action="store_true")
    m = sub.add_parser("match")
    m.add_argument("ids", nargs="+")
    m.add_argument("--limit", type=int, default=25)
    m.add_argument("--json", action="store_true")
    co = sub.add_parser("country")
    co.add_argument("name")
    sub.add_parser("window-plan")
    args = ap.parse_args()
    {"classify": cmd_classify, "checklist": cmd_checklist, "list": cmd_list, "search": cmd_search, "show": cmd_show,
     "match": cmd_match, "country": cmd_country, "window-plan": cmd_window_plan}[args.cmd](args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
