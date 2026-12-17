#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Spike 2 (pueblos harness): re-rank the solver's candidate regions with the prior.py posterior from the same observed flags.
share' ~ share * (mean posterior density in the bbox / mean density over all candidates)^beta. Reports how often the top
candidate box holds the truth and the error of a point at the top box's posterior-weighted centre.

usage: uv run spike_rerank.py KEY OBS_DIR PRIOR_DIR SKILL_DIR"""
import json
import math
import sys
from pathlib import Path

import numpy as np

key = json.loads(Path(sys.argv[1]).read_text())
key.pop("_meta", None)
OBS, PRI = Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(Path(sys.argv[4]) / "scripts"))
import prior  # noqa: E402

gd = prior.load_geoprior()


def in_box(b, lat, lon):
    s, w, n, e = b
    ok = min(s, n) <= lat <= max(s, n)
    return ok and ((w <= lon <= e) if w <= e else (lon >= w or lon <= e))


def box_mask(b):
    s, w, n, e = b
    m = (gd.lat >= min(s, n)) & (gd.lat <= max(s, n))
    return m & ((gd.lon >= w) & (gd.lon <= e) if w <= e else (gd.lon >= w) | (gd.lon <= e))


def gc(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(min(1.0, h)))


for beta in (0.0, 0.25, 0.5, 1.0):
    top_ok = any_ok = 0
    errs = []
    for tid, k in sorted(key.items()):
        o = json.loads((OBS / f"{tid}.json").read_text())
        z = np.load(PRI / f"{tid}.prior.cells.npz")
        post = np.zeros(len(gd.lat))
        post[z["cell_index"]] = z["prob"]
        cands = [c for c in o["answer"].get("candidates") or [] if c.get("bbox") and c.get("share")]
        dens = []
        for c in cands:
            m = box_mask(c["bbox"])
            a = gd.area_km2[m].sum()
            dens.append(post[m].sum() / a if a > 0 else 0.0)
        md = np.mean([d for d in dens if d > 0]) if any(d > 0 for d in dens) else 1.0
        sh = [float(c["share"]) * ((d / md) ** beta if d > 0 else 0.05) for c, d in zip(cands, dens)]
        if not cands:
            continue
        i = int(np.argmax(sh))
        t = k["wgs"]
        top_ok += in_box(cands[i]["bbox"], *t)
        any_ok += any(in_box(c["bbox"], *t) for c in cands)
        m = box_mask(cands[i]["bbox"])
        ww = post[m] * 0 + gd.area_km2[m]
        p = (float(np.average(gd.lat[m], weights=ww)), float(np.average(gd.lon[m], weights=ww))) if ww.sum() > 0 else o["answer"]["point"]
        errs.append(gc(p, t))
    errs.sort()
    print(f"beta={beta}: top box holds truth {top_ok}/40 (some box {any_ok}/40); top-box centre within 200 km "
          f"{sum(e <= 200 for e in errs)}, 750 km {sum(e <= 750 for e in errs)}, median {errs[len(errs) // 2]:.0f} km")
