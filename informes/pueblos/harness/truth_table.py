#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Per-test table for failure analysis (pueblos harness): truth country/admin1/biome/koppen, answer, error, radius, candidates.

usage: uv run truth_table.py KEY OBS_DIR SKILL_DIR"""
import json
import math
import sys
from pathlib import Path

import numpy as np

key = json.loads(Path(sys.argv[1]).read_text())
key.pop("_meta", None)
sys.path.insert(0, str(Path(sys.argv[3]) / "scripts"))
import prior  # noqa: E402

gd = prior.load_geoprior()
M = gd.meta


def dist_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(min(1.0, h)))


for tid, k in sorted(key.items()):
    t = k["wgs"]
    i = int(np.argmin((gd.lat - t[0]) ** 2 + ((gd.lon - t[1]) * math.cos(math.radians(t[0]))) ** 2))
    cc = M["countries"][int(gd.country_id[i])]
    a1 = int(gd.admin1_id[i])
    a1n = (M.get("admin1") or M.get("admin1_names") or [None] * (a1 + 1))[a1] if a1 else ""
    kg = M["kg_classes"][int(gd.kg_dom[i])] if "kg_classes" in M else ""
    bio = M["biomes"][int(gd.biome_id[i])] if "biomes" in M else ""
    o = json.loads((Path(sys.argv[2]) / f"{tid}.json").read_text())
    a = o["answer"]
    e = dist_km(a["point"], t)
    cands = "; ".join(f"{c.get('name')}:{c.get('share')}" for c in a.get("candidates", [])[:4])
    pf = {k2: v for k2, v in (o.get("prior_flags") or {}).items() if v}
    print(f"{tid} truth={t[0]:.2f},{t[1]:.2f} {cc} {a1n if isinstance(a1n, str) else a1n} kg={kg} biome={str(bio)[:30]} sub={k.get('rural_sub')}")
    print(f"     ans={a['point']} err={e:.0f} r80={a.get('radius_km')} conf={a.get('confidence')} | {cands}")
    print(f"     flags={json.dumps(pf)[:220]}")
