#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Seasons: what the sun and the vegetation say about the time of year, and what a place should look like in a given month.

The sun gives the day's declination exactly (and two dates per year for each declination: one before and one after the solstice, so
spring and autumn look the same to the sun). The vegetation, snow and crops separate them, but they only follow a temperate cycle:
inside the tropics there is a wet/dry cycle instead, and the southern hemisphere is six months out of step. Phenology here is a
coarse rule of thumb for lowlands, not a measurement: altitude, a maritime or a continental climate and a warm or cold year move a
stage by weeks.

  table  --at lat,lon       month by month: noon sun elevation, day length, sunrise azimuth, noon shadow ratio, season name, usual cues
  date   --at lat,lon ...   a noon sun elevation, a noon shadow ratio, a sunrise or sunset azimuth or a day length → the dates it fits
                            (two windows a year); add --cue to rank the windows by what the vegetation shows
  check  --at lat,lon       a month and the cues seen (snow, bare trees, leaf-out, full leaf, autumn colour, harvest, blossom, dry grass)
                            → which cues fit that month at that latitude, and which month fits all of them

Examples:
  season.py table --at 41.6,-1.9
  season.py date --at 41.6,-1.9 --noon-shadow 1.4 --cue bare-trees
  season.py date --at -33.9,18.4 --sunrise-az 100
  season.py check --at 41.6,-1.9 --month 10 --cue autumn-colour --cue full-leaf
  season.py check --at -34.6,-58.4 --cue snow --cue bare-trees          # which months fit, six months out of step in the south
"""
from __future__ import annotations

import argparse
import math
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sun

_R, _D = math.radians, math.degrees
EPS = 23.44
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# northern-hemisphere months (1-12) per cue for the temperate band: (likely, possible). Southern months are these + 6.
CUES = {
    "snow": ((12, 1, 2), (11, 3, 4), "snow lying on low ground (at altitude it lasts months longer)"),
    "bare-trees": ((12, 1, 2), (11, 3, 4), "deciduous trees without leaves (northern limit: still bare in April)"),
    "leaf-out": ((4, 5), (3, 6), "buds opening, first pale-green leaves"),
    "full-leaf": ((6, 7, 8), (5, 9), "deciduous trees in full summer leaf"),
    "autumn-colour": ((10, 11), (9, 12), "yellow, red and brown leaves, leaf fall"),
    "blossom": ((3, 4), (2, 5), "orchards and ornamental trees in flower (almond earlier: Feb-Mar)"),
    "harvest": ((6, 7, 8), (9,), "cereal fields yellow or stubble, bales, combines"),
    "green-crops": ((4, 5), (3, 6), "young green cereal and vegetation (a Mediterranean winter is also green: Nov-Mar)"),
    "dry-grass": ((7, 8), (6, 9, 10), "yellow burnt grass (dry-summer climates: Mediterranean, steppe; NOT monsoon or wet-summer climates such as eastern Asia)"),
    "short-days-low-sun": ((11, 12, 1), (10, 2), "long shadows at noon, early dusk (use the sun numbers, not this cue)"),
    "green-grass": ((4, 5, 6), (3, 7, 8, 9, 10), "fresh green grass on verges and fallow land"),
    "green-shoots-in-dry-grass": ((9, 10), (8, 11), "new green grass coming up through last season's dry straw"),
}

# --regime mediterranean (dry summer, green winter: Iberia, Italy, Greece, Maghreb, California, central Chile, SW Australia):
# grass and verges follow the rains, not the temperature; tree cues stay temperate
MEDITERRANEAN = {
    "dry-grass": ((6, 7, 8, 9, 10), (5, 11)),
    "green-grass": ((11, 12, 1, 2, 3, 4), (5, 10)),
    "green-shoots-in-dry-grass": ((10, 11, 12), (9, 1)),
    "green-crops": ((12, 1, 2, 3, 4), (11, 5)),
}


def band(lat: float) -> str:
    a = abs(lat)
    return "tropical" if a < 23.5 else "subtropical" if a < 35 else "temperate" if a < 55 else "boreal" if a < 66.5 else "polar"


def season_name(lat: float, month: int) -> str:
    """Meteorological season at that latitude's hemisphere (the tropics have none: a wet and a dry one)."""
    if band(lat) == "tropical":
        return "wet/dry (no temperate season)"
    m = month if lat >= 0 else (month + 5) % 12 + 1
    return "winter" if m in (12, 1, 2) else "spring" if m in (3, 4, 5) else "summer" if m in (6, 7, 8) else "autumn"


def decl_on(day: date) -> tuple[float, float]:
    """(declination °, equation of time min) at noon UTC of a day."""
    return sun._sun_core(datetime(day.year, day.month, day.day, 12, tzinfo=timezone.utc))


def noon_elev(lat: float, decl: float) -> float:
    return 90.0 - abs(lat - decl)


def day_length(lat: float, decl: float) -> float:
    """Hours between sunrise and sunset, with the usual 0.833° for refraction and the solar disc; 0 or 24 in polar night/day."""
    c = (math.sin(_R(-0.833)) - math.sin(_R(lat)) * math.sin(_R(decl))) / (math.cos(_R(lat)) * math.cos(_R(decl)))
    return 0.0 if c >= 1 else 24.0 if c <= -1 else 2 * _D(math.acos(c)) / 15


def sunrise_az(lat: float, decl: float) -> float | None:
    c = math.sin(_R(decl)) / math.cos(_R(lat)) if abs(lat) < 89.9 else 2.0
    return None if abs(c) > 1 else _D(math.acos(c))


def declination_candidates(args) -> list[tuple[float, str]]:
    """Every declination (°) the measurement allows, within ± the sun's range, with how it was derived."""
    lat = args.at[0]
    out: list[tuple[float, str]] = []
    if args.noon_elev is not None or args.noon_shadow is not None:
        e = args.noon_elev if args.noon_elev is not None else _D(math.atan2(1.0, args.noon_shadow))
        if not 0 < e <= 90:
            sys.exit(f"error: a noon sun elevation must be between 0° and 90° (got {e:g}°)")
        for d in (lat - (90 - e), lat + (90 - e)):                       # the sun north or south of the zenith at noon
            if abs(d) <= EPS + 0.3:
                out.append((d, f"noon elevation {e:.1f}° at latitude {lat:g}°"))
    elif args.sunrise_az is not None or args.sunset_az is not None:
        if args.sunrise_az is not None and not 0 <= args.sunrise_az <= 180:
            sys.exit("error: a sunrise azimuth is between 0° and 180° (east side); for the west side use --sunset-az (180°–360°)")
        if args.sunset_az is not None and not 180 <= args.sunset_az <= 360:
            sys.exit("error: a sunset azimuth is between 180° and 360° (west side); for the east side use --sunrise-az (0°–180°)")
        a = args.sunrise_az if args.sunrise_az is not None else 360 - args.sunset_az
        s = math.cos(_R(lat)) * math.cos(_R(a))
        if abs(s) <= 1:
            d = _D(math.asin(s))
            if abs(d) <= EPS + 0.3:
                out.append((d, f"{'sunrise' if args.sunrise_az is not None else 'sunset'} azimuth {a if args.sunrise_az is not None else args.sunset_az:g}°"))
    return out


def day_length_windows(lat: float, hours: float, tol_h: float, year: int) -> list[tuple[date, date]]:
    """Date windows in which the day length is within ±tol_h of `hours` (works at the poles and for the two dates of a year alike)."""
    d0, days = date(year, 1, 1), []
    for i in range(366):
        d = d0 + timedelta(days=i)
        if d.year == year and abs(day_length(lat, decl_on(d)[0]) - hours) <= tol_h:
            days.append(d)
    runs: list[list[date]] = []
    for d in days:
        if runs and (d - runs[-1][-1]).days == 1:
            runs[-1].append(d)
        else:
            runs.append([d])
    return [(r[0], r[-1]) for r in runs]


def windows(decl: float, tol: float, year: int) -> list[tuple[date, date]]:
    """Date windows of the year in which the declination is within ±tol of `decl` (two of them, except near a solstice)."""
    d0, days = date(year, 1, 1), []
    for i in range(366):
        d = d0 + timedelta(days=i)
        if d.year != year:
            break
        if abs(decl_on(d)[0] - decl) <= tol:
            days.append(d)
    runs: list[list[date]] = []
    for d in days:
        if runs and (d - runs[-1][-1]).days == 1:
            runs[-1].append(d)
        else:
            runs.append([d])
    return [(r[0], r[-1]) for r in runs]


# boreal belt (55°–66.5°): the temperate calendar runs about a month late in spring and early in autumn, and snow lasts longer
BOREAL = {
    "snow": ((11, 12, 1, 2, 3, 4), (10, 5)), "bare-trees": ((11, 12, 1, 2, 3, 4), (10, 5)), "leaf-out": ((5, 6), (4, 7)),
    "full-leaf": ((6, 7, 8), (5, 9)), "autumn-colour": ((9, 10), (8, 11)), "blossom": ((5, 6), (4, 7)),
    "harvest": ((8, 9), (7,)), "green-crops": ((5, 6, 7), (4, 8)), "dry-grass": ((), (7, 8)),
    "short-days-low-sun": ((11, 12, 1), (10, 2)),
}


def cue_fit(cue: str, lat: float, month: int, regime: str = "temperate") -> str:
    """'likely' | 'possible' | 'unlikely' | 'uninformative' for one cue in one month at a latitude (lowlands)."""
    b = band(lat)
    if b in ("tropical", "polar"):
        return "uninformative"                                          # no temperate cycle (tropics), or a cycle too short for these cues (polar)
    if cue == "short-days-low-sun" and b == "subtropical":
        return "uninformative"
    m = month if lat >= 0 else (month + 5) % 12 + 1                       # fold the south onto the north's calendar
    likely, possible, _ = BOREAL[cue] + (None,) if b == "boreal" else CUES[cue]
    if regime == "mediterranean" and cue in MEDITERRANEAN and b in ("subtropical", "temperate"):
        likely, possible = MEDITERRANEAN[cue]
        return "likely" if m in likely else "possible" if m in possible else "unlikely"
    r = "likely" if m in likely else "possible" if m in possible else "unlikely"
    if cue == "green-crops" and 30 <= abs(lat) < 45 and m in (11, 12, 1, 2, 3):
        return "possible" if r == "unlikely" else r                  # a Mediterranean winter is green too
    if b == "subtropical" and cue in ("snow",) and r != "unlikely":
        return "possible" if r == "likely" else "unlikely"                # rare at low altitude
    if b in ("subtropical",) and cue in ("autumn-colour", "bare-trees") and r == "likely":
        return "possible"
    return r


def month_of(d: date) -> int:
    return d.month


def fmt_window(w: tuple[date, date]) -> str:
    a, b = w
    return f"{a.day} {MONTHS[a.month - 1]} – {b.day} {MONTHS[b.month - 1]}" if a != b else f"{a.day} {MONTHS[a.month - 1]}"


def window_score(w: tuple[date, date], lat: float, cues: list[str], regime: str = "temperate") -> float:
    pts = {"likely": 1.0, "possible": 0.4, "unlikely": -1.0, "uninformative": 0.0}
    ms = {(w[0] + timedelta(days=i)).month for i in range((w[1] - w[0]).days + 1)}
    return sum(max(pts[cue_fit(c, lat, m, regime)] for m in ms) for c in cues)


def cmd_table(args) -> None:
    lat, lon = args.at
    print(f"Latitude {lat:g}°: {band(lat)} band. Day 15 of each month, year {args.year}.")
    print(f"{'month':<6}{'noon elev':>10}{'day length':>12}{'sunrise az':>11}{'noon shadow':>12}  season / usual cues (lowlands)")
    for m in range(1, 13):
        d = date(args.year, m, 15)
        decl, eqt = decl_on(d)
        e = noon_elev(lat, decl)
        dl = day_length(lat, decl)
        az = sunrise_az(lat, decl)
        ratio = "no sun" if e <= 0.5 else "overhead" if e >= 89.5 else f"{1 / math.tan(_R(e)):.2f}"
        cues = [c for c in CUES if cue_fit(c, lat, m) == "likely" and c != "short-days-low-sun"]
        print(f"{MONTHS[m - 1]:<6}{e:>9.1f}°{dl:>10.1f} h{('%.0f°' % az) if az is not None else '  - ':>11}{ratio:>12}  "
              f"{season_name(lat, m)}{': ' + ', '.join(cues) if cues else ''}")
    if band(lat) == "tropical":
        print("Inside the tropics the sun passes north or south of the zenith in different months (the noon shadow flips side), and the cues follow rain, not temperature.")
    print("Noon elevation and shadow are exact for the day; the cues are a rule of thumb for lowlands and move by weeks with altitude, climate and the year.")


def cmd_date(args) -> None:
    lat = args.at[0]
    if args.day_length is not None:
        if not 0 <= args.day_length <= 24:
            sys.exit("error: a day length is between 0 and 24 hours")
        ws = day_length_windows(lat, args.day_length, args.day_tol, args.year)
        if not ws:
            sys.exit(f"No date has a day length of {args.day_length:g} h ±{args.day_tol:g} at latitude {lat:g}°")
        cues = args.cue or []
        print(f"Day length {args.day_length:g} h ±{args.day_tol:g} h at latitude {lat:g}°:")
        for w in (sorted(ws, key=lambda w: -window_score(w, lat, cues, args.regime)) if cues else ws):
            print(f"  {fmt_window(w)}  ({season_name(lat, w[0].month)})"
                  + (f"  cues score {window_score(w, lat, cues, args.regime):+.1f}" if cues else ""))
        if len(ws) >= 2 and not cues:
            print("  Equal day lengths come twice a year (before and after the longest or shortest day); add --cue to choose")
        return
    cands = declination_candidates(args)
    if not cands:
        sys.exit("No declination fits that measurement at this latitude (sun can't be that high, low or far north/south here): check the latitude, "
                 "the hemisphere sign, or whether the shadow was measured at noon (use `sun.py when` for other times of day)")
    cues = args.cue or []
    for d, why in cands:
        ws = windows(d, args.tol, args.year)
        print(f"Declination {d:+.1f}° ({why}), ±{args.tol:g}°: ")
        ranked = sorted(ws, key=lambda w: -window_score(w, lat, cues, args.regime)) if cues else ws
        for w in ranked:
            line = f"  {fmt_window(w)}  ({season_name(lat, w[0].month)})"
            if cues:
                line += "  cues: " + ", ".join(f"{c} {cue_fit(c, lat, w[0].month, args.regime)}" for c in cues) + f"  score {window_score(w, lat, cues, args.regime):+.1f}"
            print(line)
        if len(ws) == 2 and not cues:
            print("  The sun alone can't tell these two windows apart (the same declination before and after the solstice): "
                  "add --cue with what the vegetation shows")
    if band(lat) == "tropical":
        print("Tropics: the cues carry little weight here (wet and dry season, not winter and summer).")


def cmd_check(args) -> None:
    lat = args.at[0]
    cues = args.cue
    bad = [c for c in cues if c not in CUES]
    if bad:
        sys.exit(f"Unknown cue {bad}; choose from: {', '.join(CUES)}")
    print(f"Latitude {lat:g}°: {band(lat)} band" + (" — the temperate cycle doesn't apply; treat every answer as 'uninformative'" if band(lat) == "tropical" else ""))
    if args.month:
        print(f"{MONTHS[args.month - 1]} ({season_name(lat, args.month)}):")
        for c in cues:
            print(f"  {c}: {cue_fit(c, lat, args.month, args.regime)}  ({CUES[c][2]})")
        return
    pts = {"likely": 1.0, "possible": 0.4, "unlikely": -1.0, "uninformative": 0.0}
    rows = sorted(((sum(pts[cue_fit(c, lat, m, args.regime)] for c in cues), m) for m in range(1, 13)), reverse=True)
    if len({round(sc, 6) for sc, _ in rows}) == 1:
        print("Every month scores the same here: these cues have no power to tell months apart at this latitude "
              f"({'tropical band, no temperate cycle' if band(lat) in ('tropical', 'polar') else 'they fit all months equally'}).")
        return
    print("Months ranked by how well they fit all cues together:")
    for s, m in rows[:5]:
        print(f"  {MONTHS[m - 1]}  score {s:+.1f}  ({season_name(lat, m)}) " + ", ".join(f"{c} {cue_fit(c, lat, m, args.regime)}" for c in cues))
    if args.regime == "mediterranean":
        print("Regime mediterranean: grass and crop cues follow the winter rains (green Nov-Apr, dry Jun-Oct); a rule of thumb, not a measurement.")
    print("Rule of thumb for lowlands: pair with the sun (`season.py date`) to pick between spring and autumn, never to exclude a place.")


def _pair(s: str) -> tuple[float, float]:
    a, b = s.replace(" ", "").split(",")
    return float(a), float(b)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn, h in (("table", cmd_table, "month by month"), ("date", cmd_date, "measurement → dates"), ("check", cmd_check, "cues ↔ months")):
        p = sub.add_parser(name, help=h)
        p.add_argument("--at", type=_pair, required=True, help="lat,lon (the latitude drives everything)")
        p.add_argument("--year", type=int, default=2025)
        p.add_argument("--regime", choices=["temperate", "mediterranean"], default="temperate",
                       help="climate regime for the grass/crop cues: mediterranean = dry summer, green winter")
        if name == "date":
            g = p.add_mutually_exclusive_group(required=True)
            g.add_argument("--noon-elev", type=float, help="sun elevation at local solar noon, degrees")
            g.add_argument("--noon-shadow", type=float, help="noon shadow length for an object of height 1")
            g.add_argument("--sunrise-az", type=float, help="sunrise azimuth, degrees from north (0-180)")
            g.add_argument("--sunset-az", type=float, help="sunset azimuth, degrees from north (180-360)")
            g.add_argument("--day-length", type=float, help="sunrise to sunset, hours")
            p.add_argument("--day-tol", type=float, default=0.1, help="± hours for --day-length, default 0.1")
            p.add_argument("--tol", type=float, default=1.0, help="± declination tolerance °, default 1 (about 2-3 weeks near the equinox)")
            p.add_argument("--cue", action="append", choices=list(CUES))
        if name == "check":
            p.add_argument("--month", type=int, choices=range(1, 13), help="1-12; without it, ranks all months")
            p.add_argument("--cue", action="append", required=True, choices=list(CUES))
        p.set_defaults(fn=fn)
    argv = [" " + a if a[:1] == "-" and a[1:2].isdigit() else a for a in sys.argv[1:]]
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
