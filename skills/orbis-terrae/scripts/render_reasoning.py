#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Pure-Python reasoning diagram generator for Orbis Terrae candidate boards.

Reads a board.json state and renders a self-contained SVG (stdlib only) or PNG (Pillow) image
with zero external image/tile services. Explains how the conclusion was reached:
  - Schematic map with chosen (#1), open alternatives, and excluded candidates (+ envmatch radius)
  - Clues used, colored by epistemic strength (computed, read, observed, envmatch, inferred) with LR weight bars
  - Visual map features matched/unmatched by envmatch (with bounded-weight notice)
  - Sun azimuth and shadow direction compass rose (when sun/shadow clues are present)

Examples:
  render_reasoning.py --board board.json --out reasoning.svg
  render_reasoning.py --board board.json --out reasoning.png
  board.py render --out reasoning.png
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
import textwrap
from typing import Any

HERE = Path(__file__).parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import board as board_mod  # noqa: E402


# ---------------------------------------------------------------- visual palette

PALETTE = {
    "bg": "#F8FAFC",
    "card": "#FFFFFF",
    "border": "#CBD5E1",
    "border_soft": "#E2E8F0",
    "map_bg": "#F1F5F9",
    "map_grid": "#D8E1EC",
    "ink": "#0F172A",
    "ink_sec": "#475569",
    "ink_muted": "#94A3B8",
    "chosen": "#059669",
    "chosen_bg": "#ECFDF5",
    "alt": "#2563EB",
    "alt_bg": "#EFF6FF",
    "excluded": "#DC2626",
    "excluded_bg": "#FEF2F2",
    "search": "#0D9488",
    "sun": "#F59E0B",
    "sun_bg": "#FFFBEB",
    "shadow": "#334155",
    "against": "#E11D48",
}

STRENGTH_STYLE = {
    "computed": {"color": "#1D4ED8", "bg": "#DBEAFE", "label": "computed (<=50x)"},
    "read": {"color": "#047857", "bg": "#D1FAE5", "label": "read (<=50x)"},
    "observed": {"color": "#D97706", "bg": "#FEF3C7", "label": "observed (<=5x)"},
    "envmatch": {"color": "#0F766E", "bg": "#CCFBF1", "label": "envmatch (<=3x, no excl.)"},
    "inferred": {"color": "#7C3AED", "bg": "#EDE9FE", "label": "inferred (<=3x)"},
}


# ---------------------------------------------------------------- extract structured view from board.json

def _clue_strength_key(cl: dict) -> str:
    if board_mod._clue_kind(cl.get("kind", "")) == "envmatch":
        return "envmatch"
    st = cl.get("status", "inferred")
    return st if st in STRENGTH_STYLE else "inferred"


def _extract_sun(b: dict, board_dir: Path | None, sun_override: dict | None = None) -> dict | None:
    """Extract sun azimuth/elevation and shadow bearing/ratio from override, board['sun'], linked sun.json, or sun clues."""
    info: dict[str, Any] = {}

    # 1. Board-level sun field if present
    if isinstance(b.get("sun"), dict):
        info.update({k: v for k, v in b["sun"].items() if v is not None})

    # 2. Clues with kind == "sun"
    for kid, cl in (b.get("clues") or {}).items():
        if board_mod._clue_kind(cl.get("kind", "")) != "sun":
            continue
        info.setdefault("clue_id", kid)
        if isinstance(cl.get("sun"), dict):
            info.update({k: v for k, v in cl["sun"].items() if v is not None})
        # Try reading linked sun.json if present
        fpath = cl.get("file")
        if fpath:
            fp = Path(fpath)
            if not fp.is_absolute() and board_dir is not None:
                fp = board_dir / fp
            if fp.is_file() and fp.suffix.lower() == ".json":
                try:
                    raw = json.loads(fp.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        for k in ("sun_azimuth", "sun_elevation", "shadow_bearing", "shadow_ratio", "utc", "phase"):
                            if raw.get(k) is not None and k not in info:
                                info[k] = raw[k]
                except (ValueError, OSError):
                    pass
        # Parse text fallback (handles intake.py format and manual English/Spanish sun clues)
        txt = cl.get("text") or ""
        patterns = [
            ("sun_azimuth", r"(?:sun\s*(?:az(?:imuth)?)|azimut(?:\s+solar)?)\s*[:=]?\s*(-?\d+(?:\.\d+)?)\s*°?"),
            ("sun_elevation", r"(?:elev(?:ation)?|alt(?:itude|ura)?)\s*[:=]?\s*(-?\d+(?:\.\d+)?)\s*°?"),
            ("shadow_bearing", r"(?:shadows?\s*(?:toward|bearing|dir(?:ection)?)|sombra\s*(?:hacia|rumbo)?)\s*[:=]?\s*(-?\d+(?:\.\d+)?)\s*°?"),
            ("shadow_ratio", r"(?:ratio|raz[oó]n)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*[x×]?"),
        ]
        for key, rx in patterns:
            if key not in info:
                m = re.search(rx, txt, re.I)
                if m:
                    info[key] = float(m.group(1))

    # 3. Explicit CLI override takes precedence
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
    return info


def _extract_envmatch(b: dict, chosen_name: str | None, board_dir: Path | None) -> dict | None:
    """Pull envmatch search area and matched features from candidate/clue metadata or linked JSON."""
    env_clue_id = None
    env_clue = None
    for kid, cl in (b.get("clues") or {}).items():
        if board_mod._clue_kind(cl.get("kind", "")) == "envmatch":
            env_clue_id, env_clue = kid, cl

    out: dict[str, Any] = {}
    if env_clue:
        out["clue_id"] = env_clue_id
        meta = env_clue.get("envmatch")
        if not meta and env_clue.get("file"):
            fp = Path(env_clue["file"])
            if not fp.is_absolute() and board_dir is not None:
                fp = board_dir / fp
            if fp.is_file():
                try:
                    raw = json.loads(fp.read_text(encoding="utf-8"))
                    meta = {
                        "query": raw.get("query") or {},
                        "feature_count": raw.get("feature_count"),
                        "top_candidates": raw.get("candidates") or [],
                    }
                except (ValueError, OSError):
                    meta = None
        if isinstance(meta, dict):
            out["query"] = meta.get("query") or {}
            out["top_candidates"] = meta.get("top_candidates") or []

    # Prefer matched features attached directly to the chosen candidate (or its descendants)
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

    # Gather map candidates: prefer the frontier level (including excluded at that level),
    # plus any other candidates with coordinates if frontier has none.
    map_rows: list[dict] = []
    seen_names: set[str] = set()
    for r in all_at_lv:
        c = r["c"]
        ctr = board_mod._center_of(c)
        role = "chosen" if (chosen_name == r["name"] and not r["excluded"]) else ("excluded" if r["excluded"] else "alt")
        map_rows.append({
            "name": r["name"],
            "level": c.get("level", lv or ""),
            "role": role,
            "share": float(r["share"]),
            "n_ev": int(r["n_ev"]),
            "n_verified": int(r["n_verified"]),
            "excluded": bool(r["excluded"]),
            "excluded_why": (c.get("excluded_by") or {}).get("why", ""),
            "center": ctr,
            "bbox": c.get("scan_bbox") or c.get("bbox"),
        })
        seen_names.add(r["name"])

    # Also include excluded candidates from other levels if they have coordinates and aren't too distant
    if not any(r["center"] for r in map_rows):
        for name, c in (b.get("candidates") or {}).items():
            if name in seen_names:
                continue
            ctr = board_mod._center_of(c)
            if ctr:
                map_rows.append({
                    "name": name,
                    "level": c.get("level", ""),
                    "role": "excluded" if c.get("status") == "excluded" else "alt",
                    "share": 0.0,
                    "n_ev": 0,
                    "n_verified": 0,
                    "excluded": c.get("status") == "excluded",
                    "excluded_why": (c.get("excluded_by") or {}).get("why", ""),
                    "center": ctr,
                    "bbox": c.get("scan_bbox") or c.get("bbox"),
                })

    # Clues with their applied evidence weights & exclusion usage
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
        # Pick the most impactful evidence row (preferring chosen candidate or max |log(lr)|)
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
    # Used clues first, sorted by strength impact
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

def _nice_scale_m(span_m: float) -> float:
    target = max(10.0, span_m * 0.22)
    exp = 10 ** math.floor(math.log10(target))
    for mult in (1, 2, 5, 10):
        if mult * exp >= target:
            return float(mult * exp)
    return float(10 * exp)


def _fmt_dist(m: float) -> str:
    return f"{m / 1000:.1f} km" if m >= 1000 else f"{int(round(m))} m"


def _compute_map_layout(view: dict, rect: tuple[float, float, float, float]) -> dict[str, Any]:
    """Project all georeferenced candidates + envmatch search circle into pixel space inside rect (x0,y0,x1,y1)."""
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
    # Uniform aspect ratio so circles stay circular and bearings stay true
    m_per_px = max(span_x / iw, span_y / ih) * 1.15
    cx, cy = (ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0

    def to_px(lat: float, lon: float) -> tuple[float, float]:
        px = cx + (lon - lon_c) * kx / m_per_px
        py = cy - (lat - lat_c) * ky / m_per_px
        return (px, py)

    # Compute placed markers and collision-free label rectangles
    markers: list[dict] = []
    # Draw excluded first, then alternatives, then chosen on top
    order = {"excluded": 0, "alt": 1, "chosen": 2}
    for idx, r in enumerate(sorted(view["candidates"], key=lambda x: (order[x["role"]], -x["share"]))):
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

    # Reserve corner chrome regions (legend, north arrow, scale bar, search radius badge) so labels never cover them
    placed_boxes: list[tuple[float, float, float, float]] = [
        (x0 + 6, y0 + 6, x0 + 294, y0 + 38),
        (x1 - 48, y0 + 6, x1 - 4, y0 + 50),
        (x0 + 6, y1 - 38, x0 + 168, y1 - 6),
        (x1 - 150, y1 - 36, x1 - 6, y1 - 6),
    ]
    for m in sorted(markers, key=lambda x: (-order[x["role"]], -x["share"])):
        clean_name = re.sub(r"^#\d+\s+", "", m["name"]) if m["role"] == "chosen" else m["name"]
        short = _trunc(clean_name, 26)
        if m["role"] == "chosen":
            tag = f"#1 {short} ({m['share']:.0%})"
        elif m["role"] == "excluded":
            tag = f"x {short}"
        else:
            tag = f"{short} ({m['share']:.0%})" if m["share"] >= 0.01 else short
        lw = max(60.0, len(tag) * 5.9 + 18.0)
        lh = 22.0
        px, py = m["px"], m["py"]
        offsets = [
            (14, -lh - 6), (14, -lh / 2), (14, 10),
            (-lw - 14, -lh - 6), (-lw - 14, -lh / 2), (-lw - 14, 10),
            (-lw / 2, -lh - 16), (-lw / 2, 16),
            (22, -lh - 26), (-lw - 22, -lh - 26),
        ]
        chosen_box = None
        for ox, oy in offsets:
            bx0 = min(max(x0 + 8, px + ox), x1 - lw - 8)
            by0 = min(max(y0 + 8, py + oy), y1 - lh - 28)
            box = (bx0, by0, bx0 + lw, by0 + lh)
            if not any(_boxes_overlap(box, ob, pad=3.0) for ob in placed_boxes):
                chosen_box = box
                break
        if chosen_box is None:
            bx0 = min(max(x0 + 8, px + 14), x1 - lw - 8)
            by0 = min(max(y0 + 8, py - lh - 6), y1 - lh - 28)
            chosen_box = (bx0, by0, bx0 + lw, by0 + lh)
        placed_boxes.append(chosen_box)
        m["label"] = tag
        m["label_box"] = chosen_box

    circle_px = None
    if search_circle:
        scx, scy = to_px(search_circle[0], search_circle[1])
        circle_px = (scx, scy, search_circle[2] / m_per_px, search_circle[2])

    scale_m = _nice_scale_m((x1 - x0) * m_per_px)
    scale_px = scale_m / m_per_px

    # Grid lines (4 x 4 ticks)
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

def _plan_layout(view: dict, width: int = 1400) -> dict[str, Any]:
    W = max(1100, int(width))
    margin = 24
    gap = 20
    header_h = 86

    left_w = int((W - 2 * margin - gap) * 0.515)
    right_w = W - 2 * margin - gap - left_w
    left_x = margin
    right_x = margin + left_w + gap
    top_y = header_h + 16

    # Left side: Map card + Bottom row (Ranking + optional Sun/Shadow card)
    map_h = 490
    bottom_left_y = top_y + map_h + gap
    n_rank_rows = min(7, max(2, len(view["candidates"])))
    bottom_left_h = max(255, 62 + n_rank_rows * 30)
    left_bottom = bottom_left_y + bottom_left_h

    # Right side: Clues card + Matched Features card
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
        feats_h = max(140, left_bottom - feats_y)
    right_bottom = feats_y + feats_h

    content_bottom = max(left_bottom, right_bottom)
    # Stretch shorter bottom card cleanly to align bottom edges
    if left_bottom < content_bottom:
        bottom_left_h += content_bottom - left_bottom
    elif right_bottom < content_bottom:
        feats_h += content_bottom - right_bottom

    footer_h = 54
    H = content_bottom + gap + footer_h

    map_card = (left_x, top_y, left_x + left_w, top_y + map_h)
    map_plot = (left_x + 16, top_y + 52, left_x + left_w - 16, top_y + map_h - 16)

    if view.get("sun"):
        sun_w = min(295, int(left_w * 0.44))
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
        "map_layout": _compute_map_layout(view, map_plot),
    }


def _lr_bar_fraction(lr: float) -> float:
    """Log-scaled magnitude in [0.08, 1.0] for LR relative to max cap 50x."""
    mag = abs(math.log(max(lr, 1e-4)))
    return min(1.0, max(0.08, mag / math.log(50.0)))


# ---------------------------------------------------------------- SVG renderer (pure stdlib)

def _esc(s: str) -> str:
    return html.escape(str(s or ""), quote=True)


def render_svg(view: dict, width: int = 1400) -> str:
    """Render the complete reasoning diagram as a crisp, self-contained SVG string."""
    L = _plan_layout(view, width)
    W, H = L["W"], L["H"]
    out: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<style>",
        "  text { font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', system-ui, -apple-system, sans-serif; }",
        "  .mono { font-family: 'JetBrains Mono', 'DejaVu Sans Mono', ui-monospace, monospace; }",
        "</style>",
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="{PALETTE["bg"]}"/>',
    ]

    # Header bar
    out.append(f'<rect x="0" y="0" width="{W}" height="{L["header_h"]}" fill="#0F172A"/>')
    out.append(f'<text x="28" y="28" fill="#38BDF8" font-size="11" font-weight="700" letter-spacing="1.4">ORBIS TERRAE · GEOLOCATION REASONING</text>')
    out.append(f'<text x="28" y="54" fill="#FFFFFF" font-size="22" font-weight="700">{_esc(_trunc(view["title"], 58))}</text>')
    sub_bits = []
    if view["photo"]:
        sub_bits.append(f"Photo: {Path(view['photo']).name}")
    if view["frontier_level"]:
        sub_bits.append(f"Frontier: {view['frontier_level']}")
    if view["country"]:
        sub_bits.append(f"Country: {view['country']}")
    sub_bits.append(f"Candidates: {len(view['candidates'])}")
    out.append(f'<text x="28" y="74" fill="#94A3B8" font-size="12">{_esc(" · ".join(sub_bits))}</text>')

    # Header winner badge
    chosen = view.get("chosen")
    if chosen:
        badge_w = 370
        bx = W - badge_w - 24
        out.append(f'<rect x="{bx}" y="15" width="{badge_w}" height="56" rx="10" fill="#064E3B" stroke="#10B981" stroke-width="1.5"/>')
        out.append(f'<text x="{bx + 14}" y="35" fill="#6EE7B7" font-size="10.5" font-weight="700" letter-spacing="0.8">CHOSEN CANDIDATE (#1)</text>')
        wname = _trunc(chosen["name"], 28)
        out.append(f'<text x="{bx + 14}" y="58" fill="#FFFFFF" font-size="16" font-weight="700">{_esc(wname)}</text>')
        share_txt = f"{chosen['share']:.0%}"
        out.append(f'<text x="{bx + badge_w - 14}" y="48" text-anchor="end" fill="#34D399" font-size="22" font-weight="700">{share_txt}</text>')
        out.append(f'<text x="{bx + badge_w - 14}" y="64" text-anchor="end" fill="#A7F3D0" font-size="10">{chosen["n_verified"]} verified / {chosen["n_ev"]} ev.</text>')

    def card(r: tuple[float, float, float, float], title: str, right_tag: str = "") -> None:
        x0, y0, x1, y1 = r
        out.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="12" fill="{PALETTE["card"]}" stroke="{PALETTE["border"]}" stroke-width="1"/>')
        out.append(f'<text x="{x0 + 16}" y="{y0 + 27}" fill="{PALETTE["ink"]}" font-size="14" font-weight="700">{_esc(title)}</text>')
        if right_tag:
            out.append(f'<text x="{x1 - 16}" y="{y0 + 26}" text-anchor="end" fill="{PALETTE["ink_sec"]}" font-size="11">{_esc(right_tag)}</text>')
        out.append(f'<line x1="{x0 + 14}" y1="{y0 + 38}" x2="{x1 - 14}" y2="{y0 + 38}" stroke="{PALETTE["border_soft"]}" stroke-width="1"/>')

    # --- Card A: Schematic Map ---
    card(L["map_card"], "Schematic Map — Chosen vs. Discarded Candidates", "Code-only schematic (no external map tiles)")
    mp = L["map_plot"]
    mx0, my0, mx1, my1 = mp
    out.append(f'<clipPath id="map-clip"><rect x="{mx0}" y="{my0}" width="{mx1 - mx0}" height="{my1 - my0}" rx="8"/></clipPath>')
    out.append(f'<rect x="{mx0}" y="{my0}" width="{mx1 - mx0}" height="{my1 - my0}" rx="8" fill="{PALETTE["map_bg"]}" stroke="{PALETTE["border_soft"]}" stroke-width="1"/>')

    ml = L["map_layout"]
    if ml["has_geo"]:
        out.append('<g clip-path="url(#map-clip)">')
        # Lat/lon graticule
        for gx, glbl in ml["grid_x"]:
            out.append(f'<line x1="{gx:.1f}" y1="{my0}" x2="{gx:.1f}" y2="{my1}" stroke="{PALETTE["map_grid"]}" stroke-width="1" stroke-dasharray="3 4"/>')
            out.append(f'<text x="{gx + 4:.1f}" y="{my1 - 6}" fill="{PALETTE["ink_muted"]}" font-size="9.5" class="mono">{_esc(glbl)}</text>')
        for gy, glbl in ml["grid_y"]:
            out.append(f'<line x1="{mx0}" y1="{gy:.1f}" x2="{mx1}" y2="{gy:.1f}" stroke="{PALETTE["map_grid"]}" stroke-width="1" stroke-dasharray="3 4"/>')
            out.append(f'<text x="{mx0 + 6}" y="{gy - 4:.1f}" fill="{PALETTE["ink_muted"]}" font-size="9.5" class="mono">{_esc(glbl)}</text>')

        # Search radius circle from envmatch
        if ml["circle_px"]:
            scx, scy, sr, r_m = ml["circle_px"]
            out.append(f'<circle cx="{scx:.1f}" cy="{scy:.1f}" r="{sr:.1f}" fill="#0D9488" fill-opacity="0.06" stroke="{PALETTE["search"]}" stroke-width="1.6" stroke-dasharray="6 5"/>')
            out.append(f'<circle cx="{scx:.1f}" cy="{scy:.1f}" r="3" fill="{PALETTE["search"]}"/>')

        # Candidate bounding boxes
        for m in ml["markers"]:
            if not m["bbox_px"]:
                continue
            bx0, by0, bx1, by1 = m["bbox_px"]
            if m["role"] == "chosen":
                col, op, dash = PALETTE["chosen"], "0.10", ""
            elif m["role"] == "excluded":
                col, op, dash = PALETTE["excluded"], "0.06", ' stroke-dasharray="4 3"'
            else:
                col, op, dash = PALETTE["alt"], "0.06", ""
            out.append(f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{bx1 - bx0:.1f}" height="{by1 - by0:.1f}" fill="{col}" fill-opacity="{op}" stroke="{col}" stroke-opacity="0.55" stroke-width="1.2"{dash}/>')

        # Sun & shadow rays directly on chosen candidate if sun data exists
        sun = view.get("sun")
        chosen_m = next((m for m in ml["markers"] if m["role"] == "chosen"), None)
        if sun and chosen_m:
            cpx, cpy = chosen_m["px"], chosen_m["py"]
            s_rad = math.radians(float(sun["sun_azimuth"]))
            sh_rad = math.radians(float(sun["shadow_bearing"]))
            ray_len = 56.0
            sx_end, sy_end = cpx + ray_len * math.sin(s_rad), cpy - ray_len * math.cos(s_rad)
            sh_end_x, sh_end_y = cpx + (ray_len * 0.85) * math.sin(sh_rad), cpy - (ray_len * 0.85) * math.cos(sh_rad)
            out.append(f'<line x1="{cpx:.1f}" y1="{cpy:.1f}" x2="{sx_end:.1f}" y2="{sy_end:.1f}" stroke="{PALETTE["sun"]}" stroke-width="2.2" stroke-dasharray="4 3"/>')
            out.append(f'<circle cx="{sx_end:.1f}" cy="{sy_end:.1f}" r="5.5" fill="{PALETTE["sun"]}" stroke="#FFFFFF" stroke-width="1.2"/>')
            out.append(f'<line x1="{cpx:.1f}" y1="{cpy:.1f}" x2="{sh_end_x:.1f}" y2="{sh_end_y:.1f}" stroke="{PALETTE["shadow"]}" stroke-width="3" stroke-linecap="round" stroke-opacity="0.75"/>')

        # Candidate markers
        for m in ml["markers"]:
            px, py = m["px"], m["py"]
            if m["role"] == "excluded":
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="8" fill="{PALETTE["excluded_bg"]}" stroke="{PALETTE["excluded"]}" stroke-width="1.5"/>')
                out.append(f'<line x1="{px - 4:.1f}" y1="{py - 4:.1f}" x2="{px + 4:.1f}" y2="{py + 4:.1f}" stroke="{PALETTE["excluded"]}" stroke-width="2"/>')
                out.append(f'<line x1="{px + 4:.1f}" y1="{py - 4:.1f}" x2="{px - 4:.1f}" y2="{py + 4:.1f}" stroke="{PALETTE["excluded"]}" stroke-width="2"/>')
            elif m["role"] == "alt":
                rad = 6.5 + 5.5 * math.sqrt(max(0.0, m["share"]))
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{rad:.1f}" fill="{PALETTE["alt"]}" fill-opacity="0.82" stroke="#FFFFFF" stroke-width="2"/>')
            else:
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="18" fill="{PALETTE["chosen"]}" fill-opacity="0.18" stroke="{PALETTE["chosen"]}" stroke-width="1.5"/>')
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="{PALETTE["chosen"]}" stroke="#FFFFFF" stroke-width="2.5"/>')
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="#FFFFFF"/>')

        # Leader lines + crisp pill labels
        for m in ml["markers"]:
            bx0, by0, bx1, by1 = m["label_box"]
            lcx, lcy = (bx0 + bx1) / 2.0, (by0 + by1) / 2.0
            if m["role"] == "chosen":
                fill, stroke, tcol, fw = "#065F46", "#10B981", "#FFFFFF", "700"
            elif m["role"] == "excluded":
                fill, stroke, tcol, fw = "#FEF2F2", "#FCA5A5", "#991B1B", "600"
            else:
                fill, stroke, tcol, fw = "#FFFFFF", "#93C5FD", "#1E3A8A", "600"
            out.append(f'<line x1="{m["px"]:.1f}" y1="{m["py"]:.1f}" x2="{lcx:.1f}" y2="{lcy:.1f}" stroke="{stroke}" stroke-width="1" stroke-opacity="0.8"/>')
            out.append(f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{bx1 - bx0:.1f}" height="{by1 - by0:.1f}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.1"/>')
            out.append(f'<text x="{bx0 + 7:.1f}" y="{by0 + 15:.1f}" fill="{tcol}" font-size="10.5" font-weight="{fw}">{_esc(m["label"])}</text>')
        out.append("</g>")

        # North arrow (top-right inside map)
        nx, ny = mx1 - 26, my0 + 28
        out.append(f'<circle cx="{nx}" cy="{ny}" r="16" fill="#FFFFFF" fill-opacity="0.9" stroke="{PALETTE["border"]}"/>')
        out.append(f'<polygon points="{nx},{ny - 11} {nx - 5},{ny + 3} {nx},{ny} {nx + 5},{ny + 3}" fill="#0F172A"/>')
        out.append(f'<text x="{nx}" y="{ny + 12}" text-anchor="middle" fill="#0F172A" font-size="8.5" font-weight="700">N</text>')

        # Scale bar (bottom-left inside map)
        sx0, sy0 = mx0 + 14, my1 - 18
        spx = min(140.0, max(35.0, ml["scale_px"]))
        out.append(f'<rect x="{sx0 - 6}" y="{sy0 - 16}" width="{spx + 16:.1f}" height="24" rx="4" fill="#FFFFFF" fill-opacity="0.88" stroke="{PALETTE["border_soft"]}"/>')
        out.append(f'<line x1="{sx0}" y1="{sy0}" x2="{sx0 + spx:.1f}" y2="{sy0}" stroke="#0F172A" stroke-width="2.5"/>')
        out.append(f'<line x1="{sx0}" y1="{sy0 - 4}" x2="{sx0}" y2="{sy0 + 2}" stroke="#0F172A" stroke-width="1.8"/>')
        out.append(f'<line x1="{sx0 + spx:.1f}" y1="{sy0 - 4}" x2="{sx0 + spx:.1f}" y2="{sy0 + 2}" stroke="#0F172A" stroke-width="1.8"/>')
        out.append(f'<text x="{sx0 + spx / 2:.1f}" y="{sy0 - 5}" text-anchor="middle" fill="#0F172A" font-size="9.5" font-weight="600">{_fmt_dist(ml["scale_m"])}</text>')
        if ml["circle_px"]:
            rlbl = f"envmatch r={_fmt_dist(ml['circle_px'][3])}"
            rlw = len(rlbl) * 5.8 + 16
            out.append(f'<rect x="{mx1 - rlw - 10:.1f}" y="{my1 - 30}" width="{rlw:.1f}" height="20" rx="4" fill="#FFFFFF" fill-opacity="0.92" stroke="{PALETTE["search"]}" stroke-opacity="0.55"/>')
            out.append(f'<text x="{mx1 - rlw / 2 - 10:.1f}" y="{my1 - 16.5}" text-anchor="middle" fill="{PALETTE["search"]}" font-size="9.8" font-weight="700">{_esc(rlbl)}</text>')

        # Compact Map Legend (top-left inside map)
        lx, ly = mx0 + 10, my0 + 10
        leg_w = 278 if ml["circle_px"] else 208
        out.append(f'<rect x="{lx}" y="{ly}" width="{leg_w}" height="24" rx="5" fill="#FFFFFF" fill-opacity="0.92" stroke="{PALETTE["border_soft"]}"/>')
        out.append(f'<circle cx="{lx + 12}" cy="{ly + 12}" r="4.5" fill="{PALETTE["chosen"]}"/>')
        out.append(f'<text x="{lx + 21}" y="{ly + 15.5}" fill="{PALETTE["ink"]}" font-size="10" font-weight="600">Chosen</text>')
        out.append(f'<circle cx="{lx + 72}" cy="{ly + 12}" r="4.5" fill="{PALETTE["alt"]}"/>')
        out.append(f'<text x="{lx + 81}" y="{ly + 15.5}" fill="{PALETTE["ink"]}" font-size="10">Open</text>')
        out.append(f'<text x="{lx + 122}" y="{ly + 15.5}" fill="{PALETTE["excluded"]}" font-size="11" font-weight="700">✕</text>')
        out.append(f'<text x="{lx + 135}" y="{ly + 15.5}" fill="{PALETTE["ink"]}" font-size="10">Excluded</text>')
        if ml["circle_px"]:
            out.append(f'<circle cx="{lx + 196}" cy="{ly + 12}" r="4.5" fill="none" stroke="{PALETTE["search"]}" stroke-width="1.5" stroke-dasharray="2 2"/>')
            out.append(f'<text x="{lx + 205}" y="{ly + 15.5}" fill="{PALETTE["ink"]}" font-size="10">Search area</text>')
    else:
        # Non-georeferenced fallback schematic (bubble layout)
        cx, cy = (mx0 + mx1) / 2.0, (my0 + my1) / 2.0
        out.append(f'<text x="{cx}" y="{my0 + 26}" text-anchor="middle" fill="{PALETTE["ink_sec"]}" font-size="11">No candidate coordinates on board yet — showing relative candidate shares</text>')
        for i, r in enumerate(view["candidates"][:8]):
            angle = (2 * math.pi * i) / max(1, min(8, len(view["candidates"]))) - math.pi / 2
            rad_orbit = 0 if r["role"] == "chosen" else 125
            px = cx + rad_orbit * math.cos(angle)
            py = cy + 12 + rad_orbit * math.sin(angle)
            br = 34 if r["role"] == "chosen" else (22 if not r["excluded"] else 18)
            col = PALETTE["chosen"] if r["role"] == "chosen" else (PALETTE["excluded"] if r["excluded"] else PALETTE["alt"])
            out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{br}" fill="{col}" fill-opacity="0.16" stroke="{col}" stroke-width="2"/>')
            out.append(f'<text x="{px:.1f}" y="{py - 2:.1f}" text-anchor="middle" fill="{PALETTE["ink"]}" font-size="10.5" font-weight="700">{_esc(_trunc(r["name"], 14))}</text>')
            stxt = "excluded" if r["excluded"] else f"{r['share']:.0%}"
            out.append(f'<text x="{px:.1f}" y="{py + 12:.1f}" text-anchor="middle" fill="{col}" font-size="10">{stxt}</text>')

    # --- Card B1: Candidate Ranking ---
    rc = L["rank_card"]
    card(rc, "Candidate Posterior Ranking", f"{len(view['candidates'])} at {view['frontier_level'] or 'board'}")
    ry = rc[1] + 54
    bar_x = rc[0] + 16
    bar_w = (rc[2] - rc[0]) - 32
    for r in view["candidates"][:7]:
        if ry + 26 > rc[3] - 8:
            break
        col = PALETTE["chosen"] if r["role"] == "chosen" else (PALETTE["excluded"] if r["excluded"] else PALETTE["alt"])
        bg = PALETTE["chosen_bg"] if r["role"] == "chosen" else (PALETTE["excluded_bg"] if r["excluded"] else "#F1F5F9")
        out.append(f'<rect x="{bar_x}" y="{ry}" width="{bar_w}" height="24" rx="5" fill="{bg}"/>')
        if not r["excluded"] and r["share"] > 0:
            fw = max(6.0, bar_w * r["share"])
            out.append(f'<rect x="{bar_x}" y="{ry}" width="{fw:.1f}" height="24" rx="5" fill="{col}" fill-opacity="0.22"/>')
        prefix = "★ " if r["role"] == "chosen" else ("✕ " if r["excluded"] else "• ")
        disp_name = re.sub(r"^#\d+\s+", "", r["name"]) if r["role"] == "chosen" else r["name"]
        max_chars = max(14, int((bar_w - 86) / 6.5))
        out.append(f'<text x="{bar_x + 8}" y="{ry + 15.5}" fill="{PALETTE["ink"]}" font-size="11" font-weight="{"700" if r["role"] == "chosen" else "500"}">{_esc(prefix + _trunc(disp_name, max_chars))}</text>')
        right_lbl = "EXCLUDED" if r["excluded"] else f"{r['share']:.0%}"
        out.append(f'<text x="{bar_x + bar_w - 8}" y="{ry + 15.5}" text-anchor="end" fill="{col}" font-size="11" font-weight="700">{right_lbl}</text>')
        ry += 30

    # --- Card B2: Sun & Shadow Compass (when sun info present) ---
    if L["sun_card"] and view.get("sun"):
        sc = L["sun_card"]
        sun = view["sun"]
        card(sc, "Sun & Shadow Geometry", sun.get("clue_id", ""))
        cx = (sc[0] + sc[2]) / 2.0
        cy = sc[1] + 114
        rad = 54.0
        # Compass circle & ticks
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad}" fill="{PALETTE["sun_bg"]}" fill-opacity="0.45" stroke="{PALETTE["border"]}" stroke-width="1.3"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad * 0.5:.1f}" fill="none" stroke="{PALETTE["border_soft"]}" stroke-dasharray="2 3"/>')
        for deg, lbl in ((0, "N"), (90, "E"), (180, "S"), (270, "W")):
            ar = math.radians(deg)
            tx = cx + (rad + 12) * math.sin(ar)
            ty = cy - (rad + 12) * math.cos(ar) + 4
            out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" fill="{PALETTE["ink_sec"]}" font-size="10.5" font-weight="700">{lbl}</text>')
            ix0, iy0 = cx + (rad - 5) * math.sin(ar), cy - (rad - 5) * math.cos(ar)
            ix1, iy1 = cx + rad * math.sin(ar), cy - rad * math.cos(ar)
            out.append(f'<line x1="{ix0:.1f}" y1="{iy0:.1f}" x2="{ix1:.1f}" y2="{iy1:.1f}" stroke="{PALETTE["ink_muted"]}" stroke-width="1.2"/>')

        az = float(sun["sun_azimuth"])
        sh_b = float(sun["shadow_bearing"])
        ratio = float(sun.get("shadow_ratio") or 1.0)
        sh_len = min(rad * 0.90, max(20.0, rad * 0.48 * min(2.0, ratio)))

        # Sun ray (from sun azimuth toward center)
        s_rad = math.radians(az)
        sx, sy = cx + (rad * 0.85) * math.sin(s_rad), cy - (rad * 0.85) * math.cos(s_rad)
        out.append(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{cx:.1f}" y2="{cy:.1f}" stroke="{PALETTE["sun"]}" stroke-width="2.5" stroke-dasharray="4 3"/>')
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="8" fill="{PALETTE["sun"]}" stroke="#FFFFFF" stroke-width="2"/>')
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="12" fill="none" stroke="{PALETTE["sun"]}" stroke-opacity="0.55" stroke-width="1.4" stroke-dasharray="2 3"/>')

        # Shadow vector (cast away from center along shadow_bearing)
        sh_rad = math.radians(sh_b)
        shx, shy = cx + sh_len * math.sin(sh_rad), cy - sh_len * math.cos(sh_rad)
        out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{shx:.1f}" y2="{shy:.1f}" stroke="{PALETTE["shadow"]}" stroke-width="5" stroke-linecap="round"/>')
        # Arrowhead on shadow
        a1 = sh_rad + math.radians(150)
        a2 = sh_rad - math.radians(150)
        p1 = (shx + 9 * math.sin(a1), shy - 9 * math.cos(a1))
        p2 = (shx + 9 * math.sin(a2), shy - 9 * math.cos(a2))
        out.append(f'<polygon points="{shx:.1f},{shy:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{PALETTE["shadow"]}"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.5" fill="#FFFFFF" stroke="#0F172A" stroke-width="2"/>')

        # Numeric summary below compass
        ty = sc[1] + 202
        el_str = f"{float(sun['sun_elevation']):.1f}°" if sun.get("sun_elevation") is not None else "n/a"
        rat_str = f"{float(sun['shadow_ratio']):.2f}×" if sun.get("shadow_ratio") is not None else "n/a"
        out.append(f'<text x="{sc[0] + 16}" y="{ty}" fill="{PALETTE["sun"]}" font-size="11" font-weight="700">☀ Sun:</text>')
        out.append(f'<text x="{sc[0] + 72}" y="{ty}" fill="{PALETTE["ink"]}" font-size="11" class="mono">az {az:.1f}° · elev {el_str}</text>')
        out.append(f'<text x="{sc[0] + 16}" y="{ty + 18}" fill="{PALETTE["shadow"]}" font-size="11" font-weight="700">▬ Shadow:</text>')
        out.append(f'<text x="{sc[0] + 90}" y="{ty + 18}" fill="{PALETTE["ink"]}" font-size="11" class="mono">→ {sh_b:.1f}° · ratio {rat_str}</text>')
        if sun.get("utc"):
            out.append(f'<text x="{sc[0] + 16}" y="{ty + 36}" fill="{PALETTE["ink_muted"]}" font-size="9.5" class="mono">UTC: {_esc(str(sun["utc"])[:19])}</text>')

    # --- Card C: Clues Used with Weight & Color by Strength ---
    cc = L["clues_card"]
    used_n = sum(1 for c in view["clues"] if c["used"])
    card(cc, "Clues Used — Weight & Strength Color", f"{used_n}/{len(view['clues'])} used")

    # Strength legend strip
    lx = cc[0] + 16
    ly = cc[1] + 54
    for skey in ("computed", "read", "observed", "envmatch", "inferred"):
        st = STRENGTH_STYLE[skey]
        pw = len(st["label"]) * 5.7 + 16
        if lx + pw > cc[2] - 10:
            break
        out.append(f'<rect x="{lx:.1f}" y="{ly - 11}" width="{pw:.1f}" height="17" rx="4" fill="{st["bg"]}" stroke="{st["color"]}" stroke-opacity="0.45"/>')
        out.append(f'<circle cx="{lx + 7:.1f}" cy="{ly - 2.5}" r="3" fill="{st["color"]}"/>')
        out.append(f'<text x="{lx + 13:.1f}" y="{ly + 1}" fill="{st["color"]}" font-size="9.5" font-weight="600">{_esc(st["label"])}</text>')
        lx += pw + 6

    cy = cc[1] + 74
    row_w = (cc[2] - cc[0]) - 32
    bar_col_w = 136
    for cl in L["clues_shown"]:
        st = STRENGTH_STYLE[cl["strength_key"]]
        op = "1.0" if cl["used"] else "0.52"
        out.append(f'<g opacity="{op}">')
        out.append(f'<rect x="{cc[0] + 16}" y="{cy}" width="{row_w}" height="46" rx="7" fill="#F8FAFC" stroke="{PALETTE["border_soft"]}"/>')
        out.append(f'<rect x="{cc[0] + 16}" y="{cy}" width="5" height="46" rx="2.5" fill="{st["color"]}"/>')
        # ID badge
        out.append(f'<rect x="{cc[0] + 28}" y="{cy + 7}" width="32" height="17" rx="4" fill="{st["bg"]}"/>')
        out.append(f'<text x="{cc[0] + 44}" y="{cy + 19}" text-anchor="middle" fill="{st["color"]}" font-size="10.5" font-weight="700">{_esc(cl["id"])}</text>')
        # Status/kind pill
        kpill = f"{cl['status']} · {cl['kind']}" if cl["strength_key"] != "envmatch" else "envmatch · bounded ≤3×"
        out.append(f'<text x="{cc[0] + 66}" y="{cy + 18.5}" fill="{st["color"]}" font-size="10" font-weight="700">{_esc(kpill)}</text>')
        # Clue text
        txt_max = max(24, int((row_w - bar_col_w - 30) / 6.1))
        out.append(f'<text x="{cc[0] + 28}" y="{cy + 36}" fill="{PALETTE["ink"]}" font-size="11">{_esc(_trunc(cl["text"], txt_max))}</text>')

        # Right-side LR weight bar
        bx = cc[2] - 16 - bar_col_w
        if cl["excluded_names"]:
            out.append(f'<rect x="{bx + 18}" y="{cy + 8}" width="{bar_col_w - 26}" height="18" rx="4" fill="{PALETTE["excluded_bg"]}" stroke="{PALETTE["excluded"]}"/>')
            out.append(f'<text x="{bx + 18 + (bar_col_w - 26) / 2:.1f}" y="{cy + 20}" text-anchor="middle" fill="{PALETTE["excluded"]}" font-size="10" font-weight="700">EXCLUDES ({len(cl["excluded_names"])})</text>')
            out.append(f'<text x="{bx + bar_col_w - 8}" y="{cy + 38}" text-anchor="end" fill="{PALETTE["ink_sec"]}" font-size="9.5">{_esc(_trunc(", ".join(cl["excluded_names"]), 20))}</text>')
        elif cl["lr"] is not None:
            lr = float(cl["lr"])
            is_for = lr >= 1.0
            bcol = st["color"] if is_for else PALETTE["against"]
            frac = _lr_bar_fraction(lr)
            track_w = bar_col_w - 22
            out.append(f'<text x="{bx + bar_col_w - 8}" y="{cy + 16}" text-anchor="end" fill="{bcol}" font-size="11" font-weight="700" class="mono">{"×" if is_for else "÷"}{lr if is_for else 1.0 / max(lr, 1e-6):.2g} {"for" if is_for else "against"}</text>')
            out.append(f'<rect x="{bx + 14}" y="{cy + 22}" width="{track_w}" height="7" rx="3.5" fill="#E2E8F0"/>')
            out.append(f'<rect x="{bx + 14}" y="{cy + 22}" width="{max(6.0, track_w * frac):.1f}" height="7" rx="3.5" fill="{bcol}"/>')
            if cl["target"]:
                out.append(f'<text x="{bx + bar_col_w - 8}" y="{cy + 41}" text-anchor="end" fill="{PALETTE["ink_sec"]}" font-size="9.5">→ {_esc(_trunc(cl["target"], 18))}</text>')
        else:
            out.append(f'<text x="{bx + bar_col_w - 8}" y="{cy + 26}" text-anchor="end" fill="{PALETTE["ink_muted"]}" font-size="10">unused</text>')
        out.append("</g>")
        cy += 54
    if len(view["clues"]) > len(L["clues_shown"]):
        out.append(f'<text x="{cc[0] + 18}" y="{cy + 8}" fill="{PALETTE["ink_muted"]}" font-size="10.5">… and {len(view["clues"]) - len(L["clues_shown"])} more clues</text>')

    # --- Card D: Matched Map Features (envmatch) ---
    fc = L["feats_card"]
    env = view.get("envmatch") or {}
    chosen_env = env.get("chosen") or {}
    feats = L["all_feats"]
    if feats:
        mc = chosen_env.get("matched_count", sum(1 for f in feats if f.get("matched")))
        tc = chosen_env.get("total_features", len(feats))
        sc_val = float(chosen_env.get("score", 0.0))
        card(fc, "Matched Visual Map Features (envmatch)", f"{mc}/{tc} matched · score {sc_val:.2f}")
        fy = fc[1] + 52
        fw = (fc[2] - fc[0]) - 32
        for f in feats:
            ok = bool(f.get("matched"))
            q = float(f.get("quality", 0.0))
            bg = "#F0FDFA" if ok else "#F8FAFC"
            bd = "#5EEAD4" if ok else "#E2E8F0"
            icol = PALETTE["search"] if ok else PALETTE["ink_muted"]
            icon = "✓" if ok else "○"
            out.append(f'<rect x="{fc[0] + 16}" y="{fy}" width="{fw}" height="28" rx="6" fill="{bg}" stroke="{bd}"/>')
            out.append(f'<text x="{fc[0] + 26}" y="{fy + 18}" fill="{icol}" font-size="12" font-weight="700">{icon}</text>')
            fname = _trunc(f.get("feature", ""), 22)
            out.append(f'<text x="{fc[0] + 44}" y="{fy + 18}" fill="{PALETTE["ink"]}" font-size="11" font-weight="700">{_esc(fname)}</text>')
            det = f.get("detail") or ("no match nearby" if not ok else "")
            out.append(f'<text x="{fc[0] + 204}" y="{fy + 18}" fill="{PALETTE["ink_sec"]}" font-size="10.2">{_esc(_trunc(det, 44))}</text>')
            # Mini quality bar on right
            qbx = fc[2] - 96
            out.append(f'<rect x="{qbx}" y="{fy + 10}" width="54" height="7" rx="3.5" fill="#E2E8F0"/>')
            if q > 0:
                out.append(f'<rect x="{qbx}" y="{fy + 10}" width="{max(4.0, 54 * q):.1f}" height="7" rx="3.5" fill="{icol}"/>')
            out.append(f'<text x="{fc[2] - 22}" y="{fy + 18}" text-anchor="end" fill="{icol}" font-size="10" font-weight="700" class="mono">{q:.2f}</text>')
            fy += 34
        out.append(f'<text x="{fc[0] + 16}" y="{fc[3] - 12}" fill="{PALETTE["search"]}" font-size="10" font-weight="600">Bounded-weight hint (LR &lt;= 3x): OSM map matches rank candidates and never exclude zones.</text>')
    else:
        card(fc, "Decision Notes & Falsification", "")
        ny = fc[1] + 58
        if view["falsify"]:
            for item in view["falsify"][:4]:
                out.append(f'<text x="{fc[0] + 18}" y="{ny}" fill="{PALETTE["ink"]}" font-size="11">• {_esc(_trunc(item, 72))}</text>')
                ny += 22
        else:
            out.append(f'<text x="{fc[0] + 18}" y="{ny}" fill="{PALETTE["ink_sec"]}" font-size="11">No envmatch features or falsification conditions recorded on this board yet.</text>')

    # --- Footer ---
    fr = L["footer_rect"]
    out.append(f'<rect x="{fr[0]}" y="{fr[1]}" width="{fr[2] - fr[0]}" height="{fr[3] - fr[1]}" rx="8" fill="#FFFFFF" stroke="{PALETTE["border_soft"]}"/>')
    left_foot = f"Falsify: {_trunc(view['falsify'][0], 78)}" if view["falsify"] else "Discrete candidates are never averaged to a midpoint; exclusions require computed files."
    out.append(f'<text x="{fr[0] + 14}" y="{fr[1] + 19}" fill="{PALETTE["ink_sec"]}" font-size="10.5">{_esc(left_foot)}</text>')
    out.append(f'<text x="{fr[2] - 14}" y="{fr[1] + 19}" text-anchor="end" fill="{PALETTE["ink_muted"]}" font-size="10">Rendered from board.json · pure Python (no external services)</text>')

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


def _dashed_circle(draw, cx: float, cy: float, r: float, outline, width: int, segments: int = 48) -> None:
    if r <= 2:
        return
    for i in range(0, segments, 2):
        a0 = 2 * math.pi * i / segments
        a1 = 2 * math.pi * (i + 1) / segments
        p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
        p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
        draw.line([p0, p1], fill=outline, width=width)


def render_png(view: dict, out_path: Path, width: int = 1400) -> None:
    """Render the reasoning diagram as a crisp 2x-supersampled anti-aliased PNG using Pillow."""
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError("PNG rendering requires Pillow (`pip install pillow` or `uv run`), or use --out reasoning.svg (no dependencies).") from exc

    L = _plan_layout(view, width)
    S = 2  # 2x supersampling for crisp anti-aliased lines, circles, and text
    W, H = L["W"], L["H"]
    # Draw onto RGB base with RGBA Draw mode so translucent fills alpha-composite cleanly onto backgrounds!
    img = Image.new("RGB", (W * S, H * S), _hex_rgba(PALETTE["bg"])[:3])
    d = ImageDraw.Draw(img, "RGBA")

    def f(sz: float, bold: bool = False):
        return _load_font(max(10, int(round(sz * S))), bold=bold)

    def sx(v: float) -> float:
        return v * S

    def rrect(box: tuple[float, float, float, float], rad: float, fill=None, outline=None, w: float = 1.0) -> None:
        d.rounded_rectangle([sx(box[0]), sx(box[1]), sx(box[2]), sx(box[3])],
                            radius=sx(rad), fill=fill, outline=outline, width=max(1, int(round(w * S))))

    def txt(x: float, y: float, s: str, sz: float, fill, bold: bool = False, anchor: str = "la") -> None:
        d.text((sx(x), sx(y)), str(s), font=f(sz, bold), fill=fill, anchor=anchor)

    # Header bar
    d.rectangle([0, 0, sx(W), sx(L["header_h"])], fill=_hex_rgba("#0F172A"))
    txt(28, 17, "ORBIS TERRAE · GEOLOCATION REASONING", 11, _hex_rgba("#38BDF8"), bold=True)
    txt(28, 35, _trunc(view["title"], 58), 21, _hex_rgba("#FFFFFF"), bold=True)
    sub_bits = []
    if view["photo"]:
        sub_bits.append(f"Photo: {Path(view['photo']).name}")
    if view["frontier_level"]:
        sub_bits.append(f"Frontier: {view['frontier_level']}")
    if view["country"]:
        sub_bits.append(f"Country: {view['country']}")
    sub_bits.append(f"Candidates: {len(view['candidates'])}")
    txt(28, 63, " · ".join(sub_bits), 11.5, _hex_rgba("#94A3B8"))

    chosen = view.get("chosen")
    if chosen:
        bw = 370
        bx = W - bw - 24
        rrect((bx, 15, bx + bw, 71), 10, fill=_hex_rgba("#064E3B"), outline=_hex_rgba("#10B981"), w=1.5)
        txt(bx + 14, 23, "CHOSEN CANDIDATE (#1)", 10, _hex_rgba("#6EE7B7"), bold=True)
        txt(bx + 14, 41, _trunc(chosen["name"], 28), 15.5, _hex_rgba("#FFFFFF"), bold=True)
        txt(bx + bw - 14, 24, f"{chosen['share']:.0%}", 21, _hex_rgba("#34D399"), bold=True, anchor="ra")
        txt(bx + bw - 14, 52, f"{chosen['n_verified']} verified / {chosen['n_ev']} ev.", 10, _hex_rgba("#A7F3D0"), anchor="ra")

    def card(r: tuple[float, float, float, float], title: str, right_tag: str = "") -> None:
        rrect(r, 12, fill=_hex_rgba(PALETTE["card"]), outline=_hex_rgba(PALETTE["border"]), w=1.0)
        txt(r[0] + 16, r[1] + 14, title, 13.5, _hex_rgba(PALETTE["ink"]), bold=True)
        if right_tag:
            txt(r[2] - 16, r[1] + 16, right_tag, 10.5, _hex_rgba(PALETTE["ink_sec"]), anchor="ra")
        d.line([(sx(r[0] + 14), sx(r[1] + 38)), (sx(r[2] - 14), sx(r[1] + 38))], fill=_hex_rgba(PALETTE["border_soft"]), width=S)

    # --- Card A: Schematic Map (rendered on clipped sub-layer so geometry never bleeds out) ---
    card(L["map_card"], "Schematic Map — Chosen vs. Discarded Candidates", "Code-only schematic (no external map tiles)")
    mp = L["map_plot"]
    mx0, my0, mx1, my1 = mp
    mw, mh = int(round((mx1 - mx0) * S)), int(round((my1 - my0) * S))
    map_img = Image.new("RGB", (mw, mh), _hex_rgba(PALETTE["map_bg"])[:3])
    md = ImageDraw.Draw(map_img, "RGBA")

    def msx(v: float) -> float:
        return (v - mx0) * S

    def msy(v: float) -> float:
        return (v - my0) * S

    ml = L["map_layout"]
    if ml["has_geo"]:
        for gx, glbl in ml["grid_x"]:
            _dashed_line(md, (msx(gx), 0), (msx(gx), mh), _hex_rgba(PALETTE["map_grid"]), S, 6, 8)
            md.text((msx(gx) + 4 * S, mh - 14 * S), glbl, font=f(9.5), fill=_hex_rgba(PALETTE["ink_muted"]))
        for gy, glbl in ml["grid_y"]:
            _dashed_line(md, (0, msy(gy)), (mw, msy(gy)), _hex_rgba(PALETTE["map_grid"]), S, 6, 8)
            md.text((6 * S, msy(gy) - 13 * S), glbl, font=f(9.5), fill=_hex_rgba(PALETTE["ink_muted"]))

        if ml["circle_px"]:
            scx, scy, sr, r_m = ml["circle_px"]
            ccx, ccy, cr = msx(scx), msy(scy), sr * S
            md.ellipse([ccx - cr, ccy - cr, ccx + cr, ccy + cr], fill=_hex_rgba(PALETTE["search"], 16))
            _dashed_circle(md, ccx, ccy, cr, _hex_rgba(PALETTE["search"], 210), max(2, int(1.6 * S)), segments=64)
            md.ellipse([ccx - 3 * S, ccy - 3 * S, ccx + 3 * S, ccy + 3 * S], fill=_hex_rgba(PALETTE["search"]))

        for m in ml["markers"]:
            if not m["bbox_px"]:
                continue
            bx0, by0, bx1, by1 = m["bbox_px"]
            col = PALETTE["chosen"] if m["role"] == "chosen" else (PALETTE["excluded"] if m["role"] == "excluded" else PALETTE["alt"])
            md.rectangle([msx(bx0), msy(by0), msx(bx1), msy(by1)], fill=_hex_rgba(col, 24), outline=_hex_rgba(col, 140), width=max(1, int(1.2 * S)))

        sun = view.get("sun")
        chosen_m = next((m for m in ml["markers"] if m["role"] == "chosen"), None)
        if sun and chosen_m:
            cpx, cpy = msx(chosen_m["px"]), msy(chosen_m["py"])
            s_rad = math.radians(float(sun["sun_azimuth"]))
            sh_rad = math.radians(float(sun["shadow_bearing"]))
            ray = 56.0 * S
            sx_e, sy_e = cpx + ray * math.sin(s_rad), cpy - ray * math.cos(s_rad)
            sh_e_x, sh_e_y = cpx + ray * 0.85 * math.sin(sh_rad), cpy - ray * 0.85 * math.cos(sh_rad)
            _dashed_line(md, (cpx, cpy), (sx_e, sy_e), _hex_rgba(PALETTE["sun"]), max(2, int(2.2 * S)), 8, 6)
            md.ellipse([sx_e - 5.5 * S, sy_e - 5.5 * S, sx_e + 5.5 * S, sy_e + 5.5 * S], fill=_hex_rgba(PALETTE["sun"]), outline=_hex_rgba("#FFFFFF"), width=S)
            md.line([(cpx, cpy), (sh_e_x, sh_e_y)], fill=_hex_rgba(PALETTE["shadow"], 195), width=max(3, 3 * S))

        for m in ml["markers"]:
            px, py = msx(m["px"]), msy(m["py"])
            if m["role"] == "excluded":
                r = 8 * S
                md.ellipse([px - r, py - r, px + r, py + r], fill=_hex_rgba(PALETTE["excluded_bg"]), outline=_hex_rgba(PALETTE["excluded"]), width=max(2, int(1.5 * S)))
                md.line([(px - 4 * S, py - 4 * S), (px + 4 * S, py + 4 * S)], fill=_hex_rgba(PALETTE["excluded"]), width=2 * S)
                md.line([(px + 4 * S, py - 4 * S), (px - 4 * S, py + 4 * S)], fill=_hex_rgba(PALETTE["excluded"]), width=2 * S)
            elif m["role"] == "alt":
                r = (6.5 + 5.5 * math.sqrt(max(0.0, m["share"]))) * S
                md.ellipse([px - r, py - r, px + r, py + r], fill=_hex_rgba(PALETTE["alt"], 215), outline=_hex_rgba("#FFFFFF"), width=2 * S)
            else:
                r1, r2, r3 = 18 * S, 9 * S, 3 * S
                md.ellipse([px - r1, py - r1, px + r1, py + r1], fill=_hex_rgba(PALETTE["chosen"], 45), outline=_hex_rgba(PALETTE["chosen"]), width=max(2, int(1.5 * S)))
                md.ellipse([px - r2, py - r2, px + r2, py + r2], fill=_hex_rgba(PALETTE["chosen"]), outline=_hex_rgba("#FFFFFF"), width=max(3, int(2.5 * S)))
                md.ellipse([px - r3, py - r3, px + r3, py + r3], fill=_hex_rgba("#FFFFFF"))

        for m in ml["markers"]:
            bx0, by0, bx1, by1 = m["label_box"]
            lcx, lcy = msx((bx0 + bx1) / 2.0), msy((by0 + by1) / 2.0)
            if m["role"] == "chosen":
                fill, stroke, tcol, bold = "#065F46", "#10B981", "#FFFFFF", True
            elif m["role"] == "excluded":
                fill, stroke, tcol, bold = "#FEF2F2", "#FCA5A5", "#991B1B", True
            else:
                fill, stroke, tcol, bold = "#FFFFFF", "#93C5FD", "#1E3A8A", True
            md.line([(msx(m["px"]), msy(m["py"])), (lcx, lcy)], fill=_hex_rgba(stroke, 200), width=S)
            md.rounded_rectangle([msx(bx0), msy(by0), msx(bx1), msy(by1)], radius=5 * S, fill=_hex_rgba(fill), outline=_hex_rgba(stroke), width=S)
            md.text((msx(bx0) + 7 * S, msy(by0) + 4 * S), m["label"], font=f(10.2, bold), fill=_hex_rgba(tcol))

        # North arrow
        nx, ny = mw - 26 * S, 28 * S
        md.ellipse([nx - 16 * S, ny - 16 * S, nx + 16 * S, ny + 16 * S], fill=_hex_rgba("#FFFFFF", 235), outline=_hex_rgba(PALETTE["border"]), width=S)
        md.polygon([(nx, ny - 11 * S), (nx - 5 * S, ny + 3 * S), (nx, ny), (nx + 5 * S, ny + 3 * S)], fill=_hex_rgba("#0F172A"))
        md.text((nx, ny + 8 * S), "N", font=f(8.5, True), fill=_hex_rgba("#0F172A"), anchor="mm")

        # Scale bar
        sx0, sy0 = 14 * S, mh - 18 * S
        spx = min(140.0, max(35.0, ml["scale_px"])) * S
        md.rounded_rectangle([sx0 - 6 * S, sy0 - 16 * S, sx0 + spx + 10 * S, sy0 + 8 * S], radius=4 * S, fill=_hex_rgba("#FFFFFF", 230), outline=_hex_rgba(PALETTE["border_soft"]), width=S)
        md.line([(sx0, sy0), (sx0 + spx, sy0)], fill=_hex_rgba("#0F172A"), width=max(3, int(2.5 * S)))
        md.line([(sx0, sy0 - 4 * S), (sx0, sy0 + 2 * S)], fill=_hex_rgba("#0F172A"), width=2 * S)
        md.line([(sx0 + spx, sy0 - 4 * S), (sx0 + spx, sy0 + 2 * S)], fill=_hex_rgba("#0F172A"), width=2 * S)
        md.text((sx0 + spx / 2, sy0 - 9 * S), _fmt_dist(ml["scale_m"]), font=f(9.5, True), fill=_hex_rgba("#0F172A"), anchor="mm")
        if ml["circle_px"]:
            rlbl = f"envmatch r={_fmt_dist(ml['circle_px'][3])}"
            rlw = (len(rlbl) * 5.8 + 16) * S
            md.rounded_rectangle([mw - rlw - 10 * S, mh - 30 * S, mw - 10 * S, mh - 10 * S], radius=4 * S, fill=_hex_rgba("#FFFFFF", 235), outline=_hex_rgba(PALETTE["search"], 150), width=S)
            md.text((mw - rlw / 2 - 10 * S, mh - 20 * S), rlbl, font=f(9.6, True), fill=_hex_rgba(PALETTE["search"]), anchor="mm")

        # Legend
        lx, ly = 10 * S, 10 * S
        leg_w = (278 if ml["circle_px"] else 208) * S
        md.rounded_rectangle([lx, ly, lx + leg_w, ly + 24 * S], radius=5 * S, fill=_hex_rgba("#FFFFFF", 238), outline=_hex_rgba(PALETTE["border_soft"]), width=S)
        md.ellipse([lx + 8 * S, ly + 8 * S, lx + 17 * S, ly + 17 * S], fill=_hex_rgba(PALETTE["chosen"]))
        md.text((lx + 21 * S, ly + 6 * S), "Chosen", font=f(10, True), fill=_hex_rgba(PALETTE["ink"]))
        md.ellipse([lx + 68 * S, ly + 8 * S, lx + 77 * S, ly + 17 * S], fill=_hex_rgba(PALETTE["alt"]))
        md.text((lx + 81 * S, ly + 6 * S), "Open", font=f(10), fill=_hex_rgba(PALETTE["ink"]))
        md.line([(lx + 121 * S, ly + 8.5 * S), (lx + 129 * S, ly + 16.5 * S)], fill=_hex_rgba(PALETTE["excluded"]), width=2 * S)
        md.line([(lx + 129 * S, ly + 8.5 * S), (lx + 121 * S, ly + 16.5 * S)], fill=_hex_rgba(PALETTE["excluded"]), width=2 * S)
        md.text((lx + 135 * S, ly + 6 * S), "Excluded", font=f(10), fill=_hex_rgba(PALETTE["ink"]))
        if ml["circle_px"]:
            _dashed_circle(md, lx + 196 * S, ly + 12 * S, 4.5 * S, _hex_rgba(PALETTE["search"]), max(2, S), segments=12)
            md.text((lx + 205 * S, ly + 6 * S), "Search area", font=f(10), fill=_hex_rgba(PALETTE["ink"]))
    else:
        cx, cy = mw / 2.0, mh / 2.0
        md.text((cx, 22 * S), "No candidate coordinates on board yet — showing relative candidate shares", font=f(11), fill=_hex_rgba(PALETTE["ink_sec"]), anchor="mm")
        for i, r in enumerate(view["candidates"][:8]):
            angle = (2 * math.pi * i) / max(1, min(8, len(view["candidates"]))) - math.pi / 2
            orb = 0 if r["role"] == "chosen" else 125 * S
            px, py = cx + orb * math.cos(angle), cy + 12 * S + orb * math.sin(angle)
            br = (34 if r["role"] == "chosen" else (22 if not r["excluded"] else 18)) * S
            col = PALETTE["chosen"] if r["role"] == "chosen" else (PALETTE["excluded"] if r["excluded"] else PALETTE["alt"])
            md.ellipse([px - br, py - br, px + br, py + br], fill=_hex_rgba(col, 40), outline=_hex_rgba(col), width=2 * S)
            md.text((px, py - 5 * S), _trunc(r["name"], 14), font=f(10.5, True), fill=_hex_rgba(PALETTE["ink"]), anchor="mm")
            md.text((px, py + 10 * S), "excluded" if r["excluded"] else f"{r['share']:.0%}", font=f(10), fill=_hex_rgba(col), anchor="mm")

    img.paste(map_img, (int(round(mx0 * S)), int(round(my0 * S))))
    rrect(mp, 8, fill=None, outline=_hex_rgba(PALETTE["border_soft"]), w=1.0)

    # --- Card B1: Candidate Ranking ---
    rc = L["rank_card"]
    card(rc, "Candidate Posterior Ranking", f"{len(view['candidates'])} at {view['frontier_level'] or 'board'}")
    ry = rc[1] + 54
    bar_x = rc[0] + 16
    bar_w = (rc[2] - rc[0]) - 32
    for r in view["candidates"][:7]:
        if ry + 26 > rc[3] - 8:
            break
        col = PALETTE["chosen"] if r["role"] == "chosen" else (PALETTE["excluded"] if r["excluded"] else PALETTE["alt"])
        bg = PALETTE["chosen_bg"] if r["role"] == "chosen" else (PALETTE["excluded_bg"] if r["excluded"] else "#F1F5F9")
        rrect((bar_x, ry, bar_x + bar_w, ry + 24), 5, fill=_hex_rgba(bg))
        if not r["excluded"] and r["share"] > 0:
            fw = max(6.0, bar_w * r["share"])
            rrect((bar_x, ry, bar_x + fw, ry + 24), 5, fill=_hex_rgba(col, 55))
        prefix = "#1 " if r["role"] == "chosen" else ("x " if r["excluded"] else "• ")
        disp_name = re.sub(r"^#\d+\s+", "", r["name"]) if r["role"] == "chosen" else r["name"]
        max_chars = max(14, int((bar_w - 86) / 6.5))
        txt(bar_x + 8, ry + 5, prefix + _trunc(disp_name, max_chars), 10.8, _hex_rgba(PALETTE["ink"]), bold=(r["role"] == "chosen"))
        txt(bar_x + bar_w - 8, ry + 5, "EXCLUDED" if r["excluded"] else f"{r['share']:.0%}", 10.8, _hex_rgba(col), bold=True, anchor="ra")
        ry += 30

    # --- Card B2: Sun & Shadow Compass ---
    if L["sun_card"] and view.get("sun"):
        sc = L["sun_card"]
        sun = view["sun"]
        card(sc, "Sun & Shadow Geometry", sun.get("clue_id", ""))
        cx, cy = sx((sc[0] + sc[2]) / 2.0), sx(sc[1] + 114)
        rad = sx(54.0)
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=_hex_rgba(PALETTE["sun_bg"], 130), outline=_hex_rgba(PALETTE["border"]), width=max(2, int(1.3 * S)))
        _dashed_circle(d, cx, cy, rad * 0.5, _hex_rgba(PALETTE["border_soft"]), S, segments=32)
        for deg, lbl in ((0, "N"), (90, "E"), (180, "S"), (270, "W")):
            ar = math.radians(deg)
            tx, ty = cx + (rad + 12 * S) * math.sin(ar), cy - (rad + 12 * S) * math.cos(ar)
            d.text((tx, ty), lbl, font=f(10.5, True), fill=_hex_rgba(PALETTE["ink_sec"]), anchor="mm")
            d.line([(cx + (rad - 5 * S) * math.sin(ar), cy - (rad - 5 * S) * math.cos(ar)),
                    (cx + rad * math.sin(ar), cy - rad * math.cos(ar))], fill=_hex_rgba(PALETTE["ink_muted"]), width=S)
        az = float(sun["sun_azimuth"])
        sh_b = float(sun["shadow_bearing"])
        ratio = float(sun.get("shadow_ratio") or 1.0)
        sh_len = min(rad * 0.90, max(20.0 * S, rad * 0.48 * min(2.0, ratio)))

        s_rad = math.radians(az)
        spx, spy = cx + rad * 0.85 * math.sin(s_rad), cy - rad * 0.85 * math.cos(s_rad)
        _dashed_line(d, (spx, spy), (cx, cy), _hex_rgba(PALETTE["sun"]), max(3, int(2.5 * S)), 8, 6)
        d.ellipse([spx - 8 * S, spy - 8 * S, spx + 8 * S, spy + 8 * S], fill=_hex_rgba(PALETTE["sun"]), outline=_hex_rgba("#FFFFFF"), width=2 * S)
        _dashed_circle(d, spx, spy, 12 * S, _hex_rgba(PALETTE["sun"], 150), max(2, S), segments=16)

        sh_rad = math.radians(sh_b)
        shx, shy = cx + sh_len * math.sin(sh_rad), cy - sh_len * math.cos(sh_rad)
        d.line([(cx, cy), (shx, shy)], fill=_hex_rgba(PALETTE["shadow"]), width=max(5, int(5 * S)))
        a1, a2 = sh_rad + math.radians(150), sh_rad - math.radians(150)
        d.polygon([(shx, shy), (shx + 9 * S * math.sin(a1), shy - 9 * S * math.cos(a1)),
                   (shx + 9 * S * math.sin(a2), shy - 9 * S * math.cos(a2))], fill=_hex_rgba(PALETTE["shadow"]))
        d.ellipse([cx - 3.5 * S, cy - 3.5 * S, cx + 3.5 * S, cy + 3.5 * S], fill=_hex_rgba("#FFFFFF"), outline=_hex_rgba("#0F172A"), width=2 * S)

        ty = sc[1] + 196
        el_str = f"{float(sun['sun_elevation']):.1f}°" if sun.get("sun_elevation") is not None else "n/a"
        rat_str = f"{float(sun['shadow_ratio']):.2f}x" if sun.get("shadow_ratio") is not None else "n/a"
        txt(sc[0] + 16, ty, "Sun:", 10.5, _hex_rgba(PALETTE["sun"]), bold=True)
        txt(sc[0] + 54, ty, f"az {az:.1f}° · elev {el_str}", 10.5, _hex_rgba(PALETTE["ink"]))
        txt(sc[0] + 16, ty + 18, "Shadow:", 10.5, _hex_rgba(PALETTE["shadow"]), bold=True)
        txt(sc[0] + 74, ty + 18, f"to {sh_b:.1f}° · ratio {rat_str}", 10.5, _hex_rgba(PALETTE["ink"]))
        if sun.get("utc"):
            txt(sc[0] + 16, ty + 36, f"UTC: {str(sun['utc'])[:19]}", 9.5, _hex_rgba(PALETTE["ink_muted"]))

    # --- Card C: Clues Used ---
    cc = L["clues_card"]
    used_n = sum(1 for c in view["clues"] if c["used"])
    card(cc, "Clues Used — Weight & Strength Color", f"{used_n}/{len(view['clues'])} used")
    lx, ly = cc[0] + 16, cc[1] + 44
    for skey in ("computed", "read", "observed", "envmatch", "inferred"):
        st = STRENGTH_STYLE[skey]
        pw = len(st["label"]) * 5.7 + 16
        if lx + pw > cc[2] - 10:
            break
        rrect((lx, ly, lx + pw, ly + 17), 4, fill=_hex_rgba(st["bg"]), outline=_hex_rgba(st["color"], 115), w=1.0)
        d.ellipse([sx(lx + 4), sx(ly + 5.5), sx(lx + 10), sx(ly + 11.5)], fill=_hex_rgba(st["color"]))
        txt(lx + 13, ly + 3, st["label"], 9.2, _hex_rgba(st["color"]), bold=True)
        lx += pw + 6

    cy_row = cc[1] + 74
    row_w = (cc[2] - cc[0]) - 32
    bar_col_w = 136
    for cl in L["clues_shown"]:
        st = STRENGTH_STYLE[cl["strength_key"]]
        alpha = 255 if cl["used"] else 135
        rrect((cc[0] + 16, cy_row, cc[0] + 16 + row_w, cy_row + 46), 7, fill=_hex_rgba("#F8FAFC"), outline=_hex_rgba(PALETTE["border_soft"]), w=1.0)
        rrect((cc[0] + 16, cy_row, cc[0] + 21, cy_row + 46), 2.5, fill=_hex_rgba(st["color"], alpha))
        rrect((cc[0] + 28, cy_row + 7, cc[0] + 60, cy_row + 24), 4, fill=_hex_rgba(st["bg"], alpha))
        txt(cc[0] + 44, cy_row + 15.5, cl["id"], 10.2, _hex_rgba(st["color"], alpha), bold=True, anchor="mm")
        kpill = f"{cl['status']} · {cl['kind']}" if cl["strength_key"] != "envmatch" else "envmatch · bounded <=3x"
        txt(cc[0] + 66, cy_row + 9, kpill, 9.8, _hex_rgba(st["color"], alpha), bold=True)
        txt_max = max(24, int((row_w - bar_col_w - 30) / 6.1))
        txt(cc[0] + 28, cy_row + 27, _trunc(cl["text"], txt_max), 10.8, _hex_rgba(PALETTE["ink"], alpha))

        bx = cc[2] - 16 - bar_col_w
        if cl["excluded_names"]:
            rrect((bx + 18, cy_row + 8, bx + bar_col_w - 8, cy_row + 26), 4, fill=_hex_rgba(PALETTE["excluded_bg"]), outline=_hex_rgba(PALETTE["excluded"]), w=1.0)
            txt(bx + 18 + (bar_col_w - 26) / 2, cy_row + 17, f"EXCLUDES ({len(cl['excluded_names'])})", 9.6, _hex_rgba(PALETTE["excluded"]), bold=True, anchor="mm")
            txt(bx + bar_col_w - 8, cy_row + 30, _trunc(", ".join(cl["excluded_names"]), 20), 9.2, _hex_rgba(PALETTE["ink_sec"]), anchor="ra")
        elif cl["lr"] is not None:
            lr = float(cl["lr"])
            is_for = lr >= 1.0
            bcol = st["color"] if is_for else PALETTE["against"]
            frac = _lr_bar_fraction(lr)
            track_w = bar_col_w - 22
            lbl_lr = f"{'x' if is_for else '/'}{lr if is_for else 1.0 / max(lr, 1e-6):.2g} {'for' if is_for else 'against'}"
            txt(bx + bar_col_w - 8, cy_row + 6, lbl_lr, 10.5, _hex_rgba(bcol, alpha), bold=True, anchor="ra")
            rrect((bx + 14, cy_row + 22, bx + 14 + track_w, cy_row + 29), 3.5, fill=_hex_rgba("#E2E8F0"))
            rrect((bx + 14, cy_row + 22, bx + 14 + max(6.0, track_w * frac), cy_row + 29), 3.5, fill=_hex_rgba(bcol, alpha))
            if cl["target"]:
                txt(bx + bar_col_w - 8, cy_row + 32, f"-> {_trunc(cl['target'], 18)}", 9.2, _hex_rgba(PALETTE["ink_sec"], alpha), anchor="ra")
        else:
            txt(bx + bar_col_w - 8, cy_row + 17, "unused", 10, _hex_rgba(PALETTE["ink_muted"]), anchor="ra")
        cy_row += 54

    # --- Card D: Matched Map Features ---
    fc = L["feats_card"]
    env = view.get("envmatch") or {}
    chosen_env = env.get("chosen") or {}
    feats = L["all_feats"]
    if feats:
        mc = chosen_env.get("matched_count", sum(1 for f in feats if f.get("matched")))
        tc = chosen_env.get("total_features", len(feats))
        sc_val = float(chosen_env.get("score", 0.0))
        card(fc, "Matched Visual Map Features (envmatch)", f"{mc}/{tc} matched · score {sc_val:.2f}")
        fy = fc[1] + 52
        fw = (fc[2] - fc[0]) - 32
        for ft in feats:
            ok = bool(ft.get("matched"))
            q = float(ft.get("quality", 0.0))
            bg = "#F0FDFA" if ok else "#F8FAFC"
            bd = "#5EEAD4" if ok else "#E2E8F0"
            icol = PALETTE["search"] if ok else PALETTE["ink_muted"]
            rrect((fc[0] + 16, fy, fc[0] + 16 + fw, fy + 28), 6, fill=_hex_rgba(bg), outline=_hex_rgba(bd), w=1.0)
            txt(fc[0] + 26, fy + 7, "OK" if ok else "--", 9.2, _hex_rgba(icol), bold=True)
            txt(fc[0] + 50, fy + 7, _trunc(ft.get("feature", ""), 21), 10.4, _hex_rgba(PALETTE["ink"]), bold=True)
            det = ft.get("detail") or ("no match nearby" if not ok else "")
            txt(fc[0] + 204, fy + 7, _trunc(det, 43), 10.0, _hex_rgba(PALETTE["ink_sec"]))
            qbx = fc[2] - 96
            rrect((qbx, fy + 10, qbx + 54, fy + 17), 3.5, fill=_hex_rgba("#E2E8F0"))
            if q > 0:
                rrect((qbx, fy + 10, qbx + max(4.0, 54 * q), fy + 17), 3.5, fill=_hex_rgba(icol))
            txt(fc[2] - 20, fy + 7, f"{q:.2f}", 9.8, _hex_rgba(icol), bold=True, anchor="ra")
            fy += 34
        txt(fc[0] + 16, fc[3] - 22, "Bounded-weight hint (LR <= 3x): OSM map matches rank candidates and never exclude zones.", 9.8, _hex_rgba(PALETTE["search"]), bold=True)
    else:
        card(fc, "Decision Notes & Falsification", "")
        ny = fc[1] + 52
        if view["falsify"]:
            for item in view["falsify"][:4]:
                txt(fc[0] + 18, ny, f"• {_trunc(item, 72)}", 10.8, _hex_rgba(PALETTE["ink"]))
                ny += 22
        else:
            txt(fc[0] + 18, ny, "No envmatch features or falsification conditions recorded on this board yet.", 10.8, _hex_rgba(PALETTE["ink_sec"]))

    # --- Footer ---
    fr = L["footer_rect"]
    rrect(fr, 8, fill=_hex_rgba("#FFFFFF"), outline=_hex_rgba(PALETTE["border_soft"]), w=1.0)
    left_foot = f"Falsify: {_trunc(view['falsify'][0], 78)}" if view["falsify"] else "Discrete candidates are never averaged to a midpoint; exclusions require computed files."
    txt(fr[0] + 14, fr[1] + 9, left_foot, 10, _hex_rgba(PALETTE["ink_sec"]))
    txt(fr[2] - 14, fr[1] + 9, "Rendered from board.json · pure Python (no external services)", 9.6, _hex_rgba(PALETTE["ink_muted"]), anchor="ra")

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
) -> Path:
    """Render board dictionary to SVG or PNG and return the written path."""
    out = Path(out_path)
    chosen_fmt = (fmt or out.suffix.lstrip(".") or "svg").lower()
    if chosen_fmt not in ("svg", "png"):
        raise ValueError(f"Unsupported output format {chosen_fmt!r}: use .svg or .png")

    view = extract_board_view(b, board_dir=board_dir, prior_by=prior_by, title=title, sun_override=sun_override)
    out.parent.mkdir(parents=True, exist_ok=True)
    if chosen_fmt == "svg":
        out.write_text(render_svg(view, width=width), encoding="utf-8")
    else:
        render_png(view, out, width=width)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board", type=Path, default=Path("board.json"), help="path to board.json")
    ap.add_argument("--out", type=Path, required=True, help="output path (.svg or .png)")
    ap.add_argument("--format", choices=["svg", "png"], help="force format (inferred from --out suffix if omitted)")
    ap.add_argument("--title", help="optional custom title")
    ap.add_argument("--prior-by", choices=["none", "area"], default="none")
    ap.add_argument("--width", type=int, default=1400, help="image width in pixels (default 1400)")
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
            title=args.title, width=args.width, fmt=args.format, sun_override=sun_override,
        )
    except (ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
    print(path)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
