#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pillow-heif", "numpy", "opencv-python-headless"]
# ///
"""Measure distances, heights and depth in a photo, in m, km, ft and miles. Offline; every command writes an annotated PNG and a JSON.

The camera model is a pinhole camera over a flat ground plane (with the curvature + refraction of pose.py for long ranges). It needs
three things: the focal length (--hfov, --focal-px, --focal-35mm, or the 35mm-equivalent in the photo's EXIF), the camera height
(--height, or the photographer's stature with --person-height) and the horizon row (--horizon-row, or --pitch). Row 0 is the top of the
upright photo (EXIF orientation applied, same frame as pose.py). Lengths accept units: 1.6, 1.6m, 5ft, 300km, 2mi, 40cm, 12in.

  survey     THE FIRST STEP of every photo: horizon, camera height, focal length (EXIF, or a stated range) and a table of ground distances in
             m / km / ft / mi at several rows, each with its assumptions spelled out; writes survey.json + survey.png. `intake.py` runs it before anything else
  horizon-find  find the horizon row and the roll of the camera from the photo itself (sea horizon, flat plain, skyline edge); feeds --horizon-row/--roll
  vanishing  horizon row, roll AND focal length from lines that are parallel in the world (road edges, kerbs, facade lines): the fix for photos
             where horizon-find fails (streets); two orthogonal groups of lines (road + facades) give the focal length without EXIF
  bearing    true bearing and elevation angle of picked pixels from the camera heading, the angle between two objects, and the distance of an
             object of known width from its angular size
  camheight  camera height from the photographer's stature and posture (a 1.60 m person holding a phone ≈ 1.4 m), or from a known
             object standing in the frame (foot row, top row, horizon row): the height decides every distance below
  ground     distance to ground points picked on the photo (pixel → m/km/ft/mi, forward and sideways, ± error from the pixel, horizon
             and height uncertainty); a point at or above the horizon has no ground distance
  scale      metres per pixel from a reference of known length lying in one plane, then lengths of other segments in that plane
  range      distance to an object of known height from its pixel height (d = f·H/h)
  height     height of an object: from its distance and pixel size, or from camera height + horizon (no focal needed: --ground-plane),
             or from its shadow and the sun elevation (--shadow-m with --sun-elev, or --lat/--lon/--utc via sun.py)
  horizon    how far the horizon is from a given eye height, the farthest visible target, how much of a distant target is hidden
  rings      distance rings on the ground plane drawn over the photo (100 m, 500 m, 1 km, 5 km ... picked from the visible range)
  depth      approximate depth map of the ground (colour + iso-distance contours + a scale bar); sky and anything above the
             horizon is marked "no ground"

Examples:
  measure.py survey --image photo.jpg --source phone --out-dir intake/measure
  measure.py camheight --person-height 1.60 --posture phone
  measure.py ground --image photo.jpg --hfov 66 --person-height 1.6 --horizon-row 1210 --point 2100,2650 --point 1800,1900 --out ground.png
  measure.py rings --image photo.jpg --focal-35mm 26 --height 1.4 --horizon-row 1210 --out rings.png
  measure.py depth --image photo.jpg --hfov 66 --height 1.4 --horizon-row 1210 --out depth.png
  measure.py scale --image photo.jpg --ref 100,900,300,905 --ref-m 5.5 --measure 400,880,900,890
  measure.py range --object-height 1.75 --top 800,500 --bottom 800,620 --hfov 66 --size 4000x3000
  measure.py height --ground-plane --height 1.4 --horizon-row 1210 --top 900,700 --bottom 905,980 --size 4000x3000
  measure.py height --shadow-m 6.5 --sun-elev 38
  measure.py horizon --height 1.7 --target-height 100 --distance 20km

Limits (also in each JSON `notes`): a flat plane is assumed (a slope, a bank or a wave makes distances wrong, more with range: near the
horizon a 2 px row error is a large distance error, the `error_m` shows it); a tilted horizon is handled with --roll (horizon-find measures it); lens distortion
and crops change the focal length (a cropped or digitally zoomed photo needs its own hfov); the horizon row of a sea horizon is the
VISIBLE horizon (--visible-horizon); a person's posture is a guess, so the stature-based height carries its own ± range.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from _image import open_photo
import pose

R_EARTH = pose._R_EARTH
K_REF = pose._K_REFRACTION
FT, MI = 0.3048, 1609.344
UNITS = {"m": 1.0, "km": 1000.0, "ft": FT, "mi": MI, "cm": 0.01, "in": 0.0254, "yd": 0.9144, "nm": 1852.0}

# eye / phone height as a fraction of stature, with its ± fraction (rough anthropometry, a guess, not a measurement)
POSTURES = {
    "eye": (0.94, 0.02, "camera at the eye, standing (DSLR, viewfinder)"),
    "phone": (0.88, 0.04, "phone held in front of the face, standing"),
    "chest": (0.80, 0.05, "phone or camera held at chest height"),
    "waist": (0.62, 0.06, "camera at the waist (screen-up or hip shot)"),
    "kneeling": (0.62, 0.06, "kneeling, camera at the eye"),
    "crouching": (0.45, 0.07, "crouching, camera at the eye"),
}


# ---------------------------------------------------------------- units

def length(s: str) -> float:
    """'1.6', '1.6m', '5ft', '20km' → metres."""
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*(m|km|ft|mi|cm|in|yd|nm)?\s*", str(s).lower())
    if not m:
        raise argparse.ArgumentTypeError(f"not a length: {s!r} (use e.g. 1.6, 1.6m, 5ft, 20km, 2mi)")
    return float(m.group(1)) * UNITS[m.group(2) or "m"]


def human(m: float) -> str:
    if not math.isfinite(m):
        return "∞" if m > 0 else "n/a"
    if m < 1:
        return f"{m * 100:.0f} cm"
    if m < 10:
        return f"{m:.2f} m"
    if m < 1000:
        return f"{m:.0f} m"
    km = m / 1000
    return f"{km:.2f} km" if km < 10 else f"{km:.1f} km"


def units(m: float) -> dict:
    """The same length in every unit the report shows."""
    if not math.isfinite(m):
        return {"m": None, "km": None, "ft": None, "mi": None, "text": human(m)}
    return {"m": round(m, 2), "km": round(m / 1000, 4), "ft": round(m / FT, 1), "mi": round(m / MI, 4),
            "text": f"{human(m)} ({m / FT:,.0f} ft, {m / MI:.2f} mi)" if m >= 10 else f"{human(m)} ({m / FT:.1f} ft)"}


def pair(s: str) -> tuple[float, float]:
    try:
        a, b = s.replace(" ", "").split(",")
        return float(a), float(b)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected x,y pixels, got {s!r}")


def quad(s: str) -> tuple[float, float, float, float]:
    try:
        a = [float(v) for v in s.replace(" ", "").split(",")]
        assert len(a) == 4
        return a[0], a[1], a[2], a[3]
    except (ValueError, AssertionError):
        raise argparse.ArgumentTypeError(f"expected x1,y1,x2,y2 pixels, got {s!r}")


# ---------------------------------------------------------------- camera model

@dataclass(frozen=True)
class Cam:
    W: int
    H: int
    f: float | None           # focal length in pixels
    cam_h: float              # camera height above the ground plane (m)
    v0: float                 # image row of the level horizon (the optical-horizontal line at infinity)
    curved: bool = True
    k: float = K_REF
    roll: float = 0.0         # rad, horizon tilted clockwise (right end lower), measured about the image centre

    @property
    def pitch(self) -> float:
        """Radians, positive up (pose.py convention): the horizon sits below the centre when the camera looks up."""
        return math.atan((self.v0 - self.H / 2) * math.cos(self.roll) / self.f)      # v0 is the tilted horizon's row at the centre column

    @property
    def Re(self) -> float:
        return R_EARTH / (1 - self.k) if self.curved else math.inf

    @property
    def dip(self) -> float:
        """Angle (rad) between the level and the visible sea horizon for this camera height."""
        return math.acos(self.Re / (self.Re + self.cam_h)) if self.curved and self.cam_h > 0 else 0.0


def ground_range(theta, cam_h: float, curved: bool = True, k: float = K_REF):
    """Horizontal ground distance (m) to a ground point seen theta radians below the level; nan when theta doesn't reach the ground."""
    th = np.asarray(theta, float)
    out = np.full(th.shape, np.nan)
    if cam_h <= 0:
        return out
    if not curved:
        ok = th > 1e-9
        out[ok] = cam_h / np.tan(th[ok])
        return out
    Re = R_EARTH / (1 - k)
    phi_h = math.acos(Re / (Re + cam_h))
    ok = th > phi_h
    if ok.any():
        t = th[ok]
        lo, hi = np.full(t.shape, 1e-12), np.full(t.shape, phi_h)
        for _ in range(60):
            mid = (lo + hi) / 2
            big = _theta_of_phi(mid, cam_h, Re) > t
            lo, hi = np.where(big, mid, lo), np.where(big, hi, mid)
        out[ok] = Re * (lo + hi) / 2
    return out


def _theta_of_phi(phi, h, Re):
    return np.arctan2(h + 2 * Re * np.sin(phi / 2) ** 2, Re * np.sin(phi))


def theta_of_range(d: float, cam_h: float, curved: bool = True, k: float = K_REF) -> float:
    """Depression (rad) of the ground at horizontal distance d; nan beyond the horizon."""
    if not curved:
        return math.atan2(cam_h, d)
    Re = R_EARTH / (1 - k)
    phi = d / Re
    if phi > math.acos(Re / (Re + cam_h)):
        return math.nan
    return float(_theta_of_phi(phi, cam_h, Re))


def pixel_rays(cam: Cam, u, v):
    """Depression below the level (rad) and azimuth from the optical axis (rad, +right) of pixels (u, v)."""
    x, y = np.asarray(u, float) - cam.W / 2, np.asarray(v, float) - cam.H / 2
    if cam.roll:
        cr, sr = math.cos(cam.roll), math.sin(cam.roll)
        x, y = x * cr + y * sr, -x * sr + y * cr                     # level the picture about its centre
    a, b = x / cam.f, y / cam.f
    p = cam.pitch
    up = math.sin(p) - b * math.cos(p)
    fwd = math.cos(p) + b * math.sin(p)
    return np.arctan2(-up, np.hypot(a, fwd)), np.arctan2(a, fwd)


def ground_depth(cam: Cam, u, v):
    """Ground distance of pixels (u, v) in metres; nan at or above the horizon."""
    theta, _ = pixel_rays(cam, u, v)
    return ground_range(theta, cam.cam_h, cam.curved, cam.k)


def ground_point(cam: Cam, u: float, v: float) -> dict:
    theta, az = pixel_rays(cam, u, v)
    s = float(ground_range(theta, cam.cam_h, cam.curved, cam.k))
    if not math.isfinite(s):
        return {"ground": False, "dist": math.inf}
    return {"ground": True, "dist": s, "forward": s * math.cos(float(az)), "lateral": s * math.sin(float(az)),
            "bearing_deg": math.degrees(float(az)), "slant": math.hypot(s, cam.cam_h)}


def uncertainty(cam: Cam, u: float, v: float, s_row: float, s_hor: float, s_h: float) -> tuple[float, float]:
    """Approximate 95% interval, independent normal inputs, fixed focal and roll."""
    centre = ground_point(cam, u, v)["dist"]
    if not math.isfinite(centre):
        return 0.0, math.inf
    deviations = []
    for dv, dh, dc in ((s_row, 0, 0), (0, s_hor, 0), (0, 0, s_h)):
        values = []
        for sign in (-1, 1):
            c = replace(cam, v0=cam.v0 + sign * dh, cam_h=cam.cam_h + sign * dc)
            values.append(ground_point(c, u, v + sign * dv)["dist"])
        if not all(map(math.isfinite, values)):
            return 0.0, math.inf
        deviations.append((values[1] - values[0]) / 2)
    error = 1.96 * math.hypot(*deviations)
    # A plausible ray above the horizon has no finite upper bound.
    limit = replace(cam, v0=cam.v0 + 1.96 * math.hypot(s_hor, s_row), cam_h=cam.cam_h + 1.96 * s_h)
    bounded = ground_point(limit, u, v)["ground"]
    return max(0.0, centre - error), centre + error if bounded else math.inf


# ---------------------------------------------------------------- camera options

def add_cam_args(p: argparse.ArgumentParser, need_ground: bool = True) -> None:
    p.add_argument("--image", help="photo (upright frame: EXIF orientation applied); not needed with --size")
    p.add_argument("--size", help="WxH pixels when there is no photo, e.g. 4000x3000")
    g = p.add_argument_group("focal length (one of)")
    g.add_argument("--hfov", type=float, help="horizontal field of view in degrees")
    g.add_argument("--focal-px", type=float, help="focal length in pixels of this image")
    g.add_argument("--focal-35mm", type=float, help="35mm-equivalent focal length (the photo's EXIF is read when none is given)")
    if need_ground:
        g = p.add_argument_group("ground plane")
        g.add_argument("--height", type=length, help="camera height above the ground (1.4, 5ft, 12m)")
        g.add_argument("--person-height", type=length, help="photographer's stature; with --posture it gives the camera height")
        g.add_argument("--posture", choices=list(POSTURES), default="phone", help="how the camera was held (default phone)")
        g.add_argument("--horizon-row", type=float, help="image row of the horizon")
        g.add_argument("--visible-horizon", action="store_true", help="the row is the visible SEA horizon (corrects for the dip)")
        g.add_argument("--pitch", type=float, default=0.0, help="camera pitch in degrees, + looking up (when no --horizon-row)")
        g.add_argument("--roll", type=float, default=0.0, help="horizon tilt in degrees, + when its right end is lower (horizon-find measures it)")
        g.add_argument("--flat", action="store_true", help="ignore Earth curvature and refraction")
        g.add_argument("--row-sigma", type=float, default=2.0, help="± px of a picked point (default 2)")
        g.add_argument("--horizon-sigma", type=float, default=3.0, help="± px of the horizon row (default 3)")
        g.add_argument("--height-sigma", type=length, help="± camera height (default: 0.1 m, or the posture's range)")
    o = p.add_argument_group("output")
    o.add_argument("--out", help="annotated PNG (default measure_<command>.png)")
    o.add_argument("--json", help="also write the result to this JSON file")


def load_size(args) -> tuple[int, int, Image.Image | None]:
    if args.image:
        im = open_photo(args.image).convert("RGB")
        return im.width, im.height, im
    if args.size:
        m = re.fullmatch(r"(\d+)[x×](\d+)", args.size.lower().strip())
        if not m:
            sys.exit("error: --size must look like 4000x3000")
        return int(m.group(1)), int(m.group(2)), None
    sys.exit("error: give --image or --size WxH")


def focal_px(args, W: int, H: int, notes: list[str]) -> float | None:
    if args.focal_px:
        return float(args.focal_px)
    if args.hfov:
        return (W / 2) / math.tan(math.radians(args.hfov) / 2)
    f35 = args.focal_35mm
    if not f35 and args.image:
        try:
            import exif
            f35 = exif.read(Path(args.image)).get("focal_35mm")
            if f35:
                notes.append(f"focal length from EXIF: {f35} mm (35mm equivalent); a crop or digital zoom changes it")
        except Exception as e:                                       # a photo without EXIF is normal
            notes.append(f"no EXIF focal length ({type(e).__name__})")
    if f35:
        return f35 * math.hypot(W, H) / 43.2666                    # 35mm frame diagonal; same sensor aspect as the image
    return None


def build_cam(args, need_f: bool = True) -> tuple[Cam, Image.Image | None, list[str], dict]:
    W, H, im = load_size(args)
    notes: list[str] = []
    f = focal_px(args, W, H, notes)
    if f is None and need_f:
        sys.exit("error: no focal length: give --hfov, --focal-px, --focal-35mm, or a photo with EXIF")
    h_sigma = args.height_sigma
    h = args.height
    src = "given"
    if h is None and args.person_height:
        frac, plus, what = POSTURES[args.posture]
        h = args.person_height * frac
        h_sigma = h_sigma or args.person_height * plus
        src = f"stature {human(args.person_height)} × {frac} ({what})"
    if h is None:
        sys.exit("error: no camera height: give --height, or --person-height with --posture")
    h_sigma = h_sigma or 0.1
    curved = not args.flat
    cam0 = Cam(W, H, f, h, H / 2.0, curved)
    if args.horizon_row is not None:
        v0 = args.horizon_row
        if args.visible_horizon and f:
            v0 = H / 2 + f * math.tan(math.atan((v0 - H / 2) / f) - cam0.dip)
        elif args.visible_horizon:
            notes.append("--visible-horizon ignored: it needs a focal length")
    else:
        v0 = H / 2 + (f * math.tan(math.radians(args.pitch)) if f else 0.0)
        notes.append("no --horizon-row: assumed from --pitch (default 0 = horizon at the centre row)")
    cam = replace(cam0, v0=v0, roll=math.radians(getattr(args, "roll", 0.0) or 0.0))
    info = {"image_size": [W, H], "focal_px": None if f is None else round(f, 1),
            "hfov_deg": None if f is None else round(math.degrees(2 * math.atan(W / 2 / f)), 2),
            "camera_height": {"m": round(h, 3), "sigma_m": round(h_sigma, 3), "source": src},
            "horizon_row": round(v0, 1), "roll_deg": round(math.degrees(cam.roll), 2), "pitch_deg": None if f is None else round(math.degrees(cam.pitch), 2),
            "curvature": curved,
            "sigmas": {"row_px": args.row_sigma, "horizon_px": args.horizon_sigma, "height_m": h_sigma}}
    return cam, im, notes, info


# ---------------------------------------------------------------- drawing

def _font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:                                                 # Pillow < 10.1: fixed-size default font
        return ImageFont.load_default()


class Pen:
    """Sizes that scale with the photo, so labels read the same on a phone shot and a 40 MP file."""

    def __init__(self, im: Image.Image):
        s = max(im.size) / 1000
        self.d = ImageDraw.Draw(im)
        self.lw = max(2, int(2.5 * s))
        self.fs = max(14, int(17 * s))
        self.font = _font(self.fs)
        self.r = max(5, int(7 * s))

    def text(self, xy, s: str, fill=(255, 255, 255), anchor="la", size: int | None = None):
        font = _font(size) if size else self.font
        s = s.replace("≈", "~").replace("∞", "inf").replace("·", "x").replace("→", "->")      # the bundled font lacks these glyphs
        self.d.text(xy, s, fill=fill, font=font, anchor=anchor, stroke_width=max(2, self.lw - 1), stroke_fill=(0, 0, 0))

    def hline(self, y: float, W: int, fill, dash: int = 24):
        x = 0
        while x < W:
            self.d.line([(x, y), (min(x + dash, W), y)], fill=fill, width=self.lw)
            x += dash * 1.8

    def dot(self, xy, fill=(255, 80, 40)):
        x, y = xy
        self.d.ellipse([x - self.r, y - self.r, x + self.r, y + self.r], fill=fill, outline=(0, 0, 0), width=max(1, self.lw // 2))


def card(title: str, lines: list[str], size=(1200, 640), accent=(255, 196, 60)) -> Image.Image:
    im = Image.new("RGB", size, (28, 32, 40))
    pen = Pen(im)
    pen.d.rectangle([0, 0, size[0], 10], fill=accent)
    pen.text((40, 36), title, fill=accent, size=34)
    y = 110
    for ln in lines:
        pen.text((40, y), ln, size=26)
        y += 44
    return im


def save(im: Image.Image, args, name: str, result: dict) -> None:
    out = Path(args.out or f"measure_{name}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    result["image"] = str(out)
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=1, ensure_ascii=False))
    print(f"wrote {out}" + (f" and {args.json}" if args.json else ""))


def draw_horizon(pen: Pen, cam: Cam) -> None:
    """The level horizon, dashed; tilted when the camera is rolled (v0 is its row at the centre column)."""
    t = math.tan(cam.roll)
    y_at = lambda x: cam.v0 + (x - cam.W / 2) * t
    if not (-cam.H < y_at(0) < 2 * cam.H or -cam.H < y_at(cam.W) < 2 * cam.H):
        return
    dash, x = 24, 0.0
    while x < cam.W:
        pen.d.line([(x, y_at(x)), (min(x + dash, cam.W), y_at(min(x + dash, cam.W)))], fill=(80, 200, 255), width=pen.lw)
        x += dash * 1.8
    pen.text((pen.r * 2, y_at(pen.r * 2) - pen.fs - 4), "horizon (level)", fill=(130, 215, 255))


# ---------------------------------------------------------------- camheight

def cmd_camheight(args) -> None:
    result: dict = {"command": "camheight"}
    lines: list[str] = []
    if args.object_height is not None:
        if not (args.top and args.bottom and args.horizon_row is not None):
            sys.exit("error: from an object in the frame give --object-height, --top x,y, --bottom x,y and --horizon-row")
        vt, vb, v0 = args.top[1], args.bottom[1], args.horizon_row
        if vb <= v0:
            sys.exit("error: the object's foot must be below the horizon row (the ground it stands on)")
        if vb - vt <= 0:
            sys.exit("error: --top must be above --bottom (smaller row)")
        H = args.object_height
        h = H * (vb - v0) / (vb - vt)
        vals, bounded = [], True
        for dt in (-args.row_sigma, args.row_sigma):
            for db in (-args.row_sigma, args.row_sigma):
                for d0 in (-args.horizon_sigma, args.horizon_sigma):
                    for dH in (-args.height_sigma_obj, args.height_sigma_obj):
                        den = vb + db - vt - dt
                        if den <= 0 or vb + db - v0 - d0 <= 0:
                            bounded = False                              # the pixel errors can swallow the object or the horizon: no upper bound
                            continue
                        vals.append((H + dH) * (vb + db - v0 - d0) / den)
        lo_v, hi_v = (min(vals) if vals else 0.0), (max(vals) if vals and bounded else math.inf)
        result.update(method="object in frame", camera_height=units(h), low=units(lo_v), high=units(hi_v), bounded=bounded,
                      inputs={"object_height_m": H, "top_row": vt, "foot_row": vb, "horizon_row": v0})
        lines += [f"Camera height from a {human(H)} object: {units(h)['text']}",
                  f"range {human(lo_v)} to {human(hi_v)} (±{args.row_sigma:g} px rows, ±{args.horizon_sigma:g} px horizon)"
                  + ("" if bounded else ": unbounded, the object is too small in pixels for this precision"),
                  f"h = H·(foot - horizon)/(foot - top) = {H:g}·({vb:g}-{v0:g})/({vb:g}-{vt:g})"]
        result["notes"] = ["needs a vertical object on the same level ground and a small camera pitch (vertical lines converge when the camera tilts)"]
        h_best = h
    else:
        if not args.person_height:
            sys.exit("error: give --person-height (the photographer's stature) or --object-height with the object's pixels")
        frac, plus, what = POSTURES[args.posture]
        h_best = args.person_height * frac
        lo, hi = args.person_height * (frac - plus), args.person_height * (frac + plus)
        result.update(method=f"stature × posture ({args.posture})", camera_height=units(h_best), low=units(lo), high=units(hi),
                      inputs={"person_height_m": args.person_height, "posture": args.posture, "fraction": frac})
        lines += [f"Photographer {human(args.person_height)}, {what}:",
                  f"camera height ≈ {units(h_best)['text']}", f"range {human(lo)} to {human(hi)}", "",
                  "Other postures for the same person:"]
        for name, (fr, pl, _) in POSTURES.items():
            lines.append(f"  {name}: {human(args.person_height * fr)} (±{args.person_height * pl * 100:.0f} cm)")
        result["notes"] = ["a guess from average proportions: a tripod, a car, a balcony rail or a raised arm changes it; "
                           "pass it on with --height (or --person-height --posture) to ground, rings and depth"]
        if h_best:
            dip = math.degrees(math.acos(Cam(1, 1, 1, h_best, 0).Re / (Cam(1, 1, 1, h_best, 0).Re + h_best)))
            lines += ["", f"At this height the visible horizon is {human(math.sqrt(2 * h_best * (R_EARTH / (1 - K_REF))))} away "
                      f"(dip {dip:.2f}°)"]
    save(card("Camera height", lines, size=(1200, 640 if args.object_height is None else 420)), args, "camheight", result)
    print(json.dumps({k: result[k] for k in ("method", "camera_height")}, ensure_ascii=False))


# ---------------------------------------------------------------- ground

def cmd_ground(args) -> None:
    cam, im, notes, info = build_cam(args)
    pts = [(u, v) for u, v in args.point]
    pts += [(cam.W / 2, r) for r in args.row]
    if not pts:
        sys.exit("error: give --point x,y (repeatable) or --row y")
    canvas = im.copy() if im else Image.new("RGB", (cam.W, cam.H), (40, 44, 52))
    pen = Pen(canvas)
    draw_horizon(pen, cam)
    res = []
    for i, (u, v) in enumerate(pts, 1):
        g = ground_point(cam, u, v)
        item = {"id": i, "px": [u, v]}
        if not g["ground"]:
            item["note"] = "at or above the horizon: no ground distance (a distant ridge or building is not on this plane)"
            label = f"{i}: no ground"
            col = (255, 80, 80)
        else:
            lo, hi = uncertainty(cam, u, v, args.row_sigma, args.horizon_sigma, info["sigmas"]["height_m"])
            err = max(hi - g["dist"], g["dist"] - lo) if math.isfinite(hi) else math.inf
            item.update(distance=units(g["dist"]), line_of_sight=units(g["slant"]), forward=units(g["forward"]),
                        sideways_m=round(g["lateral"], 2), bearing_from_axis_deg=round(g["bearing_deg"], 2),
                        low=units(lo), high=units(hi), error_m=None if not math.isfinite(err) else round(err, 2))
            label = f"{i}: {human(g['dist'])} (±{human(err)})" if math.isfinite(err) else f"{i}: {human(g['dist'])} (+∞)"
            col = (255, 196, 60)
        res.append(item)
        pen.dot((u, v), col)
        pen.text((u + pen.r * 2, v - pen.fs // 2), label, fill=col)
    result = {"command": "ground", "camera": info, "points": res, "notes": notes + [
        "flat ground plane assumed; approximate 95% interval for independent normal row, horizon and height errors at fixed focal and roll"]}
    save(canvas, args, "ground", result)
    for r in res:
        print(f"point {r['id']} {r['px']}: " + (r["distance"]["text"] + f"  forward {r['forward']['text']}, sideways {r['sideways_m']} m"
                                              if "distance" in r else r["note"]))


# ---------------------------------------------------------------- scale

def cmd_scale(args) -> None:
    W, H, im = load_size(args)
    x1, y1, x2, y2 = args.ref
    px = math.hypot(x2 - x1, y2 - y1)
    if px < 2:
        sys.exit("error: the reference is shorter than 2 px")
    if args.ref_m <= 0:
        sys.exit("error: --ref-m must be a positive length")
    mpp = args.ref_m / px
    canvas = im.copy() if im else Image.new("RGB", (W, H), (40, 44, 52))
    pen = Pen(canvas)
    pen.d.line([(x1, y1), (x2, y2)], fill=(80, 220, 120), width=pen.lw + 1)
    pen.dot((x1, y1), (80, 220, 120)); pen.dot((x2, y2), (80, 220, 120))
    pen.text(((x1 + x2) / 2, (y1 + y2) / 2 - pen.fs - 6), f"ref {human(args.ref_m)} = {px:.0f} px", fill=(120, 240, 150), anchor="ma")
    meas = []
    for i, (a, b, c, d) in enumerate(args.measure, 1):
        pxl = math.hypot(c - a, d - b)
        m = pxl * mpp
        err = m * math.hypot(1.0 / px, 1.0 / max(pxl, 1)) * args.row_sigma
        meas.append({"id": i, "px": [a, b, c, d], "pixels": round(pxl, 1), "length": units(m), "error_m": round(err, 3)})
        pen.d.line([(a, b), (c, d)], fill=(255, 196, 60), width=pen.lw)
        pen.dot((a, b), (255, 196, 60)); pen.dot((c, d), (255, 196, 60))
        pen.text(((a + c) / 2, (b + d) / 2 + pen.r * 2), f"{i}: {human(m)} (±{human(err)})", fill=(255, 215, 110), anchor="ma")
    result = {"command": "scale", "metres_per_pixel": mpp, "pixels_per_metre": 1 / mpp, "reference": {"px": px, "m": args.ref_m},
              "measurements": meas,
              "notes": ["valid only for segments in the same plane and at about the same distance as the reference; "
                        "depth along the viewing direction is foreshortened and is not measured by this scale"]}
    save(canvas, args, "scale", result)
    print(f"{mpp * 100:.2f} cm per pixel")
    for m in meas:
        print(f"segment {m['id']}: {m['length']['text']} (±{m['error_m']} m)")


# ---------------------------------------------------------------- range / height

def _px_size(args) -> tuple[float, tuple | None]:
    if args.top and args.bottom:
        return abs(args.bottom[1] - args.top[1]) if args.vertical else math.hypot(args.bottom[0] - args.top[0], args.bottom[1] - args.top[1]), (args.top, args.bottom)
    if args.px_height:
        return args.px_height, None
    sys.exit("error: give the object's size in pixels: --top x,y --bottom x,y, or --px-height N")


def _draw_extent(im, ends, label) -> Image.Image:
    pen = Pen(im)
    (x1, y1), (x2, y2) = ends
    pen.d.line([(x1, y1), (x2, y2)], fill=(255, 196, 60), width=pen.lw)
    pen.dot((x1, y1)); pen.dot((x2, y2))
    pen.text((max(x1, x2) + pen.r * 2, (y1 + y2) / 2 - pen.fs // 2), label, fill=(255, 215, 110))
    return im


def cmd_range(args) -> None:
    W, H, im = load_size(args)
    notes: list[str] = []
    f = focal_px(args, W, H, notes)
    if f is None:
        sys.exit("error: no focal length: give --hfov, --focal-px, --focal-35mm, or a photo with EXIF")
    n, ends = _px_size(args)
    Hr = args.object_height
    d = f * Hr / n                                                     # depth along the optical axis
    los = d
    if ends:
        r = math.hypot((ends[0][0] + ends[1][0]) / 2 - W / 2, (ends[0][1] + ends[1][1]) / 2 - H / 2)
        los = d * math.sqrt(1 + (r / f) ** 2)                          # the ray to the object's centre is longer than its depth when it is off-axis
    lo, hi = f * Hr / (n + args.row_sigma * math.sqrt(2)), f * Hr / max(n - args.row_sigma * math.sqrt(2), 1e-6)
    result = {"command": "range", "distance": units(d), "axial_depth": units(d), "line_of_sight": units(los), "low": units(lo), "high": units(hi),
              "inputs": {"object_height_m": Hr, "pixels": n, "focal_px": round(f, 1)},
              "notes": notes + ["d = f·H/h is the depth along the optical axis; the line of sight to an object off the axis is longer (line_of_sight). "
                                "A tilted object or a camera pitched hard shortens h and overestimates d"]}
    text = [f"Object {human(Hr)} tall, {n:.0f} px high, focal {f:.0f} px:", f"depth along the axis ≈ {units(d)['text']}" + (f", line of sight {human(los)}" if los > d * 1.001 else ""),
            f"range {human(lo)} to {human(hi)}  (±{args.row_sigma:g} px at each end)", "d = f · H / h"]
    if im is not None and ends:
        out = _draw_extent(im.copy(), ends, f"{human(d)} ({human(lo)}–{human(hi)})")
    else:
        out = card("Range from object height", text, size=(1200, 330))
    save(out, args, "range", result)
    print(f"depth {units(d)['text']}  ({human(lo)} to {human(hi)})" + (f"; line of sight {human(los)}" if los > d * 1.001 else ""))


def cmd_height(args) -> None:
    result: dict = {"command": "height"}
    im = None
    if args.shadow_m is not None:
        if args.sun_elev is not None:
            e, how = args.sun_elev, "given"
        elif args.lat is not None and args.lon is not None and args.utc:
            import sun
            dt = datetime.fromisoformat(args.utc.replace("Z", "+00:00"))
            dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
            az, e = sun.sun_position(args.lat, args.lon, dt)
            how = f"sun.py at {args.lat:g},{args.lon:g} {dt.isoformat()} (azimuth {az:.0f}°)"
        else:
            sys.exit("error: --shadow-m needs --sun-elev, or --lat --lon --utc")
        if e <= 0:
            sys.exit("error: the sun is below the horizon: no shadow height")
        Hh = args.shadow_m * math.tan(math.radians(e))
        lo = args.shadow_m * math.tan(math.radians(max(e - 1.5, 0.1)))
        hi = args.shadow_m * math.tan(math.radians(min(e + 1.5, 89.9)))
        result.update(method="shadow", height=units(Hh), low=units(lo), high=units(hi),
                      inputs={"shadow_m": args.shadow_m, "sun_elevation_deg": round(e, 2), "elevation_from": how},
                      notes=["the shadow must lie on level ground and be measured to the shadow of the object's top, in plan; "
                             "if the shadow runs across the viewing direction its length is true, along it it is foreshortened. ±1.5° on the sun"])
        text = [f"Shadow {human(args.shadow_m)}, sun {e:.1f}° high ({how}):", f"object height ≈ {units(Hh)['text']}",
                f"range {human(lo)} to {human(hi)}", "H = shadow · tan(elevation)"]
        out = card("Height from shadow", text, size=(1200, 330))
    elif args.ground_plane:
        cam, im, notes, info = build_cam(args, need_f=False)
        if not (args.top and args.bottom):
            sys.exit("error: --ground-plane needs --top x,y and --bottom x,y (foot on the ground)")
        vt, vb = args.top[1], args.bottom[1]
        if vb <= cam.v0:
            sys.exit("error: the foot must be below the horizon row")
        Hh = cam.cam_h * (vb - vt) / (vb - cam.v0)
        # The same foot measurement enters numerator and denominator.
        # Differentiate the ratio once per independent observation.
        den = vb - cam.v0
        err = 1.96 * math.hypot(
            cam.cam_h * args.row_sigma,
            (cam.cam_h - Hh) * args.row_sigma,
            Hh * args.horizon_sigma,
            (vb - vt) * info["sigmas"]["height_m"],
        ) / den
        bounded = den > 1.96 * math.hypot(args.row_sigma, args.horizon_sigma)
        lo, hi = max(0, Hh - err), Hh + err if bounded else math.inf
        result.update(method="camera height + horizon (no focal length)", height=units(Hh), low=units(lo), high=units(hi), bounded=bounded,
                      camera=info, notes=notes + ["H = h_cam·(foot - top)/(foot - horizon): the object must be vertical on the same ground "
                                                  "plane as the camera, with small camera pitch"])
        text = [f"Camera {human(cam.cam_h)} high, horizon row {cam.v0:.0f}, foot {vb:.0f}, top {vt:.0f}:",
                f"object height ≈ {units(Hh)['text']}", f"range {human(lo)} to {human(hi)}"]
        out = _draw_extent(im.copy(), (args.top, args.bottom), f"{human(Hh)} ({human(lo)}–{human(hi)})") if im else \
            card("Height from the ground plane", text, size=(1200, 330))
        if im:
            draw_horizon(Pen(out), cam)
    else:
        W, H, im = load_size(args)
        notes = []
        f = focal_px(args, W, H, notes)
        if f is None or args.distance is None:
            sys.exit("error: height needs --distance D and a focal length, or --ground-plane, or --shadow-m")
        n, ends = _px_size(args)
        dist = args.distance
        if ends and not args.axial:                                  # a line-of-sight distance (as `ground` and `range` report) → depth along the axis
            r = math.hypot((ends[0][0] + ends[1][0]) / 2 - W / 2, (ends[0][1] + ends[1][1]) / 2 - H / 2)
            dist = args.distance / math.sqrt(1 + (r / f) ** 2)
        Hh = dist * n / f
        err = 1.96 * math.sqrt(2) * args.row_sigma * dist / f
        lo, hi = max(0, Hh - err), Hh + err
        result.update(method="distance × pixels / focal", height=units(Hh), low=units(lo), high=units(hi),
                      inputs={"distance_m": args.distance, "depth_used_m": round(dist, 3), "pixels": n, "focal_px": round(f, 1)}, notes=notes + [
                          "with --top/--bottom the distance is taken as the line of sight to the object's centre and converted to depth along the axis; "
                          "give --axial when it already is the depth (what `range` reports as `distance`)"])
        text = [f"Object {n:.0f} px high at {human(args.distance)}, focal {f:.0f} px:", f"height ≈ {units(Hh)['text']}",
                f"range {human(lo)} to {human(hi)}", "H = d · h / f"]
        out = _draw_extent(im.copy(), ends, f"{human(Hh)} ({human(lo)}–{human(hi)})") if im is not None and ends else \
            card("Height from distance", text, size=(1200, 330))
    if args.shadow_m is None:
        result["notes"].append("Approximate 95% interval with independent Gaussian measurement errors, fixed focal and distance where supplied.")
    save(out, args, "height", result)
    print(f"height {result['height']['text']}  ({result['low']['text'].split(' (')[0]} to {result['high']['text'].split(' (')[0]})")


# ---------------------------------------------------------------- horizon

def horizon_distance(h: float, k: float = K_REF) -> float:
    Re = R_EARTH / (1 - k)
    return math.sqrt(2 * Re * h + h * h)


def cmd_horizon(args) -> None:
    h, t, D = args.height, args.target_height or 0.0, args.distance
    if h <= 0:
        sys.exit("error: the eye height must be positive (at ground level the horizon is where you stand)")
    k = 0.0 if args.flat else K_REF
    Re = R_EARTH / (1 - k)
    d_obs = horizon_distance(h, k)
    d_tgt = horizon_distance(t, k) if t > 0 else 0.0
    dip = math.degrees(math.acos(Re / (Re + h)))
    result = {"command": "horizon", "observer_height": units(h), "horizon_distance": units(d_obs), "dip_deg": round(dip, 3),
              "refraction_k": k, "notes": ["standard refraction k = 0.13 (as pose.py and terrain.py); haze, temperature layers and waves change it; "
                                           "the sea is assumed, land relief is not"]}
    lines = [f"Eye {human(h)} high: horizon at {units(d_obs)['text']}, dip {dip:.2f}°"]
    if t > 0:
        far = d_obs + d_tgt
        result.update(target_height=units(t), farthest_visible=units(far))
        lines.append(f"Target {human(t)} tall: its tip is visible up to {units(far)['text']}")
    if D is not None:
        result["distance"] = units(D)
        if D <= d_obs:
            hidden = 0.0
        else:
            hidden = ((D - d_obs) ** 2) / (2 * Re)
        hidden_shown = min(hidden, t) if t > 0 else hidden
        result["hidden_below_horizon"] = units(hidden_shown)
        if t > 0:
            vis = max(t - hidden, 0.0)
            result["visible_height"] = units(vis)
            lines.append(f"At {units(D)['text']}: {human(hidden_shown)} of its base is below the horizon, {human(vis)} shows"
                         + (" (nothing: fully hidden)" if vis <= 0 else ""))
        else:
            lines.append(f"At {units(D)['text']}: the sea hides the lowest {human(hidden_shown)} of anything standing there")
    lines.append("Schematic below: vertical scale exaggerated, tangency kept")
    out = _horizon_diagram(h, t, D, d_obs, d_tgt, Re, lines)
    save(out, args, "horizon", result)
    for ln in lines[:-1]:
        print(ln)


def _horizon_diagram(h: float, t: float, D: float | None, d_obs: float, d_tgt: float, Re: float, lines: list[str]) -> Image.Image:
    W, Hh = 1200, 760
    im = Image.new("RGB", (W, Hh), (24, 30, 40))
    pen = Pen(im)
    pen.d.rectangle([0, 0, W, 10], fill=(255, 196, 60))
    pen.text((40, 30), "Horizon", fill=(255, 196, 60), size=34)
    for i, ln in enumerate(lines):
        pen.text((40, 84 + i * 36), ln, size=22)
    far = max(D or 0.0, d_obs + d_tgt, d_obs * 1.2)
    xmax = far * 1.08
    x0, x1, ybase = 70, W - 60, Hh - 90
    sx = (x1 - x0) / xmax
    drop = xmax ** 2 / (2 * Re)
    ey = min(260.0 / max(drop, h, 1e-9), 1e6)                         # px per metre of height: exaggerated, same factor everywhere

    xs = np.linspace(0, xmax, 240)
    # the sea falls away from the observer; shift the picture up so its lowest point fits in the canvas
    shift = max(0.0, ybase + (xmax * xmax / (2 * Re)) * ey - (Hh - 40))

    def gy(x):
        return ybase + (x * x / (2 * Re)) * ey - shift
    pts = [(x0 + x * sx, gy(x)) for x in xs]
    pen.d.polygon(pts + [(x1, Hh), (x0, Hh)], fill=(22, 70, 110))
    pen.d.line(pts, fill=(110, 190, 240), width=3)
    ox, oy = x0, gy(0)
    pen.d.line([(ox, oy), (ox, oy - h * ey)], fill=(255, 255, 255), width=4)
    pen.text((ox + 8, oy - h * ey - 4), f"eye {human(h)}", anchor="ls")
    # line of sight tangent at the horizon, continued
    tx = d_obs
    sl = (gy(tx) - (oy - h * ey)) / (tx * sx)
    xe = xmax
    pen.d.line([(ox, oy - h * ey), (x0 + xe * sx, oy - h * ey + sl * xe * sx)], fill=(255, 196, 60), width=3)
    pen.d.ellipse([x0 + tx * sx - 7, gy(tx) - 7, x0 + tx * sx + 7, gy(tx) + 7], outline=(255, 196, 60), width=3)
    pen.text((x0 + tx * sx, gy(tx) + 12), f"horizon {human(d_obs)}", fill=(255, 215, 110), anchor="ma")
    tx2 = D if D is not None else (d_obs + d_tgt if t > 0 else None)
    if tx2 is not None and t > 0:
        bx, by = x0 + tx2 * sx, gy(tx2)
        pen.d.line([(bx, by), (bx, by - t * ey)], fill=(255, 120, 90), width=5)
        pen.text((bx, by - t * ey - 8), f"target {human(t)} at {human(tx2)}", fill=(255, 150, 120), anchor="ms")
    return im


# ---------------------------------------------------------------- rings and depth

def nice_distances(lo: float, hi: float, n_max: int = 8) -> list[float]:
    n_max = max(1, int(n_max))
    cand = [m * 10.0 ** e for e in range(-1, 8) for m in (1, 2, 5)]
    sel = [c for c in cand if lo < c < hi]
    while len(sel) > n_max:
        thin = [c for c in sel if f"{c:g}"[0] in "15"] if len(sel) <= 2 * n_max else sel
        sel = thin if len(thin) < len(sel) else sel[::2]                 # always strictly shorter
    return sel


def parse_distances(s: str) -> list[float]:
    return [length(p) for p in s.split(",") if p.strip()]


def depth_grid(cam: Cam, max_side: int = 900):
    sc = min(1.0, max_side / max(cam.W, cam.H))
    gw, gh = max(2, round(cam.W * sc)), max(2, round(cam.H * sc))
    u = (np.arange(gw) + 0.5) * cam.W / gw
    v = (np.arange(gh) + 0.5) * cam.H / gh
    U, V = np.meshgrid(u, v)
    return ground_depth(cam, U, V), gw, gh


def ring_curve(cam: Cam, d: float, n: int = 360) -> list[list[tuple[float, float]]]:
    """Pixel polylines of the ground circle of radius d around the camera (exact: each azimuth is projected, no sampling of a grid).
    Pieces are split where the circle leaves the picture or goes behind the camera."""
    th = theta_of_range(d, cam.cam_h, cam.curved, cam.k)
    if not math.isfinite(th):
        return []
    p, cr, sr = cam.pitch, math.cos(cam.roll), math.sin(cam.roll)
    half = math.pi / 2 - 1e-3
    segs: list[list[tuple[float, float]]] = []
    cur: list[tuple[float, float]] = []
    for al in np.linspace(-half, half, n):
        right, fwd, up = math.cos(th) * math.sin(al), math.cos(th) * math.cos(al), -math.sin(th)
        z = fwd * math.cos(p) + up * math.sin(p)
        yd = -(-fwd * math.sin(p) + up * math.cos(p))
        if z <= 1e-6:
            if len(cur) > 1:
                segs.append(cur)
            cur = []
            continue
        u, v = cam.f * right / z, cam.f * yd / z
        x, y = cam.W / 2 + u * cr - v * sr, cam.H / 2 + u * sr + v * cr
        if -0.5 * cam.W <= x <= 1.5 * cam.W and -0.5 * cam.H <= y <= 1.5 * cam.H:
            cur.append((x, y))
        else:
            if len(cur) > 1:
                segs.append(cur)
            cur = []
    if len(cur) > 1:
        segs.append(cur)
    return segs


def pick_rings(args, R: np.ndarray, cam: Cam) -> list[float]:
    if args.distances:
        return sorted(parse_distances(args.distances))
    fin = R[np.isfinite(R)]
    if fin.size == 0:
        return []
    near, far = float(fin.min()), float(np.percentile(fin, 99.5))
    return nice_distances(near * 1.05, far * 0.98, args.max_rings)


def draw_rings(pen: Pen, R: np.ndarray, cam: Cam, rings: list[float], colour=(255, 214, 80)) -> list[dict]:
    out = []
    last_y = None                                                     # labels closer than a text line to the one below are skipped
    for d in sorted(rings):
        segs = ring_curve(cam, d)
        inside = [[pt for pt in sg if 0 <= pt[0] < cam.W and 0 <= pt[1] < cam.H] for sg in segs]
        inside = [sg for sg in inside if len(sg) > 1]
        if not inside:
            out.append({"distance": units(d), "visible": False})
            continue
        for sg in segs:
            pen.d.line(sg, fill=colour, width=pen.lw)
        big = max(inside, key=len)
        x, y = big[min(len(big) - 1, int(len(big) * 0.82))]
        if last_y is None or last_y - y >= pen.fs * 1.1:
            pen.text((x, y - 4), human(d), fill=colour, anchor="rb")
            last_y = y
        out.append({"distance": units(d), "visible": True, "row_at_centre": round(float(np.median([q[1] for q in big])), 1)})
    return out


def cmd_rings(args) -> None:
    cam, im, notes, info = build_cam(args)
    canvas = im.copy() if im else Image.new("RGB", (cam.W, cam.H), (40, 44, 52))
    pen = Pen(canvas)
    R, _, _ = depth_grid(cam)
    rings = pick_rings(args, R, cam)
    draw_horizon(pen, cam)
    meta = draw_rings(pen, R, cam, rings)
    fin = R[np.isfinite(R)]
    result = {"command": "rings", "camera": info, "rings": meta,
              "visible_ground": {"nearest": units(float(fin.min())) if fin.size else None,
                                 "farthest_in_frame": units(float(fin.max())) if fin.size else None},
              "notes": notes + ["rings are circles on a flat ground plane around the camera; terrain that rises or falls bends them"]}
    save(canvas, args, "rings", result)
    print("rings: " + ", ".join(human(d) for d in rings))


_STOPS = [(0.0, (253, 231, 37)), (0.25, (94, 201, 98)), (0.5, (33, 144, 140)), (0.75, (59, 82, 139)), (1.0, (68, 1, 84))]


def colormap(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0, 1)
    xs = [s[0] for s in _STOPS]
    out = np.stack([np.interp(t, xs, [s[1][c] for s in _STOPS]) for c in range(3)], axis=-1)
    return out.astype(np.uint8)


def cmd_depth(args) -> None:
    cam, im, notes, info = build_cam(args)
    base = (im.copy() if im else Image.new("RGB", (cam.W, cam.H), (60, 64, 72))).convert("RGB")
    R, gw, gh = depth_grid(cam)
    ok = np.isfinite(R)
    fin = R[ok]
    if fin.size == 0:
        sys.exit("error: no ground in the frame for this horizon row and height")
    near, far = float(fin.min()), float(np.percentile(fin, 99.5))
    lt = (np.log(np.clip(R, near, far)) - math.log(near)) / max(math.log(far) - math.log(near), 1e-9)
    rgb = colormap(np.where(ok, lt, 1.0))
    heat = Image.fromarray(rgb, "RGB").resize(base.size, Image.BICUBIC)
    mask = Image.fromarray((ok * 255).astype(np.uint8), "L").resize(base.size, Image.BILINEAR)
    blend = Image.blend(base, heat, args.alpha)
    canvas = Image.composite(blend, Image.blend(base, Image.new("RGB", base.size, (20, 24, 32)), 0.55), mask)
    pen = Pen(canvas)
    rings = pick_rings(args, R, cam)
    meta = draw_rings(pen, R, cam, rings, colour=(255, 255, 255))
    draw_horizon(pen, cam)
    if (~ok).any() and cam.v0 > 40:
        pen.text((cam.W / 2, max(cam.v0 / 2, pen.fs * 2)), "no ground (above the horizon)", fill=(200, 210, 225), anchor="mm")
    bar_w = max(150, int(cam.W * 0.13))
    out = Image.new("RGB", (cam.W + bar_w, cam.H), (18, 20, 26))
    out.paste(canvas, (0, 0))
    bp = Pen(out)
    x0, x1 = cam.W + int(bar_w * 0.14), cam.W + int(bar_w * 0.30)
    top, bot = int(cam.H * 0.08), int(cam.H * 0.92)
    tt = np.linspace(0, 1, bot - top)
    grad = colormap(tt)[:, None, :].repeat(x1 - x0, axis=1)
    out.paste(Image.fromarray(grad, "RGB"), (x0, top))
    bp.text((x0, top - bp.fs * 2 - 6), "distance", size=bp.fs)
    for d in nice_distances(near, far, 7) + [near, far]:
        y = top + (math.log(d) - math.log(near)) / max(math.log(far) - math.log(near), 1e-9) * (bot - top)
        bp.d.line([(x1, y), (x1 + 8, y)], fill=(255, 255, 255), width=2)
        bp.text((x1 + 14, y), human(d), anchor="lm", size=max(12, bp.fs - 2))
    result = {"command": "depth", "camera": info, "nearest_in_frame": units(float(fin.min())), "farthest_in_frame": units(float(fin.max())),
              "colour_scale": {"near": units(near), "far": units(far), "note": "the scale ends at the 99.5th percentile so one row at the horizon doesn't flatten it"},
              "contours": meta, "ground_fraction": round(float(ok.mean()), 3),
              "notes": notes + ["a depth map of the flat ground plane, not of objects: a wall, a tree or a car is shown at the distance of its "
                                "base; anything above the horizon has no ground depth. Colour scale is logarithmic"]}
    save(out, args, "depth", result)
    print(f"depth: {human(float(fin.min()))} (bottom edge) to {human(float(fin.max()))} (at the horizon row); contours: " + ", ".join(human(d) for d in rings))


# ---------------------------------------------------------------- horizon-find

def find_horizon(gray: np.ndarray, band: tuple[float, float] = (0.05, 0.92)) -> dict:
    """Horizon row at the centre column and roll (degrees, + right end lower) of a grey image, from the strongest dark/light edge per
    column, fitted as one straight line with a robust (median-trimmed) least squares. Returns the line and how many columns agree."""
    g = gray.astype(float)
    h, w = g.shape
    col = np.array([np.convolve(g[:, j], np.ones(5) / 5, mode="same") for j in range(w)]).T          # smooth along the column
    grad = np.abs(col[2:, :] - col[:-2, :])                                                          # vertical gradient, row i+1
    lo, hi = int(band[0] * h), int(band[1] * h)
    rows = lo + np.argmax(grad[lo:hi, :], axis=0) + 1
    strength = grad[lo:hi, :].max(axis=0)
    if strength.max() < 8.0 or np.percentile(strength, 90) < 4.0:                                    # a flat image has no edge to find
        return {"found": False}
    keep = strength >= np.percentile(strength, 40)
    xs, ys = np.arange(w)[keep].astype(float), rows[keep].astype(float)
    if xs.size < 8:
        return {"found": False}
    a, b = np.polyfit(xs, ys, 1)
    for _ in range(4):                                                                              # trim what sits off the line
        res = np.abs(ys - (a * xs + b))
        ok = res <= max(np.percentile(res, 60), 1.5)
        if ok.sum() < 8:
            break
        a, b = np.polyfit(xs[ok], ys[ok], 1)
    res = np.abs(ys - (a * xs + b))
    inliers = float((res <= max(2.0, 0.01 * h)).mean())
    return {"found": True, "slope": float(a), "row_at_centre_px": float(a * (w / 2) + b), "roll_deg": math.degrees(math.atan(a)),
            "inlier_fraction": round(inliers, 3), "columns_used": int(xs.size)}


def cmd_horizon_find(args) -> None:
    im = open_photo(args.image).convert("RGB")
    W, H = im.size
    sc = min(1.0, 480 / max(W, H))
    small = im.resize((max(8, round(W * sc)), max(8, round(H * sc))), Image.LANCZOS).convert("L")
    r = find_horizon(np.asarray(small), (args.band_top, args.band_bottom))
    if not r["found"]:
        sys.exit("error: no horizon-like edge found: give --horizon-row by eye")
    row = r["row_at_centre_px"] / sc
    notes = ["this is the strongest straight dark/light edge, which is the sea horizon on open water and the far edge of a flat plain, "
             "but on hilly ground it is the nearest ridge or the mountain skyline, which stands ABOVE the level horizon: "
             "then read the level horizon from the sea, a lake, a long straight road or the eye line of people (`camheight`)",
             "a low inlier fraction (< 0.5) means the edge is curved or broken (clouds, hills): do not trust the roll"]
    result = {"command": "horizon-find", "image_size": [W, H], "horizon_row": round(row, 1), "roll_deg": round(r["roll_deg"], 2),
              "inlier_fraction": r["inlier_fraction"], "reliable": r["inlier_fraction"] >= 0.5, "notes": notes,
              "pass_on": f"--horizon-row {row:.0f}" + (f" --roll {r['roll_deg']:.2f}" if abs(r["roll_deg"]) >= 0.3 else "")}
    canvas = im.copy()
    pen = Pen(canvas)
    t = r["slope"]
    y_at = lambda x: row + (x - W / 2) * t
    pen.d.line([(0, y_at(0)), (W, y_at(W))], fill=(80, 200, 255), width=pen.lw + 1)
    pen.text((pen.r * 2, y_at(pen.r * 2) - pen.fs - 6),
             f"edge row {row:.0f}, roll {r['roll_deg']:+.2f}°, agreement {r['inlier_fraction']:.0%}", fill=(140, 220, 255))
    save(canvas, args, "horizon-find", result)
    print(f"horizon row {row:.0f} (of {H}), roll {r['roll_deg']:+.2f}°, agreement {r['inlier_fraction']:.0%}; pass on: {result['pass_on']}")
    if r["inlier_fraction"] < 0.5:
        print("low agreement: the edge is not one straight line (hills, clouds, trees)")


# ---------------------------------------------------------------- vanishing

def _hline(x1, y1, x2, y2) -> np.ndarray:
    l = np.cross([x1, y1, 1.0], [x2, y2, 1.0])
    n = np.hypot(l[0], l[1])
    return l / n if n > 1e-12 else l


def vanishing_point(lines: list[tuple[float, float, float, float]]) -> dict:
    """Least-squares intersection of image lines (each x1,y1,x2,y2). Returns the point (None at infinity) and the mean distance
    in pixels from the point to each line, a measure of how well the lines really meet."""
    L = np.array([_hline(*l) for l in lines])
    _, _, vt = np.linalg.svd(L)
    v = vt[-1]
    if abs(v[2]) < 1e-9 * max(abs(v[0]), abs(v[1]), 1e-30):
        return {"point": None, "residual_px": None, "direction": [float(v[0]), float(v[1])]}
    p = (float(v[0] / v[2]), float(v[1] / v[2]))
    res = float(np.mean([abs(l[0] * p[0] + l[1] * p[1] + l[2]) for l in L]))
    return {"point": p, "residual_px": res}


def horizon_from_vps(v1: tuple[float, float], v2: tuple[float, float], W: int, H: int) -> dict:
    """Horizon line through two vanishing points of horizontal directions: row at the centre column, roll (° , + right end lower) and,
    when the two directions are perpendicular in the world, the focal length f² = −(v1−c)·(v2−c)."""
    cx, cy = W / 2, H / 2
    dx, dy = v2[0] - v1[0], v2[1] - v1[1]
    slope = dy / dx if abs(dx) > 1e-9 else math.inf
    row = v1[1] + slope * (cx - v1[0]) if math.isfinite(slope) else math.nan
    dot = (v1[0] - cx) * (v2[0] - cx) + (v1[1] - cy) * (v2[1] - cy)
    f = math.sqrt(-dot) if dot < 0 else None
    return {"row_at_centre": row, "roll_deg": math.degrees(math.atan(slope)) if math.isfinite(slope) else None, "focal_px": f}


def cmd_vanishing(args) -> None:
    W, H, im = load_size(args)
    g1 = vanishing_point(args.line)
    if g1["point"] is None:
        sys.exit("error: the first group of lines is parallel in the image: it has no vanishing point (no perspective); add lines that converge")
    res: dict = {"command": "vanishing", "image_size": [W, H], "group1": g1, "notes": [
        "lines must be parallel and HORIZONTAL in the world (a road's edges, a kerb, the top and bottom of a long facade, a railway); "
        "pick them far apart and long; a sloping road's lines vanish above or below the horizon",
        "with one group the horizon row is the vanishing point's row only when the camera has no roll; with two groups the horizon is the line "
        "through both points and the roll is measured"]}
    canvas = im.copy() if im else Image.new("RGB", (W, H), (40, 44, 52))
    pen = Pen(canvas)
    cols = [(255, 196, 60), (120, 230, 160)]
    groups = [(args.line, g1)]
    if args.line2:
        g2 = vanishing_point(args.line2)
        if g2["point"] is None:
            sys.exit("error: the second group of lines is parallel in the image: it has no vanishing point")
        res["group2"] = g2
        groups.append((args.line2, g2))
    for (lines, g), col in zip(groups, cols):
        vx, vy = g["point"]
        for (x1, y1, x2, y2) in lines:
            pen.d.line([(x1, y1), (vx, vy)] if True else [], fill=col, width=pen.lw)
            pen.dot((x1, y1), col); pen.dot((x2, y2), col)
        if -2 * W < vx < 3 * W and -2 * H < vy < 3 * H:
            pen.dot((vx, vy), (255, 80, 60))
    if len(groups) == 2:
        h = horizon_from_vps(g1["point"], g2["point"], W, H)
        res["horizon"] = h
        res["pass_on"] = f"--horizon-row {h['row_at_centre']:.0f}" + (f" --roll {h['roll_deg']:.2f}" if h["roll_deg"] is not None and abs(h["roll_deg"]) >= 0.3 else "")
        if h["focal_px"]:
            res["focal_px"] = round(h["focal_px"], 1)
            res["hfov_deg"] = round(math.degrees(2 * math.atan(W / 2 / h["focal_px"])), 2)
            res["pass_on"] += f" --focal-px {h['focal_px']:.0f}"
        else:
            res["notes"].append("the two vanishing points are not on opposite sides of the principal point as perpendicular directions should be: "
                                "no focal length from them (lines not perpendicular, or picked badly)")
        (x0, y0), (x1_, y1_) = (0, h["row_at_centre"] + (0 - W / 2) * math.tan(math.radians(h["roll_deg"] or 0))), (W, h["row_at_centre"] + (W - W / 2) * math.tan(math.radians(h["roll_deg"] or 0)))
        pen.d.line([(x0, y0), (x1_, y1_)], fill=(80, 200, 255), width=pen.lw + 1)
        pen.text((pen.r * 2, y0 - pen.fs - 6), f"horizon row {h['row_at_centre']:.0f}, roll {h['roll_deg'] or 0:+.2f}°"
                 + (f", f {h['focal_px']:.0f} px (hfov {res['hfov_deg']:.0f}°)" if h["focal_px"] else ""), fill=(140, 220, 255))
    else:
        vy = g1["point"][1]
        res["horizon"] = {"row_at_centre": vy, "roll_deg": None, "focal_px": None}
        res["pass_on"] = f"--horizon-row {vy:.0f}"
        pen.hline(vy, W, (80, 200, 255)) if 0 <= vy < H else None
        pen.text((pen.r * 2, min(max(vy, 0), H) - pen.fs - 6), f"horizon row {vy:.0f} (single vanishing point, roll assumed 0)", fill=(140, 220, 255))
    save(canvas, args, "vanishing", res)
    print(f"vanishing point {g1['point'][0]:.0f},{g1['point'][1]:.0f} (residual {g1['residual_px']:.1f} px); pass on: {res['pass_on']}")


# ---------------------------------------------------------------- bearing

def cmd_bearing(args) -> None:
    W, H, im = load_size(args)
    notes: list[str] = []
    f = focal_px(args, W, H, notes)
    if f is None:
        sys.exit("error: no focal length: give --hfov, --focal-px, --focal-35mm, or a photo with EXIF")
    v0 = args.horizon_row if args.horizon_row is not None else H / 2 + f * math.tan(math.radians(args.pitch))
    c = Cam(W, H, f, 1.0, v0, False, roll=math.radians(args.roll))
    canvas = im.copy() if im else Image.new("RGB", (W, H), (40, 44, 52))
    pen = Pen(canvas)
    items, dirs = [], []
    for i, (u, v) in enumerate(args.point, 1):
        th, az = pixel_rays(c, u, v)
        rel, el = math.degrees(float(az)), -math.degrees(float(th))
        brg = (args.heading + rel) % 360
        items.append({"id": i, "px": [u, v], "relative_azimuth_deg": round(rel, 3), "bearing_deg": round(brg, 3), "elevation_deg": round(el, 3)})
        dirs.append((math.cos(math.radians(el)) * math.sin(math.radians(brg)), math.cos(math.radians(el)) * math.cos(math.radians(brg)),
                     math.sin(math.radians(el))))
        pen.dot((u, v), (255, 196, 60))
        pen.text((u + pen.r * 2, v - pen.fs // 2), f"{i}: {brg:.1f}° el {el:+.1f}°", fill=(255, 215, 110))
    res: dict = {"command": "bearing", "heading_deg": args.heading, "focal_px": round(f, 1), "horizon_row": round(v0, 1), "points": items,
                 "notes": notes + ["bearings are exact only if the camera heading, the horizon row and the field of view are; an error of 1° in the heading is a "
                                   "1° error in every bearing (use `sun.py compass` or a known landmark to pin the heading)"]}
    if len(dirs) >= 2:
        a, b = dirs[0], dirs[1]
        ang = math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))))
        res["angle_between_1_2_deg"] = round(ang, 3)
        pen.d.line([tuple(args.point[0]), tuple(args.point[1])], fill=(255, 196, 60), width=pen.lw)
        mid = ((args.point[0][0] + args.point[1][0]) / 2, (args.point[0][1] + args.point[1][1]) / 2)
        pen.text(mid, f"{ang:.2f}° apart", fill=(255, 215, 110), anchor="ma")
        if args.known_width:
            d = args.known_width / (2 * math.tan(math.radians(ang) / 2))
            lo = args.known_width / (2 * math.tan(math.radians(ang + 2 * 1 / f * 180 / math.pi) / 2))
            hi = args.known_width / (2 * math.tan(math.radians(max(ang - 2 / f * 180 / math.pi, 1e-4)) / 2))
            res["distance_from_width"] = {"distance": units(d), "low": units(lo), "high": units(hi), "known_width_m": args.known_width}
            res["notes"].append("distance from angular width assumes the object is square-on to the line of sight, and ±1 px at each end")
            pen.text((mid[0], mid[1] + pen.fs * 1.4), f"{human(args.known_width)} wide -> {human(d)}", fill=(150, 255, 180), anchor="ma")
    save(canvas, args, "bearing", res)
    for it in items:
        print(f"point {it['id']}: bearing {it['bearing_deg']:.2f}° (relative {it['relative_azimuth_deg']:+.2f}°), elevation {it['elevation_deg']:+.2f}°")
    if "angle_between_1_2_deg" in res:
        print(f"angle between 1 and 2: {res['angle_between_1_2_deg']:.2f}°" + (f", distance {res['distance_from_width']['distance']['text']}" if "distance_from_width" in res else ""))


# ---------------------------------------------------------------- automatic vanishing points

def _segments(gray: np.ndarray) -> np.ndarray:
    """Straight line segments (x1, y1, x2, y2) of a grey uint8 image: OpenCV's LSD, or a Canny + Hough fallback."""
    import cv2
    g = cv2.GaussianBlur(gray, (3, 3), 0)
    try:
        lines = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(g)[0]
        if lines is not None and len(lines):
            return lines.reshape(-1, 4).astype(float)
    except (AttributeError, cv2.error):
        pass
    h, w = g.shape
    lines = cv2.HoughLinesP(cv2.Canny(g, 60, 160), 1, np.pi / 360, 60, minLineLength=0.06 * math.hypot(w, h), maxLineGap=6)
    return np.zeros((0, 4)) if lines is None else lines.reshape(-1, 4).astype(float)


def detect_vanishing(gray: np.ndarray, iters: int = 4000, tol_deg: float = 1.6, seed: int = 7, ground_only: bool = False) -> dict:
    """Up to two vanishing points of horizontal directions from the straight lines of a photo (RANSAC over pairs of segments, weighted by length).
    Near-vertical segments are left out (they meet at the vertical vanishing point, not at the horizon). Returns the points, how much of the
    line length agrees with each, the horizon row at the centre column + roll when two points exist, and the focal length if the two directions
    are perpendicular (f² = -(v1-c)·(v2-c)). All in the pixels of `gray`."""
    h, w = gray.shape
    seg = _segments(gray)
    diag = math.hypot(w, h)
    if len(seg):
        d = seg[:, 2:] - seg[:, :2]
        ln = np.hypot(d[:, 0], d[:, 1])
        ang = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 180
        keep = (ln >= 0.035 * diag) & (np.abs(ang - 90) > 12)
        if ground_only:                       # kerbs, road edges, lane marks and plinths lie in the lower part of the frame and ARE horizontal;
            keep &= (seg[:, 1] + seg[:, 3]) / 2 > 0.5 * h     # roof ridges, eaves and cables higher up are not, and drag the point off the horizon
        seg, ln = seg[keep], ln[keep]
    if len(seg) < 6:
        return {"found": False, "reason": f"only {len(seg)} usable straight segments"}
    P1 = np.c_[seg[:, :2], np.ones(len(seg))]
    P2 = np.c_[seg[:, 2:], np.ones(len(seg))]
    L = np.cross(P1, P2)
    L /= np.maximum(np.hypot(L[:, 0], L[:, 1]), 1e-12)[:, None]
    mid = (seg[:, :2] + seg[:, 2:]) / 2
    dirs = (seg[:, 2:] - seg[:, :2]) / ln[:, None]
    rng = np.random.default_rng(seed)
    prob = ln / ln.sum()
    tol = math.radians(tol_deg)

    def consensus(p, alive):
        v = p[:2] - mid
        vn = np.hypot(v[:, 0], v[:, 1])
        cosang = np.abs((v * dirs).sum(axis=1)) / np.maximum(vn, 1e-9)
        return alive & (cosang >= math.cos(tol)) & (vn > 0.5 * ln)           # the point must lie beyond the segment, not inside it

    def best_point(alive):
        best, best_score = None, 0.0
        idx = np.flatnonzero(alive)
        if len(idx) < 3:
            return None
        pr = prob[idx] / prob[idx].sum()
        for _ in range(iters):
            i, j = rng.choice(idx, 2, replace=False, p=pr)
            x = np.cross(L[i], L[j])
            if abs(x[2]) < 1e-9:
                continue
            p = x[:2] / x[2]
            if not (-6 * w < p[0] < 7 * w and -4 * h < p[1] < 5 * h):
                continue
            inl = consensus(p, alive)
            sc = float(ln[inl].sum())
            if sc > best_score:
                best, best_score = (p, inl), sc
        if best is None:
            return None
        p, inl = best
        for _ in range(3):                                                       # refine: weighted least squares over the inliers
            A = L[inl] * ln[inl, None]
            _, _, vt = np.linalg.svd(A)
            x = vt[-1]
            if abs(x[2]) < 1e-9:
                break
            p = x[:2] / x[2]
            inl = consensus(p, alive)
        return p, inl, float(ln[inl].sum())

    total = float(ln.sum())
    alive = np.ones(len(seg), bool)
    vps = []
    for _ in range(2):
        r = best_point(alive)
        if r is None:
            break
        p, inl, sc = r
        if sc < 0.12 * total or inl.sum() < 4:
            break
        vps.append({"point": [float(p[0]), float(p[1])], "agreement": round(sc / total, 3), "segments": int(inl.sum())})
        alive &= ~inl
    if not vps:
        return {"found": False, "reason": "no direction shared by enough straight segments"}
    out: dict = {"found": True, "vps": vps, "segments_used": int(len(seg)), "image_size": [w, h]}
    cx, cy = w / 2, h / 2
    if len(vps) == 2:
        hz = horizon_from_vps(tuple(vps[0]["point"]), tuple(vps[1]["point"]), w, h)
        if math.isfinite(hz["row_at_centre"]) and hz["roll_deg"] is not None and abs(hz["roll_deg"]) < 12:
            out.update(row=float(hz["row_at_centre"]), roll_deg=float(hz["roll_deg"]), focal_px=hz["focal_px"],
                       two_points=True, hfov_deg=None if not hz["focal_px"] else math.degrees(2 * math.atan(w / 2 / hz["focal_px"])))
    if "row" not in out:                                                         # one direction only: the horizon is its vanishing row, roll assumed 0
        out.update(row=float(vps[0]["point"][1]), roll_deg=0.0, focal_px=None, two_points=False, hfov_deg=None)
    out["plausible"] = bool(-0.35 * h < out["row"] < 1.35 * h)
    return out


def _auto_vanishing(im: Image.Image, ground_only: bool = True) -> dict:
    W, H = im.size
    sc = min(1.0, 900 / max(W, H))
    small = im.resize((max(8, round(W * sc)), max(8, round(H * sc))), Image.LANCZOS).convert("L")
    try:
        r = detect_vanishing(np.asarray(small), ground_only=ground_only)
    except ImportError:
        return {"found": False, "reason": "OpenCV is not installed"}
    if not r.get("found"):
        return r
    r["row"] /= sc
    for v in r["vps"]:
        v["point"] = [v["point"][0] / sc, v["point"][1] / sc]
    if r.get("focal_px"):
        r["focal_px"] /= sc
    return r


# ---------------------------------------------------------------- survey (the first step)

SOURCES = {                      # camera height (m), ± (m), what it means
    "phone": (1.4, 0.25, "phone held in front of the face or chest, standing"),
    "eye": (1.6, 0.10, "camera at a standing person's eye"),
    "streetview": (2.5, 0.30, "street-view car camera (roof mast)"),
    "unknown": (1.5, 0.50, "source unknown: a standing person's camera is assumed, widely"),
}
HFOV_GUESS = (65.0, 80.0, 95.0, 110.0)         # phone main camera ~65-80, wide ~100-110, street-view screenshots ~90-110


def _auto_horizon(im: Image.Image) -> dict:
    W, H = im.size
    sc = min(1.0, 480 / max(W, H))
    small = im.resize((max(8, round(W * sc)), max(8, round(H * sc))), Image.LANCZOS).convert("L")
    r = find_horizon(np.asarray(small))
    # Screen bars can have perfect line agreement. Require manual confirmation
    # for edge-of-frame horizons, including genuinely steep compositions.
    if not r.get("found") or not 0.15 * H <= r["row_at_centre_px"] / sc <= 0.85 * H:
        return {"found": False}
    return {"found": True, "row": r["row_at_centre_px"] / sc, "roll_deg": r["roll_deg"], "agreement": r["inlier_fraction"]}


def cmd_survey(args) -> None:
    if not args.image:
        sys.exit("error: survey needs --image")
    W, H, im = load_size(args)
    notes: list[str] = []
    assumptions: list[str] = []
    f_known = focal_px(args, W, H, notes)
    if f_known:
        hfovs = [math.degrees(2 * math.atan(W / 2 / f_known))]
        focal_src = "given or read from EXIF"
    else:
        hfovs = list(HFOV_GUESS)
        focal_src = "assumed range"
        assumptions.append(f"focal length unknown (no EXIF): distances are given over a field of view of {HFOV_GUESS[0]:.0f}°-{HFOV_GUESS[-1]:.0f}°; "
                           "give --hfov, or --focal-35mm, to narrow it")
    # camera height
    if args.height is not None:
        h_cam, h_sig, h_src = args.height, args.height_sigma or 0.1, "given"
    elif args.person_height:
        frac, plus, what = POSTURES[args.posture]
        h_cam, h_sig, h_src = args.person_height * frac, args.person_height * plus, f"stature {human(args.person_height)} × {frac} ({what})"
    else:
        h_cam, h_sig, what = SOURCES[args.source]
        h_src = f"assumed for --source {args.source}: {what}"
        assumptions.append(f"camera height {h_cam:g} ± {h_sig:g} m is an assumption ({args.source}); `camheight` fixes it from a car, a door or a person in the frame")
    # horizon
    support = None
    row_sigma = 3 if args.horizon_row is not None else max(15, H * 0.02)
    if args.horizon_row is not None:
        v0, roll, hz_src, reliable = args.horizon_row, args.roll or 0.0, "given", True
    else:
        auto = _auto_horizon(im)
        vp = _auto_vanishing(im)
        strong_edge = auto.get("found") and auto["agreement"] >= 0.75
        two_directions = (vp.get("found") and vp.get("plausible") and vp.get("two_points")
                          and vp.get("focal_px") and 25 <= vp["hfov_deg"] <= 140
                          and min(v["agreement"] for v in vp["vps"]) >= 0.2)
        # A wall edge can have perfect line support. Require agreement with
        # independent directions in both row and slope, or withhold the table.
        if (strong_edge and two_directions and abs(auto["row"] - vp["row"]) <= row_sigma
                and abs(auto["roll_deg"] - vp["roll_deg"]) <= 2):
            v0, roll = auto["row"], auto["roll_deg"]
            hz_src, reliable = "edge corroborated by two vanishing directions", True
            support = auto["agreement"]
        elif two_directions and not strong_edge:
            support = min(v["agreement"] for v in vp["vps"])
            v0, roll = vp["row"], vp["roll_deg"]
            fractions = ", ".join(f"{v['agreement']:.0%}" for v in vp["vps"])
            hz_src = f"from {len(vp['vps'])} vanishing point(s) of the photo's straight lines (agreement {fractions})"
            reliable = True
            if vp.get("focal_px") and not f_known and 25 <= vp["hfov_deg"] <= 140:
                hfovs = [round(vp["hfov_deg"] + off, 1) for off in (-10, 0, 10)]
                focal_src = "estimated from two perpendicular vanishing points"
                assumptions = [a for a in assumptions if not a.startswith("focal length unknown")]
                assumptions.append(f"field of view {vp['hfov_deg']:.0f}° was ESTIMATED from the two vanishing points (needs perpendicular directions, ~±10°); give --hfov if you know it")
        else:
            v0, roll, hz_src, reliable = H / 2, 0.0, "unconfirmed level", False
            assumptions.append("horizon NOT found automatically (missing or conflicting level references): ground distances are NOT computed, because "
                               "a guessed horizon would give wrong numbers. Pass --horizon-row (from `measure.py vanishing` on road edges or facade lines, "
                               "or by eye) and rerun")
    cam_mid = Cam(W, H, (W / 2) / math.tan(math.radians(hfovs[len(hfovs) // 2]) / 2), h_cam, v0, not args.flat, roll=math.radians(roll))
    if reliable:
        assumptions.append(f"Horizon uncertainty {row_sigma:g} px (assumed sigma). Support is line agreement, not a probability. Verify level ground.")
    below = H - v0
    table = []
    if not reliable:
        pass                                                    # no horizon, no distances
    elif below > 12:
        for frac in (0.15, 0.4, 0.7, 0.95):
            row = v0 + frac * below
            vals = []
            for hf in hfovs:
                f = (W / 2) / math.tan(math.radians(hf) / 2)
                c = replace(cam_mid, f=f)
                vals.extend(uncertainty(c, W / 2, row, 2, row_sigma, h_sig))
            if vals and all(map(math.isfinite, vals)):
                table.append({"row": round(row, 1), "low": units(min(vals)), "high": units(max(vals)), "text": f"{human(min(vals))} to {human(max(vals))}"})
    else:
        assumptions.append("the horizon sits at the bottom of the frame: no ground is visible to measure")
    d_h = horizon_distance(h_cam, 0.0 if args.flat else K_REF)
    res = {"command": "survey", "image_size": [W, H],
           "focal": {"hfov_deg": [round(v, 1) for v in hfovs], "source": focal_src},
           "camera_height": {"m": round(h_cam, 2), "sigma_m": round(h_sig, 2), "source": h_src},
           "risks": [] if reliable else ["no_horizon"],
           "horizon": {"row": round(v0, 1) if reliable else None, "roll_deg": round(roll, 2) if reliable else None, "source": hz_src, "reliable": reliable,
                       "support_fraction": support, "assumed_sigma_px": row_sigma if reliable else None},
           "ground_distances": table, "horizon_distance": units(d_h) if reliable else None,
           "assumptions": assumptions, "notes": notes + ["a flat ground plane is assumed; distances to anything above the ground (a roof, a mast) are not measured here"]}
    # picture: horizon, the sampled rows with their ranges, and the assumptions
    canvas = im.copy()
    pen = Pen(canvas)
    if reliable:
        draw_horizon(pen, cam_mid)
    else:
        pen.text((pen.r, H // 2), "Unconfirmed horizon: no ground distances", fill="yellow")
    for t in table:
        pen.hline(t["row"], W, (255, 214, 80), dash=10)
        pen.text((W - pen.r, t["row"] - pen.fs - 4), t["text"], fill=(255, 225, 120), anchor="ra")
    pen.text((pen.r * 2, pen.r), f"camera {h_cam:g} m ({'assumed' if args.height is None and not args.person_height else 'given'}); "
             f"hfov {hfovs[0]:.0f}-{hfovs[-1]:.0f}°" if len(hfovs) > 1 else f"camera {h_cam:g} m; hfov {hfovs[0]:.0f}°", fill=(255, 255, 255))
    out_dir = args.out_dir or Path(".")
    out_dir.mkdir(parents=True, exist_ok=True)
    canvas.save(out_dir / "survey.png")
    res["image"] = str(out_dir / "survey.png")
    (out_dir / "survey.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    if args.out and Path(args.out) != out_dir / "survey.png":
        canvas.save(args.out)
    print("FIRST MEASUREMENTS")
    print(f"  camera height {h_cam:g} ± {h_sig:g} m ({h_src})")
    if reliable:
        print(f"  horizon row {v0:.0f} of {H} ({hz_src}); roll {roll:+.1f}°")
    print(f"  field of view {hfovs[0]:.0f}°" + (f" to {hfovs[-1]:.0f}° (assumed)" if len(hfovs) > 1 else f" ({focal_src})"))
    for t in table:
        print(f"  ground at row {t['row']:.0f}: {t['text']}")
    if reliable:
        print(f"  the visible horizon from this height is {units(d_h)['text']} away")
    for a in assumptions:
        print(f"  ASSUMPTION: {a}")
    print(f"wrote {out_dir / 'survey.json'} and {out_dir / 'survey.png'}")


# ---------------------------------------------------------------- main

def _neg(argv: list[str]) -> list[str]:
    """argparse takes -5 or -1.5,2 as options; a leading space makes them plain values (every float() ignores it)."""
    return [" " + a if re.match(r"^-\d", a) else a for a in argv]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("survey", help="the first step of every photo: horizon, camera height, focal range and ground distances with their assumptions")
    p.add_argument("--image", required=True)
    p.add_argument("--source", choices=list(SOURCES), default="unknown", help="how the photo was taken (sets the camera height when none is given)")
    p.add_argument("--height", type=length), p.add_argument("--height-sigma", type=length)
    p.add_argument("--person-height", type=length), p.add_argument("--posture", choices=list(POSTURES), default="phone")
    p.add_argument("--hfov", type=float), p.add_argument("--focal-px", type=float), p.add_argument("--focal-35mm", type=float)
    p.add_argument("--horizon-row", type=float), p.add_argument("--roll", type=float, default=0.0)
    p.add_argument("--flat", action="store_true")
    p.add_argument("--size")
    p.add_argument("--out-dir", type=Path, help="where survey.json and survey.png go (default: here)")
    p.add_argument("--out"), p.add_argument("--json")
    p.set_defaults(fn=cmd_survey)

    p = sub.add_parser("vanishing", help="horizon row, roll and focal length from lines parallel in the world")
    p.add_argument("--image"), p.add_argument("--size")
    p.add_argument("--line", type=quad, action="append", required=True, help="x1,y1,x2,y2 of a line parallel (in the world) to the others of this group; repeat, at least 2")
    p.add_argument("--line2", type=quad, action="append", help="a second group, perpendicular to the first in the world (e.g. facade lines vs road edges)")
    p.add_argument("--out"), p.add_argument("--json")
    p.set_defaults(fn=cmd_vanishing)

    p = sub.add_parser("bearing", help="bearing and elevation of pixels, angle between objects, distance from a known width")
    p.add_argument("--image"), p.add_argument("--size")
    p.add_argument("--hfov", type=float), p.add_argument("--focal-px", type=float), p.add_argument("--focal-35mm", type=float)
    p.add_argument("--heading", type=float, required=True, help="compass bearing ° the camera points to (the frame centre)")
    p.add_argument("--point", type=pair, action="append", required=True, help="x,y pixel (repeat)")
    p.add_argument("--horizon-row", type=float)
    p.add_argument("--pitch", type=float, default=0.0)
    p.add_argument("--roll", type=float, default=0.0)
    p.add_argument("--known-width", type=length, help="real width of the object spanning points 1 and 2 (e.g. a 12 m facade)")
    p.add_argument("--out"), p.add_argument("--json")
    p.set_defaults(fn=cmd_bearing)

    p = sub.add_parser("horizon-find", help="find the horizon row and the roll from the photo itself")
    p.add_argument("--image", required=True)
    p.add_argument("--band-top", type=float, default=0.05, help="search from this fraction of the height (default 0.05)")
    p.add_argument("--band-bottom", type=float, default=0.92, help="down to this fraction (default 0.92)")
    p.add_argument("--out"), p.add_argument("--json")
    p.set_defaults(fn=cmd_horizon_find)

    p = sub.add_parser("camheight", help="camera height from the photographer's stature + posture, or from an object in the frame")
    p.add_argument("--person-height", type=length)
    p.add_argument("--posture", choices=list(POSTURES), default="phone")
    p.add_argument("--object-height", type=length, help="a known vertical object in the frame (a person, a door, a car ...)")
    p.add_argument("--top", type=pair), p.add_argument("--bottom", type=pair)
    p.add_argument("--horizon-row", type=float)
    p.add_argument("--row-sigma", type=float, default=2.0)
    p.add_argument("--horizon-sigma", type=float, default=3.0)
    p.add_argument("--height-sigma-obj", type=length, default=0.05, help="± the known object's height (default 5 cm)")
    p.add_argument("--out"), p.add_argument("--json")
    p.set_defaults(fn=cmd_camheight)

    p = sub.add_parser("ground", help="distance to ground points picked on the photo")
    add_cam_args(p)
    p.add_argument("--point", type=pair, action="append", default=[], help="x,y pixel (repeatable)")
    p.add_argument("--row", type=float, action="append", default=[], help="a row y at the centre column (repeatable)")
    p.set_defaults(fn=cmd_ground)

    p = sub.add_parser("scale", help="metres per pixel from a reference length, then measure other segments in that plane")
    p.add_argument("--image"), p.add_argument("--size")
    p.add_argument("--ref", type=quad, required=True, help="x1,y1,x2,y2 of the reference")
    p.add_argument("--ref-m", type=length, required=True, help="its real length (5.5, 5.5m, 18ft)")
    p.add_argument("--measure", type=quad, action="append", default=[], help="x1,y1,x2,y2 to measure (repeatable)")
    p.add_argument("--row-sigma", type=float, default=2.0, help="± px of each picked point")
    p.add_argument("--out"), p.add_argument("--json")
    p.set_defaults(fn=cmd_scale)

    obj = argparse.ArgumentParser(add_help=False)
    obj.add_argument("--top", type=pair, help="x,y of the object's top")
    obj.add_argument("--bottom", type=pair, help="x,y of the object's foot")
    obj.add_argument("--px-height", type=float, help="the object's size in pixels instead of --top/--bottom")
    obj.add_argument("--vertical", action="store_true", help="use only the row difference of --top/--bottom")

    p = sub.add_parser("range", parents=[obj], help="distance to an object of known height from its pixel height")
    add_cam_args(p, need_ground=False)
    p.add_argument("--object-height", type=length, required=True)
    p.add_argument("--row-sigma", type=float, default=2.0)
    p.set_defaults(fn=cmd_range)

    p = sub.add_parser("height", parents=[obj], help="height of an object (distance + pixels, ground plane, or shadow)")
    add_cam_args(p, need_ground=False)
    p.add_argument("--distance", type=length, help="distance to the object: the line of sight to its centre (use --axial if it is the depth along the optical axis)")
    p.add_argument("--axial", action="store_true", help="--distance is already the depth along the optical axis")
    p.add_argument("--ground-plane", action="store_true", help="from camera height + horizon + foot/top rows (no focal needed)")
    p.add_argument("--height", type=length)
    p.add_argument("--person-height", type=length)
    p.add_argument("--posture", choices=list(POSTURES), default="phone")
    p.add_argument("--horizon-row", type=float)
    p.add_argument("--visible-horizon", action="store_true")
    p.add_argument("--pitch", type=float, default=0.0)
    p.add_argument("--flat", action="store_true")
    p.add_argument("--height-sigma", type=length)
    p.add_argument("--horizon-sigma", type=float, default=3.0)
    p.add_argument("--row-sigma", type=float, default=2.0)
    p.add_argument("--shadow-m", type=length, help="shadow length on level ground")
    p.add_argument("--sun-elev", type=float, help="sun elevation in degrees")
    p.add_argument("--lat", type=float), p.add_argument("--lon", type=float)
    p.add_argument("--utc", help="capture time in UTC, ISO format")
    p.set_defaults(fn=cmd_height)

    p = sub.add_parser("horizon", help="distance to the horizon from an eye height; farthest visible target; hidden part")
    p.add_argument("--height", type=length, required=True, help="eye height")
    p.add_argument("--target-height", type=length)
    p.add_argument("--distance", type=length, help="distance to the target")
    p.add_argument("--flat", action="store_true", help="no refraction (geometric horizon)")
    p.add_argument("--out"), p.add_argument("--json")
    p.set_defaults(fn=cmd_horizon)

    p = sub.add_parser("rings", help="distance rings on the ground plane over the photo")
    add_cam_args(p)
    p.add_argument("--distances", help="e.g. 50,200,1km,3mi (default: picked from the visible range)")
    p.add_argument("--max-rings", type=int, default=8)
    p.set_defaults(fn=cmd_rings)

    p = sub.add_parser("depth", help="approximate ground depth map with scale bar")
    add_cam_args(p)
    p.add_argument("--distances", help="contour distances (default: picked from the visible range)")
    p.add_argument("--max-rings", type=int, default=6)
    p.add_argument("--alpha", type=float, default=0.55, help="how strongly the colours cover the photo (0-1)")
    p.set_defaults(fn=cmd_depth)

    args = ap.parse_args(_neg(sys.argv[1:]))
    if args.cmd in ("range", "height") and getattr(args, "top", None) and getattr(args, "bottom", None) is None:
        ap.error("--top needs --bottom")
    args.fn(args)


if __name__ == "__main__":
    main()
