from pathlib import Path
p=Path('sun.py')
s=p.read_text().replace('def _to_utc(s: str, tz: str | None) -> datetime:', 'def _local_time(s: str, tz: str | None) -> datetime:')
s=s.replace('dt = datetime.fromisoformat(_EXIF_DATE.sub(r"\\1-\\2-\\3", s))','dt = datetime.fromisoformat(_EXIF_DATE.sub(r"\\1-\\2-\\3", s.replace("Z", "+00:00")))')
s=s.replace('    return dt.astimezone(timezone.utc)','''    return dt


def _to_utc(s: str, tz: str | None) -> datetime:
    return _local_time(s, tz).astimezone(timezone.utc)


# At 89.5 degrees a 1 m object casts less than 9 mm of shadow.
# Conservative observability guard, not an astronomical error estimate.
ZENITH_LIMIT = 89.5
ZENITH_NOTE = "Sun near zenith: azimuth is unstable. Do not infer directions from shadows or lit faces."''',1)
s=s.replace('"utc": t.isoformat(timespec="minutes"), "sun_azimuth": round(az, 2)', '"utc": t.isoformat(), "sun_azimuth": round(az, 2) if el < ZENITH_LIMIT else None')
s=s.replace('"shadow_bearing": round((az + 180) % 360, 1), "subsolar_point":', '''"shadow_bearing": round((az + 180) % 360, 1) if 0 < el < ZENITH_LIMIT else None,
        **({"warning": ZENITH_NOTE} if el >= ZENITH_LIMIT else {}),
        "subsolar_point":''')
s=s.replace('if taz is not None and _ang_diff(az, taz) > az_tol:', 'if taz is not None and (el >= ZENITH_LIMIT or _ang_diff(az, taz) > az_tol):')
s=s.replace('(taz is None or _ang_diff(az, taz) <= az_tol)', '(taz is None or (el < ZENITH_LIMIT and _ang_diff(az, taz) <= az_tol))')
for func in ('cmd_facing','cmd_reflect'):
    idx=s.index('    az, el = sun_position(lat, lon, t)\n',s.index('def '+func))+len('    az, el = sun_position(lat, lon, t)\n')
    s=s[:idx]+'''    if el >= ZENITH_LIMIT:
        print(ZENITH_NOTE)
        return
'''+s[idx:]
s=s.replace('        if el <= 2 or (tel', '        if not 2 < el < ZENITH_LIMIT or (tel')
s=s.replace('    if args.dates:\n        a, b = (date.fromisoformat(x) for x in args.dates.split(":"))\n    elif args.time and "T" in args.time:\n        a = b = datetime.fromisoformat(args.time).date()', '''    clock = None
    if args.time:
        # Keep seconds and any explicit UTC offset when scanning dates.
        stamp = args.time if "T" in args.time else "2000-01-01T" + args.time
        clock = _local_time(stamp, args.tz)
    if args.dates:
        a, b = (date.fromisoformat(x) for x in args.dates.split(":"))
    elif clock and "T" in args.time:
        a = b = clock.date()''')
s=s.replace('''    d = a
    while d <= b:
        if args.time:
            hh, mm = (args.time.split("T")[-1].split(":") + ["0"])[:2]
            lt = datetime(d.year, d.month, d.day, int(hh), int(mm), tzinfo=tz)
            az, el = sun_position(lat, lon, lt.astimezone(timezone.utc))
            if (el > -1 if lo_el is None else lo_el <= el <= hi_el):
                groups.setdefault(f"{int(hh):02d}:{int(mm):02d}", []).append(az)''','''    d = a
    skipped_zenith = False
    while d <= b:
        if clock:
            lt = datetime.combine(d, clock.timetz())
            az, el = sun_position(lat, lon, lt.astimezone(timezone.utc))
            if el >= ZENITH_LIMIT:
                skipped_zenith = True
            elif (el > -1 if lo_el is None else lo_el <= el <= hi_el):
                groups.setdefault(lt.strftime("%H:%M"), []).append(az)''')
s=s.replace('                    groups.setdefault("morning (sunrise side)"', '''                    if el >= ZENITH_LIMIT:
                        skipped_zenith = True
                        continue
                    groups.setdefault("morning (sunrise side)"''')
s=s.replace('    if dropped:\n        runs, s0', '''    if skipped_zenith:
        print(ZENITH_NOTE)
        if not groups:
            return
    if dropped:
        runs, s0''')
s=s.replace('    tz = ZoneInfo(args.tz) if args.tz else timezone.utc\n    sz =', '    tz = ZoneInfo(args.tz) if args.tz else _local_time(args.time, None).tzinfo\n    sz =')
s=s.replace('        for k in range(0, 24 * 6):','''        end = local_midnight(day.astimezone(tz).date() + timedelta(days=1))
        for k in range(math.ceil((end - day).total_seconds() / 600)):''')
s=s.replace('        yr = t.year','        yr = t.astimezone(tz).year')
s=s.replace('local_midnight(t.astimezone(tz).date() if args.tz else t.date())','local_midnight(t.astimezone(tz).date())')
s=s.replace('    elif not front:\n        msg =', '    elif el >= ZENITH_LIMIT:\n        msg = ZENITH_NOTE\n    elif not front:\n        msg =')
s=s.replace('if sfront and el > 0 and', 'if sfront and 0 < el < ZENITH_LIMIT and')
s=s.replace('{args.time[-5:]} az', '{t.astimezone(tz):%H:%M} az').replace("{args.time} {args.tz or 'UTC'}  heading", "{t.astimezone(tz).isoformat()}  heading")
p.write_text(s)
p=Path('_timeclues.py')
s=p.read_text().replace('    if el > 0:\n        out["shadow_bearing"]', '''    if el >= sun.ZENITH_LIMIT:
        out.update(sun_azimuth=None, warning=sun.ZENITH_NOTE)
    elif el > 0:
        out["shadow_bearing"]''')
s=s.replace('"sun_azimuth": round(az),','"sun_azimuth": round(az) if el < sun.ZENITH_LIMIT else None,')
s=s.replace(' if el > 0 else None',' if 0 < el < sun.ZENITH_LIMIT else None')
p.write_text(s)
p=Path('intake.py')
s=p.read_text().replace('        if sun["sun_elevation"] > 0:\n            L.append', '''        if sun.get("warning"):
            L.append(f"- **Sun check**: {sun['warning']}")
        elif sun.get("shadow_bearing") is not None:
            L.append''')
s=s.replace('''{r['sun_azimuth']}°''','''{r['sun_azimuth'] if r['sun_azimuth'] is not None else '-'}°''')
s=s.replace('    if sun and sun.get("mode") == "check":\n        add(kind="sun"', '    if sun and sun.get("mode") == "check" and not sun.get("warning"):\n        add(kind="sun"')
s=s.replace('if sun["sun_elevation"] > 0 else f"if the metadata', 'if sun.get("shadow_bearing") is not None else f"if the metadata')
p.write_text(s)
