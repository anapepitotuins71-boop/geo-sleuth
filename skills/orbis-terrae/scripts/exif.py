#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif", "tzdata"]
# ///
"""Read photo metadata: GPS, capture time and its UTC offset, camera and lens, XMP/IPTC place fields, editing traces,
the embedded thumbnail. The first thing to do before geolocating.

  exif.py <photo> [<photo> ...] [--thumb-dir DIR]

- With GPS: gives WGS84 coordinates and the GCJ-02 conversion (for Amap/Tencent Maps) directly, but you still must check against the image (metadata can be edited).
  warnings flags GPS placeholders (0,0), void fixes and non-WGS84 datums; gps_accuracy_m is the phone's own error estimate when written.
  Inside mainland China some Android cameras store GCJ-02 instead of WGS84: if the WGS84 point is 300–600 m off the scene, try gps_if_stored_gcj02.
- Time: `time` holds the raw EXIF clocks (camera local time, offsets, the GPS clock in UTC); `capture` is the best capture moment:
  local time, UTC offset and where the offset came from (exif = OffsetTimeOriginal, gps = camera clock vs GPS clock,
  gps-zone = nearest time-zone city to the GPS point, approximate), the UTC time, and notes when the clocks disagree.
  Feed capture.utc to sun.py (`--time <utc> --tz UTC`). A camera clock is often wrong or left on the home time zone.
- filename_time: capture/export time hidden in the file name (IMG_20240815_162011, PXL_…, WhatsApp IMG-20240815-WA0003 = day it
  was sent, WeChat mmexport<epoch ms> = export moment in UTC, Screenshot_…). The name changes when a photo is forwarded.
- With 35mm equivalent focal length: can be fed to geo.py range / geometry.md to compute the field of view, no need to guess the zoom factor.
- xmp / iptc: place names a photographer or agency typed (City, State, Country, Sub-location), keywords, captions; drone
  telemetry (DJI: position, absolute/relative altitude, gimbal yaw and pitch = camera heading and tilt); panorama heading (GPano).
- edits / ai: editing software, modification time well after capture, AI-generation or Content Credentials (C2PA) markers.
- thumbnail: the small preview inside EXIF. When its aspect ratio differs from the image, the photo was cropped after it was taken
  and the thumbnail may show what was cut off: with --thumb-dir it is saved as <stem>_exif_thumb.jpg, look at it.
- size is the stored pixel size; a photo with an EXIF orientation also gets orientation and upright_size, the size as a viewer shows it,
  which is the frame the other scripts' pixel coordinates use (imgprep.py boxes, ocr.py, terrain.py ridge, pose.py points).
- WeChat, QQ and most social platforms strip metadata when forwarding; screenshots and rephotographed images have no metadata. Empty output is normal and means nothing.
  With no camera metadata, the hints (and jpeg_quality) say when the file looks recompressed by a platform or like a screenshot.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import re
import sys
from pathlib import Path

from PIL import ExifTags, Image, ImageChops, ImageStat

sys.path.insert(0, str(Path(__file__).parent))
import geo  # noqa: E402
import _timeclues as tc  # noqa: E402
from _image import orientation  # noqa: E402

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:  # without pillow-heif, HEIC can't be read; other formats work as usual
    pass

EDITORS = ("photoshop", "lightroom", "gimp", "snapseed", "picsart", "meitu", "美图", "醒图", "vsco", "facetune", "canva", "pixelmator",
           "affinity", "luminar", "capture one", "darktable", "rawtherapee", "afterlight", "lightx", "faceapp", "b612", "inshot", "polarr")
AI_MARKERS = (b"trainedAlgorithmicMedia", b"compositeWithTrainedAlgorithmicMedia", b"Stable Diffusion", b"stable-diffusion", b"Midjourney",
              b"DALL-E", b"DALL\xc2\xb7E", b"Adobe Firefly", b"ComfyUI", b"NovelAI", b"Google Imagen")   # never bare words like "Imagen" (Spanish for image)
# XMP fields worth reading: (key in output, regex alternatives for the element/attribute name)
XMP_FIELDS = {
    "city": ("photoshop:City",), "state": ("photoshop:State",), "country": ("photoshop:Country", "Iptc4xmpCore:CountryName"),
    "country_code": ("Iptc4xmpCore:CountryCode",), "location": ("Iptc4xmpCore:Location",), "headline": ("photoshop:Headline",),
    "date_created": ("photoshop:DateCreated", "xmp:CreateDate", "exif:DateTimeOriginal"), "creator_tool": ("xmp:CreatorTool",),
    "gps_latitude": ("exif:GPSLatitude",), "gps_longitude": ("exif:GPSLongitude",),
    "dji_latitude": ("drone-dji:GpsLatitude", "drone-dji:Latitude"), "dji_longitude": ("drone-dji:GpsLongitude", "drone-dji:GpsLongtitude", "drone-dji:Longitude"),
    "dji_abs_alt": ("drone-dji:AbsoluteAltitude",), "dji_rel_alt": ("drone-dji:RelativeAltitude",),
    "dji_gimbal_yaw": ("drone-dji:GimbalYawDegree",), "dji_gimbal_pitch": ("drone-dji:GimbalPitchDegree",), "dji_flight_yaw": ("drone-dji:FlightYawDegree",),
    "pano_projection": ("GPano:ProjectionType",), "pano_heading": ("GPano:PoseHeadingDegrees",),
    "description": ("dc:description",), "subject": ("dc:subject",), "title": ("dc:title",),
    "digital_source_type": ("Iptc4xmpExt:DigitalSourceType",),
}
IPTC_FIELDS = {(2, 90): "city", (2, 92): "sublocation", (2, 95): "province_state", (2, 100): "country_code", (2, 101): "country",
               (2, 120): "caption", (2, 25): "keywords", (2, 55): "date_created", (2, 60): "time_created", (2, 105): "headline",
               (2, 5): "object_name", (2, 80): "byline", (2, 110): "credit", (2, 115): "source"}
# libjpeg's standard luminance table, to estimate the quality a JPEG was saved at
STD_LUMA = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
            18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]


def _deg(v, ref) -> float:
    d, m, s = (float(x) for x in v)
    val = d + m / 60 + s / 3600
    return -val if str(ref).strip("\x00 ").upper() in ("S", "W") else val


def _str(v) -> str:
    if isinstance(v, bytes):
        if v[:8] in (b"ASCII\x00\x00\x00", b"UNICODE\x00", b"JIS\x00\x00\x00\x00\x00", b"\x00" * 8):   # UserComment header
            body = v[8:]
            enc = "utf-16" if v[:8] == b"UNICODE\x00" else "utf-8"
            return body.decode(enc, "replace").strip("\x00 ")
        return v.decode("utf-8", "replace").strip("\x00 ")
    return str(v).strip("\x00 ")


def _xp(v) -> str:
    """Windows XP* tags: UTF-16LE in a byte tuple."""
    try:
        b = bytes(v) if not isinstance(v, bytes) else v
        return b.decode("utf-16-le", "replace").strip("\x00 ")
    except Exception:  # noqa: BLE001
        return ""


def _xmp_bytes(im: Image.Image, path: Path) -> bytes:
    for k in ("xmp", "XML:com.adobe.xmp"):
        v = im.info.get(k)
        if v:
            return v if isinstance(v, bytes) else str(v).encode("utf-8", "replace")
    try:
        with open(path, "rb") as fh:
            raw = fh.read(4 << 20)
    except OSError:
        return b""
    a = raw.find(b"<x:xmpmeta")
    b = raw.find(b"</x:xmpmeta>", a)
    return raw[a:b + 12] if a >= 0 and b > a else b""


def _xmp_value(xmp: str, name: str) -> str | None:
    n = re.escape(name)
    m = re.search(rf'{n}="([^"]*)"', xmp)
    if m:
        return m.group(1)
    m = re.search(rf"<{n}>(.*?)</{n}>", xmp, re.S)
    if not m:
        return None
    inner = m.group(1)
    items = re.findall(r"<rdf:li[^>]*>(.*?)</rdf:li>", inner, re.S)
    val = "; ".join(i.strip() for i in items if i.strip()) if items else re.sub(r"<[^>]+>", "", inner).strip()
    return val or None


def _xmp_coord(s: str) -> float | None:
    """XMP GPS: '31,14.1234N' or '31,14,7.4N' or a plain decimal."""
    s = s.strip()
    try:
        return float(s)
    except ValueError:
        pass
    m = re.match(r"^(\d+(?:\.\d+)?),(\d+(?:\.\d+)?)(?:,(\d+(?:\.\d+)?))?([NSEW])$", s)
    if not m:
        return None
    v = float(m.group(1)) + float(m.group(2)) / 60 + float(m.group(3) or 0) / 3600
    return -v if m.group(4) in "SW" else v


def read_xmp(im: Image.Image, path: Path) -> dict:
    raw = _xmp_bytes(im, path)
    if not raw:
        return {}
    xmp = raw.decode("utf-8", "replace")
    out = {}
    for key, names in XMP_FIELDS.items():
        for n in names:
            v = _xmp_value(xmp, n)
            if v:
                out[key] = v[:300]
                break
    for a, b in (("gps_latitude", "gps_longitude"), ("dji_latitude", "dji_longitude")):
        if a in out and b in out:
            la, lo = _xmp_coord(out[a]), _xmp_coord(out[b])
            if la is not None and lo is not None:
                out[a.replace("latitude", "wgs84")] = [round(la, 7), round(lo, 7)]
    return out


def read_iptc(im: Image.Image) -> dict:
    try:
        from PIL import IptcImagePlugin
        info = IptcImagePlugin.getiptcinfo(im) or {}
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for k, name in IPTC_FIELDS.items():
        v = info.get(k)
        if v is None:
            continue
        vals = v if isinstance(v, list) else [v]
        txt = "; ".join(_str(x) for x in vals if _str(x))
        if txt:
            out[name] = txt[:300]
    return out


def jpeg_quality(im: Image.Image) -> int | None:
    """Estimated libjpeg quality (1–100) from the luminance quantization table; None if not a JPEG."""
    q = getattr(im, "quantization", None)
    if not q or 0 not in q:
        return None
    t = list(q[0])
    if len(t) != 64:
        return None
    scale = sum(t) / sum(STD_LUMA) * 100
    qual = (200 - scale) / 2 if scale <= 100 else 5000 / scale
    return max(1, min(100, round(qual)))


def thumbnail(im: Image.Image, ex, path: Path, thumb_dir: Path | None) -> dict | None:
    """The JPEG preview in IFD1. Its aspect differs from the image's when the photo was cropped after capture."""
    try:
        ifd1 = ex.get_ifd(ExifTags.IFD.IFD1)
        off, n = ifd1.get(0x0201), ifd1.get(0x0202)
        raw = im.info.get("exif") or b""
    except Exception:  # noqa: BLE001
        return None
    if not off or not n or not raw:
        return None
    base = 6 if raw[:6] == b"Exif\x00\x00" else 0
    data = raw[base + off: base + off + n]
    if not data.startswith(b"\xff\xd8"):
        return None
    import io
    try:
        th = Image.open(io.BytesIO(data))
        th.load()
    except Exception:  # noqa: BLE001
        return None
    W, H = im.size                 # the thumbnail is stored like the main image: compare stored frames
    ra, rt = W / H, th.width / th.height
    out = {"size": [th.width, th.height], "aspect_differs": abs(ra - rt) / ra > 0.03}
    # Compare stored frames. Heavy cropping and tone mapping can also cause a mismatch.
    size = (24, 24)
    small = im.resize(size).convert("RGB")
    delta = ImageChops.difference(small, th.resize(size).convert("RGB"))
    out["mean_rgb_difference"] = round(sum(ImageStat.Stat(delta).mean) / 3, 2)
    if thumb_dir and out["aspect_differs"]:
        thumb_dir.mkdir(parents=True, exist_ok=True)
        f = thumb_dir / f"{path.stem}_exif_thumb.jpg"
        f.write_bytes(data)
        out["file"] = str(f)
    return out


def _gps(g: dict, out: dict, warnings: list[str]) -> None:
    if not g or 2 not in g or 4 not in g:
        return
    try:
        lat, lon = _deg(g[2], g.get(1, "N")), _deg(g[4], g.get(3, "E"))
    except Exception as e:  # noqa: BLE001
        warnings.append(f"GPS present but unreadable ({e})")
        return
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        warnings.append(f"GPS out of range ({lat:.5f}, {lon:.5f}): corrupt or edited, not used")
        return
    status = _str(g.get(9, "")).upper()
    if abs(lat) < 1e-4 and abs(lon) < 1e-4:
        warnings.append("GPS is (0, 0) 'null island': a placeholder written without a fix, not a location (kept as gps_placeholder, not used)")
        out["gps_placeholder"] = [round(lat, 7), round(lon, 7)]
        return
    if status == "V":
        warnings.append("GPSStatus is V (void): the receiver reported no valid fix (kept as gps_placeholder, not used)")
        out["gps_placeholder"] = [round(lat, 7), round(lon, 7)]
        return
    out["gps_wgs84"] = [round(lat, 7), round(lon, 7)]
    out["gps_gcj02"] = [round(x, 7) for x in geo.convert(lat, lon, "wgs", "gcj")]
    if not geo._out_of_china(lat, lon):
        out["gps_if_stored_gcj02"] = [round(x, 7) for x in geo.convert(lat, lon, "gcj", "wgs")]
    datum = _str(g.get(18, ""))
    if datum and datum.replace("-", "").replace(" ", "").upper() not in ("WGS84", ""):
        out["gps_datum"] = datum
        warnings.append(f"GPS datum is {datum}, not WGS-84: convert before comparing with maps")
    if 6 in g:
        try:
            alt = round(float(g[6]), 1)
            ref = g.get(5, 0)    # GPSAltitudeRef: 0 = above sea level, 1 = below (GPSAltitude holds the absolute value)
            if isinstance(ref, (bytes, tuple)):
                ref = ref[0] if ref else 0
            out["altitude_m"] = -alt if ref == 1 and alt else alt
        except (TypeError, ValueError, ZeroDivisionError):
            pass
    if 17 in g:
        try:
            out["image_direction_deg"] = round(float(g[17]), 1)   # some phones write the lens heading
            ref = _str(g.get(16, "")).upper()
            if ref:
                out["image_direction_ref"] = "true north" if ref == "T" else "magnetic north" if ref == "M" else ref
                if ref == "M":
                    warnings.append("image_direction_deg is magnetic: add the local declination before using it as a true bearing")
        except (TypeError, ValueError, ZeroDivisionError):
            pass
    for tag, key in ((31, "gps_accuracy_m"), (11, "gps_dop"), (13, "gps_speed"), (15, "gps_track_deg"), (24, "gps_dest_bearing_deg")):
        if tag in g:
            try:
                out[key] = round(float(g[tag]), 1)
            except (TypeError, ValueError, ZeroDivisionError):
                pass
    if "gps_speed" in out:
        out["gps_speed_unit"] = {"K": "km/h", "M": "mph", "N": "knots"}.get(_str(g.get(12, "K")).upper(), "km/h")
    if 27 in g:
        pm = _str(g[27])
        if pm:
            out["gps_method"] = pm[:40]          # GPS / NETWORK / WLAN / CELLID: network fixes can be off by kilometres
            if any(w in pm.upper() for w in ("NETWORK", "WLAN", "CELL", "WIFI")):
                warnings.append(f"GPS position came from {pm[:20]}, not satellites: error can be hundreds of metres to kilometres")


def read(path: Path, thumb_dir: Path | None = None) -> dict:
    with Image.open(path) as im:
        return _read(im, path, thumb_dir)


def _read(im: Image.Image, path: Path, thumb_dir: Path | None) -> dict:
    ex = im.getexif()
    out: dict = {"file": str(path), "size": list(im.size)}
    warnings: list[str] = []
    hints: list[str] = []
    o = orientation(im)
    if o != 1:      # size is the stored pixels; pixel coordinates for the other scripts are in the upright frame
        out["orientation"] = o
        out["upright_size"] = list(im.size) if o <= 4 else list(im.size)[::-1]
    base = {ExifTags.TAGS.get(k, k): v for k, v in ex.items()}
    sub = {ExifTags.TAGS.get(k, k): v for k, v in ex.get_ifd(0x8769).items()}
    for k in ("Make", "Model", "Software"):
        if base.get(k):
            out[k.lower()] = _str(base[k])
    for k in ("LensMake", "LensModel"):
        if sub.get(k):
            out[k.lower().replace("lens", "lens_")] = _str(sub[k])
    for k in ("DateTimeOriginal", "OffsetTimeOriginal"):
        if sub.get(k):
            out[k] = _str(sub[k])
    if not out.get("DateTimeOriginal") and base.get("DateTime"):
        out["DateTime"] = _str(base["DateTime"])
    if sub.get("FocalLengthIn35mmFilm"):
        out["focal_35mm"] = int(sub["FocalLengthIn35mmFilm"])
        lf, sf = geo.fov_from_equiv_focal(out["focal_35mm"])
        out["fov_4x3_long_short"] = [round(lf, 1), round(sf, 1)]
    elif sub.get("FocalLength"):
        try:
            out["focal_mm_actual"] = float(sub["FocalLength"])
        except (TypeError, ValueError, ZeroDivisionError):
            pass
    g = ex.get_ifd(0x8825)
    _gps(g, out, warnings)

    # Clocks: camera local time(s), offsets, sub-seconds, the GPS clock (UTC)
    t = {}
    for key, src, name in (("original", sub, "DateTimeOriginal"), ("digitized", sub, "DateTimeDigitized"), ("modified", base, "DateTime"),
                           ("offset_original", sub, "OffsetTimeOriginal"), ("offset", sub, "OffsetTime"),
                           ("offset_digitized", sub, "OffsetTimeDigitized"), ("subsec", sub, "SubsecTimeOriginal")):
        v = src.get(name)
        if v and _str(v) and not set(_str(v)) <= set("0: "):
            t[key] = _str(v)
    if g and 29 in g and 7 in g:
        try:
            t["gps_date"] = _str(g[29])
            t["gps_time"] = [float(x) for x in g[7]]
        except (TypeError, ValueError, ZeroDivisionError):
            t.pop("gps_date", None)
    if t:
        out["time"] = t
        cap = tc.resolve_utc(out)
        if cap.get("local") or cap.get("utc"):
            out["capture"] = cap
        orig, mod = tc.parse_exif_dt(t.get("original")), tc.parse_exif_dt(t.get("modified"))
        if orig and mod and (mod - orig).total_seconds() > 120:
            hints.append(f"modified {mod:%Y-%m-%d %H:%M}, after capture {orig:%Y-%m-%d %H:%M}: exported or edited later")

    # Free text a person typed: captions, titles, keywords, copyright, Windows XP tags
    txt = {}
    for name in ("ImageDescription", "Artist", "Copyright"):
        if base.get(name) and _str(base[name]):
            txt[name.lower()] = _str(base[name])[:300]
    if sub.get("UserComment") and _str(sub["UserComment"]):
        txt["user_comment"] = _str(sub["UserComment"])[:300]
    for tag, name in ((0x9C9B, "xp_title"), (0x9C9C, "xp_comment"), (0x9C9E, "xp_keywords"), (0x9C9F, "xp_subject")):
        if ex.get(tag):
            v = _xp(ex[tag])
            if v:
                txt[name] = v[:300]
    if txt:
        out["text"] = txt
    xmp = read_xmp(im, path)
    if xmp:
        out["xmp"] = xmp
        if "gps_wgs84" not in out and xmp.get("gps_wgs84"):
            hints.append("no EXIF GPS, but XMP carries a position (xmp.gps_wgs84): often written by editing or cataloguing software")
        if xmp.get("dji_wgs84"):
            hints.append("drone telemetry (DJI XMP): gimbal yaw is the camera heading, relative altitude is height above the take-off point")
    iptc = read_iptc(im)
    if iptc:
        out["iptc"] = iptc
    if im.format == "PNG":
        pt = {k: str(v)[:300] for k, v in im.info.items() if isinstance(v, str) and k not in ("XML:com.adobe.xmp",)}
        if pt:
            out["png_text"] = pt

    # Editing, AI generation, content credentials
    sw = " ".join(x for x in (out.get("software", ""), (xmp or {}).get("creator_tool", ""))).lower()
    eds = sorted({e for e in EDITORS if e in sw})
    if eds:
        out["edits"] = eds
        hints.append(f"edited with {', '.join(eds)}: the frame may be cropped, flipped or retouched")
    try:
        with open(path, "rb") as fh:
            head = fh.read(4 << 20)
    except OSError:
        head = b""
    ai = sorted({m.decode("utf-8", "replace") for m in AI_MARKERS if m in head})
    if "parameters" in (out.get("png_text") or {}) or "prompt" in (out.get("png_text") or {}):
        ai.append("generation parameters in PNG text")
    if ai:
        out["ai"] = ai
        warnings.append(f"AI-generation markers in the file ({', '.join(ai)}): the scene may not exist; say so before geolocating")
    if b"c2pa" in head or b"jumb" in head[:200000]:
        out["c2pa"] = True
        hints.append("Content Credentials (C2PA) manifest present: inspect it (e.g. contentcredentials.org/verify) for the edit history")

    th = thumbnail(im, ex, path, thumb_dir)
    if th:
        out["thumbnail"] = th
        if th.get("aspect_differs"):
            hints.append("the EXIF thumbnail has a different aspect ratio: the photo was cropped after capture; the thumbnail may show what was cut"
                         + (f" ({th['file']})" if th.get("file") else " (rerun with --thumb-dir to save it)"))

    ft = tc.filename_time(path.name)
    if ft:
        out["filename_time"] = ft

    camera_meta = any(k in out for k in ("make", "model", "gps_wgs84", "time"))
    if not camera_meta:
        q = jpeg_quality(im)
        long_side = max(im.size)
        if q is not None and q <= 90 and long_side in (1024, 1080, 1280, 1440, 1600, 2048, 2560):
            out["jpeg_quality"] = q
            hints.append(f"no camera metadata, quality ~{q}, long side {long_side}px: typical of a photo recompressed by a messaging or social platform")
        W, H = (out.get("upright_size") or out["size"])
        ar = max(W, H) / max(1, min(W, H))
        if im.format == "PNG" and (ar > 1.9 or (W, H) in ((1170, 2532), (1179, 2556), (1080, 2400), (1080, 1920), (1920, 1080), (2560, 1440))):
            hints.append("PNG with no camera metadata and a screen-like shape: probably a screenshot (check the edges for status bars and app UI)")
    if warnings:
        out["warnings"] = warnings
    if hints:
        out["hints"] = hints
    return out


def consistency(data: dict, shadow=None, tolerance=20.0) -> dict:
    """Screen for conflicts. Zone cities and image differences are approximate signals."""
    checks, issues, skipped = {}, [], {}

    def flag(name, severity, message):
        issues.append(dict(check=name, severity=severity, message=message))

    clocks = data.get("time", {})
    cap = data.get("capture") or tc.resolve_utc(data)
    for field in ("original", "digitized", "modified"):
        if clocks.get(field):
            checks[field] = clocks[field]
            if tc.parse_exif_dt(clocks[field]) is None:
                flag(field, "high", "Impossible or unsupported camera date")
    if "gps_date" in clocks:
        checks["gps_date"] = clocks["gps_date"]
        if not tc.gps_utc(clocks["gps_date"], clocks.get("gps_time")):
            flag("gps_date", "high", "Unusable GPS date or time")
    for field in ("offset_original", "offset", "offset_digitized"):
        if clocks.get(field):
            checks[field] = clocks[field]
            if tc.parse_offset(clocks[field]) is None:
                flag(field, "high", "Malformed UTC offset")
    if not checks:
        skipped["clocks"] = "No EXIF dates or offsets"
    for note in cap.get("notes", []):
        if "clock" in note.lower():
            flag("clocks", "medium", note)
    for note in data.get("warnings", []):
        flag("metadata", "medium", note)
    gps = data.get("gps_wgs84")
    utc = datetime.fromisoformat(cap["utc"]) if cap.get("utc") else None
    if gps and utc and cap.get("offset_source") == "exif" and any(gps):
        nearby = []
        for zone, km in tc.nearest_zones(*gps):
            try:
                offset = utc.astimezone(tc.ZoneInfo(zone)).utcoffset()
            except (tc.ZoneInfoNotFoundError, ValueError, OSError):
                continue
            nearby.append(dict(zone=zone, km=km, offset=tc.fmt_offset(int(offset.total_seconds() // 60))))
        if nearby:
            checks["gps_offset"] = dict(exif=cap["offset"], nearby_zone_cities=nearby)
            if not any(z["offset"] == cap["offset"] for z in nearby):
                flag("gps_offset", "medium", "Offset differs from nearby zone cities. Check borders and camera home time.")
        else:
            skipped["gps_offset"] = "No zone data available"
    else:
        skipped["gps_offset"] = "Requires GPS, a timestamp and an explicit camera offset"
    if shadow is None:
        skipped["shadow"] = "No measured shadow bearing"
    elif not gps or not any(gps) or not utc or cap.get("offset_source") in ("none", "gps-zone"):
        skipped["shadow"] = "Needs GPS and UTC independent of the estimated local zone"
    else:
        solar = tc.sun_check(*gps, utc)
        predicted = solar.get("shadow_bearing")
        if solar.get("warning"):
            skipped["shadow"] = solar["warning"]
        elif predicted is None:
            checks["shadow"] = solar
            flag("shadow", "high", "Measured daylight shadow while the sun was below the horizon")
        else:
            delta = abs((predicted - shadow + 180) % 360 - 180)
            checks["shadow"] = dict(expected=predicted, measured=shadow, difference=round(delta, 2), tolerance=tolerance)
            if delta > tolerance:
                flag("shadow", "medium", "Shadow disagrees. Verify north, ground slope, clock and position.")
    if data.get("software") or data.get("edits") or data.get("xmp", {}).get("creator_tool"):
        checks["editing"] = data.get("edits", [])
        if data.get("edits"):
            flag("editing", "info", "Editor markers alone do not prove alteration")
    else:
        skipped["editing"] = "No software marker"
    thumb = data.get("thumbnail")
    if thumb:
        checks["thumbnail"] = thumb
        if thumb.get("aspect_differs") or thumb.get("mean_rgb_difference", 0) > 45:
            flag("thumbnail", "medium", "Preview aspect or pixels differ. Inspect the crop and colour processing.")
    else:
        skipped["thumbnail"] = "No readable embedded preview"
    return dict(file=data.get("file"), checked=checks, issues=issues, skipped=skipped)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photos", nargs="+")
    ap.add_argument("--thumb-dir", type=Path, help="save an EXIF thumbnail whose aspect ratio differs from the image (cropped photo) here")
    ap.add_argument("--check", action="store_true", help="offline consistency audit as JSON, including skipped checks")
    ap.add_argument("--text", action="store_true", help="print a readable audit instead of JSON (implies --check)")
    ap.add_argument("--shadow-bearing", type=float, help="measured base-to-tip ground bearing clockwise from true north (implies --check)")
    ap.add_argument("--tolerance", type=float, default=20, help="shadow tolerance in degrees (default 20)")
    args = ap.parse_args()
    audit = args.check or args.text or args.shadow_bearing is not None
    if not 0 <= args.tolerance <= 180 or (args.shadow_bearing is not None and not 0 <= args.shadow_bearing < 360):
        ap.error("Use a bearing in [0,360) and a tolerance in [0,180].")
    failed = False
    for p in args.photos:
        try:
            data = read(Path(p), args.thumb_dir)
            if audit:
                data = consistency(data, args.shadow_bearing, args.tolerance)
            if args.text:
                print(p)
                for key, value in data["checked"].items():
                    print(f"Checked {key}: {value}")
                for item in data["issues"]:
                    print(f"{item['severity']} {item['check']}: {item['message']}")
                for key, value in data["skipped"].items():
                    print(f"Skipped {key}: {value}")
            else:
                print(json.dumps(data, ensure_ascii=False))
        except Exception as e:  # noqa: BLE001
            failed = True
            print(json.dumps({"file": p, "error": str(e)}, ensure_ascii=False))
    if audit and failed:
        sys.exit(1)


if __name__ == "__main__":
    # Chinese Windows outputs GBK by default: it crashes on m², ñ, and Chinese text the agent reads comes out garbled
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
