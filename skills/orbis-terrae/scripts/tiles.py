#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Download satellite tiles, stitch them into one large image (mosaic), and mark points on it.

A .json with the same name is written next to the mosaic (zoom level, top-left tile index, center point);
evidence.py and the mark subcommand use it to convert lat/lon to image pixels.

Google satellite imagery is the default (WGS84, the same coordinate system as GPS, no offset correction needed in China).
Other sources: --source esri (worldwide), --source pnoa (Spain only: IGN official orthophoto, often newer and sharper than Google outside cities).

Examples:
  tiles.py fetch 22.6050,114.0540 --zoom 18 --radius 4 --out area.jpg
  tiles.py mark area.jpg --points panos.json --out area_panos.jpg --label
  tiles.py mark area.jpg --points cands.json --geojson power.geojson --geojson rail.geojson \
           --sector 22.6045,114.0520,265,40,3000 --out area_lines.jpg       # overlay line features + camera-position view sector
  tiles.py sheet --points cands.json --zoom 18 --out cands_sheet.jpg     # one centered thumbnail per candidate point, numbered
  tiles.py px2ll area.jpg --px 812,440 --px 300,95                      # mosaic pixels → lat/lon (for a cropped image add --crop x0,y0 --scale s)
  tiles.py sheet --grid <s,w,n,e> --zoom 17 --size 320 --cols 5 --out town.jpg   # tile a whole urban area with a grid and look cell by cell (find running tracks, factory buildings)
"""
from __future__ import annotations

import argparse
from _image import check_raster
from _net import warn_stale, curl_args, PROXY_HELP
import json
import os
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import geo  # noqa: E402

SOURCES = {
    "google": "https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}",
    "esri": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    # Spain only (IGN PNOA orthophoto, WMTS GoogleMapsCompatible = Web Mercator XYZ); blank outside Spain. CC BY 4.0, credit "PNOA © IGN"
    "pnoa": "https://www.ign.es/wmts/pnoa-ma?request=GetTile&service=WMTS&version=1.0.0&layer=OI.OrthoimageCoverage&style=default&format=image/jpeg&tilematrixset=GoogleMapsCompatible&TileMatrix={z}&TileRow={y}&TileCol={x}",
}


def _get(url: str, path: Path, proxy: str | None) -> bool:
    """Download one tile into the cache. The file appears at `path` only after a complete, successful (HTTP 2xx) download:
    a timed-out transfer or an HTTP error page used to be left at `path` and then served from the cache forever."""
    if path.exists() and path.stat().st_size > 1000:
        warn_stale(path)
        return True
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.part")   # unique per thread: fetch runs 16 workers
    cmd = ["curl", "-q", "-s", "-f", "-m", "60", "-o", str(tmp), url]
    cmd += curl_args(proxy)
    try:
        r = subprocess.run(cmd, check=False)
        if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 1000:
            os.replace(tmp, path)
            return True
        return False
    finally:
        tmp.unlink(missing_ok=True)


def _paste_tile(image: Image.Image, path: Path, offset: tuple[int, int]) -> bool:
    try:
        with Image.open(path) as part:
            check_raster(part, (256, 256))
            image.paste(part, offset)
        return True
    except (OSError, ValueError):
        path.unlink(missing_ok=True)
        return False


def fetch(center: tuple[float, float], zoom: int, radius: int, out: Path, source: str,
          proxy: str | None, cache: Path) -> dict:
    if not (-85.05112878 < center[0] < 85.05112878 and -180 <= center[1] <= 180):
        raise ValueError("Center outside Web Mercator. Use latitude within ±85.051° and longitude within ±180°.")
    cache.mkdir(parents=True, exist_ok=True)
    gx, gy = geo.ll2px(zoom, *center)
    cx, cy = int(gx // 256), int(gy // 256)
    xs = range(cx - radius, cx + radius + 1)
    ys = range(cy - radius, cy + radius + 1)
    jobs = [(x, y) for x in xs for y in ys]
    ntiles = 2 ** zoom

    def job(t):
        x, y = t
        if not 0 <= y < ntiles:           # beyond the poles of the Mercator square: no such tile, leave it black
            return t, None, None
        x %= ntiles                       # across the antimeridian the tile column wraps (the mosaic keeps the unwrapped position)
        p = cache / f"{source}_{zoom}_{x}_{y}.jpg"
        ok = _get(SOURCES[source].format(x=x, y=y, z=zoom), p, proxy)
        return t, p, ok

    img = Image.new("RGB", (256 * len(xs), 256 * len(ys)), "black")
    failed = outside = 0
    with ThreadPoolExecutor(16) as ex:
        for (x, y), p, ok in ex.map(job, jobs):
            if ok is None:
                outside += 1
                continue
            if not ok:
                failed += 1
                continue
            if not _paste_tile(img, p, ((x - xs[0]) * 256, (y - ys[0]) * 256)):
                failed += 1
    if outside:
        print(f"Warning: {outside} tile(s) outside Web Mercator. Black padding is not imagery.", file=sys.stderr)
    img.save(out, quality=90)
    meta = {"zoom": zoom, "origin_tile": [xs[0], ys[0]], "center": list(center), "source": source,
            "size": list(img.size), "m_per_px": geo.meters_per_px(zoom, center[0]), "failed_tiles": failed, "outside_tiles": outside}
    out.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


class Mosaic:
    """lat/lon ↔ mosaic pixels."""

    def __init__(self, image: Path):
        self.meta = json.loads(Path(image).with_suffix(".json").read_text(encoding="utf-8"))
        self.z = self.meta["zoom"]
        self.ox, self.oy = self.meta["origin_tile"]

    def to_px(self, lat: float, lon: float) -> tuple[float, float]:
        x, y = geo.ll2px(self.z, lat, lon)
        world = 256 * 2 ** self.z
        width = getattr(self, "meta", {}).get("size", [0])[0]
        if self.ox < 0 or self.ox * 256 + width > world:
            centre = self.ox * 256 + width / 2
            x += round((centre - x) / world) * world
        return x - self.ox * 256, y - self.oy * 256

    def to_ll(self, x: float, y: float) -> tuple[float, float]:
        return geo.px2ll(self.z, (x + self.ox * 256) % (256 * 2 ** self.z), y + self.oy * 256)


PALETTE = ["yellow", "cyan", "magenta", "lime", "orange", "white", "red", "deepskyblue"]


LINE_COLORS = ["orange", "deepskyblue", "magenta", "lime", "white", "red"]


def _draw_geojson(d: ImageDraw.ImageDraw, m: "Mosaic", gj: dict, color: str) -> int:
    """Draw GeoJSON lines, polygons and points on the mosaic (line width 3, polygons as outlines only). Returns how many features were drawn."""
    n = 0
    for ft in gj.get("features", []):
        g = ft.get("geometry") or {}
        t, cs = g.get("type"), g.get("coordinates")
        if not cs:
            continue
        lines = {"LineString": [cs], "MultiLineString": cs, "Polygon": cs,
                 "MultiPolygon": [ring for poly in cs for ring in poly]}.get(t)
        if lines is not None:
            for ln in lines:
                xy = [m.to_px(c[1], c[0]) for c in ln]
                if len(xy) >= 2:
                    d.line(xy, fill=color, width=3)
            n += 1
        elif t == "Point":
            x, y = m.to_px(cs[1], cs[0])
            d.rectangle([x - 3, y - 3, x + 3, y + 3], outline=color, width=2)
            n += 1
    return n


def _draw_sector(d: ImageDraw.ImageDraw, m: "Mosaic", spec: str) -> None:
    """lat,lon,heading,horizontal FOV,radius m → camera-position view sector."""
    lat, lon, hd, fov, rng = map(float, spec.split(","))
    pts = [m.to_px(lat, lon)]
    steps = max(4, int(fov // 3))
    for k in range(steps + 1):
        a = hd - fov / 2 + fov * k / steps
        pts.append(m.to_px(*geo.dest((lat, lon), a, rng)))
    d.line(pts + [pts[0]], fill="yellow", width=3)
    mid = m.to_px(*geo.dest((lat, lon), hd, rng))
    d.line([pts[0], mid], fill="yellow", width=1)
    x, y = pts[0]
    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill="red", outline="yellow", width=2)


def mark(image: Path, points: dict, out: Path, label: bool, geojsons: list[Path] | None = None,
         sectors: list[str] | None = None) -> None:
    """points: {name: [lat, lon]} (wgs). Colored by the name prefix before the first space; with --label, writes the first 12 characters of the name."""
    m = Mosaic(image)
    img = Image.open(image).convert("RGB")
    d = ImageDraw.Draw(img)
    for i, gp in enumerate(geojsons or []):
        n = _draw_geojson(d, m, json.loads(Path(gp).read_text(encoding="utf-8")), LINE_COLORS[i % len(LINE_COLORS)])
        print(f"{gp}: {n} features, color {LINE_COLORS[i % len(LINE_COLORS)]}")
    for sp in sectors or []:
        _draw_sector(d, m, sp)
    groups: dict[str, str] = {}
    for name, ll in points.items():
        lat, lon = ll[0], ll[1]
        prefix = str(name).split(" ")[0].rstrip("0123456789") or "_"
        color = groups.setdefault(prefix, PALETTE[len(groups) % len(PALETTE)])
        x, y = m.to_px(lat, lon)
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=color, outline="black")
        if label:
            d.text((x + 7, y - 6), str(name)[:12], fill=color)
    img.save(out, quality=90)


def grid_points(bbox: str, zoom: int, size: int, step: float | None) -> dict:
    """Tile s,w,n,e into grid points; default spacing = 90% of the width each cell covers."""
    import math

    s, w, n, e = geo.grid_bounds(map(float, bbox.split(",")))
    mpp = 156543.03392 * math.cos(math.radians((s + n) / 2)) / 2 ** zoom
    step = step or size * mpp * 0.9
    dlat, dlon = step / 110574, step / (111320 * math.cos(math.radians((s + n) / 2)))
    # ceil: a remainder strip at the south / east edge still gets its own row / column, and a bbox smaller than one cell
    # gets one cell (the old center-based loop dropped both, and an empty grid crashed the scorer). Same count as gazetteer.cost.
    nr = max(1, math.ceil((n - s) / dlat - 1e-9))
    nc = max(1, math.ceil((e - w) / dlon - 1e-9))
    pts = {}
    for r in range(nr):
        lat = n - dlat * (r + 0.5) if nr > 1 else (s + n) / 2
        for c in range(nc):
            lon = w + dlon * (c + 0.5) if nc > 1 else (w + e) / 2
            pts[f"r{r:02d}c{c:02d}"] = [round(lat, 6), round((lon + 180) % 360 - 180, 6)]
    return pts


def sheet(points: dict, zoom: int, size: int, cols: int, out: Path, source: str, proxy: str | None, cache: Path) -> list[Path]:
    """One size×size satellite thumbnail centered on each candidate point, with number and name, laid out on one page (more pages automatically when there are too many)."""
    cache.mkdir(parents=True, exist_ok=True)
    items = list(points.items())
    per = cols * cols
    pages = []
    for pi in range(0, len(items), per):
        chunk = items[pi:pi + per]
        rows = (len(chunk) + cols - 1) // cols
        S = Image.new("RGB", (cols * size, rows * size), "black")
        dr = ImageDraw.Draw(S)
        for k, (name, ll) in enumerate(chunk):
            gx, gy = geo.ll2px(zoom, ll[0], ll[1])
            x0, y0 = gx - size / 2, gy - size / 2
            loaded = failed = 0
            tile = Image.new("RGB", (size, size), "gray")
            for tx in range(int(x0 // 256), int((x0 + size - 1) // 256) + 1):
                for ty in range(int(y0 // 256), int((y0 + size - 1) // 256) + 1):
                    if not 0 <= ty < 2 ** zoom:
                        failed += 1
                        continue
                    column = tx % (2 ** zoom)
                    p = cache / f"{source}_{zoom}_{column}_{ty}.jpg"
                    if (_get(SOURCES[source].format(x=column, y=ty, z=zoom), p, proxy)
                            and _paste_tile(tile, p, (int(tx * 256 - x0), int(ty * 256 - y0)))):
                        loaded += 1
                    else:
                        failed += 1
            if not loaded:
                raise RuntimeError(f"No satellite imagery for {name}")
            if failed:
                print(f"Warning: {name} has {failed}/{loaded + failed} missing tiles. Gray gaps are not imagery.", file=sys.stderr)
            cx, cy = (k % cols) * size, (k // cols) * size
            S.paste(tile, (cx, cy))
            c = size / 2
            dr.line([cx + c - 12, cy + c, cx + c + 12, cy + c], fill="red", width=2)
            dr.line([cx + c, cy + c - 12, cx + c, cy + c + 12], fill="red", width=2)
            dr.rectangle([cx, cy, cx + size, cy + 20], fill="black")
            dr.text((cx + 4, cy + 3), f"#{pi + k + 1} {str(name)[:28]}", fill="yellow")
        o = out if pi == 0 else out.with_name(f"{out.stem}_{pi // per + 1}{out.suffix}")
        S.save(o, quality=88)
        pages.append(o)
    return pages



def _numbers_ok(s: str, n: int) -> bool:
    try:
        return len([float(v) for v in s.split(",")]) == n
    except ValueError:
        return False


def _check_numbers(ap: argparse.ArgumentParser, args) -> None:
    """A coordinate or pixel pair without its comma ended in a ValueError traceback; name the argument instead."""
    if args.cmd == "fetch" and not _numbers_ok(args.center, 2):
        ap.error(f"center {args.center!r}: expected lat,lon")
    if args.cmd == "px2ll":
        if not _numbers_ok(args.crop, 2):
            ap.error(f"--crop {args.crop!r}: expected x0,y0 in pixels")
        for s in args.px:
            if not _numbers_ok(s, 2):
                ap.error(f"--px {s!r}: expected x,y in pixels")


def _neg_coords(argv: list[str]) -> list[str]:
    """argparse treats negative coordinates like -1.45,-48.5 as option names; prefixing a space makes them plain values (float ignores the space). Needed for every puzzle in the southern or western hemisphere."""
    return [" " + a if re.match(r"^-\d[\d.]*(,-?[\d.]+)+$", a) else a for a in argv]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch")
    f.add_argument("center", help="lat,lon (wgs)")
    f.add_argument("--zoom", type=int, default=18, help="17≈1.1m/px for an area, 19≈0.28m/px for a single building")
    f.add_argument("--radius", type=int, default=4, help="rings of tiles around the center tile, 4 → 9x9 tiles")
    f.add_argument("--out", type=Path, required=True)
    f.add_argument("--source", choices=list(SOURCES), default="google")
    f.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)
    f.add_argument("--cache", type=Path, default=Path(".geo-cache/tiles"))

    mk = sub.add_parser("mark")
    mk.add_argument("image", type=Path)
    mk.add_argument("--points", type=Path, help="JSON: {name: [lat, lon]}")
    mk.add_argument("--out", type=Path, required=True)
    mk.add_argument("--label", action="store_true")
    mk.add_argument("--geojson", type=Path, action="append", help="overlay GeoJSON (output of osm.py geom), repeatable, one color per file")
    mk.add_argument("--sector", action="append", help="camera-position view sector lat,lon,heading,horizontal FOV,radius m, repeatable")

    sh = sub.add_parser("sheet", help="centered satellite thumbnail for each candidate point, laid out as a numbered comparison page")
    shg = sh.add_mutually_exclusive_group(required=True)
    shg.add_argument("--points", type=Path, help="JSON {name: [lat, lon]}")
    shg.add_argument("--grid", help="s,w,n,e: cover an area with a grid and render cell by cell (cell name r<row>c<col>: r00 northernmost, c00 westernmost; center coordinates written to <out>.cells.json)")
    sh.add_argument("--step", type=float, help="--grid cell spacing (meters); default leaves 10%% overlap of the area each cell covers")
    sh.add_argument("--zoom", type=int, default=18)
    sh.add_argument("--size", type=int, default=320, help="pixels per cell")
    sh.add_argument("--cols", type=int, default=4, help="cols×cols cells per page")
    sh.add_argument("--out", type=Path, required=True)
    sh.add_argument("--source", choices=list(SOURCES), default="google")
    sh.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)
    sh.add_argument("--cache", type=Path, default=Path(".geo-cache/tiles"))

    pl = sub.add_parser("px2ll", help="pixels on a mosaic (or a cropped/scaled copy of it) → lat/lon")
    pl.add_argument("image", type=Path, help="mosaic from tiles.py fetch (needs the same-name .json next to it)")
    pl.add_argument("--px", action="append", required=True, help="x,y, repeatable; if you measured on a cropped/scaled image, pair with --crop/--scale")
    pl.add_argument("--crop", default="0,0", help="top-left x0,y0, in the original mosaic, of the image you measured pixels on")
    pl.add_argument("--scale", type=float, default=1.0, help="scale of that image relative to the original mosaic (0.5 for half size)")
    pl.add_argument("--out", type=Path, help="write {p1: [lat, lon], ...}")

    args = ap.parse_args(_neg_coords(sys.argv[1:]))
    _check_numbers(ap, args)
    if args.cmd == "sheet" and args.grid and not _numbers_ok(args.grid, 4):
        ap.error(f"--grid {args.grid!r}: expected s,w,n,e")
    if args.cmd == "px2ll":
        m = Mosaic(args.image)
        x0, y0 = (float(v) for v in args.crop.split(","))
        pts = {}
        for i, s in enumerate(args.px, 1):
            x, y = (float(v) for v in s.split(","))
            lat, lon = m.to_ll(x0 + x / args.scale, y0 + y / args.scale)
            pts[f"p{i}"] = [round(lat, 6), round(lon, 6)]
            print(f"p{i}  ({x:.0f},{y:.0f}) → {lat:.6f},{lon:.6f}")
        if args.out:
            args.out.write_text(json.dumps(pts, indent=1), encoding="utf-8")
            print(f"-> {args.out}")
        return
    if args.cmd == "sheet":
        pts = json.loads(args.points.read_text(encoding="utf-8")) if args.points else grid_points(args.grid, args.zoom, args.size, args.step)
        if args.grid:
            args.out.with_suffix(".cells.json").write_text(json.dumps(pts, indent=1), encoding="utf-8")
            print(f"grid: {len(pts)} cells (cell name r<row>c<col>, rows north to south, columns west to east; cell center coordinates -> {args.out.with_suffix('.cells.json')})")
        for p in sheet(pts, args.zoom, args.size, args.cols, args.out, args.source, args.proxy, args.cache):
            print(p)
        return
    if args.cmd == "fetch":
        lat, lon = map(float, args.center.split(","))
        meta = fetch((lat, lon), args.zoom, args.radius, args.out, args.source, args.proxy, args.cache)
        print(json.dumps(meta))
        total = (2 * args.radius + 1) ** 2 - meta.get("outside_tiles", 0)
        if meta["failed_tiles"] >= total:                # every tile failed: the saved image is one flat colour, not imagery
            sys.exit(f"error: all {total} tile(s) failed to download from '{args.source}' (no network, DNS or blocked source): "
                     f"{args.out} is a blank placeholder, not satellite imagery. Check `doctor.py --network` before using it")
        if meta["failed_tiles"]:
            print(f"warning: {meta['failed_tiles']} of {total} tile(s) failed; the missing ones are black in {args.out}", file=sys.stderr)
    elif args.cmd == "mark":
        if not (args.points or args.geojson or args.sector):
            ap.error("mark needs at least one of --points, --geojson, --sector")
        mark(args.image, json.loads(args.points.read_text(encoding="utf-8")) if args.points else {}, args.out, args.label,
             args.geojson, args.sector)
        print(args.out)


if __name__ == "__main__":
    # Chinese-locale Windows writes GBK by default: m², ñ make it crash, and the Chinese the agent reads comes out garbled
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
