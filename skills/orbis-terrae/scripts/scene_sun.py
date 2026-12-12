"""Conservative annual solar feasibility for a vertical object on level ground."""

from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
import math

import patterns
import sun


@lru_cache(maxsize=1)
def declinations():
    start = datetime(2024, 1, 1, 12, tzinfo=timezone.utc)
    return [
        (day.strftime("%m-%d"), sun.subsolar_point(day)[0])
        for day in (start + timedelta(days=n) for n in range(366))
    ]


def calendar_ranges(days):
    ranges = []
    for i, label in enumerate(days):
        if label:
            if i == 0 or not days[i - 1]:
                ranges.append([label, label])
            ranges[-1][1] = label
    return ranges


def constraints(observations):
    ratios = [float(s.split("=", 1)[1]) for s in observations if s.startswith("ratio=")]
    if any(not math.isfinite(r) or r < 0 for r in ratios) or len(set(ratios)) > 1:
        raise ValueError("Supply one finite non-negative shadow length / object height")
    elevation = sun.elev_from_ratio(ratios[0]) if ratios else 0
    # Without a clock, the day's maximum elevation bounds an observation from above.
    radius = 90 - max(0, elevation - 3)
    daily = [(label, max(-90, dec - radius), min(90, dec + radius)) for label, dec in declinations()]
    dates = {s[5:] for s in observations if s.startswith("date=")}
    if dates:
        if len(dates) != 1 or not dates <= {d for d, _, _ in daily}:
            raise ValueError("Supply one known calendar date as date=MM-DD")
        daily = [row for row in daily if row[0] in dates]
    bands = json.loads((patterns.DATA / "latitude_bands.json").read_text())
    windows = {}
    for code, intervals in bands.items():
        days = [
            label if any(low <= north and high >= south for south, north in intervals) else None
            for label, low, high in daily
        ]
        windows[code] = calendar_ranges(days)
    return {
        "latitude": [round(min(row[1] for row in daily), 1), round(max(row[2] for row in daily), 1)],
        "annual_dates": [daily[0][0], daily[-1][0]],
        "elevation_deg": round(elevation, 2) if ratios else None,
        "assumption": "Unknown time, annual leap-year envelope; 3 degree elevation allowance.",
        "by_country": windows,
    }
