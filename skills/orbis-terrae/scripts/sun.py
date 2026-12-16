#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif"]
# ///
"""Sky geometry: sun position, shadows, satellite TV dishes.

Sun position uses the NOAA algorithm (Meeus), error about 0.01° for 1950–2050, with atmospheric refraction correction.
Azimuths are always compass bearings: 0=north, clockwise. Times can carry a time zone (--tz Asia/Shanghai); the default is UTC.

  pos     sun azimuth, elevation angle, shadow length of a 1 m object, and shadow bearing at a given place and time
  ratio   shadow ratio ↔ sun elevation angle conversion (object height 1, shadow length r)
  locate  known capture time + measured elevation angle (or shadow ratio) / shadow bearing → find the matching band within an area
  when    known place + elevation angle / shadow bearing → work back to which times of day (or which days in a date range) match
  dish    geostationary satellite dish pointing; given the dish azimuth it can also work back to longitude
  street  known place and date + angle between shadow and street → street orientation candidates (morning and afternoon listed separately)
  facing  which walls are lit and which are shaded → camera heading range (use when there is no measurable shadow)
  compass sun in the frame → camera heading, and the true bearing of any object in the frame (with no time given, split into sunrise and sunset groups)
  panel   tilt and facing of fixed solar panels / water heaters → hemisphere and a latitude band (panels face the equator, tilt follows latitude)
  overlay draw the sun, its path through the day and the shadow direction on the photo, for a place, date and camera heading: a picture test of "was this the time?"
  reflect sun glare in a window or on water → where it appears in the sky; or a glare seen at a known bearing → which way the glass faces

Examples:
  sun.py pos --at 39.9042,116.4074 --time 2023-08-15T16:20 --tz Asia/Shanghai
  sun.py ratio --shadow 1.2
  sun.py locate --time 2023-08-15T16:20 --tz Asia/Shanghai --ratio 1.2 --tol 1.5 --bbox 34,110,42,122
  sun.py locate --time 2023-08-15T16:20 --tz Asia/Shanghai --elev 40 --shadow-bearing 60 --az-tol 10 \
                --bbox 34,110,42,122 --mosaic north.jpg --out band.jpg
  sun.py when --at 30.25,120.16 --date 2024-10-01 --tz Asia/Shanghai --ratio 1.2 --shadow-bearing 30
  sun.py when --at 30.25,120.16 --dates 2024-01-01:2024-12-31 --tz Asia/Shanghai --elev 40 --shadow-bearing 330
  sun.py dish --at 31.23,121.47 --sat 92.2
  sun.py dish --lat 31.2 --sat 92.2 --azimuth 215     # dish faces 215°, work back to longitude
  sun.py compass --at <lat,lon> --time 07:40 --dates 2024-09-01:2024-10-15 --tz <IANA time zone> --sun-x 1200 --width 4000 --hfov 60:70 --x 2900
  sun.py compass --at <lat,lon> --tz <IANA time zone> --sun-x 2600 --width 4032 --x 1500        # no time, no date: morning and evening groups over the whole year
  sun.py overlay --image photo.jpg --at 40.4,-3.7 --time 2024-06-20T17:30 --tz Europe/Madrid --heading 250 --hfov 66 --horizon-row 430 --out sunpath.png
  sun.py panel --tilt 35 --facing 180
  sun.py reflect --at 40.4,-3.7 --time 2024-06-20T17:30 --tz Europe/Madrid --wall-normal 250
  sun.py reflect --at 40.4,-3.7 --time 2024-06-20T17:30 --tz Europe/Madrid --glare-seen 70      # a window flashes toward bearing 70°
  sun.py reflect --at 36.7,-4.4 --time 2024-08-01T19:40 --tz Europe/Madrid --water               # glitter path on the sea
  sun.py street --at 49.25,-123.10 --date 2025-04-01 --tz America/Vancouver --ratio 1.5 --tol 4 --shadow-rel 90
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

sys.path.insert(0, str(Path(__file__).parent))

# ---------------------------------------------------------------- Sun position

_D = math.degrees
_R = math.radians


def _sun_core(dt_utc: datetime) -> tuple[float, float]:
    """Returns (solar declination °, equation of time in minutes)."""
    jd = dt_utc.timestamp() / 86400 + 2440587.5
    t = (jd - 2451545) / 36525
    l0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c = (math.sin(_R(m)) * (1.914602 - t * (0.004817 + 0.000014 * t))
         + math.sin(_R(2 * m)) * (0.019993 - 0.000101 * t) + math.sin(_R(3 * m)) * 0.000289)
    app_long = l0 + c - 0.00569 - 0.00478 * math.sin(_R(125.04 - 1934.136 * t))
    obliq0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    obliq = obliq0 + 0.00256 * math.cos(_R(125.04 - 1934.136 * t))
    decl = _D(math.asin(math.sin(_R(obliq)) * math.sin(_R(app_long))))
    y = math.tan(_R(obliq / 2)) ** 2
    eqt = 4 * _D(y * math.sin(2 * _R(l0)) - 2 * e * math.sin(_R(m))
                 + 4 * e * y * math.sin(_R(m)) * math.cos(2 * _R(l0))
                 - 0.5 * y * y * math.sin(4 * _R(l0)) - 1.25 * e * e * math.sin(2 * _R(m)))
    return decl, eqt


def _refraction(h: float) -> float:
    if h > 85:
        return 0.0
    te = math.tan(_R(h))
    if h > 5:
        r = 58.1 / te - 0.07 / te ** 3 + 0.000086 / te ** 5
    elif h > -0.575:
        r = 1735 + h * (-518.2 + h * (103.4 + h * (-12.79 + h * 0.711)))
    else:
        r = -20.772 / te
    return r / 3600


def sun_position(lat: float, lon: float, dt_utc: datetime, refraction: bool = True) -> tuple[float, float]:
    """(azimuth °, elevation angle °). dt_utc must carry the UTC time zone."""
    decl, eqt = _sun_core(dt_utc)
    minutes = dt_utc.hour * 60 + dt_utc.minute + dt_utc.second / 60 + dt_utc.microsecond / 6e7
    tst = (minutes + eqt + 4 * lon) % 1440
    ha = tst / 4 + 180 if tst / 4 < 0 else tst / 4 - 180
    cz = math.sin(_R(lat)) * math.sin(_R(decl)) + math.cos(_R(lat)) * math.cos(_R(decl)) * math.cos(_R(ha))
    zen = _D(math.acos(max(-1.0, min(1.0, cz))))
    elev = 90 - zen
    denom = math.cos(_R(lat)) * math.sin(_R(zen))
    if abs(denom) < 1e-9:
        az = 180.0
    else:
        ca = max(-1.0, min(1.0, (math.sin(_R(lat)) * math.cos(_R(zen)) - math.sin(_R(decl))) / denom))
        az = (_D(math.acos(ca)) + 180) % 360 if ha > 0 else (540 - _D(math.acos(ca))) % 360
    if refraction:
        elev += _refraction(elev)
    return az, elev


def subsolar_point(dt_utc: datetime) -> tuple[float, float]:
    """Subsolar point (lat, lon). At a given moment, the points with the same sun elevation angle form a circle centered on it with radius 90°-elevation angle."""
    decl, eqt = _sun_core(dt_utc)
    minutes = dt_utc.hour * 60 + dt_utc.minute + dt_utc.second / 60
    lon = -(minutes + eqt - 720) / 4
    return decl, (lon + 540) % 360 - 180


def shadow_ratio(elev: float) -> float:
    """Shadow length (m) of a 1 m vertical object on level ground."""
    return math.inf if elev <= 0 else 1 / math.tan(_R(elev))


def elev_from_ratio(ratio: float) -> float:
    return _D(math.atan2(1, ratio))                                  # ratio 0 (no shadow) = sun overhead, not a ZeroDivisionError


def _ang_diff(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


# ---------------------------------------------------------------- Satellite dishes

_RE, _RGEO = 6378.137, 42164.0


def dish_pointing(lat: float, lon: float, sat_lon: float) -> tuple[float, float]:
    """Ground point (lat, lon) pointing at the geostationary satellite at longitude sat_lon: (azimuth °, elevation angle °)."""
    la, lo = _R(lat), _R(lon)
    gx, gy, gz = _RE * math.cos(la) * math.cos(lo), _RE * math.cos(la) * math.sin(lo), _RE * math.sin(la)
    sx, sy, sz = _RGEO * math.cos(_R(sat_lon)), _RGEO * math.sin(_R(sat_lon)), 0.0
    dx, dy, dz = sx - gx, sy - gy, sz - gz
    east = -math.sin(lo) * dx + math.cos(lo) * dy
    north = -math.sin(la) * math.cos(lo) * dx - math.sin(la) * math.sin(lo) * dy + math.cos(la) * dz
    up = math.cos(la) * math.cos(lo) * dx + math.cos(la) * math.sin(lo) * dy + math.sin(la) * dz
    return (_D(math.atan2(east, north)) + 360) % 360, _D(math.atan2(up, math.hypot(east, north)))


# Common satellites (longitude, east positive)
SATELLITES = {
    "chinasat9": (92.2, "ChinaSat-9 (中星9号): small dishes of China's 户户通/村村通 (rural direct-to-home) programs, the most common nationwide"),
    "chinasat6b": (115.5, "ChinaSat-6B: large dishes at cable TV headends and organizations"),
    "asiasat7": (105.5, "AsiaSat 7"),
    "apstar6c": (134.0, "APStar-6C"),
    "astra1": (19.2, "Astra 1: Germany, Austria and other Central Europe"),
    "hotbird": (13.0, "Hot Bird: Italy, Poland, etc."),
    "astra2": (28.2, "Astra 2: UK, Ireland"),
    "eutelsat5w": (-5.0, "Eutelsat 5W: France, parts of Spain"),
    "nilesat": (-7.0, "Nilesat: Middle East, North Africa"),
    "turksat": (42.0, "Türksat: Turkey"),
}


# ---------------------------------------------------------------- Input parsing

def _pair(s: str) -> tuple[float, float]:
    a, b = s.split(",")
    return float(a), float(b)


_EXIF_DATE = re.compile(r"^(\d{4}):(\d{2}):(\d{2})(?=[ T]|$)")


def _local_time(s: str, tz: str | None) -> datetime:
    # exif.py prints DateTimeOriginal as "2024:06:06 15:39:00" (colons in the date): read it as the same date with dashes
    stamp = _EXIF_DATE.sub(r"\1-\2-\3", s.replace("Z", "+00:00"))
    # Python 3.10 accepts exactly three or six fractional digits.
    stamp = re.sub(r"(?<=:\d\d)[.,](\d+)(?=[+-]|$)", lambda m: "." + m[1][:6].ljust(6, "0"), stamp)
    dt = datetime.fromisoformat(stamp)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(tz) if tz else timezone.utc)
    return dt


def _to_utc(s: str, tz: str | None) -> datetime:
    return _local_time(s, tz).astimezone(timezone.utc)


# At 89.5 degrees a 1 m object casts less than 9 mm of shadow.
# Conservative observability guard, not an astronomical error estimate.
ZENITH_LIMIT = 89.5
ZENITH_NOTE = "Sun near zenith: azimuth is unstable. Do not infer directions from shadows or lit faces."


def _target_elev(args) -> float | None:
    if getattr(args, "ratio", None) is not None:
        return elev_from_ratio(args.ratio)
    return getattr(args, "elev", None)


def _target_az(args) -> float | None:
    """Normalize to sun azimuth. Shadow bearing = sun azimuth + 180."""
    if getattr(args, "shadow_bearing", None) is not None:
        return (args.shadow_bearing + 180) % 360
    return getattr(args, "sun_azimuth", None)


# ---------------------------------------------------------------- Subcommands

def cmd_pos(args) -> None:
    lat, lon = args.at
    t = _to_utc(args.time, args.tz)
    az, el = sun_position(lat, lon, t)
    ss = subsolar_point(t)
    print(json.dumps({
        "utc": t.isoformat(), "sun_azimuth": round(az, 2) if el < ZENITH_LIMIT else None, "sun_elevation": round(el, 2),
        "shadow_len_per_1m": None if el <= 0 else round(shadow_ratio(el), 3),
        "shadow_bearing": round((az + 180) % 360, 1) if 0 < el < ZENITH_LIMIT else None,
        **({"warning": ZENITH_NOTE} if el >= ZENITH_LIMIT else {}),
        "subsolar_point": [round(ss[0], 3), round(ss[1], 3)],
    }, ensure_ascii=False))


def cmd_ratio(args) -> None:
    if args.shadow is not None:
        print(f"Shadow ratio 1:{args.shadow} → sun elevation angle {elev_from_ratio(args.shadow):.2f}°")
    else:
        print(f"Sun elevation angle {args.elev}° → shadow length of a 1 m object {shadow_ratio(args.elev):.3f} m")


def _matches(lat, lon, times, tel, tol, taz, az_tol) -> bool:
    for t in times:
        az, el = sun_position(lat, lon, t)
        if tel is not None and abs(el - tel) > tol:
            continue
        if taz is not None and (el >= ZENITH_LIMIT or _ang_diff(az, taz) > az_tol):
            continue
        if el <= 0:
            continue
        return True
    return False


def _tol_times(t0: datetime, tol_min: float) -> list[datetime]:
    """Times covering t0 ± tol_min, at most 5 minutes apart and including both ends.
    (The old 5-minute grid dropped any tolerance under 5 min entirely and cut e.g. ±12 down to ±10.)"""
    if not tol_min or tol_min <= 0:
        return [t0]
    n = math.ceil(tol_min / 5)
    return [t0 + timedelta(minutes=tol_min * i / n) for i in range(-n, n + 1)]


def cmd_locate(args) -> None:
    tel, taz = _target_elev(args), _target_az(args)
    if tel is None and taz is None:
        sys.exit("Need at least one of --elev / --ratio or --shadow-bearing / --sun-azimuth")
    t0 = _to_utc(args.time, args.tz)
    times = _tol_times(t0, args.time_tol)
    s, w, n, e = args.bbox
    step = args.step
    pts = []
    lat = s
    while lat <= n + 1e-9:
        lon = w
        while lon <= e + 1e-9:
            if _matches(lat, lon, times, tel, args.tol, taz, args.az_tol):
                pts.append((round(lat, 4), round(lon, 4)))
            lon += step
        lat += step
    ss = subsolar_point(t0)
    out = {"utc": t0.isoformat(timespec="minutes"), "target_elev": None if tel is None else round(tel, 2),
           "target_sun_azimuth": None if taz is None else round(taz, 1), "subsolar_point": [round(ss[0], 3), round(ss[1], 3)],
           "equal_elev_circle_radius_km": None if tel is None else round((90 - tel) * 111.195, 0),
           "grid_step_deg": step, "matched_points": len(pts)}
    if pts:
        lats, lons = [p[0] for p in pts], [p[1] for p in pts]
        out["matched_bbox"] = [min(lats), min(lons), max(lats), max(lons)]
        cols: dict[float, list[float]] = {}
        for la, lo in pts:
            cols.setdefault(round(lo, 2), []).append(la)
        every = max(1, len(cols) // 12)
        out["lat_range_by_lon"] = {f"{lo:.2f}": [min(v), max(v)] for i, (lo, v) in enumerate(sorted(cols.items())) if i % every == 0}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if args.points:
        args.points.write_text(json.dumps({f"p{i}": list(p) for i, p in enumerate(pts)}), encoding="utf-8")
        print(f"points -> {args.points}")
    if args.mosaic:
        _draw(args.mosaic, pts, step, args.out or args.mosaic.with_name(args.mosaic.stem + "_sun.jpg"))


def _draw(mosaic: Path, pts, step, out: Path) -> None:
    from PIL import Image, ImageDraw
    from tiles import Mosaic
    m = Mosaic(mosaic)
    im = Image.open(mosaic).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for la, lo in pts:
        x0, y0 = m.to_px(la + step / 2, lo - step / 2)
        x1, y1 = m.to_px(la - step / 2, lo + step / 2)
        d.rectangle([x0, y0, x1, y1], fill=(255, 210, 0, 90))
    Image.alpha_composite(im, ov).convert("RGB").save(out, quality=88)
    print(f"map -> {out}")


def _day_steps(day: date, tz, step_min: int):
    """Every step_min minutes of one local day, as real instants labelled in local time. Stepping the wall clock scanned
    02:xx and 03:xx as the same instant on a spring-forward day and skipped an hour on a fall-back day."""
    t = datetime(day.year, day.month, day.day, tzinfo=tz).astimezone(timezone.utc)
    nxt = day + timedelta(days=1)
    end = datetime(nxt.year, nxt.month, nxt.day, tzinfo=tz).astimezone(timezone.utc)
    while t < end:
        yield t.astimezone(tz)
        t += timedelta(minutes=step_min)


def _scan_day(lat, lon, day: date, tz: ZoneInfo, tel, tol, taz, az_tol, step_min: int):
    """Returns the matching time windows in this day [(start, end, midpoint azimuth, midpoint elevation angle)]."""
    wins, cur = [], None
    for lt in _day_steps(day, tz, step_min):
        az, el = sun_position(lat, lon, lt.astimezone(timezone.utc))
        ok = el > 0 and (tel is None or abs(el - tel) <= tol) and (taz is None or (el < ZENITH_LIMIT and _ang_diff(az, taz) <= az_tol))
        if ok:
            cur = [lt, lt, []] if cur is None else [cur[0], lt, cur[2]]
            cur[2].append((az, el))
        elif cur is not None:
            wins.append(cur)
            cur = None
    if cur is not None:
        wins.append(cur)
    res = []
    for a, b, vals in wins:
        az, el = vals[len(vals) // 2]
        res.append((a, b, az, el))
    return res


def cmd_when(args) -> None:
    tel, taz = _target_elev(args), _target_az(args)
    if tel is None and taz is None:
        sys.exit("Need at least one of --elev / --ratio or --shadow-bearing / --sun-azimuth")
    tz = ZoneInfo(args.tz) if args.tz else timezone.utc
    lat, lon = args.at
    if args.dates:
        a, b = (date.fromisoformat(x) for x in args.dates.split(":"))
        days = [a + timedelta(days=i) for i in range((b - a).days + 1)]
    else:
        days = [date.fromisoformat(args.date)]
    hits = 0
    for d in days:
        for s, e, az, el in _scan_day(lat, lon, d, tz, tel, args.tol, taz, args.az_tol, args.step_min):
            hits += 1
            mid = s + (e - s) / 2
            _, e1 = sun_position(lat, lon, (mid - timedelta(minutes=5)).astimezone(timezone.utc))
            _, e2 = sun_position(lat, lon, (mid + timedelta(minutes=5)).astimezone(timezone.utc))
            rate = abs(e2 - e1) / 10
            sens = f"  elevation angle changes {rate:.2f}° per minute, 1° off ≈ {1 / rate:.0f} minutes" if rate > 1e-3 else "  elevation angle barely changes around noon; time resolution is poor"
            print(f"{d} {s:%H:%M}–{e:%H:%M}  sun azimuth {az:5.1f}°  elevation {el:4.1f}°  shadow bearing {(az + 180) % 360:5.1f}°  "
                  f"shadow ratio 1:{shadow_ratio(el):.2f}{sens}")
    if not hits:
        print("No matching times (loosen --tol / --az-tol, or check whether the time zone or bearing is backwards)")


def cmd_dish(args) -> None:
    sat = args.sat
    if args.at:
        lat, lon = args.at
        az, el = dish_pointing(lat, lon, sat)
        print(f"Place {lat},{lon} pointing at the satellite at longitude {sat}°E: azimuth {az:.1f}°, elevation angle {el:.1f}°")
        return
    if args.azimuth is None or args.lat is None:
        sys.exit("Forward calculation: give --at; working back to longitude: give --lat and --azimuth")
    best = []
    for i in range(-1800, 1801):
        lon = i / 10
        az, el = dish_pointing(args.lat, lon, sat)
        if el > 0 and _ang_diff(az, args.azimuth) <= args.az_tol:
            best.append((lon, az, el))
    if not best:
        print("No longitude at this latitude matches (the dish may point at a different satellite)")
        return
    print(f"Latitude {args.lat}, dish azimuth {args.azimuth}±{args.az_tol}° to the satellite at longitude {sat}°E → longitude range {best[0][0]}° ~ {best[-1][0]}°, "
          f"elevation angle about {best[len(best) // 2][2]:.0f}°")


def cmd_facing(args) -> None:
    """Which walls are lit / shaded → camera heading range. A wall is lit ⟺ |sun azimuth − wall normal| < 90°.

    Walls are described by "which way they face in the frame": camera=faces the camera (normal = heading+180), left=faces frame left (heading−90),
    right=faces frame right (heading+90), away=faces away from the camera (normal = heading).
    """
    lat, lon = args.at
    t = _to_utc(args.time, args.tz)
    az, el = sun_position(lat, lon, t)
    if el >= ZENITH_LIMIT:
        print(ZENITH_NOTE)
        return
    if el <= 0:
        print(f"The sun is below the horizon at this time (elevation {el:.1f}°); the lit-face method doesn't apply")
        return
    offs = {"camera": 180.0, "left": -90.0, "right": 90.0, "away": 0.0}
    lit = [w for w in (args.lit or "").split(",") if w]
    shaded = [w for w in (args.shaded or "").split(",") if w]
    bad = [w for w in lit + shaded if w not in offs]
    if bad:
        sys.exit(f"Walls can only be camera/left/right/away, got: {bad}")
    ok = []
    for h in range(0, 360):
        good = True
        for w in lit:
            if _ang_diff(az, (h + offs[w]) % 360) >= 90 - args.margin:
                good = False
        for w in shaded:
            if _ang_diff(az, (h + offs[w]) % 360) <= 90 + args.margin:
                good = False
        if good:
            ok.append(h)
    print(f"Sun azimuth {az:.1f}°, elevation {el:.1f}° (shadow bearing {(az + 180) % 360:.1f}°)")
    if not ok:
        print("No heading satisfies all these lit/shaded conditions: check whether you misread which wall is lit, or whether the time / time zone is wrong (the photo may also be a composite)")
        return
    runs, start = [], ok[0]
    for a, b in zip(ok, ok[1:] + [None]):
        if b is None or b != a + 1:
            runs.append((start, a))
            start = b
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == 359:      # merge across north
        runs = [(runs[-1][0] - 360, runs[0][1])] + runs[1:-1]
    print("Possible camera heading ranges: " + ", ".join(f"{a % 360}°–{b % 360}°" for a, b in runs))
    print("Tip: at the range edges the walls are nearly parallel to the sunlight and the light/dark difference is small; don't treat them as hard edges (--margin sets how conservative)")


def cmd_street(args) -> None:
    """Measure the angle in a top-down view: clockwise from the street direction to the shadow direction. If you can't tell clockwise from counterclockwise, list both (--both)."""
    tz = ZoneInfo(args.tz) if args.tz else timezone.utc
    lat, lon = args.at
    tel = _target_elev(args)
    day = date.fromisoformat(args.date)
    rows = []
    for lt in _day_steps(day, tz, args.step_min):
        az, el = sun_position(lat, lon, lt.astimezone(timezone.utc))
        if not 2 < el < ZENITH_LIMIT or (tel is not None and abs(el - tel) > args.tol):
            continue
        shadow = (az + 180) % 360
        cands = {round((shadow - args.shadow_rel) % 180)}
        if args.both:
            cands.add(round((shadow + args.shadow_rel) % 180))
        rows.append((lt, az, el, shadow, sorted(cands)))
    if not rows:
        print("No matching times (loosen the elevation angle tolerance, or check the date / time zone)")
        return
    step = max(1, len(rows) // 16)
    for k, (lt, az, el, shadow, cands) in enumerate(rows):
        if k % step and k != len(rows) - 1:
            continue
        half = "morning" if az < 180 else "afternoon"      # sun east of the meridian; clock noon can be hours off solar noon
        print(f"{lt:%H:%M} {half}  sun {az:5.1f}°/{el:4.1f}°  shadow bearing {shadow:5.1f}°  → street orientation "
              + " or ".join(f"{c}°–{c + 180}°" for c in cands))
    print("Street orientation is given as 0–180° (47° means northeast–southwest). You must keep both the morning and the afternoon group, unless other evidence tells morning from afternoon.")



def _px_angle(x: float, width: float, hfov: float) -> float:
    """Horizontal angle (°, right positive) of pixel column x relative to the frame center."""
    f = (width / 2) / math.tan(math.radians(hfov) / 2)
    return math.degrees(math.atan((x - width / 2) / f))


def _arc(angles: list[float]) -> tuple[float, float]:
    """The shortest clockwise arc holding every angle, as (start, end) in [0, 360). Plain min/max turns a range that
    crosses north, such as 358°–1°, into its complement 1°–358°; the arc starts after the widest gap instead."""
    a = sorted(x % 360 for x in angles)
    gaps = [(a[(i + 1) % len(a)] - a[i]) % 360 for i in range(len(a))]
    i = max(range(len(a)), key=gaps.__getitem__)
    return a[(i + 1) % len(a)], a[i]


def cmd_compass(args) -> None:
    """Sun in the frame → camera heading, and the true bearing of any pixel column in the frame (tower, chimney, intersection).

    Time given: use the sun azimuth at that moment directly (if the date is uncertain, give a range with --dates and the bearing becomes a range too).
    No time given: compute the morning and evening stretches of each day in --dates where the sun elevation is between 0 and --elev-max separately; list both the sunrise and the sunset group.
    """
    lat, lon = args.at
    tz = ZoneInfo(args.tz) if args.tz else timezone.utc
    clock = None
    if args.time:
        # Keep seconds and any explicit UTC offset when scanning dates.
        stamp = args.time if "T" in args.time else "2000-01-01T" + args.time
        clock = _local_time(stamp, args.tz)
    if args.dates:
        a, b = (date.fromisoformat(x) for x in args.dates.split(":"))
    elif clock and "T" in args.time:
        a = b = clock.date()
    else:
        a, b = date(2025, 1, 1), date(2025, 12, 31)
        print("No date given: computing over the whole year. Posting time is not capture time; when phenology, clothing or snow can pin down the season, narrow it with --dates")
    groups: dict[str, list[float]] = {}
    if args.elev and ":" not in args.elev:
        sys.exit(f"--elev {args.elev}: give the sun elevation as a range lo:hi (e.g. {args.elev}:{args.elev}), "
                 "read from how high the sun stands above the horizon")
    lo_el, hi_el = (float(x) for x in args.elev.split(":")) if args.elev else (None, None)
    dropped: list[date] = []
    d = a
    skipped_zenith = False
    while d <= b:
        if clock:
            lt = datetime.combine(d, clock.timetz())
            az, el = sun_position(lat, lon, lt.astimezone(timezone.utc))
            if el >= ZENITH_LIMIT:
                skipped_zenith = True
            elif (el > -1 if lo_el is None else lo_el <= el <= hi_el):
                groups.setdefault(lt.strftime("%H:%M"), []).append(az)
            elif lo_el is not None:
                dropped.append(d)
        else:
            for lt in _day_steps(d, tz, 4):
                az, el = sun_position(lat, lon, lt.astimezone(timezone.utc))
                if (0 < el <= args.elev_max) if lo_el is None else (lo_el <= el <= hi_el):
                    if el >= ZENITH_LIMIT:
                        skipped_zenith = True
                        continue
                    groups.setdefault("morning (sunrise side)" if az < 180 else "evening (sunset side)", []).append(az)
        d += timedelta(days=max(1, args.step_days))
    if skipped_zenith:
        print(ZENITH_NOTE)
        if not groups:
            return
    if dropped:
        runs, s0 = [], dropped[0]
        for x, y in zip(dropped, dropped[1:] + [None]):
            if y is None or (y - x).days > max(1, args.step_days):
                runs.append((s0, x))
                s0 = y
        print("Dates excluded because the sun elevation is outside --elev: " + ", ".join(f"{p:%m-%d}–{q:%m-%d}" for p, q in runs))
    if not groups:
        print("No matching sun position on these dates (sun below the horizon, or --elev / --elev-max too narrow)")
        return
    h0, h1 = (float(x) for x in (args.hfov.split(":") if ":" in args.hfov else (args.hfov, args.hfov)))   # one value = a known FOV
    xs = [float(v) for s in (args.x or []) for v in s.split(",")]
    for name, azs in groups.items():
        lo, hi = _arc(azs)
        cands = []
        for hf in (h0, h1):
            off = _px_angle(args.sun_x, args.width, hf)
            cands += [lo - off, hi - off]
        c0, c1 = _arc(cands)
        print(f"{name}: sun azimuth {lo:.1f}°–{hi:.1f}°; sun at frame x={args.sun_x:.0f} (offset from center "
              f"{_px_angle(args.sun_x, args.width, h0):+.1f}° to {_px_angle(args.sun_x, args.width, h1):+.1f}°)"
              f" → camera heading about {round(c0) % 360}°–{round(c1) % 360}°")
        for x in xs:
            bs = []
            for hf in (h0, h1):
                rel = _px_angle(x, args.width, hf) - _px_angle(args.sun_x, args.width, hf)
                bs += [lo + rel, hi + rel]
            b0, b1 = _arc(bs)
            print(f"    object at x={x:.0f}: bearing about {round(b0) % 360}°–{round(b1) % 360}° (relative to the sun "
                  f"{_px_angle(x, args.width, h0) - _px_angle(args.sun_x, args.width, h0):+.1f}° to "
                  f"{_px_angle(x, args.width, h1) - _px_angle(args.sun_x, args.width, h1):+.1f}°)")
    print("When a range crosses north (e.g. 350°–10°), read it clockwise. If the field of view is uncertain, widen --hfov; when the sunrise and sunset groups can't be told apart, you must build top-down templates for both headings.")


def panel_hemisphere(facing: float) -> tuple[str, str]:
    """(hemisphere, reason) from the compass bearing a fixed panel faces: panels face the equator, so south = north hemisphere."""
    to_south, to_north = _ang_diff(facing, 180.0), _ang_diff(facing, 0.0)
    if to_south <= 60:
        return "N", f"faces {facing:.0f}° (within {to_south:.0f}° of south): the equator is south, so the northern hemisphere"
    if to_north <= 60:
        return "S", f"faces {facing:.0f}° (within {to_north:.0f}° of north): the equator is north, so the southern hemisphere"
    return "?", f"faces {facing:.0f}°, more than 60° from both north and south: an east-west or roof-pitch layout says nothing about the hemisphere"


def panel_latitude(tilt: float) -> tuple[float, float, float]:
    """(best, low, high) |latitude| in degrees from a fixed tilt, with the common annual-yield rule tilt ≈ 0.76·|lat| + 3.1°.
    Installers deviate by roughly ±10° of tilt, which the band carries; a low tilt only says the site is near the equator."""
    best = max(0.0, (tilt - 3.1) / 0.76)
    return best, max(0.0, (tilt - 10 - 3.1) / 0.76), min(90.0, (tilt + 10 - 3.1) / 0.76)


def cmd_panel(args) -> None:
    hemi, why = panel_hemisphere(args.facing)
    print(f"Facing: {why}")
    if args.tilt is None:
        return
    best, lo, hi = panel_latitude(args.tilt)
    if (args.tilt - 3.1) / 0.76 > 90 or lo >= 90:
        print(f"Tilt {args.tilt:g}° is steeper than any latitude-optimised fixed panel (the rule tops out near 69° at the poles): a facade, "
              "a snow-shedding or a wall-mounted panel; it says nothing about latitude")
        return
    if args.tilt < 12:
        print(f"Tilt {args.tilt:g}° is nearly flat: consistent with the tropics (|latitude| below about {hi:.0f}°), or with a panel lying on a flat roof, so it says little")
    else:
        side = {"N": "N", "S": "S", "?": "N or S"}[hemi]
        print(f"Tilt {args.tilt:g}° → |latitude| about {best:.0f}° (band {lo:.0f}°–{hi:.0f}°{', ' + side if hemi != '?' else ''})")
    print("Weak clue: panels on a pitched roof copy the roof, trackers and east-west arrays don't aim at the equator, and the tilt rule varies by country and "
          "by whether the system is sized for summer, winter or annual yield. Use it to rank hemispheres and latitude bands, never to exclude")


def glare_bearing(sun_az: float, normal: float) -> float:
    """Bearing the glare appears at, seen from the place the reflected beam lands, for a vertical mirror whose outward normal is `normal`:
    the viewer looks back along 2n + 180 − sun azimuth, and sees the sun image at the sun's elevation."""
    return (2 * normal + 180 - sun_az) % 360


def normal_from_glare(sun_az: float, seen: float) -> list[float]:
    """The two normals (n and n + 180) of a vertical mirror that sends the sun toward a viewer looking along `seen`; invert glare_bearing."""
    n = ((seen + sun_az - 180) / 2) % 180
    return [n, n + 180]


def cmd_reflect(args) -> None:
    lat, lon = args.at
    t = _to_utc(args.time, args.tz)
    az, el = sun_position(lat, lon, t)
    if el >= ZENITH_LIMIT:
        print(ZENITH_NOTE)
        return
    print(f"Sun azimuth {az:.1f}°, elevation {el:.1f}° (shadow bearing {(az + 180) % 360:.1f}°)")
    if el <= 0:
        print("The sun is below the horizon: no direct reflection")
        return
    if args.water:
        print(f"Water: the glitter path runs from the observer straight toward bearing {az:.0f}° (the sun's azimuth), "
              f"centred under the sun: its mirror image sits {el:.1f}° below the horizon. A glitter path in a photo therefore gives the camera heading "
              f"(±the field of view) without any shadow; when it is off-centre, the camera heading is {az:.0f}° minus how many degrees right of the frame centre it appears (plus, if left)")
        print(f"Rough water spreads the glitter wider (up to ±{min(25.0, el * 0.8 + 3):.0f}° across for a choppy sea) and lower waves shorten it")
    if args.wall_normal is not None:
        b = glare_bearing(az, args.wall_normal)
        lit = _ang_diff(az, args.wall_normal) < 90
        if not lit:
            print(f"A wall facing {args.wall_normal:.0f}° is in shade at this time (the sun is behind it): no glare off it")
        else:
            print(f"Glass facing {args.wall_normal:.0f}°: a viewer who stands where the reflected beam lands, looking along {b:.0f}°, sees the sun's image in "
                  f"the window at elevation {el:.1f}° (the beam lands on the ground in front of the wall, along bearing {(2 * args.wall_normal - az) % 360:.0f}°)")
            print(f"Glare is strongest when the viewer is within a few degrees of that line; curved or tinted facades smear it")
    if args.glare_seen is not None:
        cands = normal_from_glare(az, args.glare_seen)
        toward_viewer = (args.glare_seen + 180) % 360                         # the viewer is on the wall's outward side, in this direction from it
        outward = min(cands, key=lambda n: _ang_diff(n, toward_viewer))
        if _ang_diff(az, outward) >= 88:
            print(f"Degenerate: looking along {args.glare_seen:.0f}° is looking at the sun's own azimuth ({az:.0f}°); the only glass that sends the sun along "
                  "that line would be edge-on to the sun, which doesn't reflect it. The glare must come from the sun itself, haze or another source: "
                  "no wall direction can be inferred from it")
            return
        print(f"A glare seen looking along {args.glare_seen:.0f}° comes off glass whose outward normal is {outward:.0f}° "
              f"(a vertical surface facing {outward:.0f}°; the other solution, {(outward + 180) % 360:.0f}°, points away from the viewer)")
        print(f"The glass wall itself runs along {(outward + 90) % 180:.0f}°/{(outward + 90) % 180 + 180:.0f}°; with a street or building footprint "
              "on the map, which wall faces that way is a bearing check: `geo.py bearings`")
    if not args.water and args.wall_normal is None and args.glare_seen is None:
        sys.exit("Give --water, --wall-normal <bearing the glass faces>, or --glare-seen <bearing you look along when the glare appears>")


def project_direction(az: float, el: float, heading: float, pitch: float, width: float, height: float, hfov: float,
                      horizon_row: float | None = None) -> tuple[float, float, bool]:
    """Pixel (x, y) of the direction (azimuth ° / elevation °) seen by a camera pointing at `heading` ° with `pitch` ° (+ up), roll ignored.
    The third value is False when the direction is behind the camera (the pixel is then the mirror image and must not be drawn).
    horizon_row replaces the pitch: the level horizon is that row (pitch = atan((row − height/2)/f))."""
    f = (width / 2) / math.tan(_R(hfov) / 2)
    if horizon_row is not None:
        pitch = _D(math.atan((horizon_row - height / 2) / f))
    a, e, h, p = _R(az), _R(el), _R(heading), _R(pitch)
    v = (math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e))
    fwd = (math.cos(p) * math.sin(h), math.cos(p) * math.cos(h), math.sin(p))
    right = (math.cos(h), -math.sin(h), 0.0)
    up = (-math.sin(p) * math.sin(h), -math.sin(p) * math.cos(h), math.cos(p))
    dot = lambda a_, b_: sum(x * y for x, y in zip(a_, b_))
    zc = dot(v, fwd)
    if zc <= 1e-6:
        return math.nan, math.nan, False
    return width / 2 + f * dot(v, right) / zc, height / 2 - f * dot(v, up) / zc, True


def cmd_overlay(args) -> None:
    from PIL import Image, ImageDraw, ImageFont
    from _image import open_photo
    im = open_photo(args.image).convert("RGB")
    W, H = im.size
    lat, lon = args.at
    t = _to_utc(args.time, args.tz)
    tz = ZoneInfo(args.tz) if args.tz else _local_time(args.time, None).tzinfo
    sz = max(W, H) / 1000
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.load_default(size=max(14, int(17 * sz)))
    except TypeError:
        font = ImageFont.load_default()
    lw = max(2, int(2.5 * sz))

    def label(xy, text, fill=(255, 255, 255), anchor="la"):
        d.text(xy, text, fill=fill, font=font, anchor=anchor, stroke_width=max(2, lw - 1), stroke_fill=(0, 0, 0))

    def proj(az, el):
        return project_direction(az, el, args.heading, args.pitch, W, H, args.hfov, args.horizon_row)

    f = (W / 2) / math.tan(_R(args.hfov) / 2)
    pitch = _D(math.atan((args.horizon_row - H / 2) / f)) if args.horizon_row is not None else args.pitch
    if args.horizon_row is not None:
        for x in range(0, W, int(lw * 14)):
            d.line([(x, args.horizon_row), (x + lw * 7, args.horizon_row)], fill=(110, 200, 255), width=lw)
    def day_path(day: datetime, colour, hourly: bool, tag: str | None = None) -> None:
        """The sun's path across the frame on `day` (UTC midnight of the local date), every 10 minutes."""
        prev, first = None, None
        end = local_midnight(day.astimezone(tz).date() + timedelta(days=1))
        for k in range(math.ceil((end - day).total_seconds() / 600)):
            tt = day + timedelta(minutes=10 * k)
            az_, el_ = sun_position(lat, lon, tt)
            x_, y_, front_ = proj(az_, el_)
            ok = el_ > 0 and front_
            if ok and prev is not None and abs(x_ - prev[0]) < W and abs(y_ - prev[1]) < H:
                d.line([prev, (x_, y_)], fill=colour, width=lw)
            prev = (x_, y_) if ok else None
            if ok and first is None and 0 <= x_ < W and 40 <= y_ < H:
                first = (x_, y_)
            if ok and (-0.2 * W <= x_ <= 1.2 * W) and (-0.2 * H <= y_ <= 1.2 * H):
                if hourly and k % 6 == 0:
                    r_ = lw * 2
                    d.ellipse([x_ - r_, y_ - r_, x_ + r_, y_ + r_], fill=colour, outline=(0, 0, 0))
                    label((x_ + r_ + 3, y_ - r_), tt.astimezone(tz).strftime("%H:%M"), fill=(255, 225, 120))
        if tag and first is not None:                                     # label the path where it first enters the frame
            label((first[0], first[1] - lw * 3), tag, fill=colour, anchor="ms" if first[0] > 150 else "ls")

    def local_midnight(dd: date) -> datetime:
        """00:00 local time of that date as an aware UTC datetime (daylight-saving offsets of that very midnight)."""
        return datetime(dd.year, dd.month, dd.day, tzinfo=tz).astimezone(timezone.utc)

    if args.seasons:                                                      # the same view on the solstices and the equinox: how the season moves the sun
        yr = t.astimezone(tz).year
        n_hemi = lat >= 0
        for dd, name, col in ((date(yr, 6, 21), "summer solstice" if n_hemi else "winter solstice", (255, 150, 90)),
                              (date(yr, 3, 20), "equinox", (170, 220, 255)),
                              (date(yr, 12, 21), "winter solstice" if n_hemi else "summer solstice", (130, 160, 255))):
            day_path(local_midnight(dd), col, False, f"{name} {dd.day} {dd.strftime('%b')}")
    day0 = local_midnight(t.astimezone(tz).date())
    day_path(day0, (255, 205, 70), True)
    az, el = sun_position(lat, lon, t)
    x, y, front = proj(az, el)
    rel = (az - args.heading + 180) % 360 - 180
    if el <= 0:
        msg = f"sun below the horizon (elevation {el:.1f}°)"
    elif el >= ZENITH_LIMIT:
        msg = ZENITH_NOTE
    elif not front:
        msg = f"the sun is behind the camera ({rel:+.0f}° from the heading, elevation {el:.1f}°)"
    else:
        r = lw * 6
        inside = 0 <= x < W and 0 <= y < H
        if inside:
            d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 60, 40), width=lw + 1)
            d.line([(x - r * 1.8, y), (x + r * 1.8, y)], fill=(255, 60, 40), width=lw)
            d.line([(x, y - r * 1.8), (x, y + r * 1.8)], fill=(255, 60, 40), width=lw)
            label((x + r * 2, y + r * 0.3), f"sun {t.astimezone(tz):%H:%M} az {az:.0f}° el {el:.0f}°", fill=(255, 120, 100))
        if not inside:
            ex, ey = min(max(x, r * 2), W - r * 2), min(max(y, r * 2 + font.size * 3 if hasattr(font, "size") else 80), H - r * 2)
            d.ellipse([ex - r, ey - r, ex + r, ey + r], outline=(255, 60, 40), width=lw + 1)
            side = "left" if x < 0 else "right" if x >= W else ""
            where = f"{'above' if y < 0 else 'below' if y >= H else ''}{' ' if side and (y < 0 or y >= H) else ''}{side}"
            anchor, lx = ("ra", ex - r - 4) if ex > W * 0.6 else ("la", ex + r + 4)
            label((lx, ey - r), f"sun is off-frame ({where})", fill=(255, 120, 100), anchor=anchor)
        msg = (f"sun at pixel ({x:.0f}, {y:.0f}): {'inside' if inside else 'outside'} the frame, {rel:+.0f}° from the heading, "
               f"elevation {el:.1f}°")
    # where shadows converge: the horizon point opposite the sun, if it is in front of the camera
    sx, sy, sfront = proj((az + 180) % 360, 0.0)
    if sfront and 0 < el < ZENITH_LIMIT and 0 <= sx < W and 0 <= sy < H:
        d.ellipse([sx - lw * 3, sy - lw * 3, sx + lw * 3, sy + lw * 3], outline=(120, 255, 160), width=lw)
        label((sx + lw * 4, sy - lw * 10), f"shadows point here ({(az + 180) % 360:.0f}°)", fill=(150, 255, 180))
    label((lw * 3, lw * 3), f"{t.astimezone(tz).isoformat()}  heading {args.heading:.0f}°  hfov {args.hfov:g}°  pitch {pitch:+.1f}°", fill=(255, 255, 255))
    label((lw * 3, lw * 3 + font.size * 1.5 if hasattr(font, "size") else 30), msg, fill=(255, 215, 110))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    print(msg)
    print(f"wrote {out}")


def _neg_coords(argv: list[str]) -> list[str]:
    """argparse treats negative coordinates like -1.45,-48.5 as option names; a leading space makes them plain values (float ignores the space). Every southern- or western-hemisphere case needs this.
    Covers every value that starts with '-<digit>' (no option name does), e.g. compass --elev -2:5 as well as lat,lon pairs."""
    return [" " + a if re.match(r"^-\d", a) else a for a in argv]


def _check_inputs(ap: argparse.ArgumentParser, args) -> None:
    """Turn a malformed --tz/--date/--dates/--time/--bbox into a usage error that names the option, not a traceback."""
    tz = getattr(args, "tz", None)
    if tz:
        try:
            ZoneInfo(tz)
        except (ZoneInfoNotFoundError, ValueError):
            ap.error(f"--tz {tz!r}: not an IANA time zone (e.g. Europe/Madrid, Asia/Kolkata, UTC)")
    if getattr(args, "date", None):
        try:
            date.fromisoformat(args.date)
        except ValueError:
            ap.error(f"--date {args.date!r}: expected YYYY-MM-DD")
    if getattr(args, "dates", None):
        parts = args.dates.split(":")
        try:
            a, b = (date.fromisoformat(x) for x in parts) if len(parts) == 2 else (None, None)
        except ValueError:
            a = b = None
        if a is None or b is None or b < a:
            ap.error(f"--dates {args.dates!r}: expected a range YYYY-MM-DD:YYYY-MM-DD, earlier date first")
    if getattr(args, "time", None):
        stamp = args.time if args.cmd != "compass" or "T" in args.time else "2000-01-01T" + args.time
        try:
            _local_time(stamp, None)
        except ValueError:
            ap.error(f"--time {args.time!r}: expected an ISO time such as 2024-06-06T15:39 or 2024-06-06T15:39+02:00"
                     + (" (compass also takes a clock time 07:40)" if args.cmd == "compass" else ""))
    if getattr(args, "bbox", None) is not None and len(args.bbox) != 4:
        ap.error("--bbox: expected four numbers south,west,north,east")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("pos", help="sun position at a given place and time")
    p.add_argument("--at", type=_pair, required=True, help="lat,lon")
    p.add_argument("--time", required=True, help="2024-06-06T15:39, may include +08:00")
    p.add_argument("--tz", help="IANA time zone, e.g. Asia/Shanghai, Europe/Berlin")

    r = sub.add_parser("ratio", help="shadow ratio ↔ elevation angle")
    g = r.add_mutually_exclusive_group(required=True)
    g.add_argument("--shadow", type=float, help="shadow length for an object of height 1")
    g.add_argument("--elev", type=float)

    def targets(sp):
        sp.add_argument("--elev", type=float, help="sun elevation angle °")
        sp.add_argument("--ratio", type=float, help="shadow ratio (shadow length for an object of height 1); either this or --elev")
        sp.add_argument("--tol", type=float, default=2.0, help="elevation angle tolerance °, default 2")
        sp.add_argument("--shadow-bearing", type=float, help="compass bearing ° the shadow points to (from the object to the shadow tip)")
        sp.add_argument("--sun-azimuth", type=float, help="sun azimuth °; either this or --shadow-bearing")
        sp.add_argument("--az-tol", type=float, default=10.0, help="azimuth tolerance °, default 10")
        sp.add_argument("--tz")

    lo = sub.add_parser("locate", help="known time → find the band that matches the sun conditions")
    lo.add_argument("--time", required=True)
    targets(lo)
    lo.add_argument("--time-tol", type=float, default=0, help="uncertainty of the capture time in minutes (±)")
    lo.add_argument("--bbox", type=lambda s: tuple(map(float, s.split(","))), required=True, help="south,west,north,east")
    lo.add_argument("--step", type=float, default=0.1, help="grid step °, default 0.1 (about 11 km)")
    lo.add_argument("--points", type=Path, help="write matching points as {name:[lat,lon]}, for tiles.py mark")
    lo.add_argument("--mosaic", type=Path, help="base map from tiles.py fetch; the matching band is drawn on it")
    lo.add_argument("--out", type=Path)

    w = sub.add_parser("when", help="known place → work back to capture time / date")
    w.add_argument("--at", type=_pair, required=True)
    dg = w.add_mutually_exclusive_group(required=True)
    dg.add_argument("--date", help="single day 2024-10-01")
    dg.add_argument("--dates", help="date range 2024-01-01:2024-12-31")
    targets(w)
    w.add_argument("--step-min", type=int, default=2)

    d = sub.add_parser("dish", help="satellite dish pointing / work back to longitude from the pointing")
    d.add_argument("--sat", type=float, default=92.2, help="satellite longitude, default ChinaSat-9 92.2")
    d.add_argument("--at", type=_pair, help="lat,lon: forward calculation")
    d.add_argument("--lat", type=float, help="work back: known latitude")
    d.add_argument("--azimuth", type=float, help="work back: dish azimuth")
    d.add_argument("--az-tol", type=float, default=5.0)

    st = sub.add_parser("street", help="angle between shadow and street → street orientation candidates")
    st.add_argument("--at", type=_pair, required=True, help="any point in the city, lat,lon")
    st.add_argument("--date", required=True)
    st.add_argument("--shadow-rel", type=float, required=True, help="angle in a top-down view, clockwise from the street direction to the shadow direction; 90 if the shadow is perpendicular to the street")
    st.add_argument("--both", action="store_true", help="list both when you can't tell clockwise from counterclockwise")
    st.add_argument("--elev", type=float, help="measured sun elevation angle, used to keep only the matching times")
    st.add_argument("--ratio", type=float, help="shadow ratio; either this or --elev")
    st.add_argument("--tol", type=float, default=3.0)
    st.add_argument("--tz")
    st.add_argument("--step-min", type=int, default=10)

    fc = sub.add_parser("facing", help="which walls are lit → camera heading range")
    fc.add_argument("--at", type=_pair, required=True)
    fc.add_argument("--time", required=True)
    fc.add_argument("--tz")
    fc.add_argument("--lit", help="lit walls, comma-separated: camera,left,right,away")
    fc.add_argument("--shaded", help="shaded walls, same format")
    fc.add_argument("--margin", type=float, default=5, help="edge margin °, default 5")

    cp = sub.add_parser("compass", help="sun in the frame → camera heading, bearings of objects in the frame (lists sunrise and sunset groups when there is no time)")
    cp.add_argument("--at", type=_pair, required=True, help="any point in the candidate region, lat,lon")
    cp.add_argument("--time", help="clock time 07:40, or full 2024-09-20T07:40; if omitted, computes morning and evening groups for a low sun")
    cp.add_argument("--dates", help="date range 2024-09-01:2024-10-15; if omitted, uses the whole year")
    cp.add_argument("--step-days", type=int, default=3)
    cp.add_argument("--tz")
    cp.add_argument("--elev-max", type=float, default=12, help="when no time is given: upper limit of sun elevation ° (use 5–12 when the sun in the frame is close to the horizon)")
    cp.add_argument("--elev", help="sun elevation range ° lo:hi (estimate from how high the sun is above the horizon / tree line in the frame): with a time given, drops dates whose elevation doesn't fit; with no time, replaces 0–--elev-max")
    cp.add_argument("--sun-x", type=float, required=True, help="pixel column of the sun in the frame")
    cp.add_argument("--width", type=float, required=True, help="frame width (pixels)")
    cp.add_argument("--hfov", default="55:75", help="horizontal field of view range °; phone main camera about 65–75 in landscape, about 50–60 in portrait, narrower for crops / zoom")
    cp.add_argument("--x", action="append", help="pixel columns of objects to compute bearings for, comma-separated or repeated")

    pn = sub.add_parser("panel", help="solar panel tilt + facing → hemisphere and latitude band")
    pn.add_argument("--facing", type=float, required=True, help="compass bearing ° the panel faces (use compass / facing to turn what you see into a bearing)")
    pn.add_argument("--tilt", type=float, help="tilt from horizontal ° (flat = 0, vertical = 90); estimate from the side view")

    rf = sub.add_parser("reflect", help="sun glare in glass or on water → bearing and elevation where it appears / which way the glass faces")
    rf.add_argument("--at", type=_pair, required=True)
    rf.add_argument("--time", required=True)
    rf.add_argument("--tz")
    rf.add_argument("--water", action="store_true", help="a glitter path on water")
    rf.add_argument("--wall-normal", type=float, help="bearing ° a vertical glass face points to (its outward normal)")
    rf.add_argument("--glare-seen", type=float, help="bearing ° you look along when you see the glare in the window")

    ov = sub.add_parser("overlay", help="draw the sun, its path and the shadow direction on the photo")
    ov.add_argument("--image", required=True)
    ov.add_argument("--at", type=_pair, required=True)
    ov.add_argument("--time", required=True)
    ov.add_argument("--tz")
    ov.add_argument("--heading", type=float, required=True, help="compass bearing ° the camera points to")
    ov.add_argument("--hfov", type=float, required=True, help="horizontal field of view °")
    ov.add_argument("--pitch", type=float, default=0.0, help="camera pitch °, + looking up (ignored with --horizon-row)")
    ov.add_argument("--horizon-row", type=float, help="image row of the level horizon: pins the pitch")
    ov.add_argument("--seasons", action="store_true", help="also draw the paths of the two solstices and the equinox (how the season moves the sun)")
    ov.add_argument("--out", default="sun_overlay.png")

    args = ap.parse_args(_neg_coords(sys.argv[1:]))
    _check_inputs(ap, args)
    {"pos": cmd_pos, "ratio": cmd_ratio, "locate": cmd_locate, "when": cmd_when, "dish": cmd_dish,
     "street": cmd_street, "facing": cmd_facing, "compass": cmd_compass, "panel": cmd_panel, "reflect": cmd_reflect, "overlay": cmd_overlay}[args.cmd](args)


if __name__ == "__main__":
    # Chinese Windows outputs GBK by default: it crashes on m² or ñ, and the Chinese the agent reads is garbled
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
