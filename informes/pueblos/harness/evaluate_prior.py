#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Tool-level grading of prior.py posteriors against an answer key (pueblos session harness, not part of the skill).

For each <id>.prior.json + .cells.npz: the HPD level at which the true cell enters (density order; <=0.8 means "inside the
80 % credible set"), the distance from the top 80 % mode peak to the truth, and the country rank of the truth.
usage: uv run evaluate_prior.py --key KEY --priors DIR --skill SKILL_DIR [--json out.json]"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def dist_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(min(1.0, h)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--priors", required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--json")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.skill) / "scripts"))
    import prior as prior_mod  # noqa: E402
    gd = prior_mod.load_geoprior()
    key = json.loads(Path(a.key).read_text())
    key.pop("_meta", None)
    rows = []
    for tid, k in sorted(key.items()):
        pj = Path(a.priors) / f"{tid}.prior.json"
        if not pj.exists():
            rows.append({"id": tid, "missing": True})
            continue
        P = json.loads(pj.read_text())
        z = np.load(pj.with_suffix(".cells.npz"))
        post = np.zeros(len(gd.lat))
        post[z["cell_index"]] = z["prob"]
        t = k["wgs"]
        d2 = (gd.lat - t[0]) ** 2 + ((gd.lon - t[1]) * math.cos(math.radians(t[0]))) ** 2
        ti = int(np.argmin(d2))
        dens = np.where(gd.area_km2 > 0, post / np.maximum(gd.area_km2, 1e-9), -1)
        order = np.argsort(-dens)
        pos = int(np.nonzero(order == ti)[0][0])
        level = float(post[order[: pos + 1]].sum())
        modes = P["credible_sets"].get("hpd_80_modes") or []
        peak = modes[0]["peak_latlon"] if modes else None
        cc = int(gd.country_id[ti]) if hasattr(gd, "country_id") else None
        countries = [r.get("country") or r.get("code") for r in P.get("top_countries", [])]
        truth_cc = None
        if cc is not None:
            try:
                truth_cc = prior_mod.PriorEngine().region_code(cc) if hasattr(prior_mod.PriorEngine, "region_code") else None
            except Exception:  # noqa: BLE001
                truth_cc = None
        rows.append({"id": tid, "hpd_level_at_truth": round(level, 4), "in50": level <= 0.5, "in80": level <= 0.8,
                     "in95": level <= 0.95, "hpd80_km2": P["credible_sets"]["hpd_80"]["area_km2"],
                     "peak_err_km": round(dist_km(peak, t), 1) if peak else None, "top_countries": countries[:5]})
    ok = [r for r in rows if not r.get("missing")]
    n = len(rows)
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    if ok:
        print(f"\nprior posteriors graded: {len(ok)}/{n}")
        for lv in ("in50", "in80", "in95"):
            print(f"  truth inside HPD{lv[2:]}: {sum(r[lv] for r in ok)}/{n}")
        areas = sorted(r["hpd80_km2"] for r in ok)
        print(f"  median HPD80 area: {areas[len(areas) // 2]:,.0f} km2")
        errs = sorted(r["peak_err_km"] for r in ok if r["peak_err_km"] is not None)
        print(f"  median error of the top-mode peak: {errs[len(errs) // 2]:.0f} km")
    if a.json:
        Path(a.json).write_text(json.dumps(rows, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
