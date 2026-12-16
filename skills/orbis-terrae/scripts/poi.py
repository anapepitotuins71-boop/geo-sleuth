#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Place name, residential compound name, housing development name, shop name → coordinate candidates (no API key).

Reverse image search often returns "the photo may be XX花园 (XX Garden)" or "XX大厦 (XX Tower)"; a compound name or hotel name read on a web page must be placed at coordinates before it can be checked.
The same name often exists dozens of times across China; the script lists the same-name points in every region, and other clues in the photo pick among them.

Sources:
  so    360 Maps search: good coverage of residential compounds, housing developments, shops and organizations, with address; raw coordinates are GCJ-02, converted to WGS84
  osm   OpenStreetMap Nominatim: named compounds, parks, roads; coordinates WGS84
  sug   Baidu Maps search suggestions: only "city + district + name", no coordinates; use it to see which districts in China have this name

Examples:
  poi.py "<compound name>" --city <city>                 # all same-name points in the city, outputs {name: [lat, lon]}
  poi.py "<district> <road name> 学校" --city <municipality or prefecture-level city>   # --city only accepts prefecture-level cities; put the district in the keyword (学校 = school)
  poi.py "<compound name>" --city <city> --region cn       # sources from the region pack (CN: 360 Maps + OSM + Baidu suggestions)
  poi.py "<street address or place name>" --region mx     # packs without a poi service: OSM restricted to that country
  poi.py "<compound name>"                                # no --region: sources of the pack whose keyword script matches (CN: Han characters)
  poi.py "<hotel name>" --city <city> --out pois.json && tiles.py sheet --points pois.json --zoom 18 --out pois_sheet.jpg
  poi.py "Luxx" --region gb --with "Sibella"             # two names read in one photo: only places where both are within 300 m
OSM results whose name doesn't carry the keyword are listed apart and not written (--any-name keeps them).

Baidu Maps web place search requires a CAPTCHA, so the script doesn't use it; the Tencent and Amap APIs require a key, so it doesn't use them either.
"""
from __future__ import annotations

import argparse
from _net import curl_args, PROXY_HELP
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import geo  # noqa: E402
import regions  # noqa: E402

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


class _FailedLookup(list):
    """Empty for library callers, distinguishable from a valid no-match in the CLI."""


def _curl(url: str, proxy: str | None = None, ua: str = UA, timeout: int = 25) -> str:
    cmd = ["curl", "-q", "-fsS", "-m", str(timeout), "-A", ua, url]
    cmd += curl_args(proxy)
    # Pages are UTF-8. Without encoding=, Chinese Windows decodes as GBK, and stdout is None when decoding fails
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(f"Request failed (curl exit code {r.returncode}): {r.stderr.strip()[:200]}", file=sys.stderr)
        return ""
    return r.stdout


def _coordinates(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (ValueError, TypeError):
        raise RuntimeError("Missing or unreadable POI coordinates") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise RuntimeError("Invalid POI coordinates. Check the source and coordinate order.")
    return lat, lon


def search_so(kw: str, city: str | None, n: int, proxy: str | None = None) -> tuple[list[dict], list[dict]]:
    q = {"keyword": kw, "batch": 1, "number": n, "ext": 1, "sid": 1000}
    if city:
        q["cityname"] = city
    raw = _curl("https://restapi.map.so.com/newapi?" + urllib.parse.urlencode(q), proxy=proxy)
    try:
        d = json.loads(raw)
        if (not isinstance(d, dict) or "error" in d
                or not any(isinstance(d.get(k), list) for k in ("poi", "citysuggestion"))):
            raise json.JSONDecodeError("not an object", raw, 0)
    except json.JSONDecodeError:
        print(f"360 Maps did not return JSON: {raw[:120]}", file=sys.stderr)
        return _FailedLookup(), []
    rows = []
    for p in d.get("poi") or []:
        lat, lon = geo.gcj2wgs(*_coordinates(p.get("y"), p.get("x")))
        rows.append({"src": "so", "name": p.get("name", ""), "city": p.get("city", ""), "area": p.get("area", ""),
                     "address": p.get("address", ""), "type": p.get("cat_new_name") or p.get("type", ""),
                     "wgs": [round(lat, 6), round(lon, 6)]})
    cities = [{"city": c.get("name"), "province": c.get("province"), "count": c.get("resultnum")}
              for c in d.get("citysuggestion") or []]
    return rows, cities


def search_osm(kw: str, city: str | None, n: int, proxy: str | None, country: str) -> list[dict]:
    q = {"q": f"{kw} {city}" if city else kw, "format": "jsonv2", "limit": n, "accept-language": "en"}
    if country:
        q["countrycodes"] = country
    raw = _curl("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(q), proxy=proxy,
                ua="orbis-terrae/1.0 (photo geolocation research)")
    try:
        d = json.loads(raw)
        if not isinstance(d, list):                    # an error answer is an object
            raise json.JSONDecodeError("not a list", raw, 0)
    except json.JSONDecodeError:
        print(f"Nominatim did not return JSON (check service availability with doctor.py --network): {raw[:120]}", file=sys.stderr)
        return _FailedLookup()
    return [{"src": "osm", "name": p.get("name") or p.get("display_name", "").split(",")[0],
             "city": "", "area": "", "address": p.get("display_name", ""), "type": f"{p.get('category')}/{p.get('type')}",
             "wgs": [round(x, 6) for x in _coordinates(p.get("lat"), p.get("lon"))]} for p in d]


def _fold(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", t or "")
    return re.sub(r"[^0-9a-z]+", " ", "".join(ch for ch in t if not unicodedata.combining(ch)).lower()).strip()


def names_it(kw: str, row: dict) -> bool:
    """Does the result's name carry every word (>= 3 letters) of a Latin-script keyword? Nominatim's free-text search returns
    the nearest thing when the name isn't mapped ("Bella Italia" Manchester → a Wingstop, opus5 t05). Non-Latin keywords
    (district + name with no spaces) are not checked."""
    words = [w for w in _fold(kw).split() if len(w) >= 3]
    if not words or re.search(r"[^\x00-\x7f]", re.sub(r"[\u00c0-\u024f]", "", kw)):
        return True
    name = _fold(row.get("name", ""))
    return all(re.search(rf"\b{re.escape(w)}", name) for w in words)


def colocated(rows: list[dict], others: list[dict], max_m: float) -> list[dict]:
    """Rows with a result of the other name within max_m metres, each tagged with that neighbour: two names read in one photo
    (opus5 bench2 t03: 'LUXX' and 'Sibella Shisha') fix a place where one name alone matched the wrong branch."""
    out = []
    for r in rows:
        near = [o for o in others if geo.distance(r["wgs"], o["wgs"]) <= max_m]
        if near:
            out.append({**r, "with": near[0]["name"], "with_m": round(geo.distance(r["wgs"], near[0]["wgs"]))})
    return out


def search_sug(kw: str, proxy: str | None = None) -> list[dict]:
    raw = _curl("https://map.baidu.com/su?" + urllib.parse.urlencode({"wd": kw, "cid": 1, "type": 0, "newmap": 1, "ie": "utf-8"}), proxy=proxy)
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        return _FailedLookup()
    if not isinstance(d, dict) or "error" in d or not isinstance(d.get("s"), list):
        return _FailedLookup()
    out = []
    for s in d.get("s") or []:
        parts = s.split("$")
        if len(parts) < 4:
            raise RuntimeError("Malformed Baidu suggestion. Check the service response.")
        out.append({"src": "sug", "city": parts[0], "area": parts[1], "name": parts[3]})
    return out



def dedupe(rows: list[dict]) -> list[dict]:
    """Drop a row that repeats an earlier one: within 150 m and one name contains the other. An empty name is contained in
    every name, so it must never count as a repeat (an unnamed result used to swallow, or be swallowed by, a named one nearby)."""
    uniq: list[dict] = []
    for r in rows:
        if any(geo.distance(r["wgs"], u["wgs"]) < 150 and (r["name"] == u["name"] or (r["name"] and u["name"] and (r["name"] in u["name"] or u["name"] in r["name"])))
               for u in uniq):
            continue
        uniq.append(r)
    return uniq


def _neg_coords(argv: list[str]) -> list[str]:
    """argparse treats negative coordinates like -1.45,-48.5 as option names; a leading space makes them plain values (float ignores the space). Every southern- or western-hemisphere case needs this."""
    return [" " + a if re.match(r"^-\d[\d.]*(,-?[\d.]+)+$", a) else a for a in argv]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("keyword", help="place name, residential compound name, housing development name, or shop name")
    ap.add_argument("--city", help="city name, e.g. <name>市 or <name> (omit to search the whole country)")
    ap.add_argument("--region", help="region pack (code or name): sources and Nominatim country come from its services.poi")
    ap.add_argument("--sources", help="any of so,osm,sug, comma-separated (default: the region pack's; without --region, the sources of a pack whose services.poi.keyword_scripts match the keyword, else osm)")
    ap.add_argument("--limit", type=int, default=10, help="max results per source")
    ap.add_argument("--country", help="Nominatim country code (default: the region pack's; without one, no restriction)")
    ap.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)
    ap.add_argument("--out", type=Path, help="write {name: [lat, lon]} (WGS84) for tiles.py mark / sheet")
    ap.add_argument("--any-name", action="store_true", help="keep OSM results whose name doesn't carry the keyword (default: listed apart, not written)")
    ap.add_argument("--with", dest="with_", action="append", default=[],
                    help="another name read in the same photo: keep only results with a match of it within --with-m (repeatable)")
    ap.add_argument("--with-m", type=float, default=300.0, help="max metres between the keyword's result and the --with name's")
    args = ap.parse_args(_neg_coords(sys.argv[1:]))
    svc = {}
    if args.region:
        pk = regions.resolve(args.region)
        if pk:
            svc = (pk.get("services") or {}).get("poi") or {"sources": "osm", "country": pk["code"].lower()}
        elif re.fullmatch(r"[A-Za-z]{2}", args.region.strip()):
            # No pack for this country: still restrict Nominatim to it rather than searching the whole world
            svc = {"sources": "osm", "country": args.region.strip().lower()}
            print(f"No region pack for '{args.region}': OSM only, restricted to countrycodes={svc['country']}", file=sys.stderr)
        else:
            sys.exit(f"No region pack for '{args.region}' (installed: {', '.join(sorted(regions.packs()))}): "
                     f"pass its ISO 3166-1 alpha-2 code (e.g. --region in) so the search stays inside that country")
    by_script = None if args.region else regions.poi_for_script(args.keyword)   # sources only: no country restriction without --region
    args.sources = args.sources or svc.get("sources") or (by_script or {}).get("sources") or "osm"
    args.country = args.country if args.country is not None else svc.get("country", "")

    src = {s.strip() for s in args.sources.split(",")}
    if not src <= {"so", "osm", "sug"}:
        ap.error("Unknown POI source. Use --sources so,osm,sug or a subset.")
    rows: list[dict] = []
    if "so" in src:
        so_rows, cities = search_so(args.keyword, args.city, args.limit, args.proxy)
        if isinstance(so_rows, _FailedLookup):
            raise RuntimeError("360 Maps lookup failed")
        if args.city and so_rows and not any(args.city in (r["city"] + r["area"] + r["address"]) for r in so_rows):
            print(f"Note: none of the 360 Maps results is in \"{args.city}\" — it doesn't recognize this city name and silently switched to another city. "
                  f"Pass a prefecture-level city or municipality to --city (e.g. 重庆 (Chongqing)), and put the district name in the keyword (e.g. \"<district> <name>\")")
        rows += so_rows
        if cities and not args.city:
            print("360 Maps: cities in China with same-name results (result count)")
            print("  " + ", ".join(f"{c['city']}({c['count']})" for c in cities[:30]))
    if "osm" in src:
        osm = search_osm(args.keyword, args.city, args.limit, args.proxy, args.country)
        if isinstance(osm, _FailedLookup):
            raise RuntimeError("Nominatim lookup failed")
        if not args.any_name:
            off = [r for r in osm if not names_it(args.keyword, r)]
            osm = [r for r in osm if names_it(args.keyword, r)]
            if off:
                print(f"Not named '{args.keyword}' (dropped; --any-name keeps them): "
                      + "; ".join(f"{r['name'] or '?'} {r['wgs'][0]},{r['wgs'][1]}" for r in off[:8]))
        rows += osm
    for other in args.with_:
        theirs = search_osm(other, args.city, max(args.limit, 40), args.proxy, args.country)
        if isinstance(theirs, _FailedLookup):
            raise RuntimeError("Nominatim lookup failed")
        theirs = [r for r in theirs if args.any_name or names_it(other, r)]
        before = len(rows)
        rows = colocated(rows, theirs, args.with_m)
        print(f"--with '{other}': {len(theirs)} results of it; {len(rows)}/{before} of '{args.keyword}' have one within {args.with_m:.0f} m")
    if "sug" in src:
        sug = search_sug(args.keyword, args.proxy)
        if isinstance(sug, _FailedLookup):
            raise RuntimeError("Baidu lookup failed")
        if sug:
            print("Baidu suggestions (no coordinates; only shows which districts have this name):")
            print("  " + "; ".join(f"{s['city']}{s['area']} {s['name']}" for s in sug[:15]))

    # Deduplicate when two sources return the same place (within 150 m and one name contains the other)
    uniq = dedupe(rows)
    print(f"\n{len(uniq)} candidates with coordinates (WGS84):")
    pts = {}
    for i, r in enumerate(uniq, 1):
        label = f"{i:02d} {r['name']} {r['area']}".strip()
        pts[label] = r["wgs"]
        print(f"  {label}  {r['wgs'][0]},{r['wgs'][1]}  [{r['src']}] {r['type']}  {r['address'][:60]}"
              + (f"  (+ {r['with']} at {r['with_m']} m)" if r.get("with") else ""))
    if not uniq:
        print("  None. Try another spelling (drop the \"小区/花园\" (compound/garden) suffix, add the district name), or use revimg.py --query to search the web for an address")
    if args.out:
        args.out.write_text(json.dumps(pts, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"-> {args.out}")
    if len(uniq) >= 2:
        # Several campuses of one school or several branches of a chain all show up here; the first one is not necessarily the right one
        print(f"\nAll {len(uniq)} places must be candidates; don't take only the first one: "
              + (f"`board.py add --from {args.out} --level area --parent <parent>` puts them all on the candidate board" if args.out
                 else "add --out pois.json, then `board.py add --from pois.json --level area` puts them all on the candidate board"))


if __name__ == "__main__":
    # Chinese Windows outputs GBK by default: it crashes on m² or ñ, and the Chinese the agent reads is garbled
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
