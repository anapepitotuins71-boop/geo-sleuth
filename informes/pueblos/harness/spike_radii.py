#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Spike (pueblos harness, not part of the skill): turn a solver's candidate regions (share + bbox) into a point and 50/80/95 %
radii, with variants, and grade them against a key. Decides whether a 'radii from candidates' tool is worth building.

usage: uv run spike_radii.py KEY OBS_DIR PRIOR_DIR SKILL_DIR"""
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
LAT, LON = np.radians(gd.lat), np.radians(gd.lon)
gsv = gd.sv_tier & 3
SV = np.where(gsv == 3, 1.0, np.where(gsv == 2, 0.65, np.where(gsv == 1, 0.25, 0.05))) * (0.2 + 0.8 * (1 - np.exp(-np.maximum(gd.road_max, 5) / 25)))


def gc(lat, lon, la_arr, lo_arr):
    la, lo = math.radians(lat), math.radians(lon)
    h = np.sin((la_arr - la) / 2) ** 2 + math.cos(la) * np.cos(la_arr) * np.sin((lo_arr - lo) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def in_box(b):
    s, w, n, e = b
    m = (gd.lat >= min(s, n)) & (gd.lat <= max(s, n))
    if w <= e:
        return m & (gd.lon >= w) & (gd.lon <= e)
    return m & ((gd.lon >= w) | (gd.lon <= e))


def mixture(o, post, within, tail_min):
    cands = [c for c in (o["answer"].get("candidates") or []) if c.get("bbox") and c.get("share")]
    w = np.zeros(len(gd.lat))
    tot = sum(float(c["share"]) for c in cands)
    for c in cands:
        m = in_box(c["bbox"])
        base = gd.area_km2 * m
        if within == "prior":
            base = post * m
        elif within == "sv":
            base = base * SV
        if base.sum() <= 0:
            continue
        w += float(c["share"]) * base / base.sum()
    tail = max(1 - tot, tail_min) if tot > 0 else 1.0
    if w.sum() > 0:
        w = w / w.sum() * (1 - tail)
    w += tail * post / post.sum()
    return w / w.sum()


def point_of(w, how):
    top = np.argsort(-w)[:4000]
    if how == "mode":                      # densest 1-degree block
        blk = (np.floor(gd.lat[top]) * 1000 + np.floor(gd.lon[top]))
        best, bw = None, -1
        for b in np.unique(blk):
            s = w[top][blk == b].sum()
            if s > bw:
                best, bw = b, s
        sel = top[blk == best]
        return float(np.average(gd.lat[sel], weights=w[sel])), float(np.average(gd.lon[sel], weights=w[sel]))
    # weighted geometric median (Weiszfeld) over the top cells
    ww = w[top] / w[top].sum()
    la, lo = float(np.average(gd.lat[top], weights=ww)), float(np.average(gd.lon[top], weights=ww))
    best = (la, lo)
    bestc = float((gc(la, lo, LAT[top], LON[top]) * ww).sum())
    for i in top[:300]:                    # medoid search over the heaviest cells beats a planar mean across hemispheres
        c = float((gc(gd.lat[i], gd.lon[i], LAT[top], LON[top]) * ww).sum())
        if c < bestc:
            best, bestc = (float(gd.lat[i]), float(gd.lon[i])), c
    return best


def radii_of(w, p):
    d = gc(p[0], p[1], LAT, LON)
    o = np.argsort(d)
    cw = np.cumsum(w[o])
    return {q: float(d[o][min(len(o) - 1, np.searchsorted(cw, q / 100))]) for q in (50, 80, 95)}


def run(variant):
    within, tail_min, how = variant
    res = []
    for tid, k in sorted(key.items()):
        o = json.loads((OBS / f"{tid}.json").read_text())
        z = np.load(PRI / f"{tid}.prior.cells.npz")
        post = np.full(len(gd.lat), 1e-12)
        post[z["cell_index"]] = z["prob"]
        if how == "solver":
            p = tuple(o["answer"]["point"])
            w = mixture(o, post, within, tail_min)
        else:
            w = mixture(o, post, within, tail_min)
            p = point_of(w, how)
        r = radii_of(w, p)
        e = float(gc(p[0], p[1], np.radians([k["wgs"][0]]), np.radians([k["wgs"][1]]))[0])
        res.append((tid, e, r))
    n = len(res)
    line = f"{str(variant):34s}"
    for b in (25, 200, 750):
        line += f" <{b}:{sum(e <= b for _, e, _ in res):2d}"
    for q in (50, 80, 95):
        line += f"  r{q}:{sum(e <= r[q] for _, e, r in res):2d}/{n}"
    line += f"  med_r80={sorted(r[80] for _, _, r in res)[n // 2]:.0f}"
    print(line, flush=True)
    return res


if __name__ == "__main__":
    for v in [("area", 0.0, "solver"), ("area", 0.0, "median"), ("area", 0.0, "mode"),
              ("sv", 0.0, "median"), ("sv", 0.0, "mode"), ("prior", 0.0, "median"),
              ("sv", 0.05, "median"), ("sv", 0.1, "median"), ("sv", 0.05, "mode"), ("sv", 0.05, "solver")]:
        run(v)
