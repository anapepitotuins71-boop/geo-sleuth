#!/usr/bin/env python3
"""Collect obs/tNN.json answers into the shape `make_blind_benchmark.py --grade` reads (pueblos session harness).

usage: obs_to_answers.py OBS_DIR OUT_JSON
Each answer keeps point, radius_km (declared ~80 %), radii_km {50, 80, 95} (radius_km fills "80" when missing) and confidence."""
import json
import sys
from pathlib import Path


def main():
    obs, out = Path(sys.argv[1]), Path(sys.argv[2])
    ans = {}
    for f in sorted(obs.glob("t*.json")):
        o = json.loads(f.read_text())
        a = o.get("answer") or {}
        radii = {k: v for k, v in (a.get("radii_km") or {}).items() if v}
        if a.get("radius_km") and "80" not in radii:
            radii["80"] = a["radius_km"]
        ans[f.stem] = {"point": a.get("point"), "radius_km": a.get("radius_km"), "radii_km": radii,
                       "confidence": a.get("confidence"), "blocked": True, "minutes": o.get("minutes")}
    out.write_text(json.dumps(ans, indent=1))
    print(f"{len(ans)} answers -> {out}")


if __name__ == "__main__":
    main()
