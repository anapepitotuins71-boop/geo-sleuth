#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Direction sign "<destination> <km>" (and the road number on it) -> the settlements the photo can be in.

A sign that reads "15 POUILLY-S-L" says the camera is about 15 km by road from a place named Pouilly-…, not where it is.
This lists every place matching the destination name, then every settlement at a straight-line distance that fits that road
distance (default 0.5–1.05 × km: roads wind, signs round), optionally only those within --road-m of a road whose ref matches
--road (the yellow "D 2x" cartouche). The output feeds board.py add --from, gsv.py targets --points or match.py rings.

  signpost.py --to "^Pouilly-" --km 15 --country FR --out cands.json
  signpost.py --to "^Pouilly-" --km 15 --country FR --road "^D 2[0-9]$" --out cands.json
  signpost.py --to "^Zaragoza$" --km 42 --country ES --levels town,village

Needs Nominatim (destinations) and Overpass (osm.py's servers and cache, small 'around' queries). Names are regular
expressions, matched case-insensitively.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import osm  # noqa: E402
from _net import PROXY_HELP  # noqa: E402


def dist_m(a, b) -> float:
    return math.hypot((a[0] - b[0]) * 110574, (a[1] - b[1]) * 111320 * math.cos(math.radians((a[0] + b[0]) / 2)))


def _q(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def destinations(name: str, country: str | None, run, query: str | None = None, search=None) -> list[dict]:
    """Places whose name matches the regex. Found with Nominatim (a name regex over a whole country times out on every
    Overpass mirror: opus6), then filtered with the regex; Overpass only gets the small 'around' queries."""
    import re
    rx = re.compile(name, re.I)
    q = query or re.sub(r"[\^$\\.*+?()\[\]{}|]", " ", name).strip(" -")
    rows = (search or nominatim)(q, country)
    out, seen = [], set()
    for e in rows:
        nm = e.get("name") or ""
        key = (nm, round(float(e["lat"]), 2), round(float(e["lon"]), 2))
        if rx.search(nm) and e.get("addresstype", e.get("type")) in ("city", "town", "village", "municipality", "hamlet", "suburb", None) \
                and key not in seen:
            seen.add(key)
            out.append({"name": nm, "wgs": [float(e["lat"]), float(e["lon"])], "place": e.get("addresstype")})
    return out


def nominatim(q: str, country: str | None) -> list[dict]:
    import urllib.parse
    import urllib.request
    p = {"q": q, "format": "jsonv2", "limit": 50, "featureType": "settlement"}
    if country:
        p["countrycodes"] = country.lower()
    req = urllib.request.Request("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(p),
                                 headers={"User-Agent": "orbis-terrae/1.0 (photo geolocation research)"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def origins(dest: dict, km: float, lo: float, hi: float, levels: str, run) -> list[dict]:
    la, lon = dest["wgs"]
    ql = f'[out:json][timeout:120];node["place"~"^({levels.replace(",", "|")})$"](around:{km * hi * 1000:.0f},{la},{lon});out;'
    out = []
    for e in run(ql).get("elements", []):
        if "lat" not in e:
            continue
        d = dist_m((e["lat"], e["lon"]), dest["wgs"])
        if km * lo * 1000 <= d <= km * hi * 1000:
            out.append({"name": e["tags"].get("name", "?"), "wgs": [e["lat"], e["lon"]], "place": e["tags"].get("place"),
                        "to": dest["name"], "straight_km": round(d / 1000, 1)})
    return out


def near_road(cands: list[dict], dest: dict, km: float, hi: float, road: str, road_m: float, run) -> list[dict]:
    la, lon = dest["wgs"]
    ql = f'[out:json][timeout:120];way["highway"]["ref"~"{_q(road)}",i](around:{km * hi * 1000:.0f},{la},{lon});out geom;'
    pts = [(p["lat"], p["lon"], w.get("tags", {}).get("ref", "")) for w in run(ql).get("elements", []) for p in w.get("geometry", [])]
    keep = []
    for c in cands:
        hit = min(((dist_m(c["wgs"], p[:2]), p[2]) for p in pts), default=None)
        if hit and hit[0] <= road_m:
            keep.append({**c, "road": hit[1], "road_m": round(hit[0])})
    return keep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--to", required=True, help="destination name on the sign, as a regex (e.g. '^Pouilly-')")
    ap.add_argument("--km", type=float, required=True, help="distance on the sign, km")
    ap.add_argument("--country", help="ISO 3166-1 alpha-2: look for the destination only in this country")
    ap.add_argument("--query", help="plain text for the name search (default: --to without regex characters)")
    ap.add_argument("--road", help="regex of the road ref on the sign, e.g. '^D 2[0-9]$': keep origins near such a road")
    ap.add_argument("--road-m", type=float, default=400, help="max metres from an origin's node to that road")
    ap.add_argument("--min-ratio", type=float, default=0.5, help="straight-line / road distance, lower bound")
    ap.add_argument("--max-ratio", type=float, default=1.05, help="upper bound (signs round down and up)")
    ap.add_argument("--levels", default="town,village,hamlet", help="OSM place values an origin can have")
    ap.add_argument("--max-dest", type=int, default=12, help="ignore the name if it matches more places than this (be more specific)")
    ap.add_argument("--out", type=Path, help="write {label: [lat, lon]} for board.py add --from / gsv.py targets --points")
    ap.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)
    ap.add_argument("--cache", type=Path, default=Path(".geo-cache/osm"))
    args = ap.parse_args()

    def run(ql):
        return osm.run(ql, args.proxy, args.cache)

    dests = destinations(args.to, args.country, run, args.query)
    print(f"{len(dests)} places match '{args.to}'" + (f" in {args.country.upper()}" if args.country else "") + ": "
          + "; ".join(f"{d['name']} ({d['wgs'][0]:.3f},{d['wgs'][1]:.3f})" for d in dests[:20]))
    if not dests:
        sys.exit("no destination found: check the spelling (regex, case-insensitive) or drop --country")
    if len(dests) > args.max_dest:
        sys.exit(f"{len(dests)} places match: narrow --to (whole name, ^…$) or pass --country, or raise --max-dest")
    rows = []
    for d in dests:
        cands = origins(d, args.km, args.min_ratio, args.max_ratio, args.levels, run)
        n0 = len(cands)
        if args.road:
            cands = near_road(cands, d, args.km, args.max_ratio, args.road, args.road_m, run)
        print(f"  {d['name']}: {n0} settlements at {args.min_ratio * args.km:.1f}–{args.max_ratio * args.km:.1f} km"
              + (f", {len(cands)} within {args.road_m:.0f} m of a road '{args.road}'" if args.road else ""))
        rows += cands
    rows.sort(key=lambda r: (r["to"], r["straight_km"]))
    for r in rows:
        print(f"    {r['name']} ({r['place']}) {r['wgs'][0]:.5f},{r['wgs'][1]:.5f}  {r['straight_km']} km to {r['to']}"
              + (f"  {r['road']} at {r['road_m']} m" if r.get("road") else ""))
    print(f"{len(rows)} candidate places. Next: rank the panoramas of each (gsv.py targets --points <out> or match.py rings per place); "
          "every one goes on the board, not only the nearest")
    if args.out:
        args.out.write_text(json.dumps({f"{r['name']} (→{r['to']} {r['straight_km']} km)": r["wgs"] for r in rows},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"-> {args.out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
