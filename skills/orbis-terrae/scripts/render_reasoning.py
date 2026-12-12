#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Pure-Python reasoning diagram generator for Orbis Terrae candidate boards.

Reads a board.json state (and optional local envmatch/sun JSON artifacts referenced by clues) and
renders a self-contained SVG (stdlib only) or 2x-supersampled PNG (Pillow) with zero external
image or tile services. Explains how the conclusion was reached:
  - Schematic map with optional simplified vector basemap (roads, rivers, coast, railways, matched
    feature anchor pins from envmatch.py), chosen (#1), open alternatives, excluded candidates,
    search circle, accurate scale bar, north arrow, and sun/shadow rays
  - Clues used, colored by epistemic strength (computed, read, observed, envmatch, inferred) with
    log-scaled LR weight gauges and multi-candidate counts
  - Matched/unmatched visual map features with quality gauges, ambiguity badge, and bounded-weight note
  - Sun azimuth compass rose AND vertical sun-elevation / gnomon-shadow profile (when solar clues exist)

Examples:
  render_reasoning.py --board board.json --out reasoning.svg
  render_reasoning.py --board board.json --out reasoning.png
  board.py render --out reasoning.png --theme light
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
from pathlib import Path
import re
import sys
from typing import Any

HERE = Path(__file__).parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import board as board_mod  # noqa: E402


# ---------------------------------------------------------------- visual palettes (light & dark)

THEMES: dict[str, dict[str, str]] = {
    "light": {
        "bg": "#F8FAFC",
        "header_bg": "#0F172A",
        "header_kicker": "#38BDF8",
        "header_title": "#FFFFFF",
        "header_sub": "#94A3B8",
        "winner_bg": "#064E3B",
        "winner_border": "#10B981",
        "winner_kicker": "#6EE7B7",
        "winner_pct": "#34D399",
        "winner_sub": "#A7F3D0",
        "card": "#FFFFFF",
        "row_bg": "#F8FAFC",
        "row_alt": "#F1F5F9",
        "track": "#E2E8F0",
        "border": "#CBD5E1",
        "border_soft": "#E2E8F0",
        "map_bg": "#F1F5F9",
        "map_grid": "#D8E1EC",
        "road_major": "#94A3B8",
        "road_minor": "#CBD5E1",
        "water": "#60A5FA",
        "coast": "#0284C7",
        "rail": "#64748B",
        "pin": "#0D9488",
        "chrome_bg": "#FFFFFF",
        "ink": "#0F172A",
        "ink_sec": "#475569",
        "ink_muted": "#94A3B8",
        "chosen": "#059669",
        "chosen_bg": "#ECFDF5",
        "chosen_pill": "#065F46",
        "chosen_pill_border": "#10B981",
        "chosen_pill_ink": "#FFFFFF",
        "alt": "#2563EB",
        "alt_bg": "#EFF6FF",
        "alt_pill": "#FFFFFF",
        "alt_pill_border": "#93C5FD",
        "alt_pill_ink": "#1E3A8A",
        "excluded": "#DC2626",
        "excluded_bg": "#FEF2F2",
        "excluded_pill": "#FEF2F2",
        "excluded_pill_border": "#FCA5A5",
        "excluded_pill_ink": "#991B1B",
        "search": "#0D9488",
        "feat_ok_bg": "#F0FDFA",
        "feat_ok_border": "#5EEAD4",
        "sun": "#F59E0B",
        "sun_bg": "#FFFBEB",
        "shadow": "#334155",
        "against": "#E11D48",
    },
    "dark": {
        "bg": "#0B1120",
        "header_bg": "#020617",
        "header_kicker": "#38BDF8",
        "header_title": "#F8FAFC",
        "header_sub": "#94A3B8",
        "winner_bg": "#064E3B",
        "winner_border": "#10B981",
        "winner_kicker": "#6EE7B7",
        "winner_pct": "#34D399",
        "winner_sub": "#A7F3D0",
        "card": "#111827",
        "row_bg": "#1E293B",
        "row_alt": "#1E293B",
        "track": "#334155",
        "border": "#334155",
        "border_soft": "#1F2937",
        "map_bg": "#0F172A",
        "map_grid": "#1E293B",
        "road_major": "#475569",
        "road_minor": "#334155",
        "water": "#1D4ED8",
        "coast": "#0EA5E9",
        "rail": "#64748B",
        "pin": "#2DD4BF",
        "chrome_bg": "#0F172A",
        "ink": "#F1F5F9",
        "ink_sec": "#94A3B8",
        "ink_muted": "#64748B",
        "chosen": "#10B981",
        "chosen_bg": "#064E3B",
        "chosen_pill": "#065F46",
        "chosen_pill_border": "#34D399",
        "chosen_pill_ink": "#FFFFFF",
        "alt": "#60A5FA",
        "alt_bg": "#1E3A8A",
        "alt_pill": "#1E293B",
        "alt_pill_border": "#60A5FA",
        "alt_pill_ink": "#DBEAFE",
        "excluded": "#F87171",
        "excluded_bg": "#450A0A",
        "excluded_pill": "#450A0A",
        "excluded_pill_border": "#F87171",
        "excluded_pill_ink": "#FECACA",
        "search": "#2DD4BF",
        "feat_ok_bg": "#042F2E",
        "feat_ok_border": "#0F766E",
        "sun": "#FBBF24",
        "sun_bg": "#451A03",
        "shadow": "#CBD5E1",
        "against": "#FB7185",
    },
}

# Backwards-compatible default palette reference
PALETTE = THEMES["light"]

STRENGTH_STYLE_LIGHT = {
    "computed": {"color": "#1D4ED8", "bg": "#DBEAFE", "label": "computed (<=50x)"},
    "read": {"color": "#047857", "bg": "#D1FAE5", "label": "read (<=50x)"},
    "observed": {"color": "#D97706", "bg": "#FEF3C7", "label": "observed (<=5x)"},
    "envmatch": {"color": "#0F766E", "bg": "#CCFBF1", "label": "envmatch (<=3x, no excl.)"},
    "inferred": {"color": "#7C3AED", "bg": "#EDE9FE", "label": "inferred (<=3x)"},
}

STRENGTH_STYLE_DARK = {
    "computed": {"color": "#60A5FA", "bg": "#1E3A8A", "label": "computed (<=50x)"},
    "read": {"color": "#34D399", "bg": "#064E3B", "label": "read (<=50x)"},
    "observed": {"color": "#FBBF24", "bg": "#78350F", "label": "observed (<=5x)"},
    "envmatch": {"color": "#2DD4BF", "bg": "#134E4A", "label": "envmatch (<=3x, no excl.)"},
    "inferred": {"color": "#C084FC", "bg": "#4C1D95", "label": "inferred (<=3x)"},
}

STRENGTH_STYLE = STRENGTH_STYLE_LIGHT


def _theme_tokens(theme: str) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    t = (theme or "light").lower()
    if t == "dark":
        return THEMES["dark"], STRENGTH_STYLE_DARK
    return THEMES["light"], STRENGTH_STYLE_LIGHT


# ---------------------------------------------------------------- extract structured view from board.json

def _clue_strength_key(cl: dict) -> str:
    if board_mod._clue_kind(cl.get("kind", "")) == "envmatch":
        return "envmatch"
    st = cl.get("status", "inferred")
    return st if st in STRENGTH_STYLE_LIGHT else "inferred"


def _resolve_artifact_path(fpath: str, board_dir: Path | None) -> Path | None:
    if not fpath:
        return None
    fp = Path(fpath)
    if fp.is_file():
        return fp
    if not fp.is_absolute() and board_dir is not None:
        rel = board_dir / fp
        if rel.is_file():
            return rel
    if board_dir is not None:
        base = board_dir / fp.name
        if base.is_file():
            return base
    return None


def _extract_sun(b: dict, board_dir: Path | None, sun_override: dict | None = None) -> dict | None:
    """Extract sun azimuth/elevation and shadow bearing/ratio from override, board['sun'], linked sun.py JSON, or sun clues."""
    info: dict[str, Any] = {}

    def _ingest_sun_dict(raw: dict) -> None:
        # Handle canonical keys plus native sun.py pos/locate keys (shadow_len_per_1m, target_sun_azimuth, target_elev)
        key_map = (
            ("sun_azimuth", ("sun_azimuth", "target_sun_azimuth", "azimuth")),
            ("sun_elevation", ("sun_elevation", "target_elev", "elevation")),
            ("shadow_bearing", ("shadow_bearing",)),
            ("shadow_ratio", ("shadow_ratio", "shadow_len_per_1m")),
            ("utc", ("utc",)),
            ("phase", ("phase",)),
        )
        for dst, srcs in key_map:
            if dst in info:
                continue
            for s in srcs:
                if raw.get(s) is not None:
                    info[dst] = raw[s]
                    break

    if isinstance(b.get("sun"), dict):
        _ingest_sun_dict(b["sun"])

    for kid, cl in (b.get("clues") or {}).items():
        if board_mod._clue_kind(cl.get("kind", "")) != "sun":
            continue
        info.setdefault("clue_id", kid)
        if isinstance(cl.get("sun"), dict):
            _ingest_sun_dict(cl["sun"])
        fp = _resolve_artifact_path(cl.get("file") or "", board_dir)
        if fp is not None and fp.suffix.lower() == ".json":
            try:
                raw = json.loads(fp.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    _ingest_sun_dict(raw)
            except (ValueError, OSError):
                pass
        txt = cl.get("text") or ""
        patterns = [
            ("sun_azimuth", r"(?:sun\s*(?:az(?:imuth)?)|azimut(?:\s+solar)?)\s*[:=]?\s*(-?\d+(?:\.\d+)?)\s*°?"),
            ("sun_elevation", r"(?:elev(?:ation|aci[oó]n)?|alt(?:itude|ura)?)\s*[:=]?\s*(-?\d+(?:\.\d+)?)\s*°?"),
            ("shadow_bearing", r"(?:shadows?\s*(?:toward|bearing|dir(?:ection)?)|sombra\s*(?:hacia|rumbo)?)\s*[:=]?\s*(-?\d+(?:\.\d+)?)\s*°?"),
            ("shadow_ratio", r"(?:ratio|raz[oó]n|relaci[oó]n)\s*[:=]?\s*(?:1\s*:\s*)?(\d+(?:\.\d+)?)\s*[x×]?"),
        ]
        for key, rx in patterns:
            if key not in info:
                m = re.search(rx, txt, re.I)
                if m:
                    info[key] = float(m.group(1))

    if sun_override:
        info.update({k: v for k, v in sun_override.items() if v is not None})

    if "sun_azimuth" not in info and "shadow_bearing" not in info:
        return None
    if "sun_azimuth" not in info and "shadow_bearing" in info:
        info["sun_azimuth"] = round((float(info["shadow_bearing"]) + 180.0) % 360.0, 1)
    if "shadow_bearing" not in info and "sun_azimuth" in info:
        info["shadow_bearing"] = round((float(info["sun_azimuth"]) + 180.0) % 360.0, 1)
    if "shadow_ratio" not in info and "sun_elevation" in info:
        el = float(info["sun_elevation"])
        if el > 0.5:
            info["shadow_ratio"] = round(1.0 / math.tan(math.radians(el)), 2)
    if "sun_elevation" not in info and "shadow_ratio" in info:
        rat = float(info["shadow_ratio"])
        if rat >= 0:
            info["sun_elevation"] = round(math.degrees(math.atan2(1.0, rat)), 1)
    return info


def _extract_envmatch(b: dict, chosen_name: str | None, board_dir: Path | None) -> dict | None:
    """Pull envmatch search area, ambiguity, matched features, and simplified schematic vector layer."""
    env_clue_id = None
    env_clue = None
    for kid, cl in (b.get("clues") or {}).items():
        if board_mod._clue_kind(cl.get("kind", "")) == "envmatch":
            env_clue_id, env_clue = kid, cl

    out: dict[str, Any] = {}
    if env_clue:
        out["clue_id"] = env_clue_id
        meta = env_clue.get("envmatch")
        raw_file = None
        fp = _resolve_artifact_path(env_clue.get("file") or "", board_dir)
        if fp is not None and fp.suffix.lower() == ".json":
            try:
                raw_file = json.loads(fp.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                raw_file = None
        if not isinstance(meta, dict) and isinstance(raw_file, dict):
            meta = {
                "query": raw_file.get("query") or {},
                "feature_count": raw_file.get("feature_count"),
                "ambiguity": raw_file.get("ambiguity") or {},
                "top_candidates": raw_file.get("candidates") or [],
            }
        if isinstance(meta, dict):
            out["query"] = meta.get("query") or {}
            out["top_candidates"] = meta.get("top_candidates") or []
            out["ambiguity"] = meta.get("ambiguity") or (raw_file.get("ambiguity") if isinstance(raw_file, dict) else {}) or {}
            pins = meta.get("top_feature_pins") or []
        else:
            pins = []
        # Pull full schematic vector basemap from linked env.json if available, else fallback to stored pins
        if isinstance(raw_file, dict) and isinstance(raw_file.get("schematic"), dict):
            out["schematic"] = raw_file["schematic"]
        elif pins:
            out["schematic"] = {"top_feature_pins": pins}

    cands = b.get("candidates") or {}
    chosen_env = None
    if chosen_name and chosen_name in cands and isinstance(cands[chosen_name].get("envmatch"), dict):
        chosen_env = cands[chosen_name]["envmatch"]
    elif out.get("top_candidates"):
        top0 = out["top_candidates"][0]
        chosen_env = {
            "score": top0.get("score", 0.0),
            "matched_count": top0.get("matched_count", 0),
            "total_features": top0.get("total_features", 0),
            "matched_features": top0.get("matched_features") or [],
            "unmatched_features": top0.get("unmatched_features") or [],
        }
    else:
        for c in cands.values():
            if isinstance(c.get("envmatch"), dict):
                chosen_env = c["envmatch"]
                break

    if chosen_env:
        out["chosen"] = chosen_env
    return out if out else None


def extract_board_view(
    b: dict,
    *,
    board_dir: Path | None = None,
    prior_by: str = "none",
    title: str | None = None,
    sun_override: dict | None = None,
) -> dict[str, Any]:
    """Build a normalized rendering model directly from board.json."""
    lv, running, alive = board_mod._frontier_rows(b, prior_by)
    all_at_lv = board_mod._scores(b, lv, prior_by) if lv else []
    chosen = running[0] if running else (all_at_lv[0] if all_at_lv else None)
    chosen_name = chosen["name"] if chosen else None

    map_rows: list[dict] = []
    seen_names: set[str] = set()
    for r in all_at_lv:
        c = r["c"]
        ctr = board_mod._center_of(c)
        role = "chosen" if (chosen_name == r["name"] and not r["excluded"]) else ("excluded" if r["excluded"] else "alt")
        ex_info = c.get("excluded_by") or {}
        map_rows.append({
            "name": r["name"],
            "level": c.get("level", lv or ""),
            "role": role,
            "share": float(r["share"]),
            "n_ev": int(r["n_ev"]),
            "n_verified": int(r["n_verified"]),
            "excluded": bool(r["excluded"]),
            "excluded_clue": ex_info.get("clue", ""),
            "excluded_why": ex_info.get("why", ""),
            "center": ctr,
            "bbox": c.get("scan_bbox") or c.get("bbox"),
        })
        seen_names.add(r["name"])

    if not any(r["center"] for r in map_rows):
        for name, c in (b.get("candidates") or {}).items():
            if name in seen_names:
                continue
            ctr = board_mod._center_of(c)
            if ctr:
                ex_info = c.get("excluded_by") or {}
                map_rows.append({
                    "name": name,
                    "level": c.get("level", ""),
                    "role": "excluded" if c.get("status") == "excluded" else "alt",
                    "share": 0.0,
                    "n_ev": 0,
                    "n_verified": 0,
                    "excluded": c.get("status") == "excluded",
                    "excluded_clue": ex_info.get("clue", ""),
                    "excluded_why": ex_info.get("why", ""),
                    "center": ctr,
                    "bbox": c.get("scan_bbox") or c.get("bbox"),
                })

    ev_by_clue: dict[str, list[dict]] = {}
    for e in b.get("evidence") or []:
        ev_by_clue.setdefault(e["clue"], []).append(e)
    excl_by_clue: dict[str, list[str]] = {}
    for cname, c in (b.get("candidates") or {}).items():
        if c.get("status") == "excluded":
            ek = (c.get("excluded_by") or {}).get("clue")
            if ek:
                excl_by_clue.setdefault(ek, []).append(cname)

    clue_rows: list[dict] = []
    for kid, cl in (b.get("clues") or {}).items():
        evs = ev_by_clue.get(kid, [])
        excls = excl_by_clue.get(kid, [])
        skey = _clue_strength_key(cl)
        cap = board_mod._clue_cap(cl)
        top_ev = None
        if evs:
            top_ev = max(evs, key=lambda e: (e["candidate"] == chosen_name, abs(math.log(max(float(e["lr"]), 1e-6)))))
        lr_val = float(top_ev["lr"]) if top_ev else None
        target = top_ev["candidate"] if top_ev else (excls[0] if excls else "")
        clue_rows.append({
            "id": kid,
            "kind": board_mod._clue_kind(cl.get("kind", "")),
            "status": cl.get("status", "inferred"),
            "strength_key": skey,
            "cap": cap,
            "text": cl.get("text", ""),
            "used": bool(cl.get("used") or evs or excls),
            "lr": lr_val,
            "n_targets": len(evs),
            "target": target,
            "excluded_names": excls,
        })
    clue_rows.sort(key=lambda r: (not r["used"], -(abs(math.log(max(r["lr"], 1e-6))) if r["lr"] else (3.0 if r["excluded_names"] else 0.0)), r["id"]))

    env = _extract_envmatch(b, chosen_name, board_dir)
    sun = _extract_sun(b, board_dir, sun_override)

    falsify = []
    for cname, items in (b.get("falsify") or {}).items():
        for txt in items:
            falsify.append(f"{cname}: {txt}")

    return {
        "title": title or f"Case: {b.get('case') or 'Geolocation'}",
        "photo": b.get("photo") or "",
        "country": b.get("country") or "",
        "updated": b.get("updated") or b.get("created") or "",
        "frontier_level": lv or "",
        "chosen": chosen,
        "chosen_name": chosen_name,
        "candidates": map_rows,
        "clues": clue_rows,
        "envmatch": env,
        "sun": sun,
        "falsify": falsify,
    }


# ---------------------------------------------------------------- schematic map projection & label layout

def _choose_scale_bar(m_per_px: float, min_px: float = 48.0, max_px: float = 136.0) -> tuple[float, float]:
    """Pick a nice round metric distance whose TRUE rendered pixel width lies cleanly in [min_px, max_px]."""
    nice_vals = [
        5, 10, 20, 25, 50, 100, 200, 250, 500,
        1000, 2000, 2500, 5000, 10000, 20000, 50000, 100000, 200000, 500000,
    ]
    best = None
    target_px = 0.5 * (min_px + max_px)
    for val in nice_vals:
        px = val / max(m_per_px, 1e-9)
        if min_px <= px <= max_px:
            if best is None or abs(px - target_px) < abs(best[1] - target_px):
                best = (float(val), px)
    if best is not None:
        return best
    # Fallback: closest nice value without ever mislabeling pixel length
    val = min(nice_vals, key=lambda v: abs(v / max(m_per_px, 1e-9) - target_px))
    return float(val), val / max(m_per_px, 1e-9)


def _fmt_dist(m: float) -> str:
    if m >= 1000:
        km = m / 1000.0
        return f"{int(km)} km" if abs(km - round(km)) < 0.05 else f"{km:.1f} km"
    return f"{int(round(m))} m"


def _nearest_box_edge(px: float, py: float, box: tuple[float, float, float, float]) -> tuple[float, float]:
    """Closest point on rectangle border to (px, py) for clean leader lines."""
    x0, y0, x1, y1 = box
    cx = min(max(px, x0), x1)
    cy = min(max(py, y0), y1)
    return (cx, cy)


def _compute_map_layout(view: dict, rect: tuple[float, float, float, float], show_basemap: bool = True) -> dict[str, Any]:
    """Project georeferenced candidates, envmatch search circle, and schematic basemap into pixel space."""
    x0, y0, x1, y1 = rect
    pad = 44.0
    ix0, iy0, ix1, iy1 = x0 + pad, y0 + pad, x1 - pad, y1 - pad
    iw, ih = max(10.0, ix1 - ix0), max(10.0, iy1 - iy0)

    pts: list[tuple[float, float]] = []
    for r in view["candidates"]:
        if r["center"]:
            pts.append(tuple(r["center"]))
        bb = r.get("bbox")
        if bb and len(bb) == 4:
            pts.append((float(bb[0]), float(bb[1])))
            pts.append((float(bb[2]), float(bb[3])))

    search_circle = None
    env = view.get("envmatch") or {}
    q = env.get("query") or {}
    if isinstance(q.get("lat"), (int, float)) and isinstance(q.get("lon"), (int, float)) and isinstance(q.get("radius_m"), (int, float)):
        qlat, qlon, qrad = float(q["lat"]), float(q["lon"]), float(q["radius_m"])
        search_circle = (qlat, qlon, qrad)
        dlat = qrad / 110574.0
        dlon = qrad / (111320.0 * max(math.cos(math.radians(qlat)), 1e-6))
        pts.extend([(qlat - dlat, qlon - dlon), (qlat + dlat, qlon + dlon)])

    if not pts:
        return {"has_geo": False}

    lats = [p[0] for p in pts]
    lons = [p[1] for p in pts]
    lat_c = (min(lats) + max(lats)) / 2.0
    lon_c = (min(lons) + max(lons)) / 2.0
    ky = 110574.0
    kx = 111320.0 * max(math.cos(math.radians(lat_c)), 1e-6)

    span_y = max(300.0, (max(lats) - min(lats)) * ky)
    span_x = max(300.0, (max(lons) - min(lons)) * kx)
    m_per_px = max(span_x / iw, span_y / ih) * 1.16
    cx, cy = (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0

    def to_px(lat: float, lon: float) -> tuple[float, float]:
        px = cx + (lon - lon_c) * kx / m_per_px
        py = cy - (lat - lat_c) * ky / m_per_px
        return (px, py)

    # Project optional simplified schematic vector layers from envmatch.json
    basemap: dict[str, Any] = {}
    schem = env.get("schematic") if show_basemap else None
    if isinstance(schem, dict):
        for layer_key in ("roads_major", "roads_minor", "water", "coastline", "railways", "roundabouts"):
            lines = schem.get(layer_key) or []
            proj_lines = []
            for pl in lines:
                if not isinstance(pl, list) or len(pl) < 2:
                    continue
                px_pts = [to_px(float(p[0]), float(p[1])) for p in pl if len(p) >= 2]
                if len(px_pts) >= 2:
                    proj_lines.append(px_pts)
            if proj_lines:
                basemap[layer_key] = proj_lines
        pins = []
        for pin in schem.get("top_feature_pins") or []:
            if isinstance(pin.get("lat"), (int, float)) and isinstance(pin.get("lon"), (int, float)):
                ppx, ppy = to_px(float(pin["lat"]), float(pin["lon"]))
                pins.append({**pin, "px": ppx, "py": ppy})
        if pins:
            basemap["pins"] = pins

    # Compute markers
    markers: list[dict] = []
    order = {"excluded": 0, "alt": 1, "chosen": 2}
    for r in sorted(view["candidates"], key=lambda x: (order[x["role"]], -x["share"])):
        if not r["center"]:
            continue
        px, py = to_px(r["center"][0], r["center"][1])
        bb_px = None
        if r.get("bbox") and len(r["bbox"]) == 4:
            sw = to_px(float(r["bbox"][0]), float(r["bbox"][1]))
            ne = to_px(float(r["bbox"][2]), float(r["bbox"][3]))
            bw, bh = abs(ne[0] - sw[0]), abs(sw[1] - ne[1])
            if 10.0 <= bw <= (x1 - x0) * 0.92 and 10.0 <= bh <= (y1 - y0) * 0.92:
                bb_px = (min(sw[0], ne[0]), min(sw[1], ne[1]), max(sw[0], ne[0]), max(sw[1], ne[1]))
        markers.append({**r, "px": px, "py": py, "bbox_px": bb_px})

    # Reserve corner chrome + every marker dot so label pills never cover markers or UI chrome
    placed_boxes: list[tuple[float, float, float, float]] = [
        (x0 + 6, y0 + 6, x0 + 306, y0 + 40),
        (x1 - 52, y0 + 6, x1 - 4, y0 + 52),
        (x0 + 6, y1 - 40, x0 + 168, y1 - 6),
        (x1 - 154, y1 - 38, x1 - 6, y1 - 6),
    ]
    marker_keepouts = [
        (m["px"] - (16 if m["role"] == "chosen" else 11),
         m["py"] - (16 if m["role"] == "chosen" else 11),
         m["px"] + (16 if m["role"] == "chosen" else 11),
         m["py"] + (16 if m["role"] == "chosen" else 11))
        for m in markers
    ]
    # Also keep labels clear of the sun & shadow rays on the chosen marker
    sun_info = view.get("sun")
    chosen_mk = next((m for m in markers if m["role"] == "chosen"), None)
    if sun_info and chosen_mk:
        for ang, rlen in ((float(sun_info["sun_azimuth"]), 56.0), (float(sun_info["shadow_bearing"]), 48.0)):
            rad_a = math.radians(ang)
            for frac in (0.55, 1.0):
                rx = chosen_mk["px"] + rlen * frac * math.sin(rad_a)
                ry = chosen_mk["py"] - rlen * frac * math.cos(rad_a)
                marker_keepouts.append((rx - 10, ry - 10, rx + 10, ry + 10))

    for m in sorted(markers, key=lambda x: (-order[x["role"]], -x["share"])):
        clean_name = re.sub(r"^#\d+\s+", "", m["name"]) if m["role"] == "chosen" else m["name"]
        short = _trunc(clean_name, 26)
        if m["role"] == "chosen":
            tag = f"#1 {short} ({m['share']:.0%})"
        elif m["role"] == "excluded":
            tag = f"× {short}"
        else:
            tag = f"{short} ({m['share']:.0%})" if m["share"] >= 0.01 else short
        lw = max(62.0, len(tag) * 5.9 + 18.0)
        lh = 22.0
        px, py = m["px"], m["py"]

        # 18 candidate offsets across 2 rings for clean collision-free placement
        offsets = [
            (18, -lh - 8), (18, -lh / 2), (18, 12),
            (-lw - 18, -lh - 8), (-lw - 18, -lh / 2), (-lw - 18, 12),
            (-lw / 2, -lh - 20), (-lw / 2, 20),
            (28, -lh - 28), (-lw - 28, -lh - 28), (28, 28), (-lw - 28, 28),
            (40, -lh - 40), (-lw - 40, -lh - 40), (40, 40), (-lw - 40, 40),
            (-lw / 2, -lh - 44), (-lw / 2, 44),
        ]
        best_box = None
        best_pen = float("inf")
        for ox, oy in offsets:
            bx0 = min(max(x0 + 8, px + ox), x1 - lw - 8)
            by0 = min(max(y0 + 8, py + oy), y1 - lh - 28)
            box = (bx0, by0, bx0 + lw, by0 + lh)
            pen = 0.0
            for ob in placed_boxes:
                if _boxes_overlap(box, ob, pad=4.0):
                    pen += 100.0
            for ko in marker_keepouts:
                if _boxes_overlap(box, ko, pad=2.0):
                    pen += 40.0
            # Slight tie-breaker favoring closer boxes to their marker
            ex, ey = _nearest_box_edge(px, py, box)
            pen += math.hypot(ex - px, ey - py) * 0.05
            if pen < best_pen:
                best_pen = pen
                best_box = box
                if pen < 4.0:
                    break
        assert best_box is not None
        placed_boxes.append(best_box)
        m["label"] = tag
        m["label_box"] = best_box

    circle_px = None
    if search_circle:
        scx, scy = to_px(search_circle[0], search_circle[1])
        circle_px = (scx, scy, search_circle[2] / m_per_px, search_circle[2])

    scale_m, scale_px = _choose_scale_bar(m_per_px, min_px=48.0, max_px=136.0)

    grid_x = []
    grid_y = []
    for k in range(1, 4):
        gx = x0 + (x1 - x0) * k / 4.0
        glon = lon_c + (gx - cx) * m_per_px / kx
        grid_x.append((gx, f"{abs(glon):.3f}°{'E' if glon >= 0 else 'W'}"))
        gy = y0 + (y1 - y0) * k / 4.0
        glat = lat_c - (gy - cy) * m_per_px / ky
        grid_y.append((gy, f"{abs(glat):.3f}°{'N' if glat >= 0 else 'S'}"))

    return {
        "has_geo": True,
        "rect": rect,
        "markers": markers,
        "basemap": basemap,
        "circle_px": circle_px,
        "scale_m": scale_m,
        "scale_px": scale_px,
        "grid_x": grid_x,
        "grid_y": grid_y,
        "m_per_px": m_per_px,
    }


def _boxes_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], pad: float = 0.0) -> bool:
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _trunc(s: str, n: int) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: max(1, n - 1)] + "…"


# ---------------------------------------------------------------- layout metrics (shared by SVG & PNG)

def _plan_layout(view: dict, width: int = 1400, show_basemap: bool = True) -> dict[str, Any]:
    W = max(1120, int(width))
    margin = 24
    gap = 20
    header_h = 86

    left_w = int((W - 2 * margin - gap) * 0.515)
    right_w = W - 2 * margin - gap - left_w
    left_x = margin
    right_x = margin + left_w + gap
    top_y = header_h + 16

    map_h = 496
    bottom_left_y = top_y + map_h + gap
    n_rank_rows = min(7, max(2, len(view["candidates"])))
    bottom_left_h = max(270, 62 + n_rank_rows * 32)
    left_bottom = bottom_left_y + bottom_left_h

    clues_shown = view["clues"][:9]
    clues_h = 98 + max(1, len(clues_shown)) * 54 + (20 if len(view["clues"]) > len(clues_shown) else 0)
    clues_y = top_y

    env = view.get("envmatch") or {}
    chosen_env = env.get("chosen") or {}
    all_feats = (chosen_env.get("matched_features") or []) + (chosen_env.get("unmatched_features") or [])
    feat_rows_n = min(10, len(all_feats))
    feats_y = clues_y + clues_h + gap
    if feat_rows_n > 0:
        feats_h = 104 + feat_rows_n * 34
    else:
        feats_h = max(145, left_bottom - feats_y)
    right_bottom = feats_y + feats_h

    content_bottom = max(left_bottom, right_bottom)
    if left_bottom < content_bottom:
        bottom_left_h += content_bottom - left_bottom
    elif right_bottom < content_bottom:
        feats_h += content_bottom - right_bottom

    footer_h = 52
    H = content_bottom + gap + footer_h

    map_card = (left_x, top_y, left_x + left_w, top_y + map_h)
    map_plot = (left_x + 16, top_y + 52, left_x + left_w - 16, top_y + map_h - 16)

    if view.get("sun"):
        sun_w = min(332, int(left_w * 0.48))
        rank_w = left_w - sun_w - 14
        rank_card = (left_x, bottom_left_y, left_x + rank_w, bottom_left_y + bottom_left_h)
        sun_card = (left_x + rank_w + 14, bottom_left_y, left_x + left_w, bottom_left_y + bottom_left_h)
    else:
        rank_card = (left_x, bottom_left_y, left_x + left_w, bottom_left_y + bottom_left_h)
        sun_card = None

    clues_card = (right_x, clues_y, right_x + right_w, clues_y + clues_h)
    feats_card = (right_x, feats_y, right_x + right_w, feats_y + feats_h)
    footer_rect = (margin, content_bottom + 12, W - margin, H - 12)

    return {
        "W": W, "H": H, "margin": margin, "header_h": header_h,
        "map_card": map_card, "map_plot": map_plot,
        "rank_card": rank_card, "sun_card": sun_card,
        "clues_card": clues_card, "feats_card": feats_card,
        "footer_rect": footer_rect,
        "clues_shown": clues_shown,
        "all_feats": all_feats[:10],
        "map_layout": _compute_map_layout(view, map_plot, show_basemap=show_basemap),
    }


def _lr_bar_fraction(lr: float) -> float:
    mag = abs(math.log(max(lr, 1e-4)))
    return min(1.0, max(0.08, mag / math.log(50.0)))


# ---------------------------------------------------------------- SVG renderer (pure stdlib)

def _esc(s: str) -> str:
    return html.escape(str(s or ""), quote=True)


def render_svg(view: dict, width: int = 1400, *, theme: str = "light", show_basemap: bool = True) -> str:
    """Render the complete reasoning diagram as a crisp, self-contained SVG string."""
    P, SS = _theme_tokens(theme)
    L = _plan_layout(view, width, show_basemap=show_basemap)
    W, H = L["W"], L["H"]
    out: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<style>",
        "  text { font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', system-ui, -apple-system, sans-serif; }",
        "  .mono { font-family: 'JetBrains Mono', 'DejaVu Sans Mono', ui-monospace, monospace; }",
        "</style>",
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="{P["bg"]}"/>',
    ]

    # Header bar
    out.append(f'<rect x="0" y="0" width="{W}" height="{L["header_h"]}" fill="{P["header_bg"]}"/>')
    out.append(f'<text x="28" y="28" fill="{P["header_kicker"]}" font-size="11" font-weight="700" letter-spacing="1.4">ORBIS TERRAE · GEOLOCATION REASONING</text>')
    out.append(f'<text x="28" y="54" fill="{P["header_title"]}" font-size="22" font-weight="700">{_esc(_trunc(view["title"], 58))}</text>')
    sub_bits = []
    if view["photo"]:
        sub_bits.append(f"Photo: {Path(view['photo']).name}")
    if view["frontier_level"]:
        sub_bits.append(f"Frontier: {view['frontier_level']}")
    if view["country"]:
        sub_bits.append(f"Country: {view['country']}")
    sub_bits.append(f"Candidates: {len(view['candidates'])}")
    out.append(f'<text x="28" y="74" fill="{P["header_sub"]}" font-size="12">{_esc(" · ".join(sub_bits))}</text>')

    chosen = view.get("chosen")
    if chosen:
        badge_w = 370
        bx = W - badge_w - 24
        out.append(f'<rect x="{bx}" y="15" width="{badge_w}" height="56" rx="10" fill="{P["winner_bg"]}" stroke="{P["winner_border"]}" stroke-width="1.5"/>')
        out.append(f'<text x="{bx + 14}" y="35" fill="{P["winner_kicker"]}" font-size="10.5" font-weight="700" letter-spacing="0.8">CHOSEN CANDIDATE (#1)</text>')
        wname = _trunc(chosen["name"], 28)
        out.append(f'<text x="{bx + 14}" y="58" fill="#FFFFFF" font-size="16" font-weight="700">{_esc(wname)}</text>')
        out.append(f'<text x="{bx + badge_w - 14}" y="48" text-anchor="end" fill="{P["winner_pct"]}" font-size="22" font-weight="700">{chosen["share"]:.0%}</text>')
        out.append(f'<text x="{bx + badge_w - 14}" y="64" text-anchor="end" fill="{P["winner_sub"]}" font-size="10">{chosen["n_verified"]} verified / {chosen["n_ev"]} ev.</text>')

    def card(r: tuple[float, float, float, float], title: str, right_tag: str = "") -> None:
        x0, y0, x1, y1 = r
        out.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="12" fill="{P["card"]}" stroke="{P["border"]}" stroke-width="1"/>')
        out.append(f'<text x="{x0 + 16}" y="{y0 + 27}" fill="{P["ink"]}" font-size="14" font-weight="700">{_esc(title)}</text>')
        if right_tag:
            out.append(f'<text x="{x1 - 16}" y="{y0 + 26}" text-anchor="end" fill="{P["ink_sec"]}" font-size="11">{_esc(right_tag)}</text>')
        out.append(f'<line x1="{x0 + 14}" y1="{y0 + 38}" x2="{x1 - 14}" y2="{y0 + 38}" stroke="{P["border_soft"]}" stroke-width="1"/>')

    # --- Card A: Schematic Map ---
    ml = L["map_layout"]
    has_vec = bool(ml.get("basemap"))
    map_sub = "Vector OSM schematic (pure Python)" if has_vec else "Code-only schematic (no external map tiles)"
    card(L["map_card"], "Schematic Map — Chosen vs. Discarded Candidates", map_sub)
    mp = L["map_plot"]
    mx0, my0, mx1, my1 = mp
    out.append(f'<clipPath id="map-clip"><rect x="{mx0}" y="{my0}" width="{mx1 - mx0}" height="{my1 - my0}" rx="8"/></clipPath>')
    out.append(f'<rect x="{mx0}" y="{my0}" width="{mx1 - mx0}" height="{my1 - my0}" rx="8" fill="{P["map_bg"]}" stroke="{P["border_soft"]}" stroke-width="1"/>')

    if ml["has_geo"]:
        out.append('<g clip-path="url(#map-clip)">')
        # Lat/lon graticule
        for gx, glbl in ml["grid_x"]:
            out.append(f'<line x1="{gx:.1f}" y1="{my0}" x2="{gx:.1f}" y2="{my1}" stroke="{P["map_grid"]}" stroke-width="1" stroke-dasharray="3 4"/>')
            out.append(f'<text x="{gx + 4:.1f}" y="{my1 - 6}" fill="{P["ink_muted"]}" font-size="9.5" class="mono">{_esc(glbl)}</text>')
        for gy, glbl in ml["grid_y"]:
            out.append(f'<line x1="{mx0}" y1="{gy:.1f}" x2="{mx1}" y2="{gy:.1f}" stroke="{P["map_grid"]}" stroke-width="1" stroke-dasharray="3 4"/>')
            out.append(f'<text x="{mx0 + 6}" y="{gy - 4:.1f}" fill="{P["ink_muted"]}" font-size="9.5" class="mono">{_esc(glbl)}</text>')

        # Simplified pure-Python schematic vector basemap (from envmatch.json)
        bm = ml.get("basemap") or {}
        for pl in bm.get("water") or []:
            pts_s = " ".join(f"{x:.1f},{y:.1f}" for x, y in pl)
            out.append(f'<polyline points="{pts_s}" fill="none" stroke="{P["water"]}" stroke-opacity="0.55" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>')
        for pl in bm.get("coastline") or []:
            pts_s = " ".join(f"{x:.1f},{y:.1f}" for x, y in pl)
            out.append(f'<polyline points="{pts_s}" fill="none" stroke="{P["coast"]}" stroke-opacity="0.72" stroke-width="2.6" stroke-linecap="round"/>')
        for pl in bm.get("roads_minor") or []:
            pts_s = " ".join(f"{x:.1f},{y:.1f}" for x, y in pl)
            out.append(f'<polyline points="{pts_s}" fill="none" stroke="{P["road_minor"]}" stroke-opacity="0.70" stroke-width="1.0" stroke-linecap="round"/>')
        for pl in bm.get("roads_major") or []:
            pts_s = " ".join(f"{x:.1f},{y:.1f}" for x, y in pl)
            out.append(f'<polyline points="{pts_s}" fill="none" stroke="{P["road_major"]}" stroke-opacity="0.78" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round"/>')
        for pl in bm.get("railways") or []:
            pts_s = " ".join(f"{x:.1f},{y:.1f}" for x, y in pl)
            out.append(f'<polyline points="{pts_s}" fill="none" stroke="{P["rail"]}" stroke-opacity="0.70" stroke-width="1.5" stroke-dasharray="5 3"/>')
        for pl in bm.get("roundabouts") or []:
            pts_s = " ".join(f"{x:.1f},{y:.1f}" for x, y in pl)
            out.append(f'<polyline points="{pts_s}" fill="none" stroke="{P["sun"]}" stroke-opacity="0.75" stroke-width="2.0"/>')

        # Search radius circle from envmatch
        if ml["circle_px"]:
            scx, scy, sr, _ = ml["circle_px"]
            out.append(f'<circle cx="{scx:.1f}" cy="{scy:.1f}" r="{sr:.1f}" fill="{P["search"]}" fill-opacity="0.06" stroke="{P["search"]}" stroke-width="1.6" stroke-dasharray="6 5"/>')
            out.append(f'<circle cx="{scx:.1f}" cy="{scy:.1f}" r="3" fill="{P["search"]}"/>')

        # Candidate bounding boxes
        for m in ml["markers"]:
            if not m["bbox_px"]:
                continue
            bx0, by0, bx1, by1 = m["bbox_px"]
            if m["role"] == "chosen":
                col, op, dash = P["chosen"], "0.11", ""
            elif m["role"] == "excluded":
                col, op, dash = P["excluded"], "0.08", ' stroke-dasharray="4 3"'
            else:
                col, op, dash = P["alt"], "0.07", ""
            out.append(f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{bx1 - bx0:.1f}" height="{by1 - by0:.1f}" fill="{col}" fill-opacity="{op}" stroke="{col}" stroke-opacity="0.55" stroke-width="1.2"{dash}/>')

        # Matched feature anchor pins tethered to chosen candidate
        chosen_m = next((m for m in ml["markers"] if m["role"] == "chosen"), None)
        if chosen_m and bm.get("pins"):
            for pin in bm["pins"]:
                ppx, ppy = pin["px"], pin["py"]
                if math.hypot(ppx - chosen_m["px"], ppy - chosen_m["py"]) < 5.0:
                    continue
                out.append(f'<line x1="{chosen_m["px"]:.1f}" y1="{chosen_m["py"]:.1f}" x2="{ppx:.1f}" y2="{ppy:.1f}" stroke="{P["pin"]}" stroke-opacity="0.45" stroke-width="1" stroke-dasharray="2 2"/>')
                out.append(f'<polygon points="{ppx:.1f},{ppy - 4.5:.1f} {ppx + 4.5:.1f},{ppy:.1f} {ppx:.1f},{ppy + 4.5:.1f} {ppx - 4.5:.1f},{ppy:.1f}" fill="{P["pin"]}" stroke="{P["chrome_bg"]}" stroke-width="1"/>')

        # Sun & shadow rays directly on chosen candidate
        sun = view.get("sun")
        if sun and chosen_m:
            cpx, cpy = chosen_m["px"], chosen_m["py"]
            s_rad = math.radians(float(sun["sun_azimuth"]))
            sh_rad = math.radians(float(sun["shadow_bearing"]))
            ray_len = 56.0
            sx_end, sy_end = cpx + ray_len * math.sin(s_rad), cpy - ray_len * math.cos(s_rad)
            sh_end_x, sh_end_y = cpx + (ray_len * 0.85) * math.sin(sh_rad), cpy - (ray_len * 0.85) * math.cos(sh_rad)
            out.append(f'<line x1="{cpx:.1f}" y1="{cpy:.1f}" x2="{sx_end:.1f}" y2="{sy_end:.1f}" stroke="{P["sun"]}" stroke-width="2.2" stroke-dasharray="4 3"/>')
            out.append(f'<circle cx="{sx_end:.1f}" cy="{sy_end:.1f}" r="5.5" fill="{P["sun"]}" stroke="#FFFFFF" stroke-width="1.2"/>')
            out.append(f'<line x1="{cpx:.1f}" y1="{cpy:.1f}" x2="{sh_end_x:.1f}" y2="{sh_end_y:.1f}" stroke="{P["shadow"]}" stroke-width="3.2" stroke-linecap="round" stroke-opacity="0.78"/>')

        # Candidate markers
        for m in ml["markers"]:
            px, py = m["px"], m["py"]
            if m["role"] == "excluded":
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="8" fill="{P["excluded_bg"]}" stroke="{P["excluded"]}" stroke-width="1.6"/>')
                out.append(f'<line x1="{px - 4:.1f}" y1="{py - 4:.1f}" x2="{px + 4:.1f}" y2="{py + 4:.1f}" stroke="{P["excluded"]}" stroke-width="2"/>')
                out.append(f'<line x1="{px + 4:.1f}" y1="{py - 4:.1f}" x2="{px - 4:.1f}" y2="{py + 4:.1f}" stroke="{P["excluded"]}" stroke-width="2"/>')
            elif m["role"] == "alt":
                rad = 6.5 + 5.5 * math.sqrt(max(0.0, m["share"]))
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{rad:.1f}" fill="{P["alt"]}" fill-opacity="0.86" stroke="{P["chrome_bg"]}" stroke-width="2"/>')
            else:
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="18" fill="{P["chosen"]}" fill-opacity="0.18" stroke="{P["chosen"]}" stroke-width="1.5"/>')
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="{P["chosen"]}" stroke="#FFFFFF" stroke-width="2.5"/>')
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="#FFFFFF"/>')

        # Edge-anchored leader lines + pill labels
        for m in ml["markers"]:
            bx0, by0, bx1, by1 = m["label_box"]
            ex, ey = _nearest_box_edge(m["px"], m["py"], m["label_box"])
            if m["role"] == "chosen":
                fill, stroke, tcol, fw = P["chosen_pill"], P["chosen_pill_border"], P["chosen_pill_ink"], "700"
            elif m["role"] == "excluded":
                fill, stroke, tcol, fw = P["excluded_pill"], P["excluded_pill_border"], P["excluded_pill_ink"], "600"
            else:
                fill, stroke, tcol, fw = P["alt_pill"], P["alt_pill_border"], P["alt_pill_ink"], "600"
            out.append(f'<line x1="{m["px"]:.1f}" y1="{m["py"]:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{stroke}" stroke-width="1.2" stroke-opacity="0.85"/>')
            out.append(f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{bx1 - bx0:.1f}" height="{by1 - by0:.1f}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.1"/>')
            out.append(f'<text x="{bx0 + 7:.1f}" y="{by0 + 15:.1f}" fill="{tcol}" font-size="10.5" font-weight="{fw}">{_esc(m["label"])}</text>')
        out.append("</g>")

        # North arrow
        nx, ny = mx1 - 26, my0 + 28
        out.append(f'<circle cx="{nx}" cy="{ny}" r="16" fill="{P["chrome_bg"]}" fill-opacity="0.92" stroke="{P["border"]}"/>')
        out.append(f'<polygon points="{nx},{ny - 11} {nx - 5},{ny + 3} {nx},{ny} {nx + 5},{ny + 3}" fill="{P["ink"]}"/>')
        out.append(f'<text x="{nx}" y="{ny + 12}" text-anchor="middle" fill="{P["ink"]}" font-size="8.5" font-weight="700">N</text>')

        # True-scale metric bar (pixel length strictly matches labeled distance)
        sx0, sy0 = mx0 + 14, my1 - 18
        spx = ml["scale_px"]
        out.append(f'<rect x="{sx0 - 6}" y="{sy0 - 16}" width="{spx + 16:.1f}" height="24" rx="4" fill="{P["chrome_bg"]}" fill-opacity="0.90" stroke="{P["border_soft"]}"/>')
        out.append(f'<line x1="{sx0}" y1="{sy0}" x2="{sx0 + spx:.1f}" y2="{sy0}" stroke="{P["ink"]}" stroke-width="2.5"/>')
        out.append(f'<line x1="{sx0}" y1="{sy0 - 4}" x2="{sx0}" y2="{sy0 + 2}" stroke="{P["ink"]}" stroke-width="1.8"/>')
        out.append(f'<line x1="{sx0 + spx:.1f}" y1="{sy0 - 4}" x2="{sx0 + spx:.1f}" y2="{sy0 + 2}" stroke="{P["ink"]}" stroke-width="1.8"/>')
        out.append(f'<text x="{sx0 + spx / 2:.1f}" y="{sy0 - 5}" text-anchor="middle" fill="{P["ink"]}" font-size="9.5" font-weight="600">{_fmt_dist(ml["scale_m"])}</text>')
        if ml["circle_px"]:
            rlbl = f"envmatch r={_fmt_dist(ml['circle_px'][3])}"
            rlw = len(rlbl) * 5.8 + 16
            out.append(f'<rect x="{mx1 - rlw - 10:.1f}" y="{my1 - 30}" width="{rlw:.1f}" height="20" rx="4" fill="{P["chrome_bg"]}" fill-opacity="0.92" stroke="{P["search"]}" stroke-opacity="0.55"/>')
            out.append(f'<text x="{mx1 - rlw / 2 - 10:.1f}" y="{my1 - 16.5}" text-anchor="middle" fill="{P["search"]}" font-size="9.8" font-weight="700">{_esc(rlbl)}</text>')

        # Map Legend
        lx, ly = mx0 + 10, my0 + 10
        leg_w = 290 if ml["circle_px"] else 210
        out.append(f'<rect x="{lx}" y="{ly}" width="{leg_w}" height="24" rx="5" fill="{P["chrome_bg"]}" fill-opacity="0.92" stroke="{P["border_soft"]}"/>')
        out.append(f'<circle cx="{lx + 12}" cy="{ly + 12}" r="4.5" fill="{P["chosen"]}"/>')
        out.append(f'<text x="{lx + 21}" y="{ly + 15.5}" fill="{P["ink"]}" font-size="10" font-weight="600">Chosen</text>')
        out.append(f'<circle cx="{lx + 72}" cy="{ly + 12}" r="4.5" fill="{P["alt"]}"/>')
        out.append(f'<text x="{lx + 81}" y="{ly + 15.5}" fill="{P["ink"]}" font-size="10">Open</text>')
        out.append(f'<text x="{lx + 122}" y="{ly + 15.5}" fill="{P["excluded"]}" font-size="11" font-weight="700">✕</text>')
        out.append(f'<text x="{lx + 135}" y="{ly + 15.5}" fill="{P["ink"]}" font-size="10">Excluded</text>')
        if ml["circle_px"]:
            out.append(f'<circle cx="{lx + 196}" cy="{ly + 12}" r="4.5" fill="none" stroke="{P["search"]}" stroke-width="1.5" stroke-dasharray="2 2"/>')
            out.append(f'<text x="{lx + 205}" y="{ly + 15.5}" fill="{P["ink"]}" font-size="10">Search radius</text>')
    else:
        cx, cy = (mx0 + mx1) / 2.0, (my0 + my1) / 2.0
        out.append(f'<text x="{cx}" y="{my0 + 26}" text-anchor="middle" fill="{P["ink_sec"]}" font-size="11">No candidate coordinates on board yet — showing relative candidate shares</text>')
        for i, r in enumerate(view["candidates"][:8]):
            angle = (2 * math.pi * i) / max(1, min(8, len(view["candidates"]))) - math.pi / 2
            rad_orbit = 0 if r["role"] == "chosen" else 125
            px = cx + rad_orbit * math.cos(angle)
            py = cy + 12 + rad_orbit * math.sin(angle)
            br = 34 if r["role"] == "chosen" else (22 if not r["excluded"] else 18)
            col = P["chosen"] if r["role"] == "chosen" else (P["excluded"] if r["excluded"] else P["alt"])
            out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{br}" fill="{col}" fill-opacity="0.16" stroke="{col}" stroke-width="2"/>')
            out.append(f'<text x="{px:.1f}" y="{py - 2:.1f}" text-anchor="middle" fill="{P["ink"]}" font-size="10.5" font-weight="700">{_esc(_trunc(r["name"], 14))}</text>')
            stxt = "excluded" if r["excluded"] else f"{r['share']:.0%}"
            out.append(f'<text x="{px:.1f}" y="{py + 12:.1f}" text-anchor="middle" fill="{col}" font-size="10">{stxt}</text>')

    # --- Card B1: Candidate Ranking ---
    rc = L["rank_card"]
    card(rc, "Candidate Posterior Ranking", f"{len(view['candidates'])} at {view['frontier_level'] or 'board'}")
    ry = rc[1] + 52
    bar_x = rc[0] + 16
    bar_w = (rc[2] - rc[0]) - 32
    for r in view["candidates"][:7]:
        if ry + 28 > rc[3] - 8:
            break
        col = P["chosen"] if r["role"] == "chosen" else (P["excluded"] if r["excluded"] else P["alt"])
        bg = P["chosen_bg"] if r["role"] == "chosen" else (P["excluded_bg"] if r["excluded"] else P["row_alt"])
        out.append(f'<rect x="{bar_x}" y="{ry}" width="{bar_w}" height="26" rx="5" fill="{bg}"/>')
        if not r["excluded"] and r["share"] > 0:
            fw = max(6.0, bar_w * r["share"])
            out.append(f'<rect x="{bar_x}" y="{ry}" width="{fw:.1f}" height="26" rx="5" fill="{col}" fill-opacity="0.24"/>')
        prefix = "★ " if r["role"] == "chosen" else ("✕ " if r["excluded"] else "• ")
        disp_name = re.sub(r"^#\d+\s+", "", r["name"]) if r["role"] == "chosen" else r["name"]
        right_lbl = (
            f"EXCLUDED ({r['excluded_clue']})" if (r["excluded"] and r.get("excluded_clue"))
            else ("EXCLUDED" if r["excluded"] else f"{r['share']:.0%}")
        )
        max_chars = max(12, int((bar_w - max(82, len(right_lbl) * 6.5 + 22)) / 6.3))
        out.append(f'<text x="{bar_x + 8}" y="{ry + 16.5}" fill="{P["ink"]}" font-size="11" font-weight="{"700" if r["role"] == "chosen" else "500"}">{_esc(prefix + _trunc(disp_name, max_chars))}</text>')
        out.append(f'<text x="{bar_x + bar_w - 8}" y="{ry + 16.5}" text-anchor="end" fill="{col}" font-size="10.5" font-weight="700">{_esc(right_lbl)}</text>')
        ry += 32

    # --- Card B2: Sun & Shadow Geometry (Compass + Vertical Gnomon Profile) ---
    if L["sun_card"] and view.get("sun"):
        sc = L["sun_card"]
        sun = view["sun"]
        card(sc, "Sun & Shadow Geometry", sun.get("clue_id", ""))
        has_elev = sun.get("sun_elevation") is not None and float(sun["sun_elevation"]) > 0.5
        sc_w = sc[2] - sc[0]
        # Compass on left if vertical profile fits, else centered
        cx = sc[0] + (sc_w * 0.34 if has_elev else sc_w * 0.50)
        cy = sc[1] + 118
        rad = 48.0 if has_elev else 54.0

        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad}" fill="{P["sun_bg"]}" fill-opacity="0.55" stroke="{P["border"]}" stroke-width="1.3"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad * 0.5:.1f}" fill="none" stroke="{P["border_soft"]}" stroke-dasharray="2 3"/>')
        for deg in (45, 135, 225, 315):
            ar = math.radians(deg)
            out.append(f'<line x1="{cx + (rad - 3) * math.sin(ar):.1f}" y1="{cy - (rad - 3) * math.cos(ar):.1f}" x2="{cx + rad * math.sin(ar):.1f}" y2="{cy - rad * math.cos(ar):.1f}" stroke="{P["ink_muted"]}" stroke-width="0.9"/>')
        for deg, lbl in ((0, "N"), (90, "E"), (180, "S"), (270, "W")):
            ar = math.radians(deg)
            tx = cx + (rad + 11) * math.sin(ar)
            ty = cy - (rad + 11) * math.cos(ar) + 3.5
            out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" fill="{P["ink_sec"]}" font-size="10" font-weight="700">{lbl}</text>')
            ix0, iy0 = cx + (rad - 5) * math.sin(ar), cy - (rad - 5) * math.cos(ar)
            ix1, iy1 = cx + rad * math.sin(ar), cy - rad * math.cos(ar)
            out.append(f'<line x1="{ix0:.1f}" y1="{iy0:.1f}" x2="{ix1:.1f}" y2="{iy1:.1f}" stroke="{P["ink_muted"]}" stroke-width="1.2"/>')

        az = float(sun["sun_azimuth"])
        sh_b = float(sun["shadow_bearing"])
        ratio = float(sun.get("shadow_ratio") or 1.0)
        sh_len = min(rad * 0.88, max(18.0, rad * 0.48 * min(2.0, ratio)))

        s_rad = math.radians(az)
        sx_p, sy_p = cx + (rad * 0.84) * math.sin(s_rad), cy - (rad * 0.84) * math.cos(s_rad)
        out.append(f'<line x1="{sx_p:.1f}" y1="{sy_p:.1f}" x2="{cx:.1f}" y2="{cy:.1f}" stroke="{P["sun"]}" stroke-width="2.4" stroke-dasharray="4 3"/>')
        out.append(f'<circle cx="{sx_p:.1f}" cy="{sy_p:.1f}" r="7.5" fill="{P["sun"]}" stroke="#FFFFFF" stroke-width="1.8"/>')
        out.append(f'<circle cx="{sx_p:.1f}" cy="{sy_p:.1f}" r="11" fill="none" stroke="{P["sun"]}" stroke-opacity="0.55" stroke-width="1.2" stroke-dasharray="2 3"/>')

        sh_rad = math.radians(sh_b)
        shx, shy = cx + sh_len * math.sin(sh_rad), cy - sh_len * math.cos(sh_rad)
        out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{shx:.1f}" y2="{shy:.1f}" stroke="{P["shadow"]}" stroke-width="4.5" stroke-linecap="round"/>')
        a1, a2 = sh_rad + math.radians(150), sh_rad - math.radians(150)
        p1 = (shx + 8.5 * math.sin(a1), shy - 8.5 * math.cos(a1))
        p2 = (shx + 8.5 * math.sin(a2), shy - 8.5 * math.cos(a2))
        out.append(f'<polygon points="{shx:.1f},{shy:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{P["shadow"]}"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="{P["card"]}" stroke="{P["ink"]}" stroke-width="1.8"/>')

        # Vertical sun-elevation & gnomon-shadow side profile on right half
        if has_elev:
            el_deg = max(2.0, min(88.0, float(sun["sun_elevation"])))
            gx0 = sc[0] + sc_w * 0.59
            gx1 = sc[2] - 14
            gy_base = sc[1] + 152
            gnomon_x = gx0 + 26
            gnomon_h = 46.0
            sh_px = min((gx1 - gnomon_x) - 6, max(12.0, gnomon_h * min(2.4, ratio)))
            ray_dx = -gnomon_h / math.tan(math.radians(el_deg))
            ray_scale = min(1.0, 26.0 / max(1.0, abs(ray_dx)))
            sun_x = gnomon_x + ray_dx * ray_scale
            sun_y = (gy_base - gnomon_h) - gnomon_h * ray_scale * 0.45
            out.append(f'<text x="{(gx0 + gx1) / 2:.1f}" y="{sc[1] + 64}" text-anchor="middle" fill="{P["ink_sec"]}" font-size="9.2" font-weight="700">ELEVATION PROFILE</text>')
            # Ground line
            out.append(f'<line x1="{gx0:.1f}" y1="{gy_base:.1f}" x2="{gx1:.1f}" y2="{gy_base:.1f}" stroke="{P["border"]}" stroke-width="1.4"/>')
            # Cast shadow on ground
            out.append(f'<line x1="{gnomon_x:.1f}" y1="{gy_base:.1f}" x2="{gnomon_x + sh_px:.1f}" y2="{gy_base:.1f}" stroke="{P["shadow"]}" stroke-width="5" stroke-linecap="round"/>')
            # 1 m vertical gnomon pole
            out.append(f'<line x1="{gnomon_x:.1f}" y1="{gy_base:.1f}" x2="{gnomon_x:.1f}" y2="{gy_base - gnomon_h:.1f}" stroke="{P["ink"]}" stroke-width="2.6" stroke-linecap="round"/>')
            # Incoming solar ray through top of pole to tip of shadow
            out.append(f'<line x1="{sun_x:.1f}" y1="{sun_y:.1f}" x2="{gnomon_x + sh_px:.1f}" y2="{gy_base:.1f}" stroke="{P["sun"]}" stroke-width="1.8" stroke-dasharray="3 2"/>')
            out.append(f'<circle cx="{sun_x:.1f}" cy="{sun_y:.1f}" r="5.5" fill="{P["sun"]}" stroke="#FFFFFF" stroke-width="1.2"/>')
            out.append(f'<text x="{gnomon_x - 5:.1f}" y="{gy_base - gnomon_h / 2:.1f}" text-anchor="end" fill="{P["ink_muted"]}" font-size="8.5" class="mono">1m</text>')
            out.append(f'<text x="{gnomon_x + sh_px / 2:.1f}" y="{gy_base + 14:.1f}" text-anchor="middle" fill="{P["shadow"]}" font-size="9" font-weight="700" class="mono">{ratio:.2f}m</text>')
            out.append(f'<text x="{gx1 - 2:.1f}" y="{gy_base - 48:.1f}" text-anchor="end" fill="{P["sun"]}" font-size="9.5" font-weight="700" class="mono">{el_deg:.1f}°</text>')

        ty = sc[1] + 202
        el_str = f"{float(sun['sun_elevation']):.1f}°" if sun.get("sun_elevation") is not None else "n/a"
        rat_str = f"{float(sun['shadow_ratio']):.2f}×" if sun.get("shadow_ratio") is not None else "n/a"
        out.append(f'<text x="{sc[0] + 16}" y="{ty}" fill="{P["sun"]}" font-size="11" font-weight="700">☀ Sun:</text>')
        out.append(f'<text x="{sc[0] + 74}" y="{ty}" fill="{P["ink"]}" font-size="11" class="mono">az {az:.1f}° · elev {el_str}</text>')
        out.append(f'<text x="{sc[0] + 16}" y="{ty + 19}" fill="{P["shadow"]}" font-size="11" font-weight="700">▬ Shadow:</text>')
        out.append(f'<text x="{sc[0] + 92}" y="{ty + 19}" fill="{P["ink"]}" font-size="11" class="mono">→ {sh_b:.1f}° · ratio {rat_str}</text>')
        if sun.get("utc"):
            out.append(f'<text x="{sc[0] + 16}" y="{ty + 37}" fill="{P["ink_muted"]}" font-size="9.5" class="mono">UTC: {_esc(str(sun["utc"])[:19])}</text>')

    # --- Card C: Clues Used with Weight & Color by Strength ---
    cc = L["clues_card"]
    used_n = sum(1 for c in view["clues"] if c["used"])
    card(cc, "Clues Used — Weight & Strength Color", f"{used_n}/{len(view['clues'])} used")

    lx = cc[0] + 16
    ly = cc[1] + 54
    for skey in ("computed", "read", "observed", "envmatch", "inferred"):
        st = SS[skey]
        pw = len(st["label"]) * 5.7 + 16
        if lx + pw > cc[2] - 10:
            break
        out.append(f'<rect x="{lx:.1f}" y="{ly - 11}" width="{pw:.1f}" height="17" rx="4" fill="{st["bg"]}" stroke="{st["color"]}" stroke-opacity="0.45"/>')
        out.append(f'<circle cx="{lx + 7:.1f}" cy="{ly - 2.5}" r="3" fill="{st["color"]}"/>')
        out.append(f'<text x="{lx + 13:.1f}" y="{ly + 1}" fill="{st["color"]}" font-size="9.5" font-weight="600">{_esc(st["label"])}</text>')
        lx += pw + 6

    cy_c = cc[1] + 74
    row_w = (cc[2] - cc[0]) - 32
    bar_col_w = 144
    for cl in L["clues_shown"]:
        st = SS[cl["strength_key"]]
        op = "1.0" if cl["used"] else "0.52"
        out.append(f'<g opacity="{op}">')
        out.append(f'<rect x="{cc[0] + 16}" y="{cy_c}" width="{row_w}" height="46" rx="7" fill="{P["row_bg"]}" stroke="{P["border_soft"]}"/>')
        out.append(f'<rect x="{cc[0] + 16}" y="{cy_c}" width="5" height="46" rx="2.5" fill="{st["color"]}"/>')
        out.append(f'<rect x="{cc[0] + 28}" y="{cy_c + 7}" width="32" height="17" rx="4" fill="{st["bg"]}"/>')
        out.append(f'<text x="{cc[0] + 44}" y="{cy_c + 19}" text-anchor="middle" fill="{st["color"]}" font-size="10.5" font-weight="700">{_esc(cl["id"])}</text>')
        kpill = f"{cl['status']} · {cl['kind']}" if cl["strength_key"] != "envmatch" else "envmatch · bounded ≤3×"
        out.append(f'<text x="{cc[0] + 66}" y="{cy_c + 18.5}" fill="{st["color"]}" font-size="10" font-weight="700">{_esc(kpill)}</text>')
        txt_max = max(24, int((row_w - bar_col_w - 30) / 6.1))
        out.append(f'<text x="{cc[0] + 28}" y="{cy_c + 36}" fill="{P["ink"]}" font-size="11">{_esc(_trunc(cl["text"], txt_max))}</text>')

        bx = cc[2] - 16 - bar_col_w
        if cl["excluded_names"]:
            out.append(f'<rect x="{bx + 18}" y="{cy_c + 8}" width="{bar_col_w - 26}" height="18" rx="4" fill="{P["excluded_bg"]}" stroke="{P["excluded"]}"/>')
            out.append(f'<text x="{bx + 18 + (bar_col_w - 26) / 2:.1f}" y="{cy_c + 20}" text-anchor="middle" fill="{P["excluded"]}" font-size="10" font-weight="700">EXCLUDES ({len(cl["excluded_names"])})</text>')
            out.append(f'<text x="{bx + bar_col_w - 8}" y="{cy_c + 38}" text-anchor="end" fill="{P["ink_sec"]}" font-size="9.5">{_esc(_trunc(", ".join(cl["excluded_names"]), 21))}</text>')
        elif cl["lr"] is not None:
            lr = float(cl["lr"])
            is_for = lr >= 1.0
            bcol = st["color"] if is_for else P["against"]
            frac = _lr_bar_fraction(lr)
            track_w = bar_col_w - 22
            out.append(f'<text x="{bx + bar_col_w - 8}" y="{cy_c + 16}" text-anchor="end" fill="{bcol}" font-size="11" font-weight="700" class="mono">{"×" if is_for else "÷"}{lr if is_for else 1.0 / max(lr, 1e-6):.2g} {"for" if is_for else "against"}</text>')
            out.append(f'<rect x="{bx + 14}" y="{cy_c + 22}" width="{track_w}" height="7" rx="3.5" fill="{P["track"]}"/>')
            out.append(f'<rect x="{bx + 14}" y="{cy_c + 22}" width="{max(6.0, track_w * frac):.1f}" height="7" rx="3.5" fill="{bcol}"/>')
            if cl["target"]:
                extra_n = f" (+{cl['n_targets'] - 1})" if cl.get("n_targets", 0) > 1 else ""
                out.append(f'<text x="{bx + bar_col_w - 8}" y="{cy_c + 41}" text-anchor="end" fill="{P["ink_sec"]}" font-size="9.5">→ {_esc(_trunc(cl["target"], 15) + extra_n)}</text>')
        else:
            out.append(f'<text x="{bx + bar_col_w - 8}" y="{cy_c + 26}" text-anchor="end" fill="{P["ink_muted"]}" font-size="10">unused</text>')
        out.append("</g>")
        cy_c += 54
    if len(view["clues"]) > len(L["clues_shown"]):
        out.append(f'<text x="{cc[0] + 18}" y="{cy_c + 8}" fill="{P["ink_muted"]}" font-size="10.5">… and {len(view["clues"]) - len(L["clues_shown"])} more clues</text>')

    # --- Card D: Matched Map Features (envmatch) ---
    fc = L["feats_card"]
    env = view.get("envmatch") or {}
    chosen_env = env.get("chosen") or {}
    amb = env.get("ambiguity") or {}
    feats = L["all_feats"]
    if feats:
        mc = chosen_env.get("matched_count", sum(1 for f in feats if f.get("matched")))
        tc = chosen_env.get("total_features", len(feats))
        sc_val = float(chosen_env.get("score", 0.0))
        amb_txt = f" · {amb['level']} ambiguity" if amb.get("level") and amb["level"] != "none" else ""
        card(fc, "Matched Visual Map Features (envmatch)", f"{mc}/{tc} matched · score {sc_val:.2f}{amb_txt}")
        fy = fc[1] + 52
        fw = (fc[2] - fc[0]) - 32
        for f in feats:
            ok = bool(f.get("matched"))
            q = float(f.get("quality", 0.0))
            bg = P["feat_ok_bg"] if ok else P["row_bg"]
            bd = P["feat_ok_border"] if ok else P["border_soft"]
            icol = P["search"] if ok else P["ink_muted"]
            icon = "✓" if ok else "○"
            out.append(f'<rect x="{fc[0] + 16}" y="{fy}" width="{fw}" height="28" rx="6" fill="{bg}" stroke="{bd}"/>')
            out.append(f'<text x="{fc[0] + 26}" y="{fy + 18}" fill="{icol}" font-size="12" font-weight="700">{icon}</text>')
            fname = _trunc(f.get("feature", ""), 22)
            out.append(f'<text x="{fc[0] + 44}" y="{fy + 18}" fill="{P["ink"]}" font-size="11" font-weight="700">{_esc(fname)}</text>')
            det = f.get("detail") or ("no match nearby" if not ok else "")
            out.append(f'<text x="{fc[0] + 204}" y="{fy + 18}" fill="{P["ink_sec"]}" font-size="10.2">{_esc(_trunc(det, 44))}</text>')
            qbx = fc[2] - 96
            out.append(f'<rect x="{qbx}" y="{fy + 10}" width="54" height="7" rx="3.5" fill="{P["track"]}"/>')
            if q > 0:
                out.append(f'<rect x="{qbx}" y="{fy + 10}" width="{max(4.0, 54 * q):.1f}" height="7" rx="3.5" fill="{icol}"/>')
            out.append(f'<text x="{fc[2] - 22}" y="{fy + 18}" text-anchor="end" fill="{icol}" font-size="10" font-weight="700" class="mono">{q:.2f}</text>')
            fy += 34
        out.append(f'<text x="{fc[0] + 16}" y="{fc[3] - 12}" fill="{P["search"]}" font-size="10" font-weight="600">Bounded-weight hint (LR &lt;= 3x across all passes): OSM map matches rank candidates and never exclude zones.</text>')
    else:
        card(fc, "Decision Notes & Falsification", "")
        ny = fc[1] + 58
        if view["falsify"]:
            for item in view["falsify"][:4]:
                out.append(f'<text x="{fc[0] + 18}" y="{ny}" fill="{P["ink"]}" font-size="11">• {_esc(_trunc(item, 72))}</text>')
                ny += 22
        else:
            out.append(f'<text x="{fc[0] + 18}" y="{ny}" fill="{P["ink_sec"]}" font-size="11">No envmatch features or falsification conditions recorded on this board yet.</text>')

    # --- Footer ---
    fr = L["footer_rect"]
    out.append(f'<rect x="{fr[0]}" y="{fr[1]}" width="{fr[2] - fr[0]}" height="{fr[3] - fr[1]}" rx="8" fill="{P["card"]}" stroke="{P["border_soft"]}"/>')
    left_foot = f"Falsify: {_trunc(view['falsify'][0], 78)}" if view["falsify"] else "Discrete candidates are never averaged to a midpoint; exclusions require computed files."
    out.append(f'<text x="{fr[0] + 14}" y="{fr[1] + 19}" fill="{P["ink_sec"]}" font-size="10.5">{_esc(left_foot)}</text>')
    out.append(f'<text x="{fr[2] - 14}" y="{fr[1] + 19}" text-anchor="end" fill="{P["ink_muted"]}" font-size="10">Rendered from board.json · pure Python (no external services)</text>')

    out.append("</svg>\n")
    return "\n".join(out)


# ---------------------------------------------------------------- PNG renderer (Pillow 2x supersampled)

def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont

    candidates: list[str] = []
    if os.environ.get("GEO_FONT"):
        candidates.append(os.environ["GEO_FONT"])
    if bold:
        candidates += [
            "/usr/share/fonts/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
    else:
        candidates += [
            "/usr/share/fonts/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _hex_rgba(hx: str, alpha: int = 255) -> tuple[int, int, int, int]:
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), alpha)


def _dashed_line(draw, a: tuple[float, float], b: tuple[float, float], fill, width: int, dash: float = 10.0, gap: float = 8.0) -> None:
    dist = math.hypot(b[0] - a[0], b[1] - a[1])
    if dist < 1e-3:
        return
    ux, uy = (b[0] - a[0]) / dist, (b[1] - a[1]) / dist
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + dash)
        draw.line([(a[0] + ux * pos, a[1] + uy * pos), (a[0] + ux * end, a[1] + uy * end)], fill=fill, width=width)
        pos += dash + gap


def _dashed_polyline(draw, pts: list[tuple[float, float]], fill, width: int, dash: float = 10.0, gap: float = 6.0) -> None:
    for a, b in zip(pts, pts[1:]):
        _dashed_line(draw, a, b, fill, width, dash=dash, gap=gap)


def _dashed_circle(draw, cx: float, cy: float, r: float, outline, width: int, segments: int = 48) -> None:
    if r <= 2:
        return
    for i in range(0, segments, 2):
        a0 = 2 * math.pi * i / segments
        a1 = 2 * math.pi * (i + 1) / segments
        p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
        p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
        draw.line([p0, p1], fill=outline, width=width)


def _draw_check_icon(draw, x: float, y: float, size: float, fill, width: int) -> None:
    """Crisp vector checkmark centered near (x, y)."""
    p0 = (x - size * 0.45, y + size * 0.05)
    p1 = (x - size * 0.10, y + size * 0.40)
    p2 = (x + size * 0.50, y - size * 0.35)
    draw.line([p0, p1, p2], fill=fill, width=width, joint="curve")


def render_png(view: dict, out_path: Path, width: int = 1400, *, theme: str = "light", show_basemap: bool = True) -> None:
    """Render the reasoning diagram as a crisp 2x-supersampled anti-aliased PNG using Pillow."""
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError(
            "PNG rendering requires Pillow (`pip install pillow` or `uv run`), or use --out reasoning.svg (no dependencies)."
        ) from exc

    P, SS = _theme_tokens(theme)
    L = _plan_layout(view, width, show_basemap=show_basemap)
    S = 2
    W, H = L["W"], L["H"]
    img = Image.new("RGB", (W * S, H * S), _hex_rgba(P["bg"])[:3])
    d = ImageDraw.Draw(img, "RGBA")

    def f(sz: float, bold: bool = False):
        return _load_font(max(10, int(round(sz * S))), bold=bold)

    def sx(v: float) -> float:
        return v * S

    def rrect(box: tuple[float, float, float, float], rad: float, fill=None, outline=None, w: float = 1.0) -> None:
        d.rounded_rectangle(
            [sx(box[0]), sx(box[1]), sx(box[2]), sx(box[3])],
            radius=sx(rad), fill=fill, outline=outline, width=max(1, int(round(w * S))),
        )

    def txt(x: float, y: float, s: str, sz: float, fill, bold: bool = False, anchor: str = "la") -> None:
        d.text((sx(x), sx(y)), str(s), font=f(sz, bold), fill=fill, anchor=anchor)

    # Header bar
    d.rectangle([0, 0, sx(W), sx(L["header_h"])], fill=_hex_rgba(P["header_bg"]))
    txt(28, 17, "ORBIS TERRAE · GEOLOCATION REASONING", 11, _hex_rgba(P["header_kicker"]), bold=True)
    txt(28, 35, _trunc(view["title"], 58), 21, _hex_rgba(P["header_title"]), bold=True)
    sub_bits = []
    if view["photo"]:
        sub_bits.append(f"Photo: {Path(view['photo']).name}")
    if view["frontier_level"]:
        sub_bits.append(f"Frontier: {view['frontier_level']}")
    if view["country"]:
        sub_bits.append(f"Country: {view['country']}")
    sub_bits.append(f"Candidates: {len(view['candidates'])}")
    txt(28, 63, " · ".join(sub_bits), 11.5, _hex_rgba(P["header_sub"]))

    chosen = view.get("chosen")
    if chosen:
        bw = 370
        bx = W - bw - 24
        rrect((bx, 15, bx + bw, 71), 10, fill=_hex_rgba(P["winner_bg"]), outline=_hex_rgba(P["winner_border"]), w=1.5)
        txt(bx + 14, 23, "CHOSEN CANDIDATE (#1)", 10, _hex_rgba(P["winner_kicker"]), bold=True)
        txt(bx + 14, 41, _trunc(chosen["name"], 28), 15.5, _hex_rgba("#FFFFFF"), bold=True)
        txt(bx + bw - 14, 24, f"{chosen['share']:.0%}", 21, _hex_rgba(P["winner_pct"]), bold=True, anchor="ra")
        txt(bx + bw - 14, 52, f"{chosen['n_verified']} verified / {chosen['n_ev']} ev.", 10, _hex_rgba(P["winner_sub"]), anchor="ra")

    def card(r: tuple[float, float, float, float], title: str, right_tag: str = "") -> None:
        rrect(r, 12, fill=_hex_rgba(P["card"]), outline=_hex_rgba(P["border"]), w=1.0)
        txt(r[0] + 16, r[1] + 14, title, 13.5, _hex_rgba(P["ink"]), bold=True)
        if right_tag:
            txt(r[2] - 16, r[1] + 16, right_tag, 10.5, _hex_rgba(P["ink_sec"]), anchor="ra")
        d.line([(sx(r[0] + 14), sx(r[1] + 38)), (sx(r[2] - 14), sx(r[1] + 38))], fill=_hex_rgba(P["border_soft"]), width=S)

    # --- Card A: Schematic Map ---
    ml = L["map_layout"]
    has_vec = bool(ml.get("basemap"))
    map_sub = "Vector OSM schematic (pure Python)" if has_vec else "Code-only schematic (no external map tiles)"
    card(L["map_card"], "Schematic Map — Chosen vs. Discarded Candidates", map_sub)
    mp = L["map_plot"]
    mx0, my0, mx1, my1 = mp
    mw, mh = int(round((mx1 - mx0) * S)), int(round((my1 - my0) * S))
    map_img = Image.new("RGB", (mw, mh), _hex_rgba(P["map_bg"])[:3])
    md = ImageDraw.Draw(map_img, "RGBA")

    def msx(v: float) -> float:
        return (v - mx0) * S

    def msy(v: float) -> float:
        return (v - my0) * S

    if ml["has_geo"]:
        for gx, glbl in ml["grid_x"]:
            _dashed_line(md, (msx(gx), 0), (msx(gx), mh), _hex_rgba(P["map_grid"]), S, 6, 8)
            md.text((msx(gx) + 4 * S, mh - 14 * S), glbl, font=f(9.5), fill=_hex_rgba(P["ink_muted"]))
        for gy, glbl in ml["grid_y"]:
            _dashed_line(md, (0, msy(gy)), (mw, msy(gy)), _hex_rgba(P["map_grid"]), S, 6, 8)
            md.text((6 * S, msy(gy) - 13 * S), glbl, font=f(9.5), fill=_hex_rgba(P["ink_muted"]))

        # Pure-Python vector basemap from envmatch.json
        bm = ml.get("basemap") or {}
        for pl in bm.get("water") or []:
            md.line([(msx(x), msy(y)) for x, y in pl], fill=_hex_rgba(P["water"], 145), width=max(3, int(3.2 * S)), joint="curve")
        for pl in bm.get("coastline") or []:
            md.line([(msx(x), msy(y)) for x, y in pl], fill=_hex_rgba(P["coast"], 185), width=max(3, int(2.6 * S)), joint="curve")
        for pl in bm.get("roads_minor") or []:
            md.line([(msx(x), msy(y)) for x, y in pl], fill=_hex_rgba(P["road_minor"], 175), width=max(1, S), joint="curve")
        for pl in bm.get("roads_major") or []:
            md.line([(msx(x), msy(y)) for x, y in pl], fill=_hex_rgba(P["road_major"], 195), width=max(2, int(2.0 * S)), joint="curve")
        for pl in bm.get("railways") or []:
            _dashed_polyline(md, [(msx(x), msy(y)) for x, y in pl], _hex_rgba(P["rail"], 180), max(2, int(1.5 * S)), dash=10, gap=6)
        for pl in bm.get("roundabouts") or []:
            md.line([(msx(x), msy(y)) for x, y in pl], fill=_hex_rgba(P["sun"], 195), width=max(2, int(2.0 * S)), joint="curve")

        if ml["circle_px"]:
            scx, scy, sr, _ = ml["circle_px"]
            ccx, ccy, cr = msx(scx), msy(scy), sr * S
            md.ellipse([ccx - cr, ccy - cr, ccx + cr, ccy + cr], fill=_hex_rgba(P["search"], 16))
            _dashed_circle(md, ccx, ccy, cr, _hex_rgba(P["search"], 210), max(2, int(1.6 * S)), segments=64)
            md.ellipse([ccx - 3 * S, ccy - 3 * S, ccx + 3 * S, ccy + 3 * S], fill=_hex_rgba(P["search"]))

        for m in ml["markers"]:
            if not m["bbox_px"]:
                continue
            bx0, by0, bx1, by1 = m["bbox_px"]
            col = P["chosen"] if m["role"] == "chosen" else (P["excluded"] if m["role"] == "excluded" else P["alt"])
            md.rectangle([msx(bx0), msy(by0), msx(bx1), msy(by1)], fill=_hex_rgba(col, 24), outline=_hex_rgba(col, 140), width=max(1, int(1.2 * S)))

        # Matched feature anchor pins
        chosen_m = next((m for m in ml["markers"] if m["role"] == "chosen"), None)
        if chosen_m and bm.get("pins"):
            cpx, cpy = msx(chosen_m["px"]), msy(chosen_m["py"])
            for pin in bm["pins"]:
                ppx, ppy = msx(pin["px"]), msy(pin["py"])
                if math.hypot(ppx - cpx, ppy - cpy) < 10.0:
                    continue
                _dashed_line(md, (cpx, cpy), (ppx, ppy), _hex_rgba(P["pin"], 115), max(1, S), 4, 4)
                pr = 4.5 * S
                md.polygon([(ppx, ppy - pr), (ppx + pr, ppy), (ppx, ppy + pr), (ppx - pr, ppy)],
                           fill=_hex_rgba(P["pin"]), outline=_hex_rgba(P["chrome_bg"]))

        sun = view.get("sun")
        if sun and chosen_m:
            cpx, cpy = msx(chosen_m["px"]), msy(chosen_m["py"])
            s_rad = math.radians(float(sun["sun_azimuth"]))
            sh_rad = math.radians(float(sun["shadow_bearing"]))
            ray = 56.0 * S
            sx_e, sy_e = cpx + ray * math.sin(s_rad), cpy - ray * math.cos(s_rad)
            sh_e_x, sh_e_y = cpx + ray * 0.85 * math.sin(sh_rad), cpy - ray * 0.85 * math.cos(sh_rad)
            _dashed_line(md, (cpx, cpy), (sx_e, sy_e), _hex_rgba(P["sun"]), max(2, int(2.2 * S)), 8, 6)
            md.ellipse([sx_e - 5.5 * S, sy_e - 5.5 * S, sx_e + 5.5 * S, sy_e + 5.5 * S], fill=_hex_rgba(P["sun"]), outline=_hex_rgba("#FFFFFF"), width=S)
            md.line([(cpx, cpy), (sh_e_x, sh_e_y)], fill=_hex_rgba(P["shadow"], 200), width=max(3, int(3.2 * S)))

        for m in ml["markers"]:
            px, py = msx(m["px"]), msy(m["py"])
            if m["role"] == "excluded":
                r = 8 * S
                md.ellipse([px - r, py - r, px + r, py + r], fill=_hex_rgba(P["excluded_bg"]), outline=_hex_rgba(P["excluded"]), width=max(2, int(1.6 * S)))
                md.line([(px - 4 * S, py - 4 * S), (px + 4 * S, py + 4 * S)], fill=_hex_rgba(P["excluded"]), width=2 * S)
                md.line([(px + 4 * S, py - 4 * S), (px - 4 * S, py + 4 * S)], fill=_hex_rgba(P["excluded"]), width=2 * S)
            elif m["role"] == "alt":
                r = (6.5 + 5.5 * math.sqrt(max(0.0, m["share"]))) * S
                md.ellipse([px - r, py - r, px + r, py + r], fill=_hex_rgba(P["alt"], 220), outline=_hex_rgba(P["chrome_bg"]), width=2 * S)
            else:
                r1, r2, r3 = 18 * S, 9 * S, 3 * S
                md.ellipse([px - r1, py - r1, px + r1, py + r1], fill=_hex_rgba(P["chosen"], 45), outline=_hex_rgba(P["chosen"]), width=max(2, int(1.5 * S)))
                md.ellipse([px - r2, py - r2, px + r2, py + r2], fill=_hex_rgba(P["chosen"]), outline=_hex_rgba("#FFFFFF"), width=max(3, int(2.5 * S)))
                md.ellipse([px - r3, py - r3, px + r3, py + r3], fill=_hex_rgba("#FFFFFF"))

        for m in ml["markers"]:
            bx0, by0, bx1, by1 = m["label_box"]
            ex, ey = _nearest_box_edge(m["px"], m["py"], m["label_box"])
            if m["role"] == "chosen":
                fill, stroke, tcol, bold = P["chosen_pill"], P["chosen_pill_border"], P["chosen_pill_ink"], True
            elif m["role"] == "excluded":
                fill, stroke, tcol, bold = P["excluded_pill"], P["excluded_pill_border"], P["excluded_pill_ink"], True
            else:
                fill, stroke, tcol, bold = P["alt_pill"], P["alt_pill_border"], P["alt_pill_ink"], True
            md.line([(msx(m["px"]), msy(m["py"])), (msx(ex), msy(ey))], fill=_hex_rgba(stroke, 215), width=max(2, int(1.2 * S)))
            md.rounded_rectangle([msx(bx0), msy(by0), msx(bx1), msy(by1)], radius=5 * S, fill=_hex_rgba(fill), outline=_hex_rgba(stroke), width=S)
            md.text((msx(bx0) + 7 * S, msy(by0) + 4 * S), m["label"], font=f(10.2, bold), fill=_hex_rgba(tcol))

        # North arrow
        nx, ny = mw - 26 * S, 28 * S
        md.ellipse([nx - 16 * S, ny - 16 * S, nx + 16 * S, ny + 16 * S], fill=_hex_rgba(P["chrome_bg"], 235), outline=_hex_rgba(P["border"]), width=S)
        md.polygon([(nx, ny - 11 * S), (nx - 5 * S, ny + 3 * S), (nx, ny), (nx + 5 * S, ny + 3 * S)], fill=_hex_rgba(P["ink"]))
        md.text((nx, ny + 8 * S), "N", font=f(8.5, True), fill=_hex_rgba(P["ink"]), anchor="mm")

        # True-scale metric bar
        sx0, sy0 = 14 * S, mh - 18 * S
        spx = ml["scale_px"] * S
        md.rounded_rectangle([sx0 - 6 * S, sy0 - 16 * S, sx0 + spx + 10 * S, sy0 + 8 * S], radius=4 * S, fill=_hex_rgba(P["chrome_bg"], 232), outline=_hex_rgba(P["border_soft"]), width=S)
        md.line([(sx0, sy0), (sx0 + spx, sy0)], fill=_hex_rgba(P["ink"]), width=max(3, int(2.5 * S)))
        md.line([(sx0, sy0 - 4 * S), (sx0, sy0 + 2 * S)], fill=_hex_rgba(P["ink"]), width=2 * S)
        md.line([(sx0 + spx, sy0 - 4 * S), (sx0 + spx, sy0 + 2 * S)], fill=_hex_rgba(P["ink"]), width=2 * S)
        md.text((sx0 + spx / 2, sy0 - 9 * S), _fmt_dist(ml["scale_m"]), font=f(9.5, True), fill=_hex_rgba(P["ink"]), anchor="mm")
        if ml["circle_px"]:
            rlbl = f"envmatch r={_fmt_dist(ml['circle_px'][3])}"
            rlw = (len(rlbl) * 5.8 + 16) * S
            md.rounded_rectangle([mw - rlw - 10 * S, mh - 30 * S, mw - 10 * S, mh - 10 * S], radius=4 * S, fill=_hex_rgba(P["chrome_bg"], 235), outline=_hex_rgba(P["search"], 150), width=S)
            md.text((mw - rlw / 2 - 10 * S, mh - 20 * S), rlbl, font=f(9.6, True), fill=_hex_rgba(P["search"]), anchor="mm")

        # Legend
        lx, ly = 10 * S, 10 * S
        leg_w = (290 if ml["circle_px"] else 210) * S
        md.rounded_rectangle([lx, ly, lx + leg_w, ly + 24 * S], radius=5 * S, fill=_hex_rgba(P["chrome_bg"], 238), outline=_hex_rgba(P["border_soft"]), width=S)
        md.ellipse([lx + 8 * S, ly + 8 * S, lx + 17 * S, ly + 17 * S], fill=_hex_rgba(P["chosen"]))
        md.text((lx + 21 * S, ly + 6 * S), "Chosen", font=f(10, True), fill=_hex_rgba(P["ink"]))
        md.ellipse([lx + 68 * S, ly + 8 * S, lx + 77 * S, ly + 17 * S], fill=_hex_rgba(P["alt"]))
        md.text((lx + 81 * S, ly + 6 * S), "Open", font=f(10), fill=_hex_rgba(P["ink"]))
        md.line([(lx + 121 * S, ly + 8.5 * S), (lx + 129 * S, ly + 16.5 * S)], fill=_hex_rgba(P["excluded"]), width=2 * S)
        md.line([(lx + 129 * S, ly + 8.5 * S), (lx + 121 * S, ly + 16.5 * S)], fill=_hex_rgba(P["excluded"]), width=2 * S)
        md.text((lx + 135 * S, ly + 6 * S), "Excluded", font=f(10), fill=_hex_rgba(P["ink"]))
        if ml["circle_px"]:
            _dashed_circle(md, lx + 196 * S, ly + 12 * S, 4.5 * S, _hex_rgba(P["search"]), max(2, S), segments=12)
            md.text((lx + 205 * S, ly + 6 * S), "Search radius", font=f(10), fill=_hex_rgba(P["ink"]))
    else:
        cx, cy = mw / 2.0, mh / 2.0
        md.text((cx, 22 * S), "No candidate coordinates on board yet — showing relative candidate shares", font=f(11), fill=_hex_rgba(P["ink_sec"]), anchor="mm")
        for i, r in enumerate(view["candidates"][:8]):
            angle = (2 * math.pi * i) / max(1, min(8, len(view["candidates"]))) - math.pi / 2
            orb = 0 if r["role"] == "chosen" else 125 * S
            px, py = cx + orb * math.cos(angle), cy + 12 * S + orb * math.sin(angle)
            br = (34 if r["role"] == "chosen" else (22 if not r["excluded"] else 18)) * S
            col = P["chosen"] if r["role"] == "chosen" else (P["excluded"] if r["excluded"] else P["alt"])
            md.ellipse([px - br, py - br, px + br, py + br], fill=_hex_rgba(col, 40), outline=_hex_rgba(col), width=2 * S)
            md.text((px, py - 5 * S), _trunc(r["name"], 14), font=f(10.5, True), fill=_hex_rgba(P["ink"]), anchor="mm")
            md.text((px, py + 10 * S), "excluded" if r["excluded"] else f"{r['share']:.0%}", font=f(10), fill=_hex_rgba(col), anchor="mm")

    img.paste(map_img, (int(round(mx0 * S)), int(round(my0 * S))))
    rrect(mp, 8, fill=None, outline=_hex_rgba(P["border_soft"]), w=1.0)

    # --- Card B1: Candidate Ranking ---
    rc = L["rank_card"]
    card(rc, "Candidate Posterior Ranking", f"{len(view['candidates'])} at {view['frontier_level'] or 'board'}")
    ry = rc[1] + 52
    bar_x = rc[0] + 16
    bar_w = (rc[2] - rc[0]) - 32
    for r in view["candidates"][:7]:
        if ry + 28 > rc[3] - 8:
            break
        col = P["chosen"] if r["role"] == "chosen" else (P["excluded"] if r["excluded"] else P["alt"])
        bg = P["chosen_bg"] if r["role"] == "chosen" else (P["excluded_bg"] if r["excluded"] else P["row_alt"])
        rrect((bar_x, ry, bar_x + bar_w, ry + 26), 5, fill=_hex_rgba(bg))
        if not r["excluded"] and r["share"] > 0:
            fw = max(6.0, bar_w * r["share"])
            rrect((bar_x, ry, bar_x + fw, ry + 26), 5, fill=_hex_rgba(col, 60))
        # Crisp vector role marker on left
        ix, iy = sx(bar_x + 12), sx(ry + 13)
        if r["role"] == "chosen":
            d.ellipse([ix - 4 * S, iy - 4 * S, ix + 4 * S, iy + 4 * S], fill=_hex_rgba(col))
        elif r["excluded"]:
            d.line([(ix - 3.5 * S, iy - 3.5 * S), (ix + 3.5 * S, iy + 3.5 * S)], fill=_hex_rgba(col), width=2 * S)
            d.line([(ix + 3.5 * S, iy - 3.5 * S), (ix - 3.5 * S, iy + 3.5 * S)], fill=_hex_rgba(col), width=2 * S)
        else:
            d.ellipse([ix - 3 * S, iy - 3 * S, ix + 3 * S, iy + 3 * S], fill=_hex_rgba(col, 190))

        disp_name = re.sub(r"^#\d+\s+", "", r["name"]) if r["role"] == "chosen" else r["name"]
        right_lbl = (
            f"EXCLUDED ({r['excluded_clue']})" if (r["excluded"] and r.get("excluded_clue"))
            else ("EXCLUDED" if r["excluded"] else f"{r['share']:.0%}")
        )
        max_chars = max(12, int((bar_w - max(88, len(right_lbl) * 6.5 + 26)) / 6.3))
        txt(bar_x + 22, ry + 6, _trunc(disp_name, max_chars), 10.6, _hex_rgba(P["ink"]), bold=(r["role"] == "chosen"))
        txt(bar_x + bar_w - 8, ry + 6, right_lbl, 10.2, _hex_rgba(col), bold=True, anchor="ra")
        ry += 32

    # --- Card B2: Sun & Shadow Geometry ---
    if L["sun_card"] and view.get("sun"):
        sc = L["sun_card"]
        sun = view["sun"]
        card(sc, "Sun & Shadow Geometry", sun.get("clue_id", ""))
        has_elev = sun.get("sun_elevation") is not None and float(sun["sun_elevation"]) > 0.5
        sc_w = sc[2] - sc[0]
        cx = sx(sc[0] + (sc_w * 0.34 if has_elev else sc_w * 0.50))
        cy = sx(sc[1] + 118)
        rad = sx(48.0 if has_elev else 54.0)

        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=_hex_rgba(P["sun_bg"], 150), outline=_hex_rgba(P["border"]), width=max(2, int(1.3 * S)))
        _dashed_circle(d, cx, cy, rad * 0.5, _hex_rgba(P["border_soft"]), S, segments=32)
        for deg in (45, 135, 225, 315):
            ar = math.radians(deg)
            d.line([(cx + (rad - 3 * S) * math.sin(ar), cy - (rad - 3 * S) * math.cos(ar)),
                    (cx + rad * math.sin(ar), cy - rad * math.cos(ar))], fill=_hex_rgba(P["ink_muted"]), width=S)
        for deg, lbl in ((0, "N"), (90, "E"), (180, "S"), (270, "W")):
            ar = math.radians(deg)
            tx, ty = cx + (rad + 11 * S) * math.sin(ar), cy - (rad + 11 * S) * math.cos(ar)
            d.text((tx, ty), lbl, font=f(10, True), fill=_hex_rgba(P["ink_sec"]), anchor="mm")
            d.line([(cx + (rad - 5 * S) * math.sin(ar), cy - (rad - 5 * S) * math.cos(ar)),
                    (cx + rad * math.sin(ar), cy - rad * math.cos(ar))], fill=_hex_rgba(P["ink_muted"]), width=S)

        az = float(sun["sun_azimuth"])
        sh_b = float(sun["shadow_bearing"])
        ratio = float(sun.get("shadow_ratio") or 1.0)
        sh_len = min(rad * 0.88, max(18.0 * S, rad * 0.48 * min(2.0, ratio)))

        s_rad = math.radians(az)
        spx_s, spy_s = cx + rad * 0.84 * math.sin(s_rad), cy - rad * 0.84 * math.cos(s_rad)
        _dashed_line(d, (spx_s, spy_s), (cx, cy), _hex_rgba(P["sun"]), max(3, int(2.4 * S)), 8, 6)
        d.ellipse([spx_s - 7.5 * S, spy_s - 7.5 * S, spx_s + 7.5 * S, spy_s + 7.5 * S], fill=_hex_rgba(P["sun"]), outline=_hex_rgba("#FFFFFF"), width=2 * S)
        _dashed_circle(d, spx_s, spy_s, 11 * S, _hex_rgba(P["sun"], 150), max(2, S), segments=16)

        sh_rad = math.radians(sh_b)
        shx, shy = cx + sh_len * math.sin(sh_rad), cy - sh_len * math.cos(sh_rad)
        d.line([(cx, cy), (shx, shy)], fill=_hex_rgba(P["shadow"]), width=max(5, int(4.5 * S)))
        a1, a2 = sh_rad + math.radians(150), sh_rad - math.radians(150)
        d.polygon([(shx, shy), (shx + 8.5 * S * math.sin(a1), shy - 8.5 * S * math.cos(a1)),
                   (shx + 8.5 * S * math.sin(a2), shy - 8.5 * S * math.cos(a2))], fill=_hex_rgba(P["shadow"]))
        d.ellipse([cx - 3.2 * S, cy - 3.2 * S, cx + 3.2 * S, cy + 3.2 * S], fill=_hex_rgba(P["card"]), outline=_hex_rgba(P["ink"]), width=2 * S)

        if has_elev:
            el_deg = max(2.0, min(88.0, float(sun["sun_elevation"])))
            gx0 = sc[0] + sc_w * 0.59
            gx1 = sc[2] - 14
            gy_base = sc[1] + 152
            gnomon_x = gx0 + 26
            gnomon_h = 46.0
            sh_px = min((gx1 - gnomon_x) - 6, max(12.0, gnomon_h * min(2.4, ratio)))
            ray_dx = -gnomon_h / math.tan(math.radians(el_deg))
            ray_scale = min(1.0, 26.0 / max(1.0, abs(ray_dx)))
            sun_x = gnomon_x + ray_dx * ray_scale
            sun_y = (gy_base - gnomon_h) - gnomon_h * ray_scale * 0.45
            txt((gx0 + gx1) / 2, sc[1] + 55, "ELEVATION PROFILE", 8.8, _hex_rgba(P["ink_sec"]), bold=True, anchor="ma")
            d.line([(sx(gx0), sx(gy_base)), (sx(gx1), sx(gy_base))], fill=_hex_rgba(P["border"]), width=max(2, int(1.4 * S)))
            d.line([(sx(gnomon_x), sx(gy_base)), (sx(gnomon_x + sh_px), sx(gy_base))], fill=_hex_rgba(P["shadow"]), width=max(5, 5 * S))
            d.line([(sx(gnomon_x), sx(gy_base)), (sx(gnomon_x), sx(gy_base - gnomon_h))], fill=_hex_rgba(P["ink"]), width=max(3, int(2.6 * S)))
            _dashed_line(d, (sx(sun_x), sx(sun_y)), (sx(gnomon_x + sh_px), sx(gy_base)), _hex_rgba(P["sun"]), max(2, int(1.8 * S)), 6, 4)
            d.ellipse([sx(sun_x - 5.5), sx(sun_y - 5.5), sx(sun_x + 5.5), sx(sun_y + 5.5)], fill=_hex_rgba(P["sun"]), outline=_hex_rgba("#FFFFFF"), width=S)
            txt(gnomon_x - 6, gy_base - gnomon_h / 2 - 4, "1m", 8.5, _hex_rgba(P["ink_muted"]), anchor="ra")
            txt(gnomon_x + sh_px / 2, gy_base + 7, f"{ratio:.2f}m", 8.8, _hex_rgba(P["shadow"]), bold=True, anchor="ma")
            txt(gx1 - 2, gy_base - 52, f"{el_deg:.1f}°", 9.2, _hex_rgba(P["sun"]), bold=True, anchor="ra")

        ty = sc[1] + 196
        el_str = f"{float(sun['sun_elevation']):.1f}°" if sun.get("sun_elevation") is not None else "n/a"
        rat_str = f"{float(sun['shadow_ratio']):.2f}×" if sun.get("shadow_ratio") is not None else "n/a"
        d.ellipse([sx(sc[0] + 16), sx(ty + 2), sx(sc[0] + 25), sx(ty + 11)], fill=_hex_rgba(P["sun"]))
        txt(sc[0] + 30, ty, "Sun:", 10.4, _hex_rgba(P["sun"]), bold=True)
        txt(sc[0] + 68, ty, f"az {az:.1f}° · elev {el_str}", 10.4, _hex_rgba(P["ink"]))
        d.line([(sx(sc[0] + 16), sx(ty + 25)), (sx(sc[0] + 25), sx(ty + 25))], fill=_hex_rgba(P["shadow"]), width=3 * S)
        txt(sc[0] + 30, ty + 18, "Shadow:", 10.4, _hex_rgba(P["shadow"]), bold=True)
        txt(sc[0] + 88, ty + 18, f"to {sh_b:.1f}° · ratio {rat_str}", 10.4, _hex_rgba(P["ink"]))
        if sun.get("utc"):
            txt(sc[0] + 16, ty + 37, f"UTC: {str(sun['utc'])[:19]}", 9.4, _hex_rgba(P["ink_muted"]))

    # --- Card C: Clues Used ---
    cc = L["clues_card"]
    used_n = sum(1 for c in view["clues"] if c["used"])
    card(cc, "Clues Used — Weight & Strength Color", f"{used_n}/{len(view['clues'])} used")
    lx, ly = cc[0] + 16, cc[1] + 44
    for skey in ("computed", "read", "observed", "envmatch", "inferred"):
        st = SS[skey]
        pw = len(st["label"]) * 5.7 + 16
        if lx + pw > cc[2] - 10:
            break
        rrect((lx, ly, lx + pw, ly + 17), 4, fill=_hex_rgba(st["bg"]), outline=_hex_rgba(st["color"], 115), w=1.0)
        d.ellipse([sx(lx + 4), sx(ly + 5.5), sx(lx + 10), sx(ly + 11.5)], fill=_hex_rgba(st["color"]))
        txt(lx + 13, ly + 3, st["label"], 9.2, _hex_rgba(st["color"]), bold=True)
        lx += pw + 6

    cy_row = cc[1] + 74
    row_w = (cc[2] - cc[0]) - 32
    bar_col_w = 144
    for cl in L["clues_shown"]:
        st = SS[cl["strength_key"]]
        alpha = 255 if cl["used"] else 135
        rrect((cc[0] + 16, cy_row, cc[0] + 16 + row_w, cy_row + 46), 7, fill=_hex_rgba(P["row_bg"]), outline=_hex_rgba(P["border_soft"]), w=1.0)
        rrect((cc[0] + 16, cy_row, cc[0] + 21, cy_row + 46), 2.5, fill=_hex_rgba(st["color"], alpha))
        rrect((cc[0] + 28, cy_row + 7, cc[0] + 60, cy_row + 24), 4, fill=_hex_rgba(st["bg"], alpha))
        txt(cc[0] + 44, cy_row + 15.5, cl["id"], 10.2, _hex_rgba(st["color"], alpha), bold=True, anchor="mm")
        kpill = f"{cl['status']} · {cl['kind']}" if cl["strength_key"] != "envmatch" else "envmatch · cap 3×"
        txt(cc[0] + 66, cy_row + 9, kpill, 9.8, _hex_rgba(st["color"], alpha), bold=True)
        txt_max = max(24, int((row_w - bar_col_w - 30) / 6.1))
        txt(cc[0] + 28, cy_row + 27, _trunc(cl["text"], txt_max), 10.8, _hex_rgba(P["ink"], alpha))

        bx = cc[2] - 16 - bar_col_w
        if cl["excluded_names"]:
            rrect((bx + 18, cy_row + 8, bx + bar_col_w - 8, cy_row + 26), 4, fill=_hex_rgba(P["excluded_bg"]), outline=_hex_rgba(P["excluded"]), w=1.0)
            txt(bx + 18 + (bar_col_w - 26) / 2, cy_row + 17, f"EXCLUDES ({len(cl['excluded_names'])})", 9.6, _hex_rgba(P["excluded"]), bold=True, anchor="mm")
            txt(bx + bar_col_w - 8, cy_row + 30, _trunc(", ".join(cl["excluded_names"]), 21), 9.2, _hex_rgba(P["ink_sec"]), anchor="ra")
        elif cl["lr"] is not None:
            lr = float(cl["lr"])
            is_for = lr >= 1.0
            bcol = st["color"] if is_for else P["against"]
            frac = _lr_bar_fraction(lr)
            track_w = bar_col_w - 22
            lbl_lr = f"{'×' if is_for else '÷'}{lr if is_for else 1.0 / max(lr, 1e-6):.2g} {'for' if is_for else 'against'}"
            txt(bx + bar_col_w - 8, cy_row + 6, lbl_lr, 10.5, _hex_rgba(bcol, alpha), bold=True, anchor="ra")
            rrect((bx + 14, cy_row + 22, bx + 14 + track_w, cy_row + 29), 3.5, fill=_hex_rgba(P["track"]))
            rrect((bx + 14, cy_row + 22, bx + 14 + max(6.0, track_w * frac), cy_row + 29), 3.5, fill=_hex_rgba(bcol, alpha))
            if cl["target"]:
                extra_n = f" (+{cl['n_targets'] - 1})" if cl.get("n_targets", 0) > 1 else ""
                txt(bx + bar_col_w - 8, cy_row + 32, f"on {_trunc(cl['target'], 15) + extra_n}", 9.2, _hex_rgba(P["ink_sec"], alpha), anchor="ra")
        else:
            txt(bx + bar_col_w - 8, cy_row + 17, "unused", 10, _hex_rgba(P["ink_muted"]), anchor="ra")
        cy_row += 54

    # --- Card D: Matched Map Features ---
    fc = L["feats_card"]
    env = view.get("envmatch") or {}
    chosen_env = env.get("chosen") or {}
    amb = env.get("ambiguity") or {}
    feats = L["all_feats"]
    if feats:
        mc = chosen_env.get("matched_count", sum(1 for f in feats if f.get("matched")))
        tc = chosen_env.get("total_features", len(feats))
        sc_val = float(chosen_env.get("score", 0.0))
        amb_txt = f" · {amb['level']} ambiguity" if amb.get("level") and amb["level"] != "none" else ""
        card(fc, "Matched Visual Map Features (envmatch)", f"{mc}/{tc} matched · score {sc_val:.2f}{amb_txt}")
        fy = fc[1] + 52
        fw = (fc[2] - fc[0]) - 32
        for ft in feats:
            ok = bool(ft.get("matched"))
            q = float(ft.get("quality", 0.0))
            bg = P["feat_ok_bg"] if ok else P["row_bg"]
            bd = P["feat_ok_border"] if ok else P["border_soft"]
            icol = P["search"] if ok else P["ink_muted"]
            rrect((fc[0] + 16, fy, fc[0] + 16 + fw, fy + 28), 6, fill=_hex_rgba(bg), outline=_hex_rgba(bd), w=1.0)
            # Crisp vector check or empty circle icon
            ix, iy = sx(fc[0] + 30), sx(fy + 14)
            if ok:
                _draw_check_icon(d, ix, iy, 10 * S, _hex_rgba(icol), max(2, int(2.2 * S)))
            else:
                d.ellipse([ix - 4.5 * S, iy - 4.5 * S, ix + 4.5 * S, iy + 4.5 * S], outline=_hex_rgba(icol), width=max(2, int(1.5 * S)))
            txt(fc[0] + 46, fy + 7, _trunc(ft.get("feature", ""), 21), 10.4, _hex_rgba(P["ink"]), bold=True)
            det = ft.get("detail") or ("no match nearby" if not ok else "")
            txt(fc[0] + 204, fy + 7, _trunc(det, 43), 10.0, _hex_rgba(P["ink_sec"]))
            qbx = fc[2] - 96
            rrect((qbx, fy + 10, qbx + 54, fy + 17), 3.5, fill=_hex_rgba(P["track"]))
            if q > 0:
                rrect((qbx, fy + 10, qbx + max(4.0, 54 * q), fy + 17), 3.5, fill=_hex_rgba(icol))
            txt(fc[2] - 20, fy + 7, f"{q:.2f}", 9.8, _hex_rgba(icol), bold=True, anchor="ra")
            fy += 34
        txt(fc[0] + 16, fc[3] - 22, "Bounded-weight hint (LR <= 3x across all passes): OSM map matches rank candidates and never exclude zones.", 9.6, _hex_rgba(P["search"]), bold=True)
    else:
        card(fc, "Decision Notes & Falsification", "")
        ny = fc[1] + 52
        if view["falsify"]:
            for item in view["falsify"][:4]:
                txt(fc[0] + 18, ny, f"• {_trunc(item, 72)}", 10.8, _hex_rgba(P["ink"]))
                ny += 22
        else:
            txt(fc[0] + 18, ny, "No envmatch features or falsification conditions recorded on this board yet.", 10.8, _hex_rgba(P["ink_sec"]))

    # --- Footer ---
    fr = L["footer_rect"]
    rrect(fr, 8, fill=_hex_rgba(P["card"]), outline=_hex_rgba(P["border_soft"]), w=1.0)
    left_foot = f"Falsify: {_trunc(view['falsify'][0], 78)}" if view["falsify"] else "Discrete candidates are never averaged to a midpoint; exclusions require computed files."
    txt(fr[0] + 14, fr[1] + 9, left_foot, 10, _hex_rgba(P["ink_sec"]))
    txt(fr[2] - 14, fr[1] + 9, "Rendered from board.json · pure Python (no external services)", 9.6, _hex_rgba(P["ink_muted"]), anchor="ra")

    final = img.resize((W, H), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_path, format="PNG", optimize=True)


# ---------------------------------------------------------------- public entrypoint & CLI

def render_board(
    b: dict,
    out_path: Path,
    *,
    board_dir: Path | None = None,
    prior_by: str = "none",
    title: str | None = None,
    width: int = 1400,
    fmt: str | None = None,
    sun_override: dict | None = None,
    theme: str = "light",
    show_basemap: bool = True,
) -> Path:
    """Render board dictionary to SVG or PNG and return the written path."""
    out = Path(out_path)
    chosen_fmt = (fmt or out.suffix.lstrip(".") or "svg").lower()
    if chosen_fmt not in ("svg", "png"):
        raise ValueError(f"Unsupported output format {chosen_fmt!r}: use .svg or .png")

    view = extract_board_view(b, board_dir=board_dir, prior_by=prior_by, title=title, sun_override=sun_override)
    out.parent.mkdir(parents=True, exist_ok=True)
    if chosen_fmt == "svg":
        out.write_text(render_svg(view, width=width, theme=theme, show_basemap=show_basemap), encoding="utf-8")
    else:
        render_png(view, out, width=width, theme=theme, show_basemap=show_basemap)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board", type=Path, default=Path("board.json"), help="path to board.json")
    ap.add_argument("--out", type=Path, required=True, help="output path (.svg or .png)")
    ap.add_argument("--format", choices=["svg", "png"], help="force format (inferred from --out suffix if omitted)")
    ap.add_argument("--title", help="optional custom title")
    ap.add_argument("--prior-by", choices=["none", "area"], default="none")
    ap.add_argument("--width", type=int, default=1400, help="image width in pixels (default 1400)")
    ap.add_argument("--theme", choices=["light", "dark"], default="light", help="color theme (default light)")
    ap.add_argument("--no-basemap", action="store_true", help="omit OSM schematic vector basemap overlay")
    ap.add_argument("--sun-az", type=float, help="override sun azimuth in degrees")
    ap.add_argument("--sun-elev", type=float, help="override sun elevation in degrees")
    ap.add_argument("--shadow-bearing", type=float, help="override shadow bearing in degrees")
    ap.add_argument("--shadow-ratio", type=float, help="override shadow-to-height ratio")
    args = ap.parse_args()

    if not args.board.exists():
        sys.exit(f"No {args.board}: pass --board <path> pointing to a board.json")
    b = json.loads(args.board.read_text(encoding="utf-8"))
    sun_override = None
    if args.sun_az is not None or args.shadow_bearing is not None:
        sun_override = {
            k: v for k, v in {
                "sun_azimuth": args.sun_az,
                "sun_elevation": args.sun_elev,
                "shadow_bearing": args.shadow_bearing,
                "shadow_ratio": args.shadow_ratio,
            }.items() if v is not None
        }
    try:
        path = render_board(
            b, args.out, board_dir=args.board.parent, prior_by=args.prior_by,
            title=args.title, width=args.width, fmt=args.format,
            sun_override=sun_override, theme=args.theme, show_basemap=not args.no_basemap,
        )
    except (ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
    print(path)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
