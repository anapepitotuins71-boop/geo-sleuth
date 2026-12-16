#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Candidate board: every candidate, clue, piece of evidence and exclusion during geolocation is recorded here; ranking and the next step are computed by the script, not from memory.

Rules are written as code, not left to self-discipline:
- There is no "delete candidate" operation. Exclusion has exactly one entry point, `exclude`, and it must be given a computed file (output of geo.py frame, terrain.py and the like);
  the clue itself must be text that was read or a computed result; an inference can only down-weight (likelihood ratio clamped to 1/3–3).
- Exclusion scope must be ≤ evidence scope: for candidates with extent (district/area/road), exclude must state with --covers which stretch the evidence covers;
  coverage under half is rejected. Looking at one point and excluding the whole road (one point standing in for the whole area) is a mistake that recurred twice.
- Discrete candidates are never averaged to a midpoint: the main answer in report is always first place; the rest go to alternatives.
- Population and fame are not evidence: the prior is uniform by default (optionally by area); there is no by-population option.
- Scan order is by "share ÷ pages": scan small districts first, put large districts last with a page cap.
- When discriminating tests can't separate the candidates, next gives a definite next step instead of stalling.

  init       create board.json
  add        add candidates (country/province/city/district/area/point); --from bulk-imports output of poi.py / gazetteer.py / osm.py geom
  children   use gazetteer.py to add every subdivision of an admin area as a candidate ("list the whole category first")
  clue       record a clue: seen / text read / inferred / computed
  evidence   a clue's likelihood ratio for some candidates (>1 supports, <1 opposes)
  exclude    exclude a candidate (needs a computed file)
  scan-bbox  set a candidate's scan extent (built-up area); pages are counted from it
  urban      fill scan-bbox automatically with gazetteer.py urban
  falsify    write the falsification condition before scanning/confirming
  rank       current ranking (score, share, evidence, pages, share/page)
  next       suggested next step
  check      checklist before the conclusion
  report     generate the candidates/alternatives/excluded/unused-clues fields of result.json
  pattern    observed visual patterns (patterns.py) add a clue and country-level evidence (capped as observed)
  apply      lookup clues (calling code, driving side, territories; plates, area codes… from region packs) add candidates and evidence automatically (uses clues.py)
  move       put a candidate under another candidate (a point under its road) so its supporting evidence counts there
  country    set the country context: apply restricts region-pack lookups to it, next uses its pack's tips
  ingest     record the clues intake.py found (intake.json); calling codes are looked up, country hints (script, ccTLD, currency, UTC offset) become capped evidence
  log        print the ledger

Examples:
  board.py init --photo photo.jpg
  board.py children <municipality or province name>       # all 38 districts become candidates, uniform prior
  board.py add --from pois.json --level area --parent <city>   # fine-level candidates (same-name campuses, OSM walled compounds) all go on the board; don't hand-pick
  board.py clue "bus yellow on top, green below; green rear stripe curves down" --kind livery --status observed --file bus_zoom.png
  board.py evidence --clue K1 --for <district A>:5 --for <district B>:2 --why "compared bus rears one by one across both districts' bus photos" --file livery_sheet.jpg
  board.py apply --kind plate --value <first two plate characters>
  board.py urban <district A> --within <municipality or province name>
  board.py rank
  board.py next
  board.py falsify <district A> --text "give up if the sports field's long axis isn't north-south"
  board.py exclude <district B> --clue K4 --computed frame.json --why "by the view-angle range X should be in frame and ≥40px; it isn't in the image"
  board.py check
  board.py report --merge result.json
  board.py ingest intake/intake.json                     # after intake.py: its clues on the board, lookups applied
"""
from __future__ import annotations

import argparse
import hashlib
from _net import PROXY_HELP
import json
import math
import os
import shutil
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import regions
from geo import wrap_lon

HERE = Path(__file__).parent
# uv run writes its own path into the UV env var: call child scripts with it, so uv is found even when it isn't on PATH (e.g. just installed, terminal not reopened)
UV = os.environ.get("UV") or "uv"
# Without uv (a code sandbox with no internet, e.g. ChatGPT's Python tool) run child scripts with this interpreter instead
RUN = [UV, "run"] if (os.environ.get("UV") or shutil.which("uv")) else [sys.executable]
LEVELS = ["country", "admin1", "admin2", "city", "district", "area", "road", "point"]
LEVEL_LABEL = {"country": "country", "admin1": "province/state", "admin2": "prefecture/county", "city": "city",
               "district": "district", "area": "area", "road": "road", "point": "point"}
# Candidates with extent: exclusion scope must be <= evidence scope. Looking at one point on a road/area and excluding the whole of it is a mistake that recurred twice
EXTENDED_LEVELS = {"district", "area", "road"}
COVERS_MIN = 0.5  # --covers must cover at least this fraction of the candidate's extent before the whole candidate can be excluded
STATUS = ["observed", "read", "inferred", "computed"]
# Likelihood ratio caps: inferences can only rank; only text read and computed results can move the score a lot
LR_CAP = {"inferred": 3.0, "observed": 5.0, "read": 50.0, "computed": 50.0}


def _weakest(b: dict, kid: str) -> tuple[str, str]:
    """(status, clue id) of the weakest link among a clue and what it --depends on: a computed result that only means
    something together with an observed detail is worth no more than the observation."""
    best, seen, todo = (b["clues"][kid]["status"], kid), set(), [kid]
    while todo:
        k = todo.pop()
        if k in seen or k not in b["clues"]:
            continue
        seen.add(k)
        st = b["clues"][k]["status"]
        if LR_CAP.get(st, 50.0) < LR_CAP.get(best[0], 50.0):
            best = (st, k)
        todo += b["clues"][k].get("depends", [])
    return best


COVERAGE_ONLY = {"search-miss", "search-failed"}


def _digest(path):
    if not path:
        return None
    try:
        p = Path(path)
        if not p.is_file() or not p.stat().st_size:
            return None
        h = hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def _stamp_file(record):
    if record.get("file"):
        digest = _digest(record["file"])
        if digest:
            record["sha256"] = digest
            record["file"] = str(Path(record["file"]).absolute())
        else:
            print(f"Warning: cannot fingerprint {record['file']}. Supply a readable nonempty file.", file=sys.stderr)


def _provenance(b):
    """Connect declared causes and identical content, including renamed copies on older boards."""
    labels, files, changed, unreadable = {}, {}, set(), set()
    parent = {k: k for k in b["clues"]}

    def root(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    def link(k, key):
        first = labels.setdefault(key, k)
        parent[root(k)] = root(first)

    def visit(k, record):
        path = record.get("file")
        if not path:
            return
        if path not in files:
            files[path] = _digest(path)
        current, saved = files[path], record.get("sha256")
        if saved and saved != current:
            changed.add(k)
        if not current:
            unreadable.add(k)
        for value in (saved, current):
            if value:
                link(k, ("sha256", value))

    for k, c in b["clues"].items():
        for tag in ("group", "origin"):
            if c.get(tag):
                link(k, (tag, " ".join(c[tag].casefold().split())))
        visit(k, c)
    for e in b.get("evidence", []):
        visit(e["clue"], e)
    groups = {}
    for k in parent:
        groups.setdefault(root(k), []).append(k)
    shared = [ks for ks in groups.values() if len(ks) > 1]
    return {"shared": shared, "changed": sorted(changed), "unreadable": sorted(unreadable), "files": files}


def cmd_provenance(args, p):
    report = _provenance(_load(p))
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
        return
    for path, digest in report["files"].items():
        print(f"{digest or 'unreadable'}  {path}")
    for key in ("shared", "changed", "unreadable"):
        print(f"{key}: {report[key]}")
    if not report["files"]:
        print("No files to compare. Declare known common facts with clue --origin.")


def _group_once(b: dict, ev: list[dict], groups=None) -> tuple[list[dict], dict[str, int]]:
    """Evidence from clues of one --group (one cause: the same climate, the same builder) counts once per candidate:
    the entry with the largest |log lr| stands for the group. Returns the kept entries and {group: entries collapsed}."""
    keep, best, dropped = [], {}, {}
    for e in ev:
        g = (groups or {}).get(e["clue"]) or b["clues"].get(e["clue"], {}).get("group")
        if not g:
            keep.append(e)
        elif g not in best or abs(math.log(max(e["lr"], 1e-9))) > abs(math.log(max(best[g]["lr"], 1e-9))):
            if g in best:
                dropped[g] = dropped.get(g, 0) + 1
            best[g] = e
        else:
            dropped[g] = dropped.get(g, 0) + 1
    return keep + list(best.values()), dropped


def _falsify_texts(b: dict, name: str) -> list[str]:
    return [f["text"] if isinstance(f, dict) else f for f in b["falsify"].get(name, [])]
INGEST_SCRIPT_KINDS = ("script", "language", "letters")   # ingest clue kinds that read the writing system, as script patterns do
GLOBAL_KINDS = ("calling-code", "driving-side", "territories")   # clues.py tables in data/, not region packs
CHEAP_OPS = [
    ("plate/area-code/calling-code", "plate, area code or calling code readable → `clues.py lookup` + `board.py apply`"),
    ("terrain", "flat vs hill city in the image → `terrain.py view` or z13 satellite imagery per candidate to check terrain; one call rules out a batch"),
    ("livery", "bus/taxi livery → image search for \"<city> <color> bus\" in the local language; read route signs from the results, compare the rear waistline stripe district by district"),
    ("municipal", "guardrails, street lights, bus stops, curb styles → street view of each candidate's built-up area (`gsv.py sheet --points`, or the street-view script the region pack names), one contact sheet per candidate"),
    ("network", "water/road network template → `tiles.py fetch --zoom 13` per candidate, compare river direction and number of bridges"),
    ("phenology", "vegetation + month → weak evidence only, can't exclude on its own"),
]


def _norm(s: str) -> str:
    return re.sub(r"[\s（）()]", "", s or "").rstrip("市省区县自治州自治县自治区特别行政区")


def _clue_kind(kind: str) -> str:
    # Accept the long spelling in new clues and in boards written by older versions.
    return "infra" if kind.strip().lower() in ("infra", "infrastructure") else kind


def _load(p: Path) -> dict:
    if not p.exists():
        sys.exit(f"No {p}: run `board.py init --photo photo.jpg` first")
    return json.loads(p.read_text(encoding="utf-8"))


def _write_atomic(p: Path, text: str) -> None:
    """Write a temp file next to p, then rename it over p: an interrupted write (Ctrl-C, full disk, a killed agent)
    leaves the previous file whole instead of a truncated board.json that every later command fails to read."""
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, p)
    finally:
        tmp.unlink(missing_ok=True)


def _save(p: Path, b: dict) -> None:
    b["updated"] = datetime.now().isoformat(timespec="seconds")
    _write_atomic(p, json.dumps(b, ensure_ascii=False, indent=1))


def _find(b: dict, name: str) -> str:
    if name in b["candidates"]:
        return name
    hits = [k for k in b["candidates"] if _norm(k) == _norm(name)]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        sys.exit(f"No candidate \"{name}\": add it or use children first (existing: {', '.join(list(b['candidates'])[:12])}…)")
    sys.exit(f"\"{name}\" matches several candidates: {hits}; write the full name")


def _log(b: dict, text: str) -> None:
    b.setdefault("log", []).append(f"{datetime.now():%H:%M} {text}")


def _run(cmd: list[str], live: bool = False) -> subprocess.CompletedProcess:
    """Run gazetteer.py, clues.py. Child scripts and this one both use UTF-8: Chinese Windows reads and writes GBK by default, and if the two sides differ you get mojibake or crashes.
    live=True passes the child's stderr straight through: Overpass retries can take many minutes, and captured they look like a hang."""
    return subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", stdout=subprocess.PIPE,
                          stderr=None if live else subprocess.PIPE, env={**os.environ, "PYTHONUTF8": "1"})


def _east(w: float, e: float) -> float:
    return e + 360 if w - e > 180 else e


def _mid_lon(bb) -> float:
    return wrap_lon((bb[1] + _east(bb[1], bb[3])) / 2)


def _bbox_km2(bb: list[float]) -> float:
    s, w, n, e = bb
    return abs(n - s) * 110.574 * abs(_east(w, e) - w) * 111.320 * math.cos(math.radians((s + n) / 2))


def _pages(bb: list[float], zoom: int, cell: int, cols: int) -> int:
    s, w, n, e = bb
    mpp = 156543.03392 * math.cos(math.radians((s + n) / 2)) / 2 ** zoom
    step = cell * mpp * 0.9
    r = max(1, math.ceil((n - s) * 110574 / step))
    c = max(1, math.ceil((_east(w, e) - w) * 111320 * math.cos(math.radians((s + n) / 2)) / step))
    return math.ceil(r * c / (cols * cols))


def _resolve_parent(b: dict, parent: str | None, level: str | None = None) -> str | None:
    """The board key a typed parent name refers to: the exact key, else the one candidate whose name matches it ignoring
    spaces, brackets and generic suffixes (深圳 → 深圳市), coarser than `level` when given. Unknown names are kept as typed
    (the parent may not be on the board)."""
    if not parent or parent in b["candidates"]:
        return parent
    li = LEVELS.index(level) if level in LEVELS else len(LEVELS)
    hits = [k for k, c in b["candidates"].items() if _norm(k) == _norm(parent) and LEVELS.index(c["level"]) < li]
    return hits[0] if len(hits) == 1 else parent


def _parents(b: dict) -> dict[str, str]:
    """Candidate → the candidate it sits under. The stored parent is resolved like `_resolve_parent` (boards from v2.1
    stored it as typed, so 南山区 under "深圳" never reached 深圳市); a candidate without a parent on the board (none stored,
    or one that isn't a candidate: a lookup's "Madrid" when only Spain is on the board) that carries a country code sits
    under that country's country-level candidate."""
    out: dict[str, str] = {}
    countries = {}
    for k, c in b["candidates"].items():
        if c["level"] == "country":
            code = _cand_code(k, c)
            if code:
                countries.setdefault(code, []).append(k)
    for k, c in b["candidates"].items():
        par = _resolve_parent(b, c.get("parent"), c["level"])
        if par not in b["candidates"]:
            par = None
        if not par and c["level"] != "country" and len(countries.get(c.get("country"), [])) == 1:
            par = countries[c["country"]][0]
        if par in b["candidates"] and par != k:
            out[k] = par
    return out


def _inherited(b: dict, name: str, own_clues: set[str], parents: dict[str, str] | None = None) -> list[dict]:
    """Support flows up, refutation doesn't: a point that matches supports its road, a point that doesn't match says nothing about the rest of the road.
    Per clue the strongest supporting evidence among descendants, for clues the candidate has no evidence of its own."""
    kids: dict[str, list[str]] = {}
    for n, par in (_parents(b) if parents is None else parents).items():
        if b["candidates"][n].get("status") != "excluded":
            kids.setdefault(par, []).append(n)
    seen, todo, best = {name}, list(kids.get(name, [])), {}
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        todo += kids.get(n, [])
        for e in b["evidence"]:
            if e["candidate"] == n and e["lr"] > 1 and e["clue"] not in own_clues and e["lr"] > best.get(e["clue"], {}).get("lr", 1):
                best[e["clue"]] = {**e, "via": n}
    return list(best.values())


def _scores(b: dict, level: str, prior_by: str) -> list[dict]:
    rows = []
    parents = _parents(b)
    audit = _provenance(b)
    groups = {kid: b["clues"][ks[0]].get("group") or "shared " + ks[0] for ks in audit["shared"] for kid in ks}
    for name, c in b["candidates"].items():
        if c["level"] != level:
            continue
        prior = 1.0
        if prior_by == "area" and c.get("bbox"):
            prior = max(_bbox_km2(c["bbox"]), 1.0)
        logit = math.log(prior) + math.log(max(c.get("prior", 1.0), 1e-9))
        ev = [e for e in b["evidence"] if e["candidate"] == name]
        ev += _inherited(b, name, {e["clue"] for e in ev}, parents)
        ev = [e for e in ev if e["clue"] not in audit["changed"] and b["clues"][e["clue"]].get("kind") not in COVERAGE_ONLY]
        ev, collapsed = _group_once(b, ev, groups)
        for e in ev:
            logit += math.log(max(e["lr"], 1e-9))
        rows.append({"name": name, "logit": logit, "n_ev": len(ev),
                     "n_verified": sum(1 for e in ev if b["clues"][e["clue"]]["status"] in ("read", "computed")),
                     # verified evidence *for* it: verified opposition that happens to be milder than the others' isn't support
                     "n_support": sum(1 for e in ev if e["lr"] > 1 and b["clues"][e["clue"]]["status"] in ("read", "computed")),
                     "excluded": c.get("status") == "excluded", "c": c, "ev": ev, "collapsed": collapsed})
    open_rows = [r for r in rows if not r["excluded"]]
    if open_rows:
        m = max(r["logit"] for r in open_rows)
        z = sum(math.exp(r["logit"] - m) for r in open_rows)
        for r in open_rows:
            r["share"] = math.exp(r["logit"] - m) / z
    for r in rows:
        r.setdefault("share", 0.0)
    rows.sort(key=lambda r: (r["excluded"], -r["share"]))
    return rows


def _frontier(b: dict) -> str | None:
    """The finest level that still has ≥2 non-excluded candidates; if none, the finest level that has candidates."""
    for lv in reversed(LEVELS):
        if sum(1 for c in b["candidates"].values() if c["level"] == lv and c.get("status") != "excluded") >= 2:
            return lv
    for lv in reversed(LEVELS):
        if any(c["level"] == lv and c.get("status") != "excluded" for c in b["candidates"].values()):
            return lv
    return None


def _frontier_rows(b: dict, prior_by: str) -> tuple[str | None, list[dict], list[dict]]:
    """(level, rows the main answer is taken from, every open alternative at that level).
    Levels are walked coarse to fine: a candidate is in the running only when each candidate above it on the board
    (its parent chain) is open and tied for first place at its own level. Without this, a well-supported area inside
    a district at 2%, or inside an excluded district, became the main answer just because it is the finest level.
    When no candidate at the frontier level is in the running, the main answer comes from the nearest coarser level."""
    lv = _frontier(b)
    if not lv:
        return None, [], []
    parents = _parents(b)
    cand = b["candidates"]

    def ancestors(name: str) -> list[str]:
        out, seen, cur = [], {name}, parents.get(name)
        while cur and cur not in seen:
            out.append(cur)
            seen.add(cur)
            cur = parents.get(cur)
        return out

    tops: dict[str, set[str]] = {}

    def foreign(name: str) -> bool:
        """A row with no country above it on the board, whose country code isn't one of the leading countries."""
        code = cand[name].get("country")
        if cand[name]["level"] == "country" or not code or not tops.get("country") \
                or any(cand[a]["level"] == "country" for a in ancestors(name)):
            return False
        return code not in {_cand_code(k, cand[k]) for k in tops["country"]}

    running: dict[str, list[dict]] = {}
    alive: dict[str, list[dict]] = {}
    for l in LEVELS[: LEVELS.index(lv) + 1]:
        rows = [r for r in _scores(b, l, prior_by) if not r["excluded"]]
        alive[l] = [r for r in rows if not any(cand[a].get("status") == "excluded" for a in ancestors(r["name"]))]
        running[l] = [r for r in alive[l] if all(cand[a]["level"] not in tops or a in tops[cand[a]["level"]]
                                                 for a in ancestors(r["name"])) and not foreign(r["name"])]
        best = running[l][0]["share"] if running[l] else 0.0
        tops[l] = {r["name"] for r in running[l] if r["share"] >= best * (1 - 1e-9)}
    for l in reversed(LEVELS[: LEVELS.index(lv) + 1]):
        if running[l]:
            return l, running[l], alive[l]
    rows = [r for r in _scores(b, lv, prior_by) if not r["excluded"]]
    return lv, rows, rows


def _cost_of(c: dict, args) -> tuple[int | None, str]:
    bb = c.get("scan_bbox") or c.get("bbox")
    if not bb:
        return None, "no extent"
    pages = _pages(bb, args.zoom, args.cell, args.cols)
    return pages, ("built-up area" if c.get("scan_bbox") else "whole-district bbox")


# ---------------------------------------------------------------- subcommands

def cmd_init(args, p: Path) -> None:
    if p.exists() and not args.force:
        sys.exit(f"{p} already exists (add --force to overwrite)")
    b = {"case": args.case or Path.cwd().name, "photo": args.photo, "created": datetime.now().isoformat(timespec="seconds"),
         "country": _country_code(args.country) if args.country else None,
         "candidates": {}, "clues": {}, "evidence": [], "falsify": {}, "log": []}
    _save(p, b)
    print(f"Created {p}" + (f" (country {b['country']})" if b["country"] else ""))


def _country_code(text: str) -> str:
    pk = regions.resolve(text)
    if not pk:
        print(f"Note: no region pack for '{text}' (installed: {', '.join(sorted(regions.packs())) or 'none'}); "
              f"lookups that need a pack will answer unsupported, global tools still work.")
        return text.upper()
    return pk["code"]


def cmd_country(args, p: Path) -> None:
    b = _load(p)
    if args.code in ("none", "-", ""):
        b["country"] = None
        _log(b, "country cleared")
        _save(p, b)
        print("Country context cleared: lookups search every region pack.")
        return
    b["country"] = _country_code(args.code)
    _log(b, f"country {b['country']}")
    _save(p, b)
    pk = regions.resolve(b["country"])
    print(f"Country context {b['country']}: `apply` restricts region-pack lookups to it; `next` uses its tips."
          + (f" Card: `regions.py show {b['country'].lower()}`." if pk else ""))


def _bbox_around(lat: float, lon: float, r: float) -> list[float]:
    dy, dx = r / 110574, r / (111320 * math.cos(math.radians(lat)))
    return [round(lat - dy, 6), round(wrap_lon(lon - dx), 6), round(lat + dy, 6), round(wrap_lon(lon + dx), 6)]


def _coords(g) -> list[tuple[float, float]]:
    """All (lon, lat) in a GeoJSON geometry."""
    if isinstance(g, (list, tuple)) and g and isinstance(g[0], (int, float)):
        return [(float(g[0]), float(g[1]))]
    out = []
    for x in g or []:
        out += _coords(x)
    return out


def _read_from(path: Path, radius: float) -> list[tuple[str, dict]]:
    """--from file → [(name, {bbox, center})]. Accepts four forms:
    poi.py/tiles.py {name: [lat, lon]}; gazetteer.py {name: {bbox, center}};
    GeoJSON (osm.py geom, name taken from properties.name); [{name, lat, lon} or {name, bbox}]. Points get an extent from --radius."""
    d = json.loads(path.read_text(encoding="utf-8"))
    rows: list[tuple[str, dict]] = []

    def one(name: str, v) -> None:
        if isinstance(v, (list, tuple)) and len(v) >= 2 and all(isinstance(x, (int, float)) for x in v[:2]):
            lat, lon = float(v[0]), float(v[1])
            rows.append((name, {"center": [lat, lon], "bbox": _bbox_around(lat, lon, radius)}))
        elif isinstance(v, dict):
            bb = v.get("bbox")
            c = v.get("center") or ([v["lat"], v["lon"]] if "lat" in v and "lon" in v else None)
            if bb:
                rows.append((name, {"center": c or [(bb[0] + bb[2]) / 2, _mid_lon(bb)], "bbox": bb}))
            elif c:
                rows.append((name, {"center": c, "bbox": _bbox_around(float(c[0]), float(c[1]), radius)}))
            else:
                # gazetteer.py children lists areas found only in a pack's admin table with bbox null: still candidates
                # (hard rule 5: the whole category), just without an extent yet
                rows.append((name, {"center": None, "bbox": None}))

    if isinstance(d, dict) and d.get("type") == "FeatureCollection":
        for i, f in enumerate(d.get("features", []), 1):
            pr = f.get("properties") or {}
            pts = _coords((f.get("geometry") or {}).get("coordinates"))
            if not pts:
                continue
            lons, lats = [q[0] for q in pts], [q[1] for q in pts]
            name = pr.get("name") or f"{pr.get('@id') or pr.get('id') or f'#{i}'}"
            bb = [min(lats), min(lons), max(lats), max(lons)]
            if bb[3] - bb[1] > 180:
                shifted = [v % 360 for v in lons]
                if max(shifted) - min(shifted) < 180:
                    bb[1], bb[3] = wrap_lon(min(shifted)), wrap_lon(max(shifted))
            if len(pts) == 1:
                bb = _bbox_around(lats[0], lons[0], radius)
            rows.append((name, {"center": [round((bb[0] + bb[2]) / 2, 6), round(_mid_lon(bb), 6)],
                                "bbox": [round(v, 6) for v in bb]}))
    elif isinstance(d, dict):
        for name, v in d.items():
            if not str(name).startswith("_"):
                one(str(name), v)
    elif isinstance(d, list):
        for i, v in enumerate(d, 1):
            if isinstance(v, dict):
                one(str(v.get("name") or f"#{i}"), v)
    # Same names (several campuses of one school, several same-name walled areas in OSM) get a sequence number; none are dropped
    seen: dict[str, int] = {}
    out = []
    for name, v in rows:
        seen[name] = seen.get(name, 0) + 1
        out.append((name if seen[name] == 1 else f"{name}#{seen[name]}", v))
    return out


def cmd_add(args, p: Path) -> None:
    b = _load(p)
    if args.level not in LEVELS:
        sys.exit(f"--level must be one of {LEVELS}")
    if not args.names and not args.from_:
        sys.exit("Give candidate names, or --from a file (poi.py --out, gazetteer.py --out, GeoJSON from osm.py geom)")
    # Store the parent's board key, not the spelling typed: support only flows up to a parent whose key matches
    args.parent = _resolve_parent(b, args.parent, args.level)
    if args.from_:
        rows = _read_from(Path(args.from_), args.radius)
        if not rows:
            sys.exit(f"No candidates with coordinates read from {args.from_}")
        n, added = 0, []
        for name, v in rows:
            key = _slot(b, name, args.parent, None, args.level)
            if not key:
                continue
            added.append(key)
            b["candidates"][key] = {"level": args.level, "parent": args.parent, "bbox": v["bbox"], "scan_bbox": None,
                                     "center": v["center"], "prior": args.prior, "status": "open",
                                     "note": args.note or "", "from": str(args.from_)}
            n += 1
        _log(b, f"add --from {args.from_} → +{n} {args.level}")
        _save(p, b)
        hints = [h for k in added for h in [_skip_hint(b, k)] if h]
        if hints:
            print(f"NOTE {hints[0]}" + (f" (and {len(hints) - 1} more)" if len(hints) > 1 else ""))
        no_ext = [k for k in added if not b["candidates"][k].get("bbox")]
        if no_ext:
            print(f"NOTE {len(no_ext)} without coordinates ({', '.join(no_ext[:5])}{' …' if len(no_ext) > 5 else ''}): "
                  f"give them an extent with `board.py urban` or `scan-bbox`")
        print(f"Added {n} {LEVEL_LABEL[args.level]} candidates from {args.from_} ({len(rows)} read; duplicate names skipped). "
              f"Same names under another parent get the parent in the key. All on the board with a uniform prior: record evidence for every one you look at (record --against too when it doesn't match); check lists the ones not looked at.")
    for raw in args.names:
        name = _slot(b, raw, args.parent, None, args.level)
        if not name:
            print(f"Already have {raw}" + (f" under {args.parent}" if args.parent else "") + ", skipping")
            continue
        c = {"level": args.level, "parent": args.parent, "bbox": None, "scan_bbox": None, "prior": args.prior,
             "status": "open", "note": args.note or ""}
        if args.bbox:
            c["bbox"] = [float(v) for v in args.bbox.split(",")]
        b["candidates"][name] = c
        _log(b, f"add {name} ({args.level})")
        hint = _skip_hint(b, name)
        if hint:
            print(f"NOTE {hint}")
    _save(p, b)
    print(f"{len(b['candidates'])} candidates")


def cmd_move(args, p: Path) -> None:
    b = _load(p)
    name = _find(b, args.name)
    parent = _find(b, args.parent)
    if parent == name:
        sys.exit("A candidate can't be its own parent")
    if LEVELS.index(b["candidates"][parent]["level"]) >= LEVELS.index(b["candidates"][name]["level"]):
        sys.exit(f"{parent} ({b['candidates'][parent]['level']}) isn't coarser than {name} ({b['candidates'][name]['level']})")
    old = b["candidates"][name].get("parent")
    b["candidates"][name]["parent"] = parent
    _log(b, f"move {name}: {old} → {parent}")
    _save(p, b)
    print(f"{name} now under {parent} (was {old}); its supporting evidence now counts for {parent} in the {b['candidates'][parent]['level']} ranking")
    hint = _skip_hint(b, name)
    if hint:
        print(f"NOTE {hint}")


def cmd_children(args, p: Path) -> None:
    b = _load(p)
    cmd = [*RUN, str(HERE / "gazetteer.py"), "children", args.parent, "--out", str(p.parent / ".gz_children.json")]
    if args.level:
        cmd += ["--level", str(args.level)]
    if args.within:
        cmd += ["--within", args.within]
    if args.proxy:
        cmd += ["--proxy", args.proxy]
    r = _run(cmd, live=True)
    out = r.stdout.strip(); print(out if len(out) < 1800 else out[:1800].rsplit('\n', 1)[0] + '\n  …')
    if r.returncode != 0:
        sys.exit("gazetteer failed; its messages are above")
    kids = json.loads((p.parent / ".gz_children.json").read_text(encoding="utf-8"))
    as_level, why = _child_level(b, args, out)
    parent_key = _resolve_parent(b, args.parent, as_level)
    # Stable ids from a region pack's admin table, so lookups (plates, area codes) land on these same candidates
    pk, local = regions.admin_children(args.parent, b.get("country"))
    by_local = {}
    if pk:
        chain = regions.admin_chain(pk, regions.admin_find(args.parent, pk["code"])[0][1])
        for it in local:
            by_local[_norm(it["name"])] = "/".join([pk["code"], *chain, it["name"]])
    n = 0
    for raw, k in kids.items():
        cid = by_local.get(_norm(raw))
        name = _slot(b, raw, parent_key, cid, as_level)
        if not name:
            continue
        b["candidates"][name] = {"level": as_level, "parent": parent_key, "bbox": k.get("bbox"), "scan_bbox": None,
                                 "prior": 1.0, "status": "open", "note": k.get("note", ""), "osm_id": k.get("osm_id"),
                                 "country": pk["code"] if pk else b.get("country"), "cid": cid}
        n += 1
    _log(b, f"children {args.parent} → +{n} {as_level}")
    _save(p, b)
    print(f"Added {n} candidates (level {as_level}: {why}; uniform prior). Population and fame don't enter the score.")


# Parent's level on the board → level the children are recorded as
NEXT_LEVEL = {"country": "admin1", "admin1": "admin2", "admin2": "district", "city": "district", "district": "area",
              "area": "road", "road": "point"}


def _child_level(b: dict, args, gz_out: str) -> tuple[str, str]:
    """Candidate level for children: use --as-level if given; parent is a country → admin1; parent already on the board → its next level
    (where a province's next level down is directly districts, as with a municipality, record as district); otherwise → district."""
    if args.as_level:
        return args.as_level, "set by --as-level"
    m = re.search(r"admin_level (\d+)\) children admin_level (\d+)", gz_out)
    p_lv, c_lv = (int(m.group(1)), int(m.group(2))) if m else (None, None)
    if p_lv is not None and p_lv <= 2:
        # When jumping straight from a country to a finer level (--level 5/6), don't record as province level
        lv = "admin1" if c_lv is None or c_lv <= 4 else ("admin2" if c_lv == 5 else "district")
        return lv, f"parent is a country, children admin_level {c_lv}"
    hits = [k for k in b["candidates"] if _norm(k) == _norm(args.parent)]
    if len(hits) == 1:
        lv = b["candidates"][hits[0]]["level"]
        nxt = NEXT_LEVEL.get(lv, "district")
        if lv == "admin1" and p_lv is not None and c_lv is not None and c_lv >= p_lv + 2:
            nxt = "district"
        return nxt, f"parent {hits[0]} is {lv} on the candidate board"
    return "district", "default"


def cmd_clue(args, p: Path) -> None:
    b = _load(p)
    kid = f"K{len(b['clues']) + 1}"
    if args.status not in STATUS:
        sys.exit(f"--status must be one of {STATUS}: observed=shape/color seen directly in the image, read=text/numbers read, inferred=inference (building about 8 floors, road going uphill), computed=computed by a script")
    resolves = list(dict.fromkeys(getattr(args, "resolves", None) or []))
    output = args.file or ""
    if resolves:
        if args.status != "computed":
            sys.exit("--resolves requires --status computed: link a result that actually tests the named clues")
        unknown = [k for k in resolves if k not in b["clues"]]
        if unknown:
            sys.exit(f"Unknown clues in --resolves: {', '.join(unknown)}")
        if not output or not Path(output).is_file():
            sys.exit("--resolves requires --file pointing to an existing computed output file")
        output = str(Path(output).resolve())
    depends = list(dict.fromkeys(getattr(args, "depends", None) or []))
    unknown = [k for k in depends if k not in b["clues"]]
    if unknown:
        sys.exit(f"Unknown clues in --depends: {', '.join(unknown)}")
    kind = _clue_kind(args.kind)
    b["clues"][kid] = {"text": args.text, "kind": kind, "status": args.status, "file": output,
                       "source": args.source or "", "used": False}
    _stamp_file(b["clues"][kid])
    if getattr(args, "origin", None):
        b["clues"][kid]["origin"] = args.origin.strip()
    if resolves:
        b["clues"][kid]["resolves"] = resolves
    if depends:
        b["clues"][kid]["depends"] = depends
    if getattr(args, "group", None):
        b["clues"][kid]["group"] = args.group
    _log(b, f"clue {kid} [{kind}/{args.status}] {args.text}" + (f"; resolves {', '.join(resolves)}" if resolves else ""))
    _save(p, b)
    st, via = _weakest(b, kid)
    cap = LR_CAP[st]
    print(f"{kid} recorded. Status {args.status}" + (f" (depends on {st} {via})" if via != kid else "") + f": likelihood ratio cap {cap:g}"
          + (", can only rank, can't exclude" if st in ("inferred", "observed") else ", usable for exclude (still needs a computed file)"))


def _parse_lr(items: list[str] | None, default: float | None) -> list[tuple[str, float]]:
    out = []
    for it in items or []:
        if ":" in it:
            name, v = it.rsplit(":", 1)
            try:
                out.append((name, float(v)))
            except ValueError:
                sys.exit(f"'{it}': the part after the last ':' must be a likelihood ratio, e.g. {name}:5")
        elif default is not None:
            out.append((it, default))
        else:
            sys.exit(f"Write it as name:likelihood_ratio, e.g. {it}:5")
    return out


def _put_evidence(b: dict, rec: dict) -> dict | None:
    """Revise one clue/candidate pair, including duplicate entries in older boards."""
    key = (rec["clue"], rec["candidate"])
    old = next((e for e in b["evidence"] if (e["clue"], e["candidate"]) == key), None)
    if old is not None:
        previous = dict(old)
        old.pop("sha256", None)
        old.update(rec)
        b["evidence"] = [e for e in b["evidence"] if e is old or (e["clue"], e["candidate"]) != key]
        return previous
    next_id = max((int(e["id"][1:]) for e in b["evidence"]), default=0) + 1
    b["evidence"].append({"id": f"E{next_id}", **rec})
    return None


def cmd_evidence(args, p: Path) -> None:
    b = _load(p)
    if args.clue not in b["clues"]:
        sys.exit(f"No clue {args.clue}; run `board.py clue` first")
    cl = b["clues"][args.clue]
    if cl.get("kind") in COVERAGE_ONLY:
        sys.exit("Search logs describe coverage only. Record an independent observation before scoring or excluding.")
    st, via = _weakest(b, args.clue)
    cap = LR_CAP[st]
    fors, againsts = _parse_lr(args.for_, 3.0), _parse_lr(args.against, 1 / 3)
    # The direction is in the flag: --against X:4 used to be recorded as support ×4, --for X:0.3 as opposition
    wrong = [f"--for {n}:{v:g}" for n, v in fors if v < 1] + [f"--against {n}:{v:g}" for n, v in againsts if v > 1]
    if wrong:
        sys.exit(f"{', '.join(wrong)}: --for takes a likelihood ratio ≥ 1 and --against one ≤ 1 (3× less likely is --against X:0.33). Nothing recorded.")
    pairs = fors + againsts
    if not pairs:
        sys.exit("Give at least one --for name:likelihood_ratio or --against name:likelihood_ratio")
    clipped, replaced = [], []
    for name, lr in pairs:
        cname = _find(b, name)
        if lr <= 0:
            sys.exit("A likelihood ratio of 0 means exclusion; use `board.py exclude` (needs a computed file)")
        lr2 = min(max(lr, 1 / cap), cap)
        if abs(lr2 - lr) > 1e-9:
            clipped.append(f"{cname}:{lr:g}→{lr2:g}")
        rec = {"clue": args.clue, "candidate": cname, "lr": lr2, "why": args.why or "", "file": args.file or "", "cmd": args.command_ or ""}
        _stamp_file(rec)
        # one clue counts once per candidate: recording it again revises that estimate instead of multiplying it in a second time
        old = _put_evidence(b, rec)
        if old:
            replaced.append(f"{old['id']} {cname}:{old['lr']:g}→{lr2:g}")
    cl["used"] = True
    if args.file and not Path(args.file).exists():
        print(f"Note: {args.file} doesn't exist; evidence files must be real outputs of this session")
    _log(b, f"evidence {args.clue} → {', '.join(f'{n}:{v:g}' for n, v in pairs)}")
    _save(p, b)
    if clipped:
        print((f"Clue {args.clue} depends on {st} {via}" if via != args.clue else f"Clue {args.clue} is \"{cl['status']}\"")
              + f", likelihood ratio clamped to 1/{cap:g}–{cap:g}: {'; '.join(clipped)}. "
              f"For more weight, first verify the clue as read/computed (read the text, run a script), then record a new clue.")
    if replaced:
        print(f"Clue {args.clue} already had evidence for these candidates; replaced it instead of counting it twice: {'; '.join(replaced)}. "
              f"An independent observation (another photo detail, another source) is a new clue: `board.py clue` first.")
    print("Recorded." + ("" if args.why else " Suggest adding --why to state the basis."))


def cmd_exclude(args, p: Path) -> None:
    b = _load(p)
    cname = _find(b, args.name)
    if args.clue not in b["clues"]:
        sys.exit(f"No clue {args.clue}")
    cl = b["clues"][args.clue]
    if cl.get("kind") in COVERAGE_ONLY:
        sys.exit("Search logs describe coverage only. Record an independent observation before scoring or excluding.")
    st, via = _weakest(b, args.clue)
    if via != args.clue and st not in ("read", "computed"):
        sys.exit(f"Clue {args.clue} depends on {st} {via}: a result resting on an observation or inference can't exclude, only `evidence --against {cname}:0.34`.")
    if cl["status"] not in ("read", "computed"):
        sys.exit(f"Clue {args.clue} is \"{cl['status']}\" (inferred/observed): it can't exclude, only `evidence --against {cname}:0.34`. "
                 f"Hard rule 9: exclusion and confirmation use the same standard.")
    if not args.computed or not Path(args.computed).exists():
        sys.exit("Exclusion must attach a computed file (--computed, e.g. geo.py frame output or a terrain.py comparison image), and the file must actually exist")
    c = b["candidates"][cname]
    if c["level"] in EXTENDED_LEVELS:
        if not args.covers:
            sys.exit(
                f"{cname} is a {LEVEL_LABEL[c['level']]}-level candidate (has extent): exclusion needs --covers stating where the evidence actually covers "
                f"('lat,lon' or 'lat,lon:lat,lon'). Hard rule 9: exclusion scope must be ≤ evidence scope — "
                f"looking at one point and excluding the whole thing is one point standing in for the whole area. If you only checked one stretch, use instead: "
                f"board.py evidence --clue {args.clue} --against {cname}:0.34 --file {args.computed}")
        pts = _parse_covers(args.covers)
        if not pts:
            sys.exit("--covers must parse to coordinates: 'lat,lon' (single point) or 'lat,lon:lat,lon' (span)")
        r = _covers_ratio(c, pts)
        if r is not None and r[0] < COVERS_MIN:
            cov_m = r[0] * r[1]
            sys.exit(
                f"--covers covers only about {r[0]:.0%} of {cname} (evidence inside it {cov_m:.0f} m / candidate extent diagonal {r[1]:.0f} m): "
                f"not enough to exclude the whole thing. Add comparison images for the remaining stretches before excluding, or down-weight first: "
                f"board.py evidence --clue {args.clue} --against {cname}:0.34 --file {args.computed}")
    c["status"] = "excluded"
    c["excluded_by"] = {"clue": args.clue, "computed": args.computed, "why": args.why or "",
                        "covers": args.covers or ""}
    cl["used"] = True
    _log(b, f"exclude {cname} by {args.clue} ({args.computed})")
    _save(p, b)
    print(f"Excluded {cname}. Excluded candidates stay in the ledger; check looks back at them.")


def cmd_scan_bbox(args, p: Path) -> None:
    b = _load(p)
    cname = _find(b, args.name)
    b["candidates"][cname]["scan_bbox"] = [float(v) for v in args.bbox.split(",")]
    _log(b, f"scan-bbox {cname} {args.bbox}")
    _save(p, b)
    print("ok")


def cmd_urban(args, p: Path) -> None:
    b = _load(p)
    cname = _find(b, args.name)
    cmd = [*RUN, str(HERE / "gazetteer.py"), "urban", cname]
    if args.within:
        cmd += ["--within", args.within]
    if args.proxy:
        cmd += ["--proxy", args.proxy]
    r = _run(cmd, live=True)
    if r.returncode != 0:
        sys.exit("gazetteer urban failed; its messages are above")
    d = json.loads(r.stdout[r.stdout.index("{"):])
    if d.get("urban_bbox"):
        b["candidates"][cname]["scan_bbox"] = d["urban_bbox"]
        b["candidates"][cname]["urban_source"] = d.get("source")
        _log(b, f"urban {cname} {d['urban_bbox']} ({d.get('source')})")
        _save(p, b)
        print(f"{cname} built-up area {d['urban_bbox']}, about {d.get('urban_bbox_km2')} km² (source {d.get('source')})"
              + (f"; {d['note']}" if d.get("note") else ""))
    else:
        print(f"{cname}: {d.get('note', 'no built-up area data')}; set it by hand with `board.py scan-bbox`")


def cmd_falsify(args, p: Path) -> None:
    b = _load(p)
    cname = _find(b, args.name)
    # remember how much evidence existed: a condition written after the candidate already looked right may be fitted to it
    seen = max((int(e["id"][1:]) for e in b["evidence"] if e["candidate"] == cname and e["lr"] > 1), default=0)
    b["falsify"].setdefault(cname, []).append({"text": args.text, "after_evidence": seen})
    _log(b, f"falsify {cname}: {args.text}")
    _save(p, b)
    print("Falsification condition recorded. If it shows up, give up; don't look for reasons to explain it away.")


def cmd_rank(args, p: Path, quiet: bool = False) -> dict:
    b = _load(p)
    out = {}
    for lv in LEVELS:
        rows = _scores(b, lv, args.prior_by)
        if not rows:
            continue
        out[lv] = rows
        if quiet:
            continue
        print(f"\n[{LEVEL_LABEL[lv]}] {len(rows)} candidates ({sum(1 for r in rows if not r['excluded'])} not excluded)")
        print(f"  {'candidate':<14}{'share':>7}{'evidence':>9}{'verified':>9}{'pages':>6}  {'share/page':>10}  note")
        for r in rows[: args.limit]:
            pages, src = _cost_of(r["c"], args)
            ratio = (r["share"] / pages) if pages else None
            flag = "excluded" if r["excluded"] else ""
            print(f"  {r['name']:<14}{r['share']:>7.1%}{r['n_ev']:>9}{r['n_verified']:>9}{(pages if pages is not None else '?'):>6}"
                  f"  {(f'{ratio:.4f}' if ratio is not None else '?'):>10}  {flag} {src if pages is not None else ''} {r['c'].get('note', '')[:30]}")
        if len(rows) > args.limit:
            print(f"  … {len(rows) - args.limit} more (raise --limit)")
    if not out and not quiet:
        print("No candidates: run `board.py add` or `board.py children` first")
    return out


def _corridor_pending(b: dict) -> list[str]:
    """Infrastructure observations without a computed result explicitly addressing them."""
    infra = [k for k, c in b["clues"].items() if _clue_kind(c["kind"]) == "infra" and c["status"] in ("observed", "read")]
    done = {k for c in b["clues"].values()
            if c["status"] == "computed" and c.get("resolves") and c.get("file") and Path(c["file"]).is_file()
            for k in c.get("resolves", [])}
    return [k for k in infra if k not in done]


def cmd_next(args, p: Path) -> None:
    b = _load(p)
    pend = _corridor_pending(b)
    if pend:
        print(f"→ First: infrastructure clue {', '.join(pend)} has no linked corridor result yet. `osm.py geom '<filter>' --bbox <region> --out lines.geojson` → "
              f"`terrain.py scan --lines lines.geojson` (mountains fill the frame: add `--flat-run 0 --min-low-deg 0`) → `terrain.py fit`; "
              f"two or three kinds of infrastructure: `osm.py near`. Record a result that actually tests the clue with "
              f"`board.py clue '<result>' --kind corridor --status computed --file <output> --resolves <clue-id>` "
              f"(repeat --resolves for each clue tested).")
    lv, rows, _ = _frontier_rows(b, args.prior_by)
    if not lv:
        print("No candidates. First do Step 1 (lookup clues) or Step 2 (coarse location from the environment) and list the candidates in full (board.py children)")
        return
    top = rows[0]
    second = rows[1] if len(rows) > 1 else None
    unused = [k for k, c in b["clues"].items() if not c["used"] and c.get("kind") not in COVERAGE_ONLY]
    print(f"Current frontier: {LEVEL_LABEL[lv]}, {len(rows)} not excluded; first {top['name']} {top['share']:.0%}"
          + (f", second {second['name']} {second['share']:.0%}" if second else ""))
    if unused:
        pending = ", ".join(f"{k}({b['clues'][k]['kind']})" for k in unused)
        print(f"Clues not used yet: {pending} → evidence or apply first")
    separable = (not second) or (top["share"] >= 0.7 and top["share"] / max(second["share"], 1e-9) >= 3)
    if separable and top["n_support"] == 0 and second:
        print(f"{top['name']} leads but has no verified evidence at all (read/computed); it's built from inferences only: do one cheap verification before scanning.")
    if separable:
        pages, src = _cost_of(top["c"], args)
        print(f"→ Ready to narrow/scan: {top['name']} ({src}, about {pages if pages is not None else '?'} pages).")
        if src == "whole-district bbox":
            print("  First `board.py urban <name>` or `scan-bbox` to shrink the extent to the built-up area; pages drop by an order of magnitude.")
        elif pages is None:
            print(f"  It has no extent yet: `board.py urban {top['name']} --within <parent>` or `board.py scan-bbox {top['name']} --bbox s,w,n,e`, otherwise pages can't be computed.")
        if top["name"] not in b["falsify"]:
            print(f"  Write the falsification condition before scanning: `board.py falsify {top['name']} --text \"…\"`")
        print("  Let the machine rank the scan first: `sat_scan.py grid --bbox <scan_bbox> --preset …`, `osm.py buildings`, `poi.py`; look only at the top 20–30.")
        return
    print("→ Can't separate. Do discriminating tests from cheap to expensive, each on all non-excluded candidates together, not just the leader:")
    kinds_have = {c["kind"] for c in b["clues"].values()}
    pk = _region_of(b, rows)
    tips = (pk or {}).get("tips") or {}
    if pk:
        print(f"  (region pack {pk['code']}: `regions.py show {pk['code'].lower()}` lists its lookups, services and clue index)")
    for kind, tip in [(k, tips.get(k, t)) for k, t in CHEAP_OPS]:
        mark = "(you already have a clue of this kind; record evidence)" if any(k in kinds_have for k in kind.split("/")) else ""
        print(f"  - {kind}: {tip} {mark}")
    print("→ All cheap tests done and still can't separate: don't stop. Scan in \"share ÷ pages\" order, finish the small ones first, set a page cap on the large ones:")
    order = []
    for r in rows:
        pages, src = _cost_of(r["c"], args)
        order.append((r["share"] / pages if pages else 0, r, pages, src))
    order.sort(key=lambda t: -t[0])
    for ratio, r, pages, src in order[:8]:
        print(f"    {r['name']:<14} share {r['share']:.0%}  pages {pages if pages is not None else '?'} ({src})  share/page {ratio:.4f}")
    if any(pages is None for _, _, pages, _ in order):
        print("    Some candidates have no extent: fill it in with `board.py urban` or `scan-bbox`, otherwise they can't be ordered")


def _region_of(b: dict, rows: list[dict]) -> dict | None:
    """The board's country, else the one country all open frontier candidates share."""
    if b.get("country"):
        return regions.resolve(b["country"])
    codes = {r["c"].get("country") for r in rows}
    return regions.resolve(codes.pop()) if len(codes) == 1 and None not in codes else None


def _parse_covers(s: str) -> list[tuple[float, float]]:
    """--covers: 'lat,lon' or 'lat,lon:lat,lon' (the point/span the evidence actually covers). Returns [] if no coordinates parse."""
    pts = []
    for part in str(s).split(":"):
        m = re.findall(r"-?\d+\.\d+|-?\d+", part)
        if len(m) >= 2:
            pts.append((float(m[0]), float(m[1])))
    return pts


def _cov_span_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    kx = 111320.0 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(((b[1] - a[1] + 180) % 360 - 180) * kx, (b[0] - a[0]) * 110540.0)


def _covers_ratio(c: dict, pts: list[tuple[float, float]]) -> tuple[float, float] | None:
    """(evidence coverage length / candidate extent diagonal, diagonal in meters). None if the candidate has no bbox (can't compute, only warn)."""
    bb = c.get("bbox") or c.get("scan_bbox")
    if not bb or len(bb) != 4:
        return None
    try:
        sw, ww, nn, ee = (float(v) for v in bb)
    except (TypeError, ValueError):
        return None
    diag = _cov_span_m((sw, ww), (nn, ee))
    if diag <= 1.0:
        return None
    seg = _clip(pts[0], pts[-1], (sw, ww, nn, ee)) if len(pts) >= 2 else None
    # Only the part of the span inside the candidate counts: a long span somewhere else (another road, a typo) used to
    # "cover" a short road it never touched
    cov = _cov_span_m(*seg) if seg else 0.0
    return cov / diag, diag


def _clip(a: tuple[float, float], z: tuple[float, float], bb: tuple[float, float, float, float],
          pad_m: float = 30) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """The part of segment a→z inside bbox (s, w, n, e) padded by pad_m (a road's bbox is thin across it), or None."""
    s, w, n, e = bb
    # Put the short evidence segment and candidate in a common longitude frame.
    e = _east(w, e)
    centre = (w + e) / 2
    end = a[1] + wrap_lon(z[1] - a[1])
    shift = 360 * round((centre - (a[1] + end) / 2) / 360)
    a, z = (a[0], a[1] + shift), (z[0], end + shift)
    lat = (s + n) / 2
    dy, dx = pad_m / 110574, pad_m / (111320 * max(math.cos(math.radians(lat)), 1e-6))
    s, w, n, e = min(s, n) - dy, min(w, e) - dx, max(s, n) + dy, max(w, e) + dx
    t0, t1 = 0.0, 1.0
    for p0, d, lo, hi in ((a[0], z[0] - a[0], s, n), (a[1], z[1] - a[1], w, e)):
        if abs(d) < 1e-15:
            if not lo <= p0 <= hi:
                return None
            continue
        u, v = (lo - p0) / d, (hi - p0) / d
        t0, t1 = max(t0, min(u, v)), min(t1, max(u, v))
        if t0 > t1:
            return None
    return ((a[0] + t0 * (z[0] - a[0]), a[1] + t0 * (z[1] - a[1])),
            (a[0] + t1 * (z[0] - a[0]), a[1] + t1 * (z[1] - a[1])))


def _unseen(rows: list[dict], lv: str) -> list[str]:
    """Non-excluded candidates at fine levels (area/road/point) without a single piece of evidence. Coarse levels are scanned in share/pages order, where no evidence is normal, so they don't count."""
    if lv not in ("area", "road", "point"):
        return []
    return [r["name"] for r in rows if r["n_ev"] == 0 and not r["excluded"]]


def _center_of(c: dict) -> tuple[float, float] | None:
    if c.get("center"):
        return float(c["center"][0]), float(c["center"][1])
    bb = c.get("bbox")
    return ((bb[0] + bb[2]) / 2, _mid_lon(bb)) if bb else None


def _inside(c: dict, lat: float, lon: float, pad_m: float = 30) -> bool | None:
    """Is (lat, lon) inside the candidate's bbox (padded)? None when the candidate has no bbox."""
    bb = c.get("bbox")
    if not bb:
        return None
    dy, dx = pad_m / 110574, pad_m / (111320 * math.cos(math.radians(lat)))
    east = _east(bb[1], bb[3])
    return bb[0] - dy <= lat <= bb[2] + dy and any(bb[1] - dx <= x <= east + dx for x in (lon, lon - 360, lon + 360))


def _skipped_level(b: dict, name: str) -> tuple[str, list[str], str | None] | None:
    """A candidate that skips a level its siblings use: a point added under a city that also has road candidates.
    Its evidence then never reaches that level's ranking, which goes on ranking the other roads.
    Returns (skipped level, the siblings at that level, the one whose bbox contains it or None).
    Parents are compared as the ranking resolves them (`_parents`): an admin row a lookup created with no parent sits
    under its country's candidate, and a raw None or a spelling variant is not a shared parent."""
    c = b["candidates"][name]
    li = LEVELS.index(c["level"])
    parents = _parents(b)
    par = parents.get(name)
    for lv in reversed(LEVELS[:li]):
        sibs = [n for n, s in b["candidates"].items() if s["level"] == lv and parents.get(n) == par
                and n != par and s.get("status") != "excluded"]
        if not sibs:
            continue
        at = _center_of(c)
        home = next((n for n in sibs if at and _inside(b["candidates"][n], *at)), None)
        return lv, sibs, home
    return None


def _skip_hint(b: dict, name: str) -> str | None:
    gap = _skipped_level(b, name)
    if not gap:
        return None
    lv, sibs, home = gap
    c = b["candidates"][name]
    par = _parents(b).get(name)
    where = (f"it lies inside {home} → `board.py move '{name}' --parent '{home}'`" if home else
             f"none of them contains it, so that ranking leaves the answer out → `board.py add <its {lv}> --level {lv}"
             + (f" --parent '{par}'" if par else "") + " --bbox s,w,n,e`, "
             f"then `board.py move '{name}' --parent <it>`")
    at = f"sits directly under {par}, which also has" if par else "has no parent on the board, like"
    return (f"{name} ({c['level']}) {at} {len(sibs)} {lv} candidates; "
            f"its evidence never reaches the {lv} ranking: {where}")


def _blockers(b, rows, alive):
    """Minimum conditions for releasing coordinates, independent of rank."""
    issues = list(b.get("risks") or [])
    if not rows:
        return issues + ["no candidate"]
    top = rows[0]
    if b["candidates"][top["name"]]["level"] not in ("road", "point"):
        issues.append("no road or point match")
    if any(r["name"] != top["name"] and r["share"] >= .15 for r in alive):
        issues.append("unresolved alternatives")
    if not b["falsify"].get(top["name"]):
        issues.append("missing counter-test")
    files = set()
    clues = set()
    for e in top["ev"]:
        clue = b["clues"][e["clue"]]
        path = e.get("file") or clue.get("file")
        if (e["lr"] > 1 and clue["status"] in ("read", "computed") and path
                and Path(path).is_file() and Path(path).stat().st_size):
            files.add(Path(path).resolve())
            clues.add(e["clue"])
    if min(len(files), len(clues)) < 2:
        issues.append("need two distinct verified clues with files")
    return issues


CITY_LEVELS = ("city", "district", "area")
CITY_RELEASE_MAX_M = 25000   # a "city point" wider than this is a region, and stays a range
CITY_ONLY_BLOCKERS = {"no road or point match", "need two distinct verified clues with files"}


def _city_release(b, rows, alive, blockers):
    """A city/zone point (bbox centre, radius to its corner, confidence at most 'media') when the street-level rule blocks
    coordinates only for lack of a street match: the top is a city/district/area with a bbox <= 25 km, text read in the photo
    (status read, with a file) supports it, no alternative keeps >= 15% and it has a counter-test. None otherwise.
    opus5: 2 city points blocked this way were 303 and 517 m off; 'alta' still needs the street-level rule."""
    if not rows or not blockers or set(blockers) - CITY_ONLY_BLOCKERS:
        return None
    top = rows[0]
    c = b["candidates"][top["name"]]
    bb = c.get("bbox")
    if c["level"] not in CITY_LEVELS or not bb:
        return None
    reads = sorted({e["clue"] for e in top["ev"] if e["lr"] > 1 and b["clues"][e["clue"]]["status"] == "read"
                    and (e.get("file") or b["clues"][e["clue"]].get("file"))
                    and _digest(e.get("file") or b["clues"][e["clue"]]["file"])})
    if not reads:
        return None
    lat, lon = (bb[0] + bb[2]) / 2, _mid_lon(bb)
    radius = math.hypot((bb[2] - bb[0]) / 2 * 110574, (_east(bb[1], bb[3]) - bb[1]) / 2 * 111320 * math.cos(math.radians(lat)))
    if radius > CITY_RELEASE_MAX_M:
        return None
    return {"level": "city", "name": top["name"], "lat": round(lat, 6), "lon": round(lon, 6), "radius_m": round(radius),
            "max_confidence": "media", "read_clues": reads, "street_blockers": list(blockers)}


def cmd_check(args, p: Path) -> None:
    b = _load(p)
    if getattr(args, "risk", None):
        b["risks"] = sorted(set(b.get("risks", [])) | set(args.risk))
        _log(b, "Unresolved risks: " + ", ".join(args.risk))
        _save(p, b)
    ok = True
    print("Pre-conclusion check:")
    audit = _provenance(b)
    for k, clue in b["clues"].items():
        if clue.get("kind") not in COVERAGE_ONLY:
            continue
        if any(e["clue"] == k for e in b["evidence"]) or any(
                (c.get("excluded_by") or {}).get("clue") == k for c in b["candidates"].values()):
            print(f"  FAIL {k} records search coverage only. Remove its score or exclusion before reporting.")
            ok = False
        elif not clue.get("file") or k in audit["unreadable"]:
            print(f"  WARN {k} lacks a search log. Record query, extent, service, date and outcome.")
    for ids in audit["shared"]:
        print(f"  WARN shared content or origin: {', '.join(ids)} count once")
    for kid in audit["changed"]:
        print(f"  FAIL {kid} evidence changed or disappeared. Recheck the file and record a new clue.")
        ok = False
    if audit["unreadable"]:
        print("  WARN cannot hash empty, missing or non-file sources: " + ", ".join(audit["unreadable"]))
    for name, c in b["candidates"].items():
        if c.get("status") == "excluded":
            ex = c.get("excluded_by", {})
            if not ex.get("computed") or not Path(ex["computed"]).exists():
                ok = False
                print(f"  FAIL file for excluding {name} doesn't exist: {ex.get('computed')}")
    for name, c in b["candidates"].items():
        if c.get("status") != "excluded" or c["level"] not in EXTENDED_LEVELS:
            continue
        ex = c.get("excluded_by", {})
        pts = _parse_covers(ex.get("covers", ""))
        if not pts:
            ok = False
            print(f"  FAIL excluding {name} ({LEVEL_LABEL[c['level']]} level) has no --covers recorded: no way to judge how much the evidence covered, "
                  f"possibly one point standing in for the whole area → re-run exclude with --covers, or switch to evidence --against to down-weight")
            continue
        r = _covers_ratio(c, pts)
        if r is None:
            print(f"  NOTE evidence for excluding {name} covers {ex['covers']}; the candidate has no bbox, so the coverage ratio can't be computed → "
                  f"state in the conclusion that only this stretch was checked")
        elif r[0] < COVERS_MIN:
            ok = False
            print(f"  FAIL evidence for excluding {name} covers only about {r[0]:.0%} (candidate extent diagonal {r[1]:.0f} m): exclusion scope exceeds evidence scope")
    for name, c in b["candidates"].items():
        if c.get("status") != "excluded" and any(e["candidate"] == name and e["lr"] > 1 for e in b["evidence"]):
            hint = _skip_hint(b, name)
            if hint:
                ok = False
                print(f"  FAIL {hint}")
    lv, rows, alive = _frontier_rows(b, args.prior_by)
    if lv:
        top = rows[0]
        if top["n_support"] == 0:
            ok = False
            print(f"  FAIL main answer {top['name']} has no read/computed evidence supporting it, only observations, inferences or opposition: you can't claim this level or finer")
        else:
            print(f"  ok   main answer {top['name']}: {top['n_ev']} pieces of evidence, {top['n_verified']} verified")
        weak = [r["name"] for r in alive if r["name"] != top["name"] and r["share"] >= 0.15]
        if weak:
            print(f"  WARN alternatives with share ≥15% remain: {', '.join(weak)} → write them into alternatives with a discriminating test; no midpoint")
        unseen = _unseen(alive, lv)
        if unseen:
            print(f"  WARN {len(unseen)}/{len(alive)} {LEVEL_LABEL[lv]} candidates have no evidence at all, i.e. were never looked at: "
                  f"{', '.join(unseen[:10])}{' …' if len(unseen) > 10 else ''} → look at each; record evidence --against even when it doesn't match; "
                  f"unseen ones don't count as excluded; state this in the conclusion")
        down = [(e["candidate"], e["clue"]) for e in b["evidence"]
                if e["lr"] < 1 and b["clues"][e["clue"]]["status"] in ("inferred", "observed")
                and b["candidates"][e["candidate"]].get("status") != "excluded"]
        if down:
            names = sorted({n for n, _ in down})
            print(f"  NOTE candidates down-weighted by inference but not excluded: {', '.join(names[:10])} → when no candidate matches, look back at these first")
        for r in alive[:2]:
            fs = b["falsify"].get(r["name"], [])
            if not fs:
                print(f"  WARN {r['name']} (top 2) has no falsification condition → `board.py falsify {r['name']} --text \"…\"` before searching further")
                continue
            first = min((f.get("after_evidence", 0) if isinstance(f, dict) else 0) for f in fs)
            if first > 0:
                print(f"  WARN {r['name']}: its first falsification condition was written after it already had supporting evidence (E{first}): "
                      f"written after looking, it may be fitted to the answer → add one written from the photo alone and test it")
        groups = {}
        for r in rows:
            for g, n in r.get("collapsed", {}).items():
                groups.setdefault(g, set()).add(r["name"])
        if groups:
            print("  NOTE counted once (same cause): " + "; ".join(f"group {g} on {', '.join(sorted(ns)[:3])}" for g, ns in groups.items()))
    ranked_neg = [e for e in b["evidence"] if e["lr"] < 1 and ("match.py" in (e.get("cmd") or "") or "rank" in Path(e.get("file") or "").name)]
    if ranked_neg and not any(c.get("kind") == "recall" for c in b["clues"].values()):
        print(f"  WARN {len(ranked_neg)} piece(s) of evidence against come from a ranking that found nothing ({', '.join(sorted({e['candidate'] for e in ranked_neg})[:3])}): "
              f"a ranking that found nothing is negative evidence only after a recall probe (`match.py recall`) on the same items → "
              f"record it as `board.py clue \"recall k/n\" --kind recall --status computed --file recall.json`")
    for k, c in b["clues"].items():
        if c["status"] in ("read", "computed") and not c.get("file"):
            print(f"  WARN {k} is {c['status']} but has no file: text read needs a zoomed image, computed results need an output file")
    if not any(c.get("kind") == "measure" for c in b["clues"].values()):
        print("  WARN no measurement recorded: the first thing to do with a photo is `measure.py survey` (intake.py runs it); then "
              "`board.py clue \"<camera height, horizon, distances>\" --kind measure --status computed --file <survey.json>` so the report can quote it")
    # fine-level answer needs the evidence image the Output section asks for
    fine = [n for n, c in b["candidates"].items() if c["level"] in ("area", "road", "point") and c.get("status") != "excluded"
            and any(e["candidate"] == n and e["lr"] > 1 for e in b["evidence"])]
    if fine:
        ev = Path(args.evidence) if args.evidence else p.parent / "evidence.jpg"
        if not ev.exists():
            ok = False
            print(f"  FAIL evidence image {ev} doesn't exist: supporting evidence reaches area/road/point level ({', '.join(fine[:3])}) → make it with evidence.py "
                  f"(camera + heading wedge on satellite, comparison panels), or pass --evidence <path>")
        else:
            print(f"  ok   evidence image {ev}")
    unused = [k for k, c in b["clues"].items() if not c["used"] and c.get("kind") not in COVERAGE_ONLY]
    if unused:
        print(f"  NOTE unused clues: {', '.join(unused)} → write them into unused_clues")
    for name in [n for n, c in b["candidates"].items() if c.get("status") != "excluded"]:
        if b["falsify"].get(name):
            print(f"  ok   {name} falsification condition: {'; '.join(_falsify_texts(b, name))}")
    blockers = _blockers(b, rows, alive)
    if blockers:
        print("  COORDINATES BLOCKED: " + ", ".join(blockers))
        if b.get("risks"):
            ok = False
    rel = _city_release(b, rows, alive, blockers) if lv else None
    if rel:
        print(f"  CITY POINT ALLOWED: {rel['name']} at {rel['lat']}, {rel['lon']} ±{rel['radius_m']} m, confidence 'media' at most "
              f"(read: {', '.join(rel['read_clues'])}); 'alta' still needs a street match → `report --merge` writes it")
    if blockers and ok and rel:
        print("Result: city point allowed (media at most), street coordinates blocked")
    elif blockers and ok:
        print("Result: unresolved, coordinates blocked")
    else:
        print("Result: " + ("pass" if ok else "has FAIL, fix those first"))


def cmd_report(args, p: Path) -> None:
    b = _load(p)
    lv, rows, alive = _frontier_rows(b, args.prior_by)
    rep = {"blockers": _blockers(b, rows, alive), "candidate_levels": {}, "main": None, "alternatives": [], "excluded": [], "unused_clues": [],
           "downweighted_not_excluded": [], "falsify": b["falsify"]}
    for l2 in LEVELS:
        lrows = _scores(b, l2, args.prior_by)
        if lrows:
            rep["candidate_levels"][l2] = [{"name": r["name"], "share": round(r["share"], 3), "evidence": r["n_ev"],
                                            "verified": r["n_verified"], "excluded": r["excluded"]} for r in lrows]
    if lv:
        top = rows[0]
        rep["main"] = {"level": lv, "name": top["name"], "share": round(top["share"], 3),
                       "evidence": [{"clue": b["clues"][e["clue"]]["text"], "status": b["clues"][e["clue"]]["status"],
                                     "lr": e["lr"], "why": e["why"], "file": e["file"], **({"via": e["via"]} if e.get("via") else {})}
                                    for e in top["ev"]]}
        for r in alive:
            if r["name"] != top["name"] and r["share"] >= 0.05:
                rep["alternatives"].append({"name": r["name"], "share": round(r["share"], 3),
                                            "how_to_separate": "run one cheap test on both together (terrain/livery/municipal fixtures/water template), or scan the first 3 pages of each built-up area"})
        rep["unexamined"] = _unseen(alive, lv)
    rep["level_gaps"] = [h for n, c in b["candidates"].items() if c.get("status") != "excluded"
                         and any(e["candidate"] == n and e["lr"] > 1 for e in b["evidence"]) for h in [_skip_hint(b, n)] if h]
    for name, c in b["candidates"].items():
        if c.get("status") == "excluded":
            ex = c.get("excluded_by", {})
            rep["excluded"].append({"name": name, "clue": b["clues"].get(ex.get("clue"), {}).get("text", ""),
                                    "computed": ex.get("computed"), "why": ex.get("why", "")})
    rep["unused_clues"] = [c["text"] for c in b["clues"].values() if not c["used"] and c.get("kind") not in COVERAGE_ONLY]
    rep["downweighted_not_excluded"] = sorted({e["candidate"] for e in b["evidence"] if e["lr"] < 1
                                               and b["clues"][e["clue"]]["status"] in ("inferred", "observed")
                                               and b["candidates"][e["candidate"]].get("status") != "excluded"})
    if args.merge:
        mp = Path(args.merge)
        base = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
        valid = (all(type(base.get(k)) in (int, float) and math.isfinite(base[k]) for k in ("lat", "lon", "radius_m"))
                 and abs(base["lat"]) <= 90 and abs(base["lon"]) <= 180 and base["radius_m"] > 0)
        if not valid and any(k in base for k in ("lat", "lon", "confidence")):
            rep["blockers"].append("invalid coordinates or radius")
        if rep["main"] and valid:
            inside = _inside(b["candidates"][rep["main"]["name"]], base["lat"], base["lon"], pad_m=max(30, float(base.get("radius_m") or 0)))
            if inside is False:
                rep["main_mismatch"] = (f"result.json lat/lon is outside the board's main answer {rep['main']['name']} ({rep['main']['level']}): "
                                        f"the answer's candidate isn't on that level, or the board ranking disagrees with the conclusion")
        if rep["level_gaps"] or rep.get("main_mismatch"):
            rep["blockers"].append("location contradicts candidate hierarchy")
        rel = _city_release(b, rows, alive, rep["blockers"]) if lv else None
        if rel:
            rep["release"] = rel
            base.update(lat=rel["lat"], lon=rel["lon"], radius_m=max(rel["radius_m"], float(base.get("radius_m") or 0)) if valid else rel["radius_m"],
                        confidence=base.get("confidence") if base.get("confidence") in ("media", "baja") else "media",
                        search_bbox=b["candidates"][rel["name"]]["bbox"])
        elif rep["blockers"]:
            base.update(lat=None, lon=None, radius_m=None, confidence="unlocated",
                        search_bbox=base.get("search_bbox") or [-90, -180, 90, 180])
            # a range must hold every live alternative with share >= 15%, not only the leader (opus5 t02)
            sb, rep["range_gaps"] = base["search_bbox"], []
            for r in alive if lv else []:
                bb = b["candidates"][r["name"]].get("bbox")
                if r["share"] < 0.15:
                    continue
                if not bb:
                    rep["range_gaps"].append(f"{r['name']} (share {r['share']:.0%}) has no bbox: can't check that search_bbox covers it")
                elif bb[2] < sb[0] or bb[0] > sb[2] or bb[3] < sb[1] or bb[1] > sb[3]:
                    rep["range_gaps"].append(f"search_bbox misses {r['name']} (share {r['share']:.0%}): widen the range or lower its confidence")
        base["board"] = rep
        if rep["alternatives"]:
            base.setdefault("alternatives", [])
            base["alternatives"] = [f"{a['name']} (share {a['share']:.0%}): {a['how_to_separate']}" for a in rep["alternatives"]] + \
                [x for x in base.get("alternatives", []) if not isinstance(x, str) or "(share " not in x]
        base["excluded"] = [f"{x['name']}: {x['why']} ({x['computed']})" for x in rep["excluded"]] or base.get("excluded", [])
        base["unused_clues"] = rep["unused_clues"] or base.get("unused_clues", [])
        _write_atomic(mp, json.dumps(base, ensure_ascii=False, indent=1))
        print(f"Merged into {mp} (board field + alternatives/excluded/unused_clues)")
    print(json.dumps(rep, ensure_ascii=False, indent=1)[:4000])
    for w in rep["level_gaps"] + ([rep["main_mismatch"]] if rep.get("main_mismatch") else []) + rep.get("range_gaps", []):
        print(f"WARN {w}")
    if rep["main"] and rep["alternatives"]:
        print("\nReminder: main answer = first place, alternatives listed separately; no midpoint, no big circle.")


SUB_LEVELS = {"admin2", "city", "district"}   # children may record a prefecture as district; these count as one tier for name matching


def _same_tier(a: str, b: str) -> bool:
    """Levels at which two same-named places could be one place (吉林省 and its 吉林市 share a stem, not a level)."""
    return a == b or (a in SUB_LEVELS and b in SUB_LEVELS)


def _slot(b: dict, name: str, parent: str | None, cid: str | None, level: str) -> str | None:
    """Key for a new candidate, or None when the board already has this place. A same-name place under another parent
    (Gulou District in Nanjing and in Fuzhou) is a different candidate and gets its parent in the key."""
    if name in b["candidates"] and not _same_tier(b["candidates"][name]["level"], level):
        return f"{name} ({level})" if f"{name} ({level})" not in b["candidates"] else None
    same = [k for k in b["candidates"] if _norm(k.split(" (")[0]) == _norm(name) and _same_tier(b["candidates"][k]["level"], level)]
    if not same:
        return name
    for k in same:
        c = b["candidates"][k]
        if cid and c.get("cid"):
            if c["cid"] == cid:
                return None
            continue
        if not parent or not c.get("parent") or _norm(c["parent"]) == _norm(parent):
            return None
    key = f"{name} ({parent})"
    return None if key in b["candidates"] else key


def _same_place(c: dict, name: str, parent: str | None, code: str | None, cid: str | None) -> bool:
    """Is board candidate c the place a lookup names? Same stable id; or same name with no conflicting id, country or parent."""
    if cid and c.get("cid"):
        return c["cid"] == cid
    if code and c.get("country") and c["country"] != code:
        return False
    if parent and c.get("parent") and _norm(c["parent"]) != _norm(parent):
        return False
    return True


def _ensure(b: dict, level: str, name: str, parent: str | None, code: str | None, cid: str | None, why: str) -> str:
    """Candidate key for this place, creating it if needed. Same-name places elsewhere get their parent in the key, e.g. 朝阳区 (长春市)."""
    for k, c in b["candidates"].items():
        if cid and c.get("cid") == cid:
            return k
    for k, c in b["candidates"].items():
        a, z = _norm(k.split(" (")[0]), _norm(name)
        # A hand-added candidate (no cid, no country) spelled without accents or in capitals ("Sao Paulo", "ISTANBUL") is the
        # same place as the lookup's "São Paulo" / "İstanbul": regions.admin_find folds the same way when deciding coverage.
        same = a == z or (not c.get("cid") and not c.get("country") and regions.fold_name(a) == regions.fold_name(z))
        if same and _same_tier(c["level"], level) and _same_place(c, name, parent, code, cid):
            if cid and not c.get("cid"):
                c["cid"] = cid
            if code and not c.get("country"):
                c["country"] = code
            return k
    key = name
    if key in b["candidates"]:
        key = f"{name} ({parent or code})"
    b["candidates"][key] = {"level": level, "parent": parent, "bbox": None, "scan_bbox": None, "prior": 1.0, "status": "open",
                            "note": why, "country": code, "cid": cid}
    return key


def _country_key(b: dict, m: dict) -> str | None:
    """Existing country-level candidate for a region match (by pack code or any of the pack's names), if any."""
    for k, c in b["candidates"].items():
        if c["level"] != "country":
            continue
        if c.get("country") == m["country_code"]:
            return k
        p = regions.resolve(k.split(" (")[0])
        if p and p["code"] == m["country_code"]:
            c["country"] = m["country_code"]
            return k
    return None


def _drop_lookup_evidence(b: dict, kid: str, why: str, keep: set[str]) -> int:
    """Remove the evidence an earlier run of this lookup (same clue, the why `apply` writes) gave to candidates not in keep.
    Evidence recorded by hand under the same clue is left alone. Returns how many were removed."""
    def stale(e: dict) -> bool:
        return e["clue"] == kid and e["candidate"] not in keep and e.get("why") in (why, f"{why} doesn't point here")
    n = sum(1 for e in b["evidence"] if stale(e))
    b["evidence"] = [e for e in b["evidence"] if not stale(e)]
    return n


def cmd_apply(args, p: Path) -> str:
    """Look a value up and add the evidence. Returns the lookup status (ok, not_applicable, unsupported, error, none)."""
    b = _load(p)
    if not args.lr > 1:
        sys.exit(f"--lr {args.lr:g}: a lookup's likelihood ratio for the places it names must be > 1 (the others get 1/lr). Nothing recorded.")
    if args.clue and args.clue not in b["clues"]:
        sys.exit(f"No clue {args.clue}; run `board.py clue` first, or leave --clue out to record the lookup as a new read clue")
    cl = HERE / "clues.py"
    country = args.country or b.get("country")
    # The country context only narrows region-pack lookups. Global kinds read --country as an observation target
    # (driving-side --country X = "which side does X drive on"), so passing the context there would overwrite the value.
    is_global = args.kind in GLOBAL_KINDS
    cmd = [*RUN, str(cl), "lookup", args.kind, args.value, "--json"] + (["--country", country] if country and not is_global else [])
    r = _run(cmd)
    if r.returncode != 0:
        sys.exit(f"clues.py failed: {(r.stderr or r.stdout).strip()[-400:]}")
    try:
        d = json.loads(r.stdout[r.stdout.index("{"):])
    except Exception:  # noqa: BLE001
        sys.exit(f"clues.py output isn't JSON: {r.stdout[:300]}")
    matches = d.get("matches") or []
    kid = args.clue
    text = f"{args.kind} {args.value}"
    why_of = f"lookup {args.kind}={args.value}"
    if not kid:
        # Re-running the same lookup is the same clue: a second clue would multiply its likelihood ratio in again
        kid = next((k for k, c in b["clues"].items() if c.get("text") == text and c.get("kind") == args.kind
                    and c.get("status") == "read"), None)
        if kid:
            print(f"Reusing clue {kid} ({text}): the same lookup counts once. A second, independent sighting is a new clue: `board.py clue` first, then `apply --clue`.")
            if args.file and not b["clues"][kid].get("file"):
                b["clues"][kid]["file"] = args.file
    if not kid:
        kid = f"K{len(b['clues']) + 1}"
        b["clues"][kid] = {"text": text, "kind": args.kind, "status": "read",
                           "file": args.file or "", "source": d.get("source", ""), "used": False}
    if not matches:
        what = {"unsupported": "Lookup not supported",
                "not_applicable": "Value doesn't fit the table's format",
                "error": "Lookup error"}.get(d.get("status"), "Lookup returned nothing")
        stale = _drop_lookup_evidence(b, kid, why_of, set())
        print(f"{what}: {d.get('note', '')}. Clue {kid} recorded, no evidence added."
              + (f" Removed {stale} earlier pieces of evidence of this lookup." if stale else ""))
        _save(p, b)
        return d.get("status") or "none"
    # Hard rule 9: the clue's status caps the ratio, also when apply scores an observed or inferred clue given with --clue
    cap = LR_CAP.get(_weakest(b, kid)[0], 50.0)
    lr = min(args.lr, cap)
    if lr < args.lr:
        print(f"Clue {kid} is \"{b['clues'][kid]['status']}\": likelihood ratio clamped {args.lr:g}→{lr:g} (others 1/{lr:g}).")
    touched: dict[tuple[str, str], None] = {}
    why = why_of
    had_countries = any(c["level"] == "country" for c in b["candidates"].values())

    def hit(lv: str, cname: str) -> None:
        lv = b["candidates"][cname]["level"]   # an existing candidate keeps its level (children may have recorded a prefecture as district)
        if (lv, cname) in touched:   # one piece of evidence per place, however many table rows name it
            return
        touched[(lv, cname)] = None
        _put_evidence(b, {"clue": kid, "candidate": cname, "lr": lr,
                          "why": why, "file": args.file or "", "cmd": f"clues.py lookup {args.kind} {args.value}"})

    for m in matches:
        code = m.get("country_code")
        if not code:   # global tables: country level only
            if m.get("country"):
                # by ISO code first: a hand-added "España" is the table's "Spain", not a second candidate next to it
                import patterns
                iso = patterns.country_code(m["country"]) or (regions.resolve(m["country"]) or {}).get("code")
                hit("country", (_country_cand(b, iso) if iso else None)
                    or _ensure(b, "country", m["country"], None, iso, None, f"from lookup {args.kind}"))
            continue
        ck = _country_key(b, m) or _country_cand(b, code)
        if not ck and had_countries:
            # countries are being compared: the match's country joins them, so its admin rows sit under it in the
            # coarse-to-fine ranking instead of competing as orphans with the leading country's rows
            ck = _ensure(b, "country", m.get("country") or code, None, code, None, f"from lookup {args.kind}")
        if ck:   # only when countries are already being compared; a single-country board isn't given a country row
            hit("country", ck)
        parent = None
        for lv in ("admin1", "admin2", "city", "district"):
            name = m.get(lv)
            if not name:
                continue
            hit(lv, _ensure(b, lv, name, parent, code, regions.cid(code, m, upto=lv), f"from lookup {args.kind}"))
            parent = name
    # Finest place each match names: candidates inside it (a district of a pointed-to city) aren't "elsewhere"
    leaves = {_norm(next((m[lv] for lv in ("district", "city", "admin2", "admin1", "country") if m.get(lv)), "")) for m in matches}
    # Other non-excluded candidates at the same level: against, but not excluded (lookups have exceptions too: out-of-town vehicles,
    # headquarters phone numbers). Only candidates the lookup could have pointed to: a country whose pack has no such table
    # (or isn't installed) was never consulted, so "not pointed to" says nothing about it.
    searched = set(d.get("searched") or [])
    ctx = (regions.resolve(country) or {}).get("code") if country else None

    def covered(k: str, c: dict) -> bool:
        if is_global:
            return True
        code = c.get("country")
        if c["level"] == "country":
            # A country row is its own country: the context mustn't stand in for one we can't identify (India with no pack)
            code = code or (regions.resolve(k.split(" (")[0]) or {}).get("code")
            return code in searched
        if code or ctx:
            return (code or ctx) in searched
        # Hand-added candidate of unknown country: covered if a searched pack's admin table knows the name
        return any(pk["code"] in searched for pk, _ in regions.admin_find(k.split(" (")[0]))

    against: set[str] = set()
    for lv in {lv for lv, _ in touched}:
        for k, c in b["candidates"].items():
            if c["level"] == lv and (lv, k) not in touched and c.get("status") != "excluded" and _norm(c.get("parent") or "") not in leaves \
                    and covered(k, c):
                _put_evidence(b, {"clue": kid, "candidate": k, "lr": 1 / lr,
                                  "why": f"lookup {args.kind}={args.value} doesn't point here", "file": "", "cmd": ""})
                against.add(k)
    # Re-applying the same lookup (after `country`, or with a newer table) replaces its evidence: places it named last
    # time and no longer names keep no ratio from it
    _drop_lookup_evidence(b, kid, why_of, {k for _, k in touched} | against)
    b["clues"][kid]["used"] = True
    _log(b, f"apply {args.kind}={args.value} → {[n for _, n in touched]}")
    _save(p, b)
    countries = sorted({m.get("country_code") for m in matches if m.get("country_code")})
    print(f"{kid}: {args.kind}={args.value} → {', '.join(n for _, n in sorted(touched))} (likelihood ratio {lr:g}; others at the same level 1/{lr:g}, not excluded)"
          + (f"\n  Matches in several countries ({', '.join(countries)}): all kept as hypotheses. If the country is known, `board.py country <cc>` and re-apply." if len(countries) > 1 else ""))
    if d.get("note") and len(countries) <= 1:
        print(f"  Note: {d['note'][:300]}")
    return "ok"


def _cand_code(k: str, c: dict) -> str | None:
    """ISO code of a country-level candidate: stored code, English name or alias, or a region pack's names."""
    import patterns
    name = k.split(" (")[0]
    return c.get("country") or patterns.country_code(name) or (regions.resolve(name) or {}).get("code")


def _country_cand(b: dict, code: str) -> str | None:
    """Existing country-level candidate for an ISO code."""
    for k, c in b["candidates"].items():
        if c["level"] == "country" and _cand_code(k, c) == code:
            return k
    return None


def cmd_pattern(args, p: Path) -> None:
    """Observed visual patterns (patterns.py) → one observed clue each + country-level evidence. Observed caps the ratio at 5:
    patterns rank countries, they never exclude one. Patterns of one category (bollards, scripts…) look at related things,
    so their combined ratio per country is capped at 5 as well. Re-running a pattern updates its clue instead of adding one."""
    import patterns
    b = _load(p)
    ctx = ((regions.resolve(b["country"]) or {}).get("code") or patterns.country_code(b["country"])) if b.get("country") else None
    cap = LR_CAP["observed"]
    pts = [patterns.get(pid) for pid in dict.fromkeys(args.ids)]
    if len(pts) < len(args.ids):
        print("Repeated ids counted once: one observation is one piece of evidence.")
    # Pass 1: narrow patterns create their country candidates (listed and 'also'), so broad patterns given in the same call score them too
    for pt in pts:
        if len(pt["countries"]) + len(pt["also"]) <= args.add_max:
            for code in pt["countries"] + pt["also"]:
                if not _country_cand(b, code):
                    _ensure(b, "country", patterns.country_name(code), None, code, None, f"from pattern {pt['id']}")
    for pt in pts:
        pid = pt["id"]
        kid = next((k for k, c in b["clues"].items() if c.get("kind") == "pattern" and c["text"].startswith(f"pattern {pid}:")), None)
        if kid:
            if args.file:
                b["clues"][kid]["file"] = args.file
        else:
            kid = f"K{len(b['clues']) + 1}"
            b["clues"][kid] = {"text": f"pattern {pid}: {pt['name']}", "kind": "pattern", "status": "observed",
                               "file": args.file or "", "source": args.source or "", "used": False}
        listed, also = pt["countries"], pt["also"]
        open_c = {k: _cand_code(k, c) for k, c in b["candidates"].items() if c["level"] == "country" and c.get("status") != "excluded"}
        universe = {code for code in open_c.values() if code and code not in listed + also}
        # Other patterns of this category already on the board, per candidate: their product counts against the category cap
        same_cat = {k for k, c in b["clues"].items() if k != kid and c.get("kind") == "pattern"
                    and (patterns.get_or_none(c["text"].split(":")[0][len("pattern "):]) or {}).get("category") == pt["category"]}
        if pt["category"] == "script":
            # intake's writing-system and letter clues (ingest) are the same observation of the writing: one cap for all
            same_cat |= {k for k, c in b["clues"].items() if k != kid and c.get("kind") in INGEST_SCRIPT_KINDS}
        touched = []
        for code, lr in patterns.weights(pt, universe, args.official).items():
            k = _country_cand(b, code)
            if not k or b["candidates"][k].get("status") == "excluded":
                continue
            prior = math.prod(e["lr"] for e in b["evidence"] if e["candidate"] == k and e["clue"] in same_cat)
            lr = min(max(lr, 1 / cap), cap)
            lr = min(max(lr * prior, 1 / cap), cap) / prior
            _put_evidence(b, {"clue": kid, "candidate": k, "lr": round(lr, 3), "why": f"pattern {pid} ({pt['strength']})",
                              "file": args.file or b["clues"][kid]["file"], "cmd": f"board.py pattern {pid}"})
            touched.append(f"{k} ×{lr:.2g}")
        if touched:
            b["clues"][kid]["used"] = True
        _log(b, f"pattern {pid} → {touched}")
        print(f"{kid}: {pid} [{pt['strength']}] → {', '.join(touched) or 'no country candidates touched'}")
        if pt.get("closed") and not patterns.closed(pt, args.official):
            print("  Scored as an open list: other countries were not down-weighted. If the writing is on official/public signs or "
                  f"repeated across the scene, re-run with --official (the clue {kid} is updated).")
        if not touched and len(listed) + len(also) > args.add_max:
            print(f"  {len(listed) + len(also)} countries listed (more than --add-max {args.add_max}): none added. Put the country candidates on the board first "
                  f"(`patterns.py match <ids>` ranks them) and re-run: the clue {kid} is updated, not duplicated. Or pass --add-max {len(listed) + len(also)}.")
        conflict = ctx in pt["against"] if not (listed or also) else (ctx in pt["against"] or ctx not in listed + also)
        if ctx and conflict:
            print(f"  Warning: the board's country is {ctx}, which this pattern "
                  + ("argues against" if ctx in pt["against"] else "doesn't list" + (" (closed list)" if pt.get("closed") else ""))
                  + ". Recheck the pattern or the country.")
        if pt.get("within"):
            print(f"  Within the country: {pt['within']}")
        print(f"  Counterexamples: {pt['counterexamples']}")
    _save(p, b)


_ISO_NAMES: dict | None = None


def _iso_names() -> dict:
    """ISO alpha-2 → [English names], from data/country_names.json."""
    global _ISO_NAMES
    if _ISO_NAMES is None:
        try:
            _ISO_NAMES = json.loads((HERE.parent / "data" / "country_names.json").read_text(encoding="utf-8")).get("iso3166") or {}
        except Exception:  # noqa: BLE001
            _ISO_NAMES = {}
    return _ISO_NAMES


def _iso_of(b: dict, key: str) -> str | None:
    """ISO code of a country-level candidate: its recorded code, a region pack, or its English name."""
    c = b["candidates"][key]
    code = c.get("country")
    if code and len(code) == 2:
        return code.upper()
    name = key.split(" (")[0]
    pk = regions.resolve(name)
    if pk:
        return pk["code"].upper()
    low = name.lower()
    for cc, names in _iso_names().items():
        if any(n.lower() == low for n in names):
            return cc
    return None


def _script_pattern_clues(b: dict) -> set[str]:
    """Clues of `board.py pattern` in the script category (Thai script, Turkish letters…)."""
    import patterns
    return {k for k, c in b["clues"].items() if c.get("kind") == "pattern"
            and (patterns.get_or_none(c["text"].split(":")[0][len("pattern "):]) or {}).get("category") == "script"}


def _country_set_evidence(b: dict, kid: str, countries: list[str], lr: float, why: str, add_max: int, closed: bool = False,
                          cap_with: set[str] | None = None) -> list[str]:
    """A clue that points to a set of countries: lr for country candidates in the set; 1/lr for the others only when the clue
    marks the hint closed (a predominant writing system, the 〒 mark: outside the list it really argues against), never an
    exclusion. Lists of languages and domains cross borders or leave countries out, so by default a hint only raises its list. With no country candidates yet and a set of at most
    add_max countries, the set becomes the country candidates."""
    want = {c.upper() for c in countries}
    rows = [k for k, c in b["candidates"].items() if c["level"] == "country" and c.get("status") != "excluded"]
    if not rows and len(want) <= add_max:
        names = _iso_names()
        for cc in sorted(want):
            rows.append(_ensure(b, "country", (names.get(cc) or [cc])[0], None, cc, None, f"from {why}"))
    touched = []
    for k in rows:
        iso = _iso_of(b, k)
        if not iso:
            continue
        inside = iso in want
        if not inside and not closed:
            continue
        x = lr if inside else 1 / lr
        if cap_with:
            # the same observation already scored by script patterns: together they stay within the observed cap
            cap = LR_CAP["observed"]
            prior = math.prod(e["lr"] for e in b["evidence"] if e["candidate"] == k and e["clue"] in cap_with)
            x = round(min(max(x * prior, 1 / cap), cap) / prior, 3)
        _put_evidence(b, {"clue": kid, "candidate": k, "lr": x,
                          "why": why if inside else f"{why}: not one of them", "file": "", "cmd": "board.py ingest"})
        touched.append(f"{k}:{x:.2g}")
    return touched


def cmd_ingest(args, p: Path) -> None:
    """Record the clues of an intake.json; apply calling-code lookups and country hints. Recording a clue and applying its
    evidence are tracked apart: a clue already on the board (same kind and value) is not recorded again, and an action already
    applied is not applied again, but an action still pending (after --clues-only, or a lookup that failed) runs on the next
    ingest. So re-running intake and ingest never counts evidence twice and never loses it."""
    src = Path(args.intake)
    if src.is_dir():
        src = src / "intake.json"
    if not src.exists():
        sys.exit(f"No {src}: run intake.py first")
    data = json.loads(src.read_text(encoding="utf-8"))
    clues = data.get("clues")
    if clues is None:
        sys.exit(f"{src} has no clues list: it was written by an older intake.py; run intake.py again")
    if not clues:
        print(f"No clues in {src}: every clue has to come from looking at the image")
        return
    b = _load(p)
    done = b.setdefault("ingested", {})          # kind|value → clue id: the clue is on the board
    if "ingest_applied" not in b:
        # boards from before actions were tracked: a clue with evidence had its actions applied then
        with_ev = {e["clue"] for e in b.get("evidence", [])}
        b["ingest_applied"] = {k: ["lookup", "countries"] for k in done.values() if k in with_ev}
    applied_ok = b["ingest_applied"]             # clue id → actions applied ("lookup", "countries")
    this_run: set = set()
    mapping: dict = {}
    lookups, sets, hints, follow, resumed = [], [], [], [], []
    n_place, skipped = 0, 0
    for c in clues:
        status = c.get("status") if c.get("status") in STATUS else "inferred"
        if c.get("kind") == "place-name":
            n_place += 1
            if n_place > args.max_text:
                continue
        ident = f"{c.get('kind')}|{c.get('value')}"
        if ident in this_run:                     # the same clue twice in one intake (two engines, two lines): once
            continue
        this_run.add(ident)
        kid = done.get(ident)
        new = not (kid and kid in b["clues"])
        if not new and LR_CAP[status] > LR_CAP.get(b["clues"][kid].get("status"), 3.0):
            b["clues"][kid]["status"] = status    # a later intake read it better (a second OCR reader agreed)
        if new:
            kid = f"K{len(b['clues']) + 1}"
            while kid in b["clues"]:
                kid = f"K{int(kid[1:]) + 1}"
        have = set(applied_ok.get(kid, []))
        pend_lookup = pend_set = None
        lk = c.get("lookup")
        if lk and "lookup" not in have:
            if status == "read" and c.get("corroborated"):
                pend_lookup = (kid, lk)
            elif status == "read" and new:
                # one OCR reader (or several passes of it) is not an independent check: a person confirms it first
                follow.append(f"{kid}: read by one OCR reader only: zoom in, and if it really says {lk['value']}, "
                              f"`board.py apply --kind {lk['kind']} --value {lk['value']} --clue {kid}`")
        if c.get("countries") and c.get("lr") and "countries" not in have:
            pend_set = (kid, c, status)
        if args.clues_only:
            pend_lookup = pend_set = None
        if not new:
            if pend_lookup or pend_set:
                resumed.append(kid)
            else:
                skipped += 1
                continue
        else:
            b["clues"][kid] = {"text": c.get("text") or str(c.get("value")), "kind": _clue_kind(c.get("kind") or "text"), "status": status,
                               "file": c.get("file") or "", "source": f"intake {c.get('id', '')}: {c.get('source', '')}".strip(), "used": False}
            mapping[c.get("id") or kid] = kid
            done[ident] = kid
            if c.get("at"):
                b["clues"][kid]["at"] = c["at"]
        if pend_lookup:
            lookups.append(pend_lookup)
        if pend_set:
            sets.append(pend_set)
        if not new:
            continue
        kind = c.get("kind")
        if kind in ("exif-gps", "drone") and c.get("at"):
            lat, lon = c["at"]
            follow.append(f"{kid}: metadata position {lat},{lon} → check it against the image first; to test it, `board.py add \"EXIF point\" --level point --bbox "
                          f"{','.join(map(str, _bbox_around(lat, lon, 300)))}` under the area that contains it, and compare street view there")
        elif kind == "place-name":
            follow.append(f"{kid}: `poi.py \"{c.get('value')}\"` (list every same-name place, then `board.py add --from`)")
        elif kind in ("revimg-place", "revimg-city"):
            follow.append(f"{kid}: `poi.py \"{c.get('value')}\"` for coordinates; image-search tags are a lead, not evidence")
        elif kind == "phone-local":
            follow.append(f"{kid}: once the country is known, `board.py apply --kind area-code --value <prefix> --clue {kid}`")
        elif kind == "ai-generated":
            follow.append(f"{kid}: AI-generation markers: tell the user before spending effort on a place that may not exist")
        elif kind == "sun":
            follow.append(f"{kid}: compare the shadows in the photo with {c.get('text')}; a match or mismatch is a computed result on the metadata")
    if not mapping and not resumed:
        print(f"Nothing new in {src}: its {skipped} clues are already on the board")
        return
    _log(b, f"ingest {src} → {len(mapping)} clues" + (f", {len(resumed)} pending actions" if resumed else ""))
    _save(p, b)

    def mark(kid: str, action: str) -> None:
        bb = _load(p)
        acts = bb.setdefault("ingest_applied", {}).setdefault(kid, [])
        if action not in acts:
            acts.append(action)
        _save(p, bb)

    # Lookups first (they name places and can create the country candidates), then country hints, strongest first,
    # so a hint read from text can create the candidates that weaker hints (UTC offset, image-search tags) then weigh.
    # Each action is marked applied only once it has run, so a failure is retried on the next ingest.
    for kid, lk in lookups:
        ns = argparse.Namespace(kind=lk["kind"], value=lk["value"], country=None, clue=kid, file=_load(p)["clues"][kid]["file"], lr=args.lr)
        try:
            res = cmd_apply(ns, p)
        except SystemExit as e:
            res, why = "error", str(e)
        else:
            why = "lookup error"
        if res == "error":
            print(f"{kid}: lookup {lk['kind']} {lk['value']} failed: {why} (it runs again on the next ingest)")
            continue
        mark(kid, "lookup")
    if sets:
        b = _load(p)
        rank = {"read": 0, "computed": 0, "observed": 1, "inferred": 2}
        for kid, c, status in sorted(sets, key=lambda t: (rank[t[2]], len(t[1]["countries"]))):
            lr = min(max(float(c["lr"]), 1.0), LR_CAP[status])
            if lr <= 1:
                b.setdefault("ingest_applied", {}).setdefault(kid, []).append("countries")
                continue
            # Only strong kinds read cleanly (a predominant writing system, country-code domain, postal mark) may create the
            # country candidates; only closed hints lower the countries outside their list
            seed = 3 if status in ("read", "computed") and c.get("seed") else 0
            cap_with = _script_pattern_clues(b) if c.get("kind") in INGEST_SCRIPT_KINDS else None
            t = _country_set_evidence(b, kid, c["countries"], lr, f"{c.get('kind')} {c.get('value')}", seed, closed=bool(c.get("closed")),
                                      cap_with=cap_with)
            if t:
                b["clues"][kid]["used"] = True
                hints.append(f"{kid} {c.get('kind')} {c.get('value')} → {', '.join(t[:8])}{' …' if len(t) > 8 else ''}")
            # with no country candidate to weigh yet, the hint stays pending and applies once there are some
            if t or any(x["level"] == "country" for x in b["candidates"].values()):
                b.setdefault("ingest_applied", {}).setdefault(kid, []).append("countries")
        _save(p, b)
    if mapping:
        print(f"Ingested {len(mapping)} clues from {src}: {', '.join(f'{v}={k}' for k, v in list(mapping.items())[:30])}"
              + (f" ({skipped} already on the board, skipped)" if skipped else ""))
    if resumed:
        print(f"Ran the pending actions of {len(resumed)} clues already on the board: {', '.join(resumed[:20])}")
    if args.clues_only:
        print("Recorded only (--clues-only): run `board.py ingest` again to apply the lookups and country hints")
    for h in hints:
        print(f"  country hint: {h}")
    if follow:
        print("Follow-ups (not automatic):")
        for f in follow[:20]:
            print(f"  - {f}")


def cmd_log(args, p: Path) -> None:
    b = _load(p)
    print("\n".join(b.get("log", [])[-args.n:]))
    print(f"\n{len(b['clues'])} clues, {len(b['evidence'])} pieces of evidence, {len(b['candidates'])} candidates")


def _neg_coords(argv: list[str]) -> list[str]:
    """argparse reads a value like -33.9,151.1,-33.8,151.3 as an option name and stops with "expected one argument", so
    --bbox, --covers and scan-bbox failed for every place south of the equator (or a bbox written west-first).
    A leading space makes it a plain value; float() and _parse_covers ignore it."""
    return [" " + a if re.match(r"^-\d[\d.]*([,:]\s*-?[\d.]+)+$", a) else a for a in argv]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board", type=Path, default=Path("board.json"))
    sub = ap.add_subparsers(dest="cmd", required=True)

    def rank_opts(sp):
        sp.add_argument("--prior-by", choices=["none", "area"], default="none", help="prior: uniform (default) or by bbox area. There is no by-population option")
        sp.add_argument("--zoom", type=int, default=16, help="scan pages are computed at this zoom (sports field overview z16, factories z16, buildings z17)")
        sp.add_argument("--cell", type=int, default=320)
        sp.add_argument("--cols", type=int, default=5)

    i = sub.add_parser("init")
    i.add_argument("--photo", required=True)
    i.add_argument("--case")
    i.add_argument("--force", action="store_true")
    i.add_argument("--country", help="country context when it's already known (code or name): region-pack lookups use only that pack")

    co = sub.add_parser("country", help="set the country context (code or name; 'none' clears it)")
    co.add_argument("code")

    a = sub.add_parser("add")
    a.add_argument("names", nargs="*")
    a.add_argument("--from", dest="from_", help="bulk import: JSON from poi.py --out / gazetteer.py --out, or GeoJSON from osm.py geom")
    a.add_argument("--radius", type=float, default=500, help="when --from has only point coordinates, the candidate extent is this many meters around the point (default 500)")
    a.add_argument("--level", required=True, help=f"{'/'.join(LEVELS)}")
    a.add_argument("--parent")
    a.add_argument("--bbox", help="s,w,n,e")
    a.add_argument("--prior", type=float, default=1.0)
    a.add_argument("--note")

    ch = sub.add_parser("children", help="list every subordinate admin area with gazetteer.py and add them as candidates")
    ch.add_argument("parent")
    ch.add_argument("--level", type=int, help="OSM admin_level (automatic if omitted)")
    ch.add_argument("--within")
    ch.add_argument("--as-level", help=f"level to record the candidates as: {'/'.join(LEVELS)}. Automatic if omitted: parent is a country → admin1, "
                                        "parent already on the candidate board → its next level, otherwise district")
    ch.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)

    provenance = sub.add_parser("provenance", help="audit SHA-256, changed files and shared clue origins")
    provenance.add_argument("--json", action="store_true", help="print the audit as JSON")
    c = sub.add_parser("clue")
    c.add_argument("--origin", help="stable identifier of one fact, shared across derived clues and different crops")
    c.add_argument("text")
    c.add_argument("--kind", required=True, help="plate/area-code/text/search-miss/search-failed/livery/terrain/sun/infra/vegetation/network/municipal/ip/hint/pattern/…; infrastructure is an alias for infra")
    c.add_argument("--status", required=True, help="/".join(STATUS))
    c.add_argument("--file", help="zoomed image, script output")
    c.add_argument("--source", help="where in the image, who said it")
    c.add_argument("--group", help="correlation group: clues with the same cause (same climate, same builder, same sign) count once per candidate")
    c.add_argument("--depends", action="append", metavar="CLUE_ID",
                   help="earlier clue this one only means something together with; the weakest status caps the likelihood ratio and blocks exclude")
    c.add_argument("--resolves", action="append", metavar="CLUE_ID",
                   help="earlier clue actually tested by this computed result; repeatable, requires --status computed and an existing --file")

    e = sub.add_parser("evidence")
    e.add_argument("--clue", required=True)
    e.add_argument("--for", dest="for_", action="append", help="name:likelihood_ratio (>1), repeatable; name alone defaults to 3")
    e.add_argument("--against", action="append", help="name:likelihood_ratio (<1), repeatable; name alone defaults to 1/3")
    e.add_argument("--why")
    e.add_argument("--file")
    e.add_argument("--command", dest="command_", help="the command that produced this evidence")

    x = sub.add_parser("exclude")
    x.add_argument("name")
    x.add_argument("--clue", required=True)
    x.add_argument("--computed", required=True, help="computed file (must exist)")
    x.add_argument("--covers", help="where the evidence actually covers: 'lat,lon' or 'lat,lon:lat,lon'; required for district/area/road candidates")
    x.add_argument("--why")

    sb = sub.add_parser("scan-bbox")
    sb.add_argument("name")
    sb.add_argument("--bbox", required=True)

    u = sub.add_parser("urban")
    u.add_argument("name")
    u.add_argument("--within")
    u.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)

    f = sub.add_parser("falsify")
    f.add_argument("name")
    f.add_argument("--text", required=True)

    r = sub.add_parser("rank")
    rank_opts(r)
    r.add_argument("--limit", type=int, default=15)

    n = sub.add_parser("next")
    rank_opts(n)

    k = sub.add_parser("check")
    rank_opts(k)
    k.add_argument("--risk", action="append", help="persist an unresolved risk and block coordinates (repeatable)")
    k.add_argument("--evidence", help="evidence image path (default: evidence.jpg next to board.json)")

    rp = sub.add_parser("report")
    rank_opts(rp)
    rp.add_argument("--merge", help="merge into an existing result.json")

    ap_ = sub.add_parser("apply", help="lookup clues add candidates and evidence automatically (clues.py)")
    ap_.add_argument("--kind", required=True, help="calling-code/driving-side/territories, or a region-pack kind (plate, area-code, …: `regions.py list`)")
    ap_.add_argument("--country", help="restrict region-pack lookups to this country (default: the board's country, else every pack)")
    ap_.add_argument("--value", required=True)
    ap_.add_argument("--clue", help="id of an already recorded clue; if omitted, a new read clue is created")
    ap_.add_argument("--file", help="zoomed image the text was read from")
    ap_.add_argument("--lr", type=float, default=20.0)

    mv = sub.add_parser("move", help="put a candidate under another candidate (e.g. a point under its road); evidence stays with it")
    mv.add_argument("name")
    mv.add_argument("--parent", required=True)

    pt_ = sub.add_parser("pattern", help="observed visual patterns (patterns.py: scripts, plates, bollards, signs, poles…) → clues + country evidence")
    pt_.add_argument("ids", nargs="+", help="pattern ids from `patterns.py checklist` / `search`")
    pt_.add_argument("--file", help="zoomed crop showing the pattern")
    pt_.add_argument("--source", help="where in the image")
    pt_.add_argument("--add-max", type=int, default=8, help="add missing country candidates (listed and 'also') only when the pattern names at most this many (default 8)")
    pt_.add_argument("--official", action="store_true", help="the writing is on official/public signage or repeated across the scene: script patterns' closed lists down-weight other countries")

    ig = sub.add_parser("ingest", help="record the clues intake.py found (intake.json) and apply calling-code lookups and country hints")
    ig.add_argument("intake", help="intake.json, or the intake output folder")
    ig.add_argument("--clues-only", action="store_true", help="only record the clues, add no evidence")
    ig.add_argument("--lr", type=float, default=10.0, help="likelihood ratio for calling-code lookups from text read (default 10)")
    ig.add_argument("--max-text", type=int, default=8, help="at most this many place-name clues from OCR")

    lg = sub.add_parser("log")
    lg.add_argument("-n", type=int, default=40)

    args = ap.parse_args(_neg_coords(sys.argv[1:]))
    p = args.board
    fn = {"init": cmd_init, "add": cmd_add, "children": cmd_children, "clue": cmd_clue, "provenance": cmd_provenance, "evidence": cmd_evidence,
          "exclude": cmd_exclude, "scan-bbox": cmd_scan_bbox, "urban": cmd_urban, "falsify": cmd_falsify,
          "rank": cmd_rank, "next": cmd_next, "check": cmd_check, "report": cmd_report, "apply": cmd_apply, "log": cmd_log,
          "country": cmd_country, "move": cmd_move, "pattern": cmd_pattern, "ingest": cmd_ingest}
    fn[args.cmd](args, p)


if __name__ == "__main__":
    # Chinese Windows outputs GBK by default: it crashes on m², ñ, and Chinese text the agent reads comes out garbled
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
