#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Build a blind geolocation benchmark from Street View renders, with the answer key kept OUTSIDE the repo.

No place or region list lives in this file. By default every test starts from a uniformly random point on land anywhere in
latitudes WORLD (area-weighted; land = DEM elevation above sea level), snapped to the nearest Street View panorama within
--world-snap km, so the sample follows the coverage layer and nothing a solver could read here narrows it down. --regions <JSON
kept outside the repo> samples your own boxes instead. Then, per kind:
  narrow    a random village/town node from OpenStreetMap near that panorama (or in a random sub-box of a --regions box), then a
            panorama within --max-snap m of a point near its centre; the render must look like a closed street (walls on both
            sides, a strip of sky)
  city      the same with city/town nodes and a wider offset; the render must show built frontage, not mostly trees
  mountain  a panorama whose DEM relief within ~2.5 km is >= --min-relief m; the render must show an open, uneven skyline and the
            DEM terrain must rise >= --min-horizon degrees (mean over the view) in the direction it looks
  rural     (opt-in, --kinds rural) the panorama nearest the random land point itself (a road) or, half of the draws, one near a
            random village/hamlet node around it; OSM must show no city/town node within 3 km and at most RURAL_MAX_BUILDINGS
            buildings within 150 m; the render must show open sky and ground, not a walled street
Narrow renders must also have OpenStreetMap buildings within 18 m on both sides of the view.
Rejected: renders that fail the class check, panoramas already used, near-duplicate images (dHash), tests closer than
--min-gap-km to another, output files that carry metadata, and a --key inside the repository. The seed, the regions used and
every chosen place are written only to the key. Needs network. Example:

  python3 tools/make_blind_benchmark.py --per-kind 4 --seed 53 --out casos/opus5/bench --key /tmp/opus5_key.json
  # solve casos/opus5/bench/<id>.jpg with the skill, then:
  python3 tools/make_blind_benchmark.py --grade casos/opus5/answers.json --key /tmp/opus5_key.json

Answers file: {"<id>": {"lat": 41.0, "lon": -2.6, "radius_m": 50, "confidence": "alta|media|baja"}}; ids with no answer count as
"unlocated". Temporary renders and caches go next to the key (<key>_work/, deleted at the end), never into --out.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

SK = Path(__file__).resolve().parent.parent / "skills" / "orbis-terrae" / "scripts"
REPO = Path(__file__).resolve().parent.parent

# Latitudes sampled when no --regions file is given: the whole inhabited world (no Street View south of Tierra del Fuego or
# north of Svalbard). Not a list of places.
WORLD = (-56, 72)
KINDS = ("narrow", "city", "mountain", "rural")
DEFAULT_KINDS = ("narrow", "city", "mountain")   # rural is opt-in (--kinds rural): earlier commands build the same sample
RURAL_MAX_BUILDINGS = 60                         # OSM buildings within 150 m: more is a town street, not a hamlet or a road
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
UA = "orbis-terrae benchmark (+https://github.com/Oldcircle/orbis-terrae)"
DEM = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"


def run(*a, cwd=None):
    return subprocess.run(["uv", "run", str(SK / a[0]), *a[1:]], capture_output=True, text=True, cwd=cwd)


def near(lat, lon, work, radii=(60, 150, 400)):
    for r in radii:
        p = run("gsv.py", "near", f"{lat},{lon}", "--radius", str(r), cwd=work)
        if p.returncode == 0 and p.stdout.strip().startswith("{"):
            return json.loads(p.stdout)
    return None


def render(pid, heading, path, work, w=1600, h=1200, pitch=0, fov=80):
    p = run("gsv.py", "render", pid, "--heading", str(heading), "--pitch", str(pitch), "--fov", str(fov), "--width", str(w), "--height", str(h),
            "--out", str(Path(path).resolve()), cwd=work)
    return p.returncode == 0 and Path(path).exists()


def overpass(ql, timeout=30):
    """Overpass reply as a dict, trying each public endpoint once, the last one that answered first (one busy server answering
    504 after a minute made every draw cost a minute); None when all fail."""
    for ep in list(OVERPASS):
        try:
            req = urllib.request.Request(ep, data=urllib.parse.urlencode({"data": ql}).encode(), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                j = json.loads(r.read().decode("utf-8"))
            OVERPASS.remove(ep)
            OVERPASS.insert(0, ep)
            return j
        except Exception:   # noqa: BLE001 - any failure means "try the next endpoint"
            continue
    return None


_TILES: dict = {}


def dem(lat, lon, z):
    """(elevation array, pixel (x, y), metres per pixel) of the terrarium DEM tile holding the point; None when it can't be read."""
    n = 2 ** z
    fx = (lon + 180) / 360 * n
    fy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    k = (z, int(fx) % n, int(fy))
    if k not in _TILES:
        try:
            req = urllib.request.Request(DEM.format(z=z, x=k[1], y=k[2]), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                a = np.asarray(Image.open(BytesIO(r.read())).convert("RGB"), float)
        except Exception:   # noqa: BLE001
            return None
        if len(_TILES) > 64:
            _TILES.clear()
        _TILES[k] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    return _TILES[k], (int((fx % 1) * 256), int((fy % 1) * 256)), 40075016 * math.cos(math.radians(lat)) / (n * 256)


def relief(lat, lon, radius_m=2500, z=12):
    """Max minus min elevation (m) within radius_m of the point, from one terrarium DEM tile; None when the tile can't be read."""
    t = dem(lat, lon, z)
    if t is None:
        return None
    e, px, m_per_px = t
    k = max(1, int(radius_m / m_per_px))
    win = e[max(0, px[1] - k):px[1] + k + 1, max(0, px[0] - k):px[0] + k + 1]
    return float(win.max() - win.min()) if win.size and e[px[1], px[0]] > 0 else None   # sea level or below: not a mountain road


def on_land(lat, lon):
    """True when the DEM puts the point above sea level (coarse z7 tile, ~1 km pixels); False on sea or when the tile fails."""
    t = dem(lat, lon, 7)
    return t is not None and float(t[0][t[1][1], t[1][0]]) > 0


def horizon(lat, lon, heading, span=40, step=10, dmax=8000):
    """Mean DEM horizon elevation angle (deg) over heading +/- span: how much terrain rises above the camera in the view.
    The relief around a panorama says nothing about where the render looks (opus5: 5 of 8 'mountains' were orchards,
    greenhouses or flat roads); terrain that rises >= --min-horizon degrees in the frame does. None when the DEM fails."""
    def elev(la, lo):
        t = dem(la, lo, 12)
        return None if t is None else float(t[0][t[1][1], t[1][0]])
    e0 = elev(lat, lon)
    if e0 is None:
        return None
    out = []
    for h in range(int(heading - span), int(heading + span) + 1, step):
        best = -90.0
        for d in [*range(60, 1000, 60), *range(1000, dmax, 250)]:
            e = elev(lat + d * math.cos(math.radians(h)) / 110540, lon + d * math.sin(math.radians(h)) / (111320 * math.cos(math.radians(lat))))
            if e is not None:
                best = max(best, math.degrees(math.atan2(e - e0 - 2.5 - d * d / 12.74e6, d)))
        out.append(best)
    return sum(out) / len(out)


def walls(lat, lon, heading, r=18):
    """True when OpenStreetMap has buildings within r m on both sides of the view (left and right of the heading): what makes a
    street narrow. Pixel rules let through a tree, a field and a facade as 'narrow' (opus5: 6 of 7). None when Overpass fails."""
    j = overpass(f'[out:json][timeout:25];way["building"](around:{r},{lat},{lon});out geom;', timeout=30)
    if j is None:
        return None
    sides = set()
    for w in j.get("elements", []):
        for p in w.get("geometry", []):
            if dist_m((p["lat"], p["lon"]), (lat, lon)) > r:
                continue
            rel = (math.degrees(math.atan2((p["lon"] - lon) * math.cos(math.radians(lat)), p["lat"] - lat)) - heading) % 360
            sides |= {"R"} if 30 <= rel <= 150 else {"L"} if 210 <= rel <= 330 else set()
    return sides == {"L", "R"}


def settlement(lat, lon, town_m=3000, build_m=150):
    """{'towns': city/town nodes within town_m, 'buildings': OSM buildings within build_m} in one Overpass query; None when it
    fails. What tells a road or hamlet from the edge of a town: the world draw alone lands in suburbs too."""
    q = (f'[out:json][timeout:25];node["place"~"^(city|town)$"](around:{town_m},{lat},{lon});out count;'
         f'way["building"](around:{build_m},{lat},{lon});out count;')
    j = overpass(q, timeout=30)
    if j is None:
        return None
    counts = [int((e.get("tags") or {}).get("total", 0)) for e in j.get("elements", []) if e.get("type") == "count"]
    if len(counts) != 2:
        return None
    return {"towns": counts[0], "buildings": counts[1]}


def world_point(rng):
    """A uniformly random point (area-weighted) in the WORLD latitude band, any longitude."""
    s, n = (math.sin(math.radians(v)) for v in WORLD)
    return math.degrees(math.asin(rng.uniform(s, n))), rng.uniform(-180, 180)


def score(path, kind):
    g = np.asarray(Image.open(path).convert("L"), float)
    e = np.abs(np.diff(g, axis=0))[:, :-1] + np.abs(np.diff(g, axis=1))[:-1, :]
    if kind == "mountain":
        return e[int(0.12 * e.shape[0]):int(0.55 * e.shape[0])].mean() + 0.3 * e.mean()
    return e.mean()


def sky_depth(path):
    """Per column, the fraction of the image height that is sky counted from the top (bright or bluish, smooth pixels)."""
    a = np.asarray(Image.open(path).convert("RGB").resize((160, 120)), float) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    grad = np.zeros_like(mx)
    grad[1:-1, 1:-1] = np.abs(mx[2:, 1:-1] - mx[:-2, 1:-1]) + np.abs(mx[1:-1, 2:] - mx[1:-1, :-2])
    sky = (((mx > 0.62) & (sat < 0.25)) | ((b > r + 0.06) & (b >= g) & (mx > 0.45))) & (grad < 0.12)
    h = sky.shape[0]
    not_sky = ~sky
    first = np.where(not_sky.any(0), not_sky.argmax(0), h)
    return first / h


def green(path):
    """Per column, the fraction of non-sky pixels that are vegetation (green dominant, saturated)."""
    a = np.asarray(Image.open(path).convert("RGB").resize((160, 120)), float) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    veg = (g >= r) & (g > b + 0.02) & ((mx - mn) / np.maximum(mx, 1e-6) > 0.18)
    return veg.mean(0)


def looks_like(path, kind):
    """(ok, metrics): does the render show the requested class? Coarse on purpose; it removes the obvious misses
    (a 'street' that is a pinewood, a 'mountain' that is a wall)."""
    d, v = sky_depth(path), green(path)
    w = len(d)
    side = int(0.15 * w)
    left, right, mid = d[:side].mean(), d[-side:].mean(), d[int(0.3 * w):int(0.7 * w)].mean()
    m = {"sky": round(float(d.mean()), 3), "left": round(float(left), 3), "right": round(float(right), 3), "mid": round(float(mid), 3),
         "skyline_sd": round(float(d.std()), 3), "open_cols": round(float((d > 0.05).mean()), 3), "edges": round(float(score(path, kind)), 1),
         "green": round(float(v.mean()), 3), "green_sides": round(float(max(v[:side].mean(), v[-side:].mean())), 3)}
    if kind == "narrow":   # built walls (not trees) up to the top on both sides, a strip of sky between them
        ok = left < 0.12 and right < 0.12 and d.mean() < 0.3 and m["edges"] > 10 and m["green_sides"] < 0.35 and m["green"] < 0.3
    elif kind == "city":
        ok = d.mean() < 0.45 and (d < 0.3).mean() > 0.4 and m["edges"] > 10 and m["green"] < 0.3 and m["green_sides"] < 0.4
    elif kind == "rural":   # open sky over most of the width and ground below it; not a walled street
        ok = 0.12 < d.mean() < 0.7 and m["open_cols"] > 0.6 and not (left < 0.12 and right < 0.12 and d.mean() < 0.3)
    else:
        ok = 0.1 < d.mean() < 0.65 and m["open_cols"] > 0.7 and m["skyline_sd"] > 0.03
    return ok, m


def dhash(path):
    g = np.asarray(Image.open(path).convert("L").resize((9, 8)), float)
    return int("".join("1" if v else "0" for v in (g[:, 1:] > g[:, :-1]).ravel()), 2)


def dist_m(a, b):
    return math.hypot((a[0] - b[0]) * 110540, (a[1] - b[1]) * 111320 * math.cos(math.radians(a[0])))


def gc_km(a, b):
    """Great-circle distance in km. dist_m is a flat formula for metres around a panorama; graded errors span continents."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(min(1.0, h)))


def sub_box(rng, box, size=0.5):
    s, w, n, e = box
    la = rng.uniform(s, max(s, n - size))
    lo = rng.uniform(w, max(w, e - size))
    return la, lo, la + size, lo + size


_PLACES: dict = {}


def _offset(c, off, rng):
    b, d = rng.uniform(0, 2 * math.pi), rng.uniform(0, off)
    return c["lat"] + d * math.cos(b) / 110540, c["lon"] + d * math.sin(b) / (111320 * math.cos(math.radians(c["lat"])))


def world_seed(kind, rng, args, work):
    """World mode: random land point -> nearest panorama within --world-snap km -> (mountain) relief check, or (narrow/city) a
    random place node around that panorama. None when the draw found nothing."""
    # ~70% of points are sea (one DEM tile) and many land points have no coverage within --world-snap (one 0.3 s lookup):
    # neither costs a draw (opus6: 136 of 150 narrow draws died at sea, then 83 of 150 on land without coverage)
    j = None
    for _ in range(40):
        lat, lon = world_point(rng)
        if on_land(lat, lon):
            j = near(lat, lon, work, (getattr(args, "world_snap", 50.0) * 1000,))
            if j:
                break
    if not j:
        return _reject(kind, "seed: 40 points in a row at sea or without coverage")
    pl, po = j["wgs"]
    extra = {"world_draw": [round(lat, 3), round(lon, 3)]}
    if kind == "mountain":
        rel = relief(pl, po)
        if rel is None or rel < args.min_relief:
            return _reject(kind, "seed: relief below --min-relief at the panorama")
        return pl, po, "world", {**extra, "relief_m": round(rel)}
    if kind == "rural":
        st = settlement(pl, po)
        if st is None:
            return _reject(kind, "seed: settlement check failed (Overpass)")
        if st["towns"] or st["buildings"] > RURAL_MAX_BUILDINGS:
            return _reject(kind, "seed: a town around the panorama")
        if rng.random() >= 0.5:
            return pl, po, "world", {**extra, "rural_sub": "road", "buildings_150m": st["buildings"]}
        q = f'[out:json][timeout:60];node["place"~"^(village|hamlet)$"]({pl - 0.25},{po - 0.25},{pl + 0.25},{po + 0.25});out qt;'
        nodes = [x for x in (overpass(q, timeout=70) or {}).get("elements", []) if "lat" in x]
        if not nodes:
            return _reject(kind, "seed: no village/hamlet node near the panorama (or Overpass failed)")
        c = rng.choice(nodes)
        la, lo = _offset(c, 150, rng)
        st = settlement(la, lo)
        if st is None or st["towns"] or st["buildings"] > RURAL_MAX_BUILDINGS:
            return _reject(kind, "seed: the village is a town or its check failed")
        return la, lo, "world", {**extra, "rural_sub": "village", "osm_node": c.get("id"), "buildings_150m": st["buildings"]}
    places, half = ("village|town", 0.25) if kind == "narrow" else ("city|town", 0.75)
    q = f'[out:json][timeout:60];node["place"~"^({places})$"]({pl - half},{po - half},{pl + half},{po + half});out qt;'
    nodes = [x for x in (overpass(q, timeout=70) or {}).get("elements", []) if "lat" in x]
    if kind == "city":          # prefer cities; towns only where the area has none
        cities = [x for x in nodes if (x.get("tags") or {}).get("place") == "city"]
        nodes = cities or nodes
    if not nodes:
        return _reject(kind, "seed: no OSM place node near the panorama (or Overpass failed)")
    c = rng.choice(nodes)
    la, lo = _offset(c, 150 if kind == "narrow" else 600, rng)
    return la, lo, "world", {**extra, "osm_node": c.get("id")}


def seed_point(kind, rng, regions, args, work=None):
    """A random point to look for a panorama around, with the region it came from; None when the draw found nothing.
    regions None/empty: world mode (world_seed)."""
    if not regions:
        return world_seed(kind, rng, args, work)
    name = rng.choice(sorted(regions))
    if kind == "mountain":
        s, w, n, e = regions[name]
        lat, lon = rng.uniform(s, n), rng.uniform(w, e)
        rel = relief(lat, lon)
        return (lat, lon, name, {"relief_m": round(rel)}) if rel is not None and rel >= args.min_relief else None
    if (name, kind) not in _PLACES:          # one query per region and kind (a query per draw cost up to a minute each)
        places = "village|town" if kind == "narrow" else "city"
        s, w, n, e = sub_box(rng, regions[name], 2.0 if kind == "narrow" else 3.0)
        j = overpass(f'[out:json][timeout:90];node["place"~"^({places})$"]({s},{w},{n},{e});out skel qt;', timeout=100)
        if j is None:
            return None                         # service failure: not cached, retried on a later draw
        _PLACES[(name, kind)] = [x for x in j.get("elements", []) if "lat" in x]
    nodes = _PLACES[(name, kind)]
    if not nodes:
        return None
    c = rng.choice(nodes)
    lat, lon = _offset(c, 150 if kind == "narrow" else 600, rng)
    return lat, lon, name, {"osm_node": c.get("id")}


def around(lat, lon, work, radius=250, per=6):
    """Other panoramas within radius m of the point, from the coverage layer: (id, lat, lon). [] when the lookup fails."""
    try:
        sys.path.insert(0, str(SK))
        import gsv
        return [(pid, la, lo) for pid, la, lo, _ in gsv.panos_around(lat, lon, 0, radius, per + 1, 40, None, Path(work) / ".geo-cache" / "gsv")]
    except Exception:   # noqa: BLE001 - extra candidates are optional
        return []


def build(kind, rng, work, args, used):
    """One test of this kind, or None: seed point -> panorama(s) -> best heading that passes the class check.
    Closed streets are rare among random village panoramas, so a narrow draw also tries the panoramas around the village centre."""
    sp = seed_point(kind, rng, args.regions_map, args, work)
    if not sp:
        return None if not args.regions_map else _reject(kind, "seed: nothing in the region draw")
    lat, lon, region, extra = sp
    snap = 300.0 if kind == "rural" else args.max_snap        # a hamlet node is often off the road its panoramas are on
    j = near(lat, lon, work, (300, 1000, 2000) if kind == "mountain" else (60, snap))
    if not j:
        return _reject(kind, "no panorama near the seed")
    if kind != "mountain" and dist_m(j["wgs"], (lat, lon)) > snap:
        return _reject(kind, "panorama too far from the seed")
    ph = j.get("pano_heading") or 0
    cands = [(j["id"], j["wgs"], j.get("date"), (ph, ph + 180, ph + 90, ph + 270) if kind in ("narrow", "rural") else (0, 90, 180, 270, ph))]
    if kind == "narrow":
        cands += [(pid, [la, lo], None, (0, 90, 180, 270)) for pid, la, lo in around(lat, lon, work) if pid != j["id"]][:6]
    for pid, wgs, date, heads in cands:
        if pid in used["panos"] or any(dist_m(wgs, p) < args.min_gap_km * 1000 for p in used["points"]):
            continue
        best = None
        for i, hd in enumerate(heads):
            tmp = work / f"probe_{i}.jpg"                     # neutral names even inside the work folder
            if render(pid, hd % 360, tmp, work, 640, 480, 4 if kind == "mountain" else 0):
                ok, m = looks_like(tmp, kind)
                sc = score(tmp, kind)
                if ok and (best is None or sc > best[0]):
                    best = (sc, hd % 360, m)
        if best is not None and kind == "mountain":
            hz = horizon(wgs[0], wgs[1], best[1])
            if hz is None or hz < getattr(args, "min_horizon", 4.0):
                _reject(kind, "terrain too low in the view (DEM horizon)")
                continue
            best[2]["horizon_deg"] = round(hz, 1)
        if best is not None and kind == "narrow":
            w = walls(wgs[0], wgs[1], best[1])
            if not w:
                _reject(kind, "no OSM buildings on both sides" if w is False else "OSM buildings unknown (Overpass failed)")
                continue
        if best is None:
            _reject(kind, "pixel class check failed at every heading")
        if best is not None:
            return {"kind": kind, "region": region, "seed_point": [round(lat, 5), round(lon, 5)], **extra, "pano": pid, "wgs": wgs,
                    "date": date, "heading": best[1], "class_check": best[2]}
    return None


REJECTS: dict = {}


def _reject(kind, why):
    """Count why draws are dropped (printed per kind at the end): opus6 tanda 2 filled 1 of 2 narrow streets in 300 draws."""
    REJECTS.setdefault(kind, {}).setdefault(why, 0)
    REJECTS[kind][why] += 1
    return None


def leaks(out, key):
    """Problems that would reveal the answer from the output folder alone; [] when clean."""
    bad = []
    names = {str(v.get(f)) for v in key.values() for f in ("pano", "region", "osm_node") if len(str(v.get(f) or "")) >= 6}   # short ids occur in any binary
    for f in sorted(Path(out).iterdir()):
        if f.name not in {f"{t}.jpg" for t in key}:
            bad.append(f"unexpected file in --out: {f.name}")
            continue
        with Image.open(f) as im:
            meta = {k for k in im.info if k not in ("jfif", "jfif_version", "jfif_unit", "jfif_density", "dpi")}
            has_exif = bool(im.getexif())
        if meta or has_exif:
            bad.append(f"{f.name}: metadata {sorted(meta) or ['exif']}")
        raw = f.read_bytes()
        bad += [f"{f.name}: contains '{n}'" for n in names if n.encode() in raw]
    return bad


def _inside_repo(p):
    try:
        Path(p).resolve().relative_to(REPO)
        return True
    except ValueError:
        return False


def make(args):
    seed = getattr(args, "seed", 1)
    rng = random.Random(seed)
    random.seed(seed)
    for k, v in (("max_snap", 70.0), ("min_gap_km", 2.0), ("min_relief", 300.0), ("max_tries", 150), ("regions", None), ("world_snap", 50.0),
                 ("min_horizon", 4.0)):
        if not hasattr(args, k):
            setattr(args, k, v)
    if _inside_repo(args.key):
        sys.exit(f"--key {args.key} is inside the repository: keep the answer key outside it")
    if args.regions and _inside_repo(args.regions):
        sys.exit(f"--regions {args.regions} is inside the repository: a region list a solver can read is a leak; keep it outside")
    args.regions_map = json.loads(Path(args.regions).read_text()) if args.regions else None
    out, work = Path(args.out), Path(args.key).with_name(Path(args.key).stem + "_work")   # outside --out: work files carry answers
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    key, hashes, used = {}, [], {"panos": set(), "points": []}
    for k in (getattr(args, "avoid", None) or []):        # earlier keys: no test within --min-gap-km of one already solved
        prev = json.loads(Path(k).read_text())
        prev.pop("_meta", None)
        used["panos"] |= {v["pano"] for v in prev.values() if v.get("pano")}
        used["points"] += [v["wgs"] for v in prev.values() if v.get("wgs")]
    kinds = [k for k in (getattr(args, "kinds", None) or ",".join(DEFAULT_KINDS)).split(",") if k in KINDS]
    for kind in kinds:
        got = tries = 0
        while got < args.per_kind and tries < args.max_tries:
            tries += 1
            b = build(kind, rng, work, args, used)
            if not b:
                continue
            tid = f"t{len(key) + 1:02d}"
            f = out / f"{tid}.jpg"
            # many panoramas only render up to 1024 px wide: a failed 1600 render silently discarded every accepted draw
            if not any(render(b["pano"], b["heading"], f, work, w, h, 4 if kind == "mountain" else 0) for w, h in ((1600, 1200), (1024, 768))):
                print(f"{kind}: final render failed for an accepted draw", file=sys.stderr)
                continue
            Image.open(f).convert("RGB").save(f, quality=92)          # no metadata at all
            h = dhash(f)
            if any(bin(h ^ o).count("1") <= 6 for o in hashes):
                f.unlink()
                continue
            hashes.append(h)
            used["panos"].add(b["pano"])
            used["points"].append(b["wgs"])
            key[tid] = {**b, "tries": tries}
            got += 1
        print(f"{kind}: {got}/{args.per_kind} after {tries} draws", file=sys.stderr)
        for why, n in sorted(REJECTS.get(kind, {}).items(), key=lambda kv: -kv[1]):
            print(f"  {kind} rejected: {n} x {why}", file=sys.stderr)
    # shuffle ids so the order of kinds doesn't show: rename files through neutral temporary names
    ids = list(key)
    new = [f"t{i + 1:02d}" for i in range(len(ids))]
    rng.shuffle(new)
    for old, nw in zip(ids, new):
        (out / f"{old}.jpg").rename(out / f"_{nw}.jpg")
    for nw in new:
        (out / f"_{nw}.jpg").rename(out / f"{nw}.jpg")
    key = {nw: key[old] for old, nw in sorted(zip(ids, new), key=lambda p: p[1])}
    meta = {"seed": seed, "regions": args.regions_map or {"world": list(WORLD)}, "per_kind": args.per_kind}
    Path(args.key).write_text(json.dumps({"_meta": meta, **key}, indent=1, ensure_ascii=False))
    shutil.rmtree(work, ignore_errors=True)
    bad = leaks(out, key)
    if bad:
        sys.exit("Leak check failed:\n  " + "\n  ".join(bad))
    print(f"built {len(key)} tests in {out}; answer key in {args.key} (do not put it in the repo)")
    if len(key) != len(kinds) * args.per_kind:
        sys.exit(f"Incomplete benchmark: expected {len(kinds) * args.per_kind}, got {len(key)}. Partial sample retained.")


def _in_box(pt, box):
    s, w, n, e = box
    return s <= pt[0] <= n and w <= pt[1] <= e


BANDS_KM = (1, 25, 200, 750)


def grade_radii(key, ans):
    """Answers with a point and radii_km {"50", "80", "95"} (rural class): accuracy at BANDS_KM and how often each radius holds
    the true spot. A calibrated r80 holds it about 80 % of the time; far more means radii too wide, far less overconfidence."""
    rows = []
    for tid, k in key.items():
        a = ans.get(tid) or {}
        if a.get("point") and a["point"][0] is not None:
            rows.append((tid, gc_km(a["point"], k["wgs"]), a.get("radii_km") or {}, a.get("confidence")))
    if not rows:
        return
    n = len(key)
    print(f"\npoint + radii answers: {len(rows)} of {n} tests (no point counts as a miss)")
    for tid, e, r, c in rows:
        print(f"  {tid}\terror_km={e:.1f}\tr50={r.get('50')}\tr80={r.get('80')}\tr95={r.get('95')}\t{c}")
    for b in BANDS_KM:
        print(f"  within {b} km: {sum(e <= b for _, e, _, _ in rows)}/{n}")
    for lvl in ("50", "80", "95"):
        got = [e <= float(r[lvl]) for _, e, r, _ in rows if r.get(lvl) is not None]
        print(f"  r{lvl} holds the spot: {sum(got)}/{n}" + (f" = {sum(got) / n:.0%} (target {lvl} %)" if n else ""))
    med = sorted(float(r["80"]) for _, _, r, _ in rows if r.get("80") is not None)
    if med:
        print(f"  median r80: {med[len(med) // 2]:.0f} km")


def grade(args):
    """Point answers: hit when the error is within max(100 m, radius). Range answers (coordinates blocked, a search_bbox given):
    hit when the true spot is inside the box, scored apart under their range_confidence. A blocked_point (the point the solver
    would have given) is graded too, to see whether blocking prevented errors or hid hits."""
    key = json.loads(Path(args.key).read_text())
    key.pop("_meta", None)
    ans = json.loads(Path(args.grade).read_text())
    rows, hits, ranges, blocked, released = [], {"alta": [0, 0], "media": [0, 0], "baja": [0, 0]}, {}, [], []
    for tid, k in key.items():
        a = ans.get(tid) or {}
        if a.get("lat") is None:
            bp = a.get("blocked_point")
            if bp and bp[0] is not None:
                be = dist_m((bp[0], bp[1]), k["wgs"])
                blocked.append((tid, round(be), "hit" if be <= max(100.0, float(bp[2] or 0)) else "miss", bp[3]))
            if a.get("search_bbox"):
                ok = _in_box(k["wgs"], a["search_bbox"])
                c = a.get("range_confidence") or "baja"
                ranges.setdefault(c, [0, 0])
                ranges[c][0] += ok
                ranges[c][1] += 1
                rows.append((tid, k["kind"], "range-hit" if ok else "range-MISS", None, c))
            else:
                rows.append((tid, k["kind"], "unlocated", None, None))
            continue
        err = dist_m((a["lat"], a["lon"]), k["wgs"])
        ok = err <= max(100.0, float(a.get("radius_m") or 0))
        c = a.get("confidence", "baja")
        hits.setdefault(c, [0, 0])
        hits[c][0] += ok
        hits[c][1] += 1
        rows.append((tid, k["kind"], "hit" if ok else "WRONG", round(err), c))
        if a.get("released"):
            released.append((tid, round(err), round(float(a.get("radius_m") or 0)), "hit" if ok else "MISS", c))
    for r in rows:
        print(*r, sep="\t")
    print("\ncalibration (confidence -> hit rate):")
    for c, (h, n) in hits.items():
        print(f"  {c}: {h}/{n}" + (f" = {h / n:.0%}" if n else ""))
    if ranges:
        print("range answers (true spot inside search_bbox, by range confidence):")
        for c, (h, n) in ranges.items():
            print(f"  {c}: {h}/{n}" + (f" = {h / n:.0%}" if n else ""))
    if blocked:
        print("blocked points (what the solver would have said; error m, hit within max(100 m, radius), confidence):")
        for b in blocked:
            print("  " + "\t".join(map(str, b)))
    if released:
        print("city points released by board.py (error m, radius m, hit within max(100 m, radius), confidence):")
        for r in released:
            print("  " + "\t".join(map(str, r)))
        print(f"  released and wrong: {sum(r[3] == 'MISS' for r in released)}  <- must be 0 too")
    grade_radii(key, ans)
    wrong_high = sum(1 for r in rows if r[2] == "WRONG" and r[4] == "alta")
    print(f"confidently wrong ('alta' and wrong): {wrong_high}  <- the number that must be 0")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--per-kind", type=int, default=3)
    ap.add_argument("--kinds", default=",".join(DEFAULT_KINDS), help="comma-separated subset of narrow,city,mountain,rural (rural is opt-in; narrow needs Overpass the most)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="casos/benchmark")
    ap.add_argument("--key", default="/tmp/benchmark_key.json")
    ap.add_argument("--max-snap", type=float, default=70.0, help="street/city tests: max metres between the drawn point and the panorama")
    ap.add_argument("--grade", help="answers JSON: grade it against --key instead of building")
    ap.add_argument("--regions", help="JSON {name: [s, w, n, e]} to sample from instead of the whole world; must be outside the repo")
    ap.add_argument("--world-snap", type=float, default=50.0, help="world mode: max km from the random land point to the panorama")
    ap.add_argument("--min-relief", type=float, default=300.0, help="mountain tests: min elevation range within ~2.5 km, m")
    ap.add_argument("--min-horizon", type=float, default=4.0, help="mountain tests: min mean DEM horizon angle in the view, degrees")
    ap.add_argument("--min-gap-km", type=float, default=2.0, help="min distance between two tests")
    ap.add_argument("--avoid", nargs="*", help="answer keys of earlier batches: no new test within --min-gap-km of theirs "
                    "(opus6: two batches drew the same South Australian town, 600 m apart)")
    ap.add_argument("--max-tries", type=int, default=150, help="draws per kind before giving up (the sample is then incomplete, exit 1)")
    args = ap.parse_args()
    grade(args) if args.grade else make(args)


if __name__ == "__main__":
    main()
