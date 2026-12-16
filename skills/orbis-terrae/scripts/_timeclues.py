"""Time clues for intake: EXIF times and offsets, the GPS clock, capture times hidden in file names, UTC offset →
the time zones and countries that used it on that date, and the sun check (where the sun must have been if the
metadata is true). Standard library only; `tzdata` (declared by the callers) supplies the zone tables on systems
without /usr/share/zoneinfo (Windows).

Everything here is a hypothesis about the photo, never a fact: a camera clock can be wrong or left on the home time
zone, the GPS time stamp is the time of the last fix, and file names change when a photo is forwarded.
"""
from __future__ import annotations

import math
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

sys.path.insert(0, str(Path(__file__).parent))

EXIF_DT = re.compile(r"^\s*(\d{4})[:\-/](\d{2})[:\-/](\d{2})[ T](\d{2}):(\d{2}):(\d{2})")
OFFSET = re.compile(r"^\s*([+\-−])(\d{1,2}):?(\d{2})?\s*$")


def parse_exif_dt(s) -> datetime | None:
    """'2024:08:15 16:20:11' (EXIF) or ISO-like → naive datetime; None for blanks and the all-zero placeholder."""
    if not s:
        return None
    m = EXIF_DT.match(str(s).strip("\x00 "))
    if not m:
        return None
    try:
        dt = datetime(*(int(g) for g in m.groups()))
    except ValueError:
        return None
    return dt if dt.year > 1900 else None


def parse_offset(s) -> int | None:
    """'+08:00', '-0530', 'Z' → minutes east of UTC; None if absent or malformed (EXIF writes '   :  ' when unknown)."""
    if s is None:
        return None
    s = str(s).strip("\x00 ")
    if s in ("Z", "+00:00", "-00:00"):
        return 0
    m = OFFSET.match(s)
    if not m:
        return None
    sign = -1 if m.group(1) in "-−" else 1
    mins = int(m.group(2)) * 60 + int(m.group(3) or 0)
    return sign * mins if int(m.group(3) or 0) < 60 and mins <= 14 * 60 else None


def fmt_offset(mins: int) -> str:
    sign = "+" if mins >= 0 else "-"
    return f"{sign}{abs(mins) // 60:02d}:{abs(mins) % 60:02d}"


def gps_utc(datestamp, timestamp) -> datetime | None:
    """GPSDateStamp ('2024:08:15') + GPSTimeStamp ((16, 20, 11.5)) → aware UTC datetime."""
    try:
        y, mo, d = (int(x) for x in re.split(r"[:\-]", str(datestamp).strip("\x00 "))[:3])
        h, mi, s = (float(x) for x in timestamp)
        if not (0 <= h < 24 and 0 <= mi < 60 and 0 <= s < 60):
            return None
        return datetime(y, mo, d, tzinfo=timezone.utc) + timedelta(hours=h, minutes=mi, seconds=s)
    except Exception:  # noqa: BLE001
        return None


def derive_offset(local: datetime, utc: datetime) -> tuple[int | None, float]:
    """UTC offset implied by a local camera time and a UTC time of the same moment, rounded to 15 minutes.
    Returns (minutes or None when the result isn't a real offset, residual in minutes). A large residual means the
    two clocks don't describe the same moment (stale GPS fix, camera clock off)."""
    diff = (local - utc.replace(tzinfo=None)).total_seconds() / 60
    off = int(round(diff / 15) * 15)
    if abs(off) > 14 * 60:
        return None, diff
    return off, diff - off


# ---------------------------------------------------------------- zones

def _tab_text(name: str) -> str | None:
    for base in (Path("/usr/share/zoneinfo"), Path("/usr/lib/zoneinfo"), Path("/usr/share/lib/zoneinfo")):
        if (base / name).is_file():
            return (base / name).read_text(encoding="utf-8")
    try:
        import importlib.resources as res
        return res.files("tzdata").joinpath("zoneinfo", name).read_text(encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None


def _coord(s: str) -> tuple[float, float]:
    m = re.match(r"([+-])(\d{2})(\d{2})(\d{2})?([+-])(\d{3})(\d{2})(\d{2})?$", s)
    if not m:
        return 0.0, 0.0
    lat = int(m.group(2)) + int(m.group(3)) / 60 + int(m.group(4) or 0) / 3600
    lon = int(m.group(6)) + int(m.group(7)) / 60 + int(m.group(8) or 0) / 3600
    return (-lat if m.group(1) == "-" else lat), (-lon if m.group(5) == "-" else lon)


_ZONES: list[dict] | None = None


def zones() -> list[dict]:
    """[{zone, countries: [ISO alpha-2], lat, lon}] from zone1970.tab (falls back to zone.tab); [] if neither is found."""
    global _ZONES
    if _ZONES is None:
        out = []
        text = _tab_text("zone1970.tab") or _tab_text("zone.tab") or ""
        for line in text.splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            lat, lon = _coord(parts[1])
            out.append({"zone": parts[2], "countries": parts[0].split(","), "lat": lat, "lon": lon})
        _ZONES = out
    return _ZONES


def zones_with_offset(offset_min: int, when_utc: datetime) -> list[dict]:
    """Zones whose UTC offset at that instant (daylight saving included) equals offset_min."""
    out = []
    for z in zones():
        try:
            off = when_utc.astimezone(ZoneInfo(z["zone"])).utcoffset()
        except (ZoneInfoNotFoundError, ValueError, OSError):
            continue
        if off is not None and int(off.total_seconds() // 60) == offset_min:
            out.append(z)
    return out


def _real_offset(mins: int, when_utc: datetime) -> bool:
    """Did any time zone use this offset at that moment? Without zone tables: whole and half hours, and the 45-minute ones."""
    if zones():
        return bool(zones_with_offset(mins, when_utc))
    return mins % 30 == 0 or abs(mins) in (345, 525, 765, 825)


def countries_with_offset(offset_min: int, when_utc: datetime) -> list[str]:
    return sorted({c for z in zones_with_offset(offset_min, when_utc) for c in z["countries"]})


def _hav_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(min(1.0, math.sqrt(h)))


def nearest_zones(lat: float, lon: float, k: int = 3) -> list[tuple[str, float]]:
    """Time zones whose principal city is nearest the point, (zone, km). An approximation: near a border or in a
    large country with several zones the nearest city's zone can be the wrong one."""
    zs = sorted(((z["zone"], _hav_km((lat, lon), (z["lat"], z["lon"]))) for z in zones()), key=lambda t: t[1])
    return [(n, round(d)) for n, d in zs[:k]]


# ---------------------------------------------------------------- file names

FILENAME_PATTERNS = [
    # (regex, kind, clock): kind says what the time is; clock 'local' = camera/phone local time, 'utc' = epoch
    (re.compile(r"PXL_(\d{8})_(\d{6})"), "capture (Pixel, UTC)", "utc-stamp"),        # Pixel names carry UTC, not local time
    (re.compile(r"DJI_(\d{8})_?(\d{6})"), "capture (DJI)", "local"),
    (re.compile(r"(?:IMG|VID|MVIMG|PANO|BURST\d*)[_\-](\d{8})[_\-](\d{6})"), "capture", "local"),
    (re.compile(r"(?:Screenshot|Screen ?Shot|截屏|截图|スクリーンショット)[_\- ]*(\d{4})-?(\d{2})-?(\d{2})(?:[_\-]|\s+at\s+|\s+)(\d{1,2})[.\-:]?(\d{2})[.\-:]?(\d{2})"
                r"(?:[\s\u202f]*([AaPp][Mm]|上午|下午))?"), "screenshot", "local"),
    (re.compile(r"(?:IMG|VID)-(\d{8})-WA\d+"), "received/sent (WhatsApp)", "local"),
    (re.compile(r"(?:PHOTO|VIDEO)-(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})"), "received/sent (WhatsApp export)", "local"),
    (re.compile(r"photo_(\d{4})-(\d{2})-(\d{2})_(\d{2})-(\d{2})-(\d{2})"), "received/saved (Telegram)", "local"),
    (re.compile(r"signal-(\d{4})-(\d{2})-(\d{2})-(\d{2})(\d{2})(\d{2})"), "received/saved (Signal)", "local"),
    (re.compile(r"微信图片_(\d{14})"), "saved from WeChat", "local"),
    (re.compile(r"(?:mmexport|wx_camera_)(1\d{12})"), "exported/saved (WeChat), epoch", "utc"),
    (re.compile(r"(?<!\d)(\d{8})[_\-](\d{6})(?!\d)"), "capture (camera-style name)", "local"),
]


def filename_time(name: str) -> dict | None:
    """Capture/export time hidden in a file name: {"time", "kind", "clock", "pattern"} or None.
    'local' times carry no zone; WeChat's mmexport/wx_camera numbers are epoch milliseconds (UTC)."""
    stem = Path(name).stem
    for rx, kind, clock in FILENAME_PATTERNS:
        m = rx.search(stem)
        if not m:
            continue
        groups = list(m.groups())
        ampm = None
        if kind == "screenshot":
            ampm = groups.pop()
            hour = int(groups[3])
            if ampm and ampm.lower() in ("pm", "下午") and hour < 12:
                hour += 12
            elif ampm and ampm.lower() in ("am", "上午") and hour == 12:
                hour = 0
            groups[3] = f"{hour:02d}"
        digits = "".join(groups)
        try:
            if clock == "utc":
                t = datetime.fromtimestamp(int(digits) / 1000, tz=timezone.utc)
                if not 2010 <= t.year <= datetime.now().year + 1:
                    continue
                return {"time": t.isoformat(timespec="seconds"), "kind": kind, "clock": "utc", "pattern": m.group(0)}
            if len(digits) == 8:
                t = datetime.strptime(digits, "%Y%m%d")
                if not 1995 <= t.year <= datetime.now().year + 1:
                    continue
                return {"time": t.date().isoformat(), "kind": kind, "clock": "local (date only)", "pattern": m.group(0)}
            t = datetime.strptime(digits[:14], "%Y%m%d%H%M%S")
        except ValueError:
            continue
        if not 1995 <= t.year <= datetime.now().year + 1:
            continue
        if clock == "utc-stamp":
            return {"time": t.replace(tzinfo=timezone.utc).isoformat(timespec="seconds"), "kind": kind, "clock": "utc", "pattern": m.group(0)}
        return {"time": t.isoformat(timespec="seconds"), "kind": kind, "clock": "local", "pattern": m.group(0)}
    return None


# ---------------------------------------------------------------- sun

def sun_check(lat: float, lon: float, utc: datetime) -> dict:
    """Where the sun was at that place and moment: what the image must show if the metadata is true."""
    import sun  # stdlib-only module; imported late so this file loads without it
    az, el = sun.sun_position(lat, lon, utc)
    out = {"utc": utc.astimezone(timezone.utc).isoformat(timespec="seconds"), "at": [round(lat, 5), round(lon, 5)],
           "sun_azimuth": round(az, 1), "sun_elevation": round(el, 1)}
    if el >= sun.ZENITH_LIMIT:
        out.update(sun_azimuth=None, warning=sun.ZENITH_NOTE)
    elif el > 0:
        out["shadow_bearing"] = round((az + 180) % 360, 1)
        out["shadow_ratio"] = round(sun.shadow_ratio(el), 2)
    out["phase"] = ("day" if el > 6 else "golden hour" if el > 0 else "civil twilight" if el > -6
                    else "nautical twilight" if el > -12 else "astronomical twilight" if el > -18 else "night")
    # Sun at the same moment over the day, to say whether a small clock or time-zone error would change the picture
    noon = None
    best = -99.0
    base = utc.astimezone(timezone.utc) - timedelta(hours=12)    # the solar day around the photo, not the UTC calendar day
    for m in range(0, 24 * 60, 10):
        t = base + timedelta(minutes=m)
        e = sun.sun_position(lat, lon, t)[1]
        if e > best:
            best, noon = e, t
    out["max_elevation_that_day"] = round(best, 1)
    out["solar_noon_utc"] = noon.isoformat(timespec="minutes") if noon else None
    return out


def sun_table(lat: float, lon: float, day: date, offset_min: int, hours=range(5, 21)) -> list[dict]:
    """Hourly sun azimuth/elevation and shadow bearing at local clock hours of one day (for a date with no time)."""
    import sun
    rows = []
    for h in hours:
        utc = datetime(day.year, day.month, day.day, h, tzinfo=timezone.utc) - timedelta(minutes=offset_min)
        az, el = sun.sun_position(lat, lon, utc)
        if el <= -1:
            continue
        rows.append({"local": f"{h:02d}:00", "sun_azimuth": round(az) if el < sun.ZENITH_LIMIT else None, "sun_elevation": round(el, 1),
                     "shadow_bearing": round((az + 180) % 360) if 0 < el < sun.ZENITH_LIMIT else None,
                     "shadow_ratio": round(sun.shadow_ratio(el), 2) if 0 < el < sun.ZENITH_LIMIT else None})
    return rows


def resolve_utc(exif: dict) -> dict:
    """Best capture moment from exif.py output: {"local", "utc", "offset", "offset_source", "notes"}.
    offset_source: exif (OffsetTimeOriginal/OffsetTime), gps (derived from the GPS clock), gps-zone (nearest zone to the
    GPS position, approximate), gps-clock-only (UTC from the GPS clock: no camera time, or the two clocks disagree), none."""
    t = exif.get("time") or {}
    local = parse_exif_dt(t.get("original") or exif.get("DateTimeOriginal") or t.get("digitized") or exif.get("DateTime"))
    res: dict = {"local": local.isoformat(timespec="seconds") if local else None, "utc": None, "offset": None,
                 "offset_source": "none", "notes": []}
    gutc = gps_utc(*(t.get("gps_date"), t.get("gps_time"))) if t.get("gps_date") and t.get("gps_time") else None
    off = parse_offset(t.get("offset_original") or exif.get("OffsetTimeOriginal") or t.get("offset"))
    conflict = False
    if off is not None:
        res.update(offset=fmt_offset(off), offset_source="exif")
    elif local and gutc:
        o, resid = derive_offset(local, gutc)
        if o is not None and abs(resid) <= 5 and not _real_offset(o, gutc):
            conflict = True
            res["notes"].append(f"camera clock minus GPS clock is {fmt_offset(o)}, an offset no time zone used then: one clock is wrong; no offset derived")
        elif o is not None and abs(resid) <= 5:
            off = o
            res.update(offset=fmt_offset(o), offset_source="gps")
        else:
            conflict = True
            res["notes"].append(f"the GPS clock and the camera clock are {resid:+.0f} min off any whole-quarter-hour offset: "
                                "a stale GPS fix or a wrong camera clock; no offset derived")
    gps = exif.get("gps_wgs84")
    if conflict:
        # The two clocks disagree: guessing an offset from the zone would hide that. The GPS clock is UTC by construction.
        res.update(utc=gutc.isoformat(timespec="seconds"), offset_source="gps-clock-only")
        res["notes"].append("UTC taken from the GPS clock; the camera's local time is not trusted")
        return res
    if off is None and local and gps and abs(gps[0]) + abs(gps[1]) > 1e-3:
        lat, lon = gps
        near = nearest_zones(lat, lon, 1)
        if near:
            try:
                zi = ZoneInfo(near[0][0])
                o = local.replace(tzinfo=zi).utcoffset()
                off = int(o.total_seconds() // 60)
                res.update(offset=fmt_offset(off), offset_source="gps-zone", zone=near[0][0])
                res["notes"].append(f"offset from the time zone of the nearest zone city ({near[0][0]}, {near[0][1]} km): approximate near borders")
                # A clock change makes a wall time happen twice (autumn) or never (spring): say so instead of picking one silently
                o1 = local.replace(tzinfo=zi, fold=1).utcoffset()
                if o1 is not None and o1 != o:
                    m1 = int(o1.total_seconds() // 60)
                    back = local.replace(tzinfo=zi).astimezone(timezone.utc).astimezone(zi).replace(tzinfo=None)
                    if back == local:
                        res["offset_ambiguous"] = [fmt_offset(off), fmt_offset(m1)]
                        alt = (local - timedelta(minutes=m1)).replace(tzinfo=timezone.utc).isoformat(timespec="seconds")
                        res["notes"].append(f"{local:%Y-%m-%d %H:%M} is ambiguous in {near[0][0]}: the clock change repeats it "
                                            f"({fmt_offset(off)} first, then {fmt_offset(m1)}); UTC is the first, or {alt}")
                    else:
                        res["notes"].append(f"{local:%Y-%m-%d %H:%M} does not exist in {near[0][0]} (the clock jumped past it): "
                                            "the camera clock was probably not changed; UTC assumes the offset before the jump")
            except (ZoneInfoNotFoundError, ValueError):
                pass
    if local and off is not None:
        res["utc"] = (local - timedelta(minutes=off)).replace(tzinfo=timezone.utc).isoformat(timespec="seconds")
    elif gutc and not local:
        res["utc"] = gutc.isoformat(timespec="seconds")
        res["offset_source"] = "gps-clock-only"
    if gutc and res["utc"]:
        drift = (datetime.fromisoformat(res["utc"]) - gutc).total_seconds() / 60
        if abs(drift) > 5 and res["offset_source"] in ("exif", "gps-zone"):
            res["notes"].append(f"camera time (with its offset) and the GPS clock differ by {drift:+.0f} min: one of them is wrong")
    return res
