"""Generate coarse massif hypotheses and re-evaluate mapped viewpoints at their OSM positions."""

import json
import math
import tempfile
from pathlib import Path

import numpy as np


def add_commands(sub):
    m = sub.add_parser(
        "massifs", help="coarse DEM peaks and compatible observer positions, followed by fixed-focal fit"
    )
    area = m.add_mutually_exclusive_group(required=True)
    area.add_argument("--bbox", help="south,west,north,east")
    area.add_argument("--country", help="use the OSM country bounding box (includes neighbouring territory)")
    m.add_argument("--ridge", required=True, type=Path)
    m.add_argument("--out", required=True)
    m.add_argument("--step-m", type=float, default=3000)
    m.add_argument("--distance", type=float, nargs=2, default=[5000, 30000], metavar=("MIN_M", "MAX_M"))
    m.add_argument("--angle", type=float, nargs=2, default=[1, 25], metavar=("MIN_DEG", "MAX_DEG"))
    m.add_argument(
        "--prominence",
        type=float,
        default=200,
        help="minimum local relief above the highest sampled boundary saddle, metres",
    )
    m.add_argument("--limit", type=int, default=12, help="maximum number of massifs to fit")
    m.add_argument("--focal-scale", type=float, default=1, help="fixed multiple of ridge f0")
    v = sub.add_parser(
        "viewpoints",
        help="fit each mapped landmark in the consensus radius at its exact node or representative centre",
    )
    v.add_argument("fit", type=Path)
    v.add_argument("--out", required=True, type=Path)


def massif_centers(args, terrain):
    if args.country:
        import gazetteer

        rows = gazetteer.find_relation(args.country, args.proxy, args.cache.parent / "osm", level=2)
        if len(rows) != 1:
            raise SystemExit("Country extent ambiguous or unavailable; give --bbox")
        box = rows[0]["bbox"]
    else:
        box = list(map(float, args.bbox.split(",")))
    s, w, n, e = box
    lo, hi = args.distance
    if not (
        -85 < s < n < 85
        and -180 <= w < e <= 180
        and 0 < lo < hi
        and args.angle[0] <= args.angle[1]
        and args.step_m > 0
        and args.limit > 0
        and args.focal_scale > 0
    ):
        raise SystemExit("Invalid search bounds, sampling interval, distance, angle, focal or limit")
    mid = ((s + n) / 2, (w + e) / 2)
    radius = max(terrain._haversine(mid, corner) for corner in [(s, w), (n, e), (s, e), (n, w)])
    zoom = 10
    while zoom > 0 and radius / terrain.geo.meters_per_px(zoom, mid[0]) > 2000:
        zoom -= 1
    dx = 111320 * math.cos(math.radians(mid[0]))
    lat = np.arange(s, n, args.step_m / 110540)
    lon = np.arange(w, e, args.step_m / dx)
    if len(lat) * len(lon) > 2000000:
        raise SystemExit("Increase --step-m or split the bbox (over two million samples)")
    dem = terrain.DEM(mid, radius + args.step_m, zoom, args.cache, args.proxy)
    yy, xx = np.meshgrid(lat, lon, indexing="ij")
    z = dem.sample(yy, xx)
    if not np.isfinite(z).all():
        raise SystemExit("DEM grid incomplete; reduce or split the bbox")
    # A summit higher than its entire surrounding square must descend at least
    # to the highest boundary cell to escape it: a lower bound on local prominence.
    pad = max(1, math.ceil(hi / args.step_m))
    peaks = np.ones(z.shape, dtype=bool)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        peaks &= z > np.roll(z, (di, dj), axis=(0, 1))
    candidates = []
    for i, j in zip(*np.where(peaks)):
        if min(i, j, len(lat) - 1 - i, len(lon) - 1 - j) < pad:
            continue
        block = z[i - pad : i + pad + 1, j - pad : j + pad + 1]
        if z[i, j] != block.max():
            continue
        prominence = float(
            z[i, j] - max(block[0].max(), block[-1].max(), block[:, 0].max(), block[:, -1].max())
        )
        if prominence < args.prominence:
            continue
        iy, ix = np.indices(block.shape)
        distance = np.hypot(iy - pad, ix - pad) * args.step_m
        angle = np.degrees(np.arctan2(z[i, j] - block - 1.6 - distance**2 / (2 * terrain.R_EARTH), distance))
        ok = (lo <= distance) & (distance <= hi) & (args.angle[0] <= angle) & (angle <= args.angle[1])
        choices = np.argwhere(ok)
        if len(choices):
            candidates.append((prominence, i, j, choices))
    centers = []
    for hit, (prom, i, j, choices) in enumerate(sorted(candidates, key=lambda x: -x[0])[: args.limit]):
        # Cover different approach directions instead of fitting the summit as the camera.
        for sector in range(8):
            offsets = choices - pad
            octants = (np.arctan2(offsets[:, 1], offsets[:, 0]) % (2 * np.pi) / (np.pi / 4)).astype(int)
            group = offsets[octants == sector]
            if len(group):
                di, dj = group[np.argmin(abs(np.hypot(group[:, 0], group[:, 1]) * args.step_m - (lo + hi) / 2))]
                centers.append(
                    dict(
                        lat=lat[i + di],
                        lon=lon[j + dj],
                        src_idx=hit,
                        massif=[lat[i], lon[j]],
                        name=f"Massif {lat[i]:.4f},{lon[j]:.4f} ({prom:.0f} m relief)",
                    )
                )
    print(f"Sampled {z.size} DEM cells at zoom {zoom}; fitting {len(centers)} observer hypotheses.")
    return centers


def search(args, parser, terrain):
    with tempfile.TemporaryDirectory() as tmp:
        hits = Path(tmp) / "centers.json"
        fit = parser.parse_args(
            ["fit", "--hits", str(hits), "--ridge", "ridge.json", "--out", str(Path(tmp) / "fit.json")]
        )
        fit.cache, fit.proxy = args.cache, args.proxy
        if args.cmd == "massifs":
            centers = massif_centers(args, terrain)
            fit.ridge, fit.out, fit.range = args.ridge, args.out, args.distance[1] * 1.05
            fit.focal_scales = str(args.focal_scale)
        else:
            import osm

            original = json.loads(args.fit.read_text())
            consensus = original.get("consensus")
            if not consensus:
                raise SystemExit("Fit has no consensus to search")
            lat, lon = consensus["centroid"]
            radius = consensus["radius90_m"]
            where = f"(around:{radius},{lat},{lon})"
            filters = [
                '[historic~"^(castle|ruins|tower)$"]',
                "[tourism=viewpoint]",
                "[man_made=tower]",
                "[natural=peak]",
                "[amenity=parking]",
            ]
            query = (
                "[out:json][timeout:60];("
                + "".join("nwr" + tag + where + ";" for tag in filters)
                + ");out center;"
            )
            points = osm._points(osm.run(query, args.proxy, args.cache.parent / "osm", timeout=75))
            centers = [
                dict(name=name, lat=lat1, lon=lon1)
                for name, (lat1, lon1) in points.items()
                if terrain._haversine((lat, lon), (lat1, lon1)) <= radius
            ]
            options = original["fit_options"]
            for key in vars(fit).keys() & options.keys():
                if key not in ("cache", "proxy", "cmd", "out", "hits", "at", "select", "sheet", "photo"):
                    setattr(fit, key, options[key])
            fit.ridge = Path(fit.ridge)
        fit.radius, fit.min_peak, fit.cam_flat = 0, -90, 100000
        if not centers:
            if args.cmd == "viewpoints":
                args.out.write_text("[]\n")
                print("No mapped viewpoints inside the consensus radius.")
                return
            raise SystemExit("No compatible coarse peaks; check coverage, distance and sampling step")
        hits.write_text(json.dumps(centers))
        terrain._cmd_fit(fit)
        result = json.loads(Path(fit.out).read_text())
        if args.cmd == "massifs":
            ranking = {}
            for row in result["clusters"]:
                hit, best = row["hit"], row["best"]
                if best and (hit not in ranking or best["total"] < ranking[hit]["best"]["total"]):
                    ranking[hit] = dict(hit=hit, name=row["name"], best=best)
            result["massifs"] = sorted(ranking.values(), key=lambda row: row["best"]["total"])
            Path(fit.out).write_text(json.dumps(result, ensure_ascii=False))
        else:
            scores = {
                (centers[r["hit"]]["lat"], centers[r["hit"]]["lon"]): r["best"]["rms_px"]
                for r in result["clusters"]
                if r["best"]
            }
            table = [
                dict(name=c["name"], center=[c["lat"], c["lon"]], rms_px=scores.get((c["lat"], c["lon"])))
                for c in centers
            ]
            table.sort(key=lambda r: r["rms_px"] if r["rms_px"] is not None else math.inf)
            args.out.write_text(json.dumps(table, indent=2))
            for r in table:
                print(f"{r['name']}  {r['center']}  {r['rms_px']} px")
