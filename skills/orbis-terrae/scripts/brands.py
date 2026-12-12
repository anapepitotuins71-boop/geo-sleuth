#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Brands, models and corporate uniforms: deduce candidate countries from visible footwear, sportswear,
streetwear and work uniforms, and narrow down zones with Overpass nearby store/HQ lookups when coordinates exist.

Fixed privacy rule: ONLY garments, footwear, uniforms and visible logos. Never identify people, infer personal
attributes, or use faces.

Catalog: data/brands.json (curated with cited web sources, honest strength ratings and explicit unverified flags).
Every entry is an open list: brands never penalize or exclude unmentioned countries, because clothing travels via
tourism, e-commerce, diaspora and second-hand trade. Unverified entries are automatically down-weighted.

  checklist [--category c]          what garments, shoes and uniform logos to look for
  list [--category c]               one line per catalog entry: id, strength, verified status, markets
  search <words>                    find brand, model or uniform entries from keywords
  show <id_or_name>                 full entry, models, OSM tags, counterexamples and sources
  match <item> [<item> ...]         rank candidate countries with score + explanation; with --at / --bbox / --board
                                    also queries Overpass for nearby stores or offices to narrow the zone
  nearby <item> [<item> ...]        query Overpass for nearby stores, branches or offices/HQs of the brand(s)
  country <cc|name>                 brands and corporate uniforms most associated with a country

Recording on the board: `board.py brand <item> [<item> ...] --file crop.png` records one observed clue per
matched brand/model/uniform and applies capped country-level evidence (capped at 3.0 per clue and 3.0 combined
across all brand clues per country; never down-weights or excludes any country).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from _net import PROXY_HELP  # noqa: E402
import osm  # noqa: E402
import patterns  # noqa: E402

DATA = HERE.parent / "data"

PRIVACY_RULE = (
    "Garments, footwear, uniforms, and visible logos only. "
    "Never identify people, infer personal attributes, or use faces."
)
LIMITS_NOTE = (
    "Brands, models, and uniforms are soft, open-list observations: clothing travels via tourism, "
    "e-commerce, diaspora, and second-hand trade, and OSM store/office coverage is incomplete. "
    "They rank candidate countries with capped weight (<=3.0 combined) and never exclude any country."
)

# Conservative likelihood ratios (strictly lower than patterns.py; always >= 1.0, never excludes).
LR_FOR = {"strong": 2.5, "medium": 1.8, "weak": 1.3, "minimal": 1.05}
UNVERIFIED_MAX_LR = 1.3
BRAND_CAP = 3.0

_CAT: dict | None = None


def catalog() -> dict:
    global _CAT
    if _CAT is None:
        f = DATA / "brands.json"
        if not f.exists():
            sys.exit(f"{f} not found: reinstall the skill folder")
        _CAT = json.loads(f.read_text(encoding="utf-8"))
    return _CAT


def brands() -> list[dict]:
    return catalog()["brands"]


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in s if not unicodedata.combining(ch)).lower())


def _norm_text(s: str) -> str:
    """Lowercased, accent-folded text preserving non-Latin scripts (CJK, Cyrillic, Hangul, Arabic, Thai)."""
    s = unicodedata.normalize("NFKD", s or "")
    stripped = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    return " ".join(re.findall(r"\w+", stripped))


def _tokens(s: str) -> list[str]:
    return _norm_text(s).split()


def _same_label(a: str, b: str) -> bool:
    na, nb = _norm_text(a), _norm_text(b)
    if na and nb and na == nb:
        return True
    fa, fb = _fold(a), _fold(b)
    return bool(fa and fb and fa == fb)


def resolve(query: str) -> tuple[dict, dict | None] | None:
    """Resolve an id, brand name, alias, model name, or uniform label to (brand_entry, matched_model_or_None)."""
    q = (query or "").strip()
    if not q:
        return None
    ql = q.lower()

    # 1. Exact id match
    for b in brands():
        if b["id"].lower() == ql:
            return b, None

    # 2. Exact model name / alias match (prefer specific model/sub-banner like "Penneys" or "Lieferando")
    for b in brands():
        for m in b.get("models", []):
            if any(_same_label(q, cand) for cand in [m["name"], *m.get("aliases", [])]):
                return b, m

    # 3. Exact brand name / alias match
    for b in brands():
        if any(_same_label(q, cand) for cand in [b["name"], *b.get("aliases", [])]):
            return b, None

    # 4. Token-level match against models (e.g. "Panam Campeon", "Olympikus Corre 4")
    q_toks = set(_tokens(q))
    if q_toks:
        model_hits: list[tuple[int, int, dict, dict]] = []
        for b in brands():
            brand_toks = set(_tokens(" ".join([b["id"], b["name"], *b.get("aliases", [])])))
            for m in b.get("models", []):
                m_toks = set(_tokens(" ".join([m["name"], *m.get("aliases", [])])))
                if not m_toks:
                    continue
                if q_toks <= (m_toks | brand_toks) and (q_toks & m_toks):
                    model_hits.append((len(q_toks & m_toks), len(m_toks), b, m))
        if model_hits:
            model_hits.sort(key=lambda t: (-t[0], t[1]))
            if len(model_hits) == 1 or model_hits[0][0] > model_hits[1][0]:
                return model_hits[0][2], model_hits[0][3]

    # 5. Token-level match against brand id/name/aliases
    if q_toks:
        brand_hits: list[tuple[int, int, dict]] = []
        for b in brands():
            all_names = [b["id"], b["name"], *b.get("aliases", [])]
            b_toks = set(_tokens(" ".join(all_names)))
            if q_toks <= b_toks:
                brand_hits.append((len(q_toks), len(b_toks), b))
        if brand_hits:
            brand_hits.sort(key=lambda t: (-t[0], t[1]))
            if len(brand_hits) == 1 or brand_hits[0][1] < brand_hits[1][1]:
                return brand_hits[0][2], None

    return None


def get(query: str) -> tuple[dict, dict | None]:
    hit = resolve(query)
    if hit:
        return hit
    close = [b["id"] for b in search(query.replace("-", " "))][:5]
    sys.exit(
        f"No brand, model or uniform '{query}' in data/brands.json."
        + (f" Did you mean: {', '.join(close)}?" if close else " `brands.py search <words>` finds entries.")
    )


def search(text: str) -> list[dict]:
    """Rank catalog entries by how many query words match id, name, aliases, models, look_for, category, or within."""
    words = [w for w in text.lower().split() if w.strip()]
    scored: list[tuple[int, int, dict]] = []
    for b in brands():
        model_text = " ".join(
            " ".join([m["name"], *m.get("aliases", []), m.get("look_for", ""), m.get("note", "")])
            for m in b.get("models", [])
        )
        raw = " ".join([
            b["id"], b["name"], *b.get("aliases", []), model_text,
            b["category"], b["look_for"], b.get("within", ""),
        ]).lower()
        tokens = re.findall(r"\w+", raw)
        folded = [_fold(t) for t in tokens]
        name_raw = " ".join([b["id"], b["name"], *b.get("aliases", []), model_text]).lower()
        name_tokens = re.findall(r"\w+", name_raw)
        name_folded = [_fold(t) for t in name_tokens]
        hits = 0
        name_hits = 0
        for w in words:
            fw = _fold(w)
            in_name = any(w in t for t in name_tokens) or (bool(fw) and any(fw in t for t in name_folded if t))
            in_all = in_name or any(w in t for t in tokens) or (bool(fw) and any(fw in t for t in folded if t))
            if in_all:
                hits += 1
            if in_name:
                name_hits += 1
        if hits:
            scored.append((hits, name_hits, b))
    scored.sort(key=lambda t: (-t[0], -t[1], t[2]["id"]))
    return [b for _, _, b in scored]


def effective_spec(brand: dict, model: dict | None = None) -> dict:
    """Effective countries, also, strength, LR, osm_names, and verification status for a (brand, model) match."""
    if model is not None:
        countries = list(model.get("countries", brand.get("countries", [])))
        also = list(model.get("also", [])) if "countries" in model else list(brand.get("also", []))
        strength = model.get("strength") or brand["strength"]
        if brand["name"].lower() in model["name"].lower() or model["name"].lower() in brand["name"].lower():
            label = model["name"]
        else:
            label = f"{brand['name']} — {model['name']}"
        look_for = model.get("look_for") or brand["look_for"]
        note = model.get("note") or brand.get("within", "")
        osm_names = list(model.get("osm_names") or (brand.get("osm") or {}).get("brand_names") or [brand["name"]])
    else:
        countries = list(brand.get("countries", []))
        also = list(brand.get("also", []))
        strength = brand["strength"]
        label = brand["name"]
        look_for = brand["look_for"]
        note = brand.get("within", "")
        osm_names = list((brand.get("osm") or {}).get("brand_names") or [brand["name"]])

    unverified = bool(brand.get("unverified"))
    base_lr = LR_FOR[strength]
    lr_primary = min(base_lr, UNVERIFIED_MAX_LR) if unverified else base_lr
    lr_also = round(math.sqrt(lr_primary), 3) if also else 1.0
    return {
        "id": brand["id"],
        "label": label,
        "model": model["name"] if model else None,
        "category": brand["category"],
        "countries": countries,
        "also": also,
        "strength": strength,
        "unverified": unverified,
        "unverified_reason": brand.get("unverified_reason", ""),
        "lr_primary": round(lr_primary, 3),
        "lr_also": lr_also,
        "look_for": look_for,
        "within": note,
        "counterexamples": brand["counterexamples"],
        "osm_names": osm_names,
        "osm_tags": list((brand.get("osm") or {}).get("tags") or []),
        "sources": list(brand.get("sources", [])),
    }


def weights(brand: dict, model: dict | None = None) -> dict[str, float]:
    """Open-list likelihood ratio per ISO country code for one observed brand/model/uniform (always >= 1.0)."""
    spec = effective_spec(brand, model)
    w: dict[str, float] = {}
    for c in spec["countries"]:
        w[c] = spec["lr_primary"]
    for c in spec["also"]:
        w.setdefault(c, spec["lr_also"])
    return w


def match(items: list[str]) -> dict:
    """Combine one or more observed brands, models or uniforms into candidate countries with score and explanation."""
    resolved: list[tuple[dict, dict | None, str]] = []
    seen_keys: set[tuple[str, str | None]] = set()
    unmatched: list[str] = []
    duplicates: list[str] = []

    for raw in items:
        hit = resolve(raw)
        if not hit:
            unmatched.append(raw)
            continue
        b, m = hit
        key = (b["id"], m["name"] if m else None)
        if key in seen_keys:
            duplicates.append(raw)
            continue
        seen_keys.add(key)
        resolved.append((b, m, raw))

    specs = [effective_spec(b, m) for b, m, _ in resolved]
    raw_scores: dict[str, float] = {}
    reasons: dict[str, list[dict]] = {}

    for spec in specs:
        for c in spec["countries"]:
            raw_scores[c] = raw_scores.get(c, 1.0) * spec["lr_primary"]
            reasons.setdefault(c, []).append({
                "id": spec["id"],
                "label": spec["label"],
                "role": "primary",
                "lr": spec["lr_primary"],
                "strength": spec["strength"],
                "unverified": spec["unverified"],
                "within": spec["within"],
            })
        for c in spec["also"]:
            if c in spec["countries"]:
                continue
            raw_scores[c] = raw_scores.get(c, 1.0) * spec["lr_also"]
            reasons.setdefault(c, []).append({
                "id": spec["id"],
                "label": spec["label"],
                "role": "secondary",
                "lr": spec["lr_also"],
                "strength": spec["strength"],
                "unverified": spec["unverified"],
                "within": spec["within"],
            })

    capped_scores = {c: round(min(v, BRAND_CAP), 3) for c, v in raw_scores.items()}
    total = sum(capped_scores.values()) or 1.0
    ordered = sorted(capped_scores, key=lambda c: (-capped_scores[c], -raw_scores[c], c))

    ranking = []
    for c in ordered:
        bits = []
        for r in reasons[c]:
            tier = "dominant/core market" if r["role"] == "primary" else "secondary market (half weight)"
            tag = f"{r['strength']}, unverified" if r["unverified"] else r["strength"]
            bits.append(f"{r['label']} ({tier}, {tag}, ×{r['lr']:g})")
        capped_note = (
            f" [combined raw ×{raw_scores[c]:.2g} capped at ×{BRAND_CAP:g}]"
            if raw_scores[c] > BRAND_CAP + 1e-6 else ""
        )
        ranking.append({
            "code": c,
            "name": patterns.country_name(c),
            "lr": capped_scores[c],
            "raw_lr": round(raw_scores[c], 3),
            "share": round(capped_scores[c] / total, 3),
            "matched": [r["id"] for r in reasons[c]],
            "explanation": "; ".join(bits) + capped_note,
            "reasons": reasons[c],
        })

    return {
        "privacy_rule": PRIVACY_RULE,
        "limits": LIMITS_NOTE,
        "others_lr": 1.0,
        "cap": BRAND_CAP,
        "observed": specs,
        "unmatched": unmatched,
        "duplicates": duplicates,
        "ranking": ranking,
    }


# ---------------------------------------------------------------- Overpass narrowing

def _overpass_regex_escape(text: str) -> str:
    """Escape a literal brand name for use inside an Overpass QL double-quoted regex."""
    escaped = re.sub(r"([.^$*+?()\[\]{}|\\])", r"\\\1", text.strip())
    return escaped.replace('"', '\\"')


def _tag_clause(tag: str) -> str:
    if "=" in tag:
        k, v = tag.split("=", 1)
        return f'["{k}"="{v}"]'
    return f'["{tag}"]'


def _name_regex(names: list[str]) -> str:
    """Regex for OSM name tags: short ASCII tokens (<=3 chars like CU, 4F, Max) match full name only to avoid false substrings."""
    short = [_overpass_regex_escape(n) for n in names if len(n) <= 3 and n.isascii()]
    long_ = [_overpass_regex_escape(n) for n in names if not (len(n) <= 3 and n.isascii())]
    branches = []
    if short:
        branches.append(f"^({'|'.join(short)})$")
    if long_:
        branches.append(f"({'|'.join(long_)})")
    return "|".join(branches)


def build_overpass_query(brand_names: list[str], tags: list[str] | None, scope: str, timeout: int = 120) -> str:
    """Build an Overpass QL query finding stores, branches, or corporate offices/HQs for the given brand names."""
    clean_names = list(dict.fromkeys(n.strip() for n in brand_names if n and n.strip()))
    if not clean_names:
        raise ValueError("At least one brand name is required to build an Overpass query")
    rx = "|".join(_overpass_regex_escape(n) for n in clean_names)
    name_rx = _name_regex(clean_names)
    # Exact brand/operator tag matches plus name matches restricted to relevant shop/amenity/office tags.
    tag_filters = list(dict.fromkeys([*(tags or []), "office"]))
    if not tags:
        tag_filters = ["shop", "amenity", "office"]
    parts = [
        f'nwr["brand"~"^({rx})$",i]{scope};',
        f'nwr["operator"~"^({rx})$",i]{scope};',
    ]
    for tf in tag_filters:
        parts.append(f'nwr["name"~"{name_rx}",i]{_tag_clause(tf)}{scope};')
    return f"[out:json][timeout:{timeout}];(" + "".join(parts) + ");out center tags;"


def _place_kind(tags: dict) -> str:
    if "office" in tags or tags.get("building") == "office":
        return f"office:{tags.get('office') or 'yes'}"
    for key in ("shop", "amenity", "craft", "industrial"):
        if tags.get(key):
            return f"{key}:{tags[key]}"
    return "brand_poi"


def _format_address(tags: dict) -> str:
    parts = [tags.get(k, "") for k in ("addr:street", "addr:housenumber", "addr:city", "addr:postcode")]
    return ", ".join(p for p in parts if p)


def _pad_bbox(s: float, w: float, n: float, e: float, pad_m: float = 300.0) -> list[float]:
    lat = (s + n) / 2
    dy = pad_m / 110574.0
    dx = pad_m / (111320.0 * max(math.cos(math.radians(lat)), 1e-6))
    return [round(s - dy, 6), round(w - dx, 6), round(n + dy, 6), round(e + dx, 6)]


def nearby_overpass(
    items: list[str],
    *,
    at: tuple[float, float] | None = None,
    bbox: tuple[float, float, float, float] | None = None,
    radius: float = 5000.0,
    limit: int = 20,
    proxy: str | None = None,
    cache: Path | None = None,
) -> dict:
    """Query Overpass for nearby stores, branches, or corporate offices/HQs of the observed brand(s)."""
    if at is None and bbox is None:
        raise ValueError("Provide either at=(lat, lon) or bbox=(s, w, n, e)")

    brand_names: list[str] = []
    tags: list[str] = []
    resolved_labels: list[str] = []
    for raw in items:
        hit = resolve(raw)
        if hit:
            spec = effective_spec(*hit)
            resolved_labels.append(spec["label"])
            brand_names.extend(spec["osm_names"])
            tags.extend(spec["osm_tags"])
        elif raw.strip():
            resolved_labels.append(raw.strip())
            brand_names.append(raw.strip())

    brand_names = list(dict.fromkeys(brand_names))
    tags = list(dict.fromkeys(tags))

    if bbox is not None:
        s, w, n, e = bbox
        if not (-90 <= s <= n <= 90) or w > e:
            sys.exit(f"--bbox must be south,west,north,east with south <= north and west <= east (got {s},{w},{n},{e})")
        scope = f"({s:.6f},{w:.6f},{n:.6f},{e:.6f})"
        ref = ((s + n) / 2.0, (w + e) / 2.0)
        scope_desc = f"bbox {s:.4f},{w:.4f},{n:.4f},{e:.4f}"
    else:
        lat, lon = at  # type: ignore[misc]
        scope = f"(around:{radius:.0f},{lat:.6f},{lon:.6f})"
        ref = (lat, lon)
        scope_desc = f"within {radius:.0f} m of {lat:.5f},{lon:.5f}"

    ql = build_overpass_query(brand_names, tags, scope)
    cache_dir = cache or Path(".geo-cache/osm")
    try:
        data = osm.run(ql, proxy, cache_dir)
    except SystemExit as exc:
        return {
            "status": "error",
            "error": str(exc),
            "scope": scope_desc,
            "query_brands": brand_names,
            "ql": ql,
            "count": 0,
            "places": [],
            "narrowed_bbox": None,
            "note": "Overpass unavailable: missing OSM results never exclude a candidate zone.",
        }

    seen_ids: set[tuple[str, int]] = set()
    places: list[dict] = []
    for el in data.get("elements", []):
        key = (el.get("type", ""), int(el.get("id", 0)))
        if key in seen_ids:
            continue
        seen_ids.add(key)
        ll = osm._center(el)
        if not ll or ll[0] is None or ll[1] is None:
            continue
        el_tags = el.get("tags") or {}
        name = el_tags.get("name") or el_tags.get("brand") or el_tags.get("operator") or f"{el['type']}/{el['id']}"
        dist_m = round(osm._dist(ref, ll), 1)
        places.append({
            "osm_id": f"{el['type']}/{el['id']}",
            "name": name,
            "brand": el_tags.get("brand") or el_tags.get("operator") or "",
            "kind": _place_kind(el_tags),
            "lat": round(float(ll[0]), 6),
            "lon": round(float(ll[1]), 6),
            "distance_m": dist_m,
            "address": _format_address(el_tags),
        })

    places.sort(key=lambda x: (x["distance_m"], x["name"]))
    top_places = places[:limit]
    narrowed_bbox = None
    if top_places:
        lats = [p["lat"] for p in top_places]
        lons = [p["lon"] for p in top_places]
        narrowed_bbox = _pad_bbox(min(lats), min(lons), max(lats), max(lons), pad_m=300.0)

    return {
        "status": "ok",
        "scope": scope_desc,
        "labels": resolved_labels,
        "query_brands": brand_names,
        "ql": ql,
        "count": len(places),
        "places": top_places,
        "narrowed_bbox": narrowed_bbox,
        "note": (
            "Nearby OSM stores/offices narrow the candidate search area, especially for staff uniforms. "
            "Missing or zero OSM results NEVER exclude a zone: retail coverage in OSM is incomplete and people move away from stores."
        ),
    }


def board_coord_candidates(board_path: Path, candidate_filter: str | None = None) -> list[dict]:
    """Read open candidates with coordinates (center, scan_bbox, or bbox) from a board.json file."""
    if not board_path.exists():
        sys.exit(f"No {board_path}: run `board.py init` first")
    b = json.loads(board_path.read_text(encoding="utf-8"))
    out = []
    for name, c in (b.get("candidates") or {}).items():
        if c.get("status") == "excluded":
            continue
        if candidate_filter and name.lower() != candidate_filter.lower():
            continue
        bb = c.get("scan_bbox") or c.get("bbox")
        center = c.get("center")
        if not center and bb and len(bb) == 4:
            center = [(float(bb[0]) + float(bb[2])) / 2.0, (float(bb[1]) + float(bb[3])) / 2.0]
        if center or bb:
            out.append({
                "name": name,
                "level": c.get("level", ""),
                "center": [float(center[0]), float(center[1])] if center else None,
                "bbox": [float(v) for v in bb] if bb and len(bb) == 4 else None,
                "has_scan_bbox": bool(c.get("scan_bbox")),
            })
    return out


def narrow_board_candidates(
    items: list[str],
    board_path: Path,
    *,
    candidate_filter: str | None = None,
    radius: float = 5000.0,
    limit: int = 10,
    proxy: str | None = None,
    cache: Path | None = None,
) -> list[dict]:
    """Run Overpass store/HQ lookups for each open coordinate candidate on board.json."""
    cands = board_coord_candidates(board_path, candidate_filter)
    results = []
    for c in cands:
        bb = c["bbox"]
        use_bbox = None
        use_at = None
        if bb is not None:
            diag = osm._dist((bb[0], bb[1]), (bb[2], bb[3]))
            if c["has_scan_bbox"] or diag <= max(radius * 2.5, 50000.0):
                use_bbox = (bb[0], bb[1], bb[2], bb[3])
            elif c["center"]:
                use_at = (c["center"][0], c["center"][1])
        elif c["center"]:
            use_at = (c["center"][0], c["center"][1])
        res = nearby_overpass(
            items, at=use_at, bbox=use_bbox, radius=radius, limit=limit, proxy=proxy, cache=cache
        )
        results.append({"candidate": c["name"], "level": c["level"], **res})
    return results


def _write_pois(out_path: Path, places: list[dict]) -> None:
    pts: dict[str, list[float]] = {}
    for p in places:
        label = f"{p['name']} ({p['kind']}, {int(round(p['distance_m']))}m)"
        if label in pts:
            label = f"{label} #{p['osm_id']}"
        pts[label] = [p["lat"], p["lon"]]
    out_path.write_text(json.dumps(pts, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- CLI commands

def _fmt_markets(b: dict) -> str:
    out = ", ".join(b.get("countries", [])) or "global"
    if b.get("also"):
        out += " + also " + ", ".join(b["also"])
    return out


def cmd_checklist(args) -> None:
    print(f"FIXED PRIVACY RULE: {PRIVACY_RULE}\n")
    cats = catalog()["_meta"].get("categories", {})
    for cat, desc in cats.items():
        if args.category and cat != args.category:
            continue
        print(f"## {cat}: {desc}")
        for b in brands():
            if b["category"] == cat:
                flag = " [unverified]" if b.get("unverified") else ""
                print(f"- [{b['id']}] {b['name']} ({b['strength']}{flag}): {b['look_for']}")
                for m in b.get("models", []):
                    mc = ", ".join(m.get("countries", [])) or "global"
                    print(f"    · model {m['name']} [{m.get('strength', b['strength'])} → {mc}]: {m['look_for']}")
        print()
    print(f"Limits: {LIMITS_NOTE}")


def cmd_list(args) -> None:
    for b in brands():
        if args.category and b["category"] != args.category:
            continue
        if args.unverified_only and not b.get("unverified"):
            continue
        flag = "unverified" if b.get("unverified") else "verified  "
        print(f"{b['id']:28} {b['category']:16} {b['strength']:7} {flag} {_fmt_markets(b)}")


def cmd_search(args) -> None:
    hits = search(" ".join(args.words))
    if not hits:
        print("No catalog brand/model/uniform matches; you can still run `brands.py nearby <brand> --at lat,lon` to search OSM.")
        return
    for b in hits[: args.limit]:
        flag = " [unverified]" if b.get("unverified") else ""
        print(f"{b['id']:28} {b['name']} [{b['strength']}{flag}]  →  {_fmt_markets(b)}")


def cmd_show(args) -> None:
    b, m = get(args.query)
    spec = effective_spec(b, m)
    if args.json:
        print(json.dumps({"privacy_rule": PRIVACY_RULE, "entry": b, "matched_model": m, "effective": spec},
                         ensure_ascii=False, indent=1))
        return
    flag = " [UNVERIFIED]" if b.get("unverified") else ""
    print(f"{b['id']}  [{b['category']}, {spec['strength']}]{flag}  {spec['label']}")
    print(f"  Privacy rule: {PRIVACY_RULE}")
    print(f"  Look for: {spec['look_for']}")
    print(f"  Primary markets (×{spec['lr_primary']:g}): {', '.join(f'{c} {patterns.country_name(c)}' for c in spec['countries']) or 'global / none boosted'}")
    if spec["also"]:
        print(f"  Secondary markets (×{spec['lr_also']:g}): {', '.join(f'{c} {patterns.country_name(c)}' for c in spec['also'])}")
    if spec["within"]:
        print(f"  Regional note: {spec['within']}")
    if b.get("unverified"):
        print(f"  Unverified reason: {b['unverified_reason']} (weight automatically capped at ×{UNVERIFIED_MAX_LR:g})")
    if b.get("models"):
        print("  Models / sub-banners:")
        for mod in b["models"]:
            mc = ", ".join(mod.get("countries", [])) or "global"
            print(f"    - {mod['name']} [{mod.get('strength', b['strength'])} → {mc}]: {mod['look_for']}")
    print(f"  OSM search names: {', '.join(spec['osm_names'])}  tags: {', '.join(spec['osm_tags']) or 'shop/amenity/office'}")
    print(f"  Counterexamples: {b['counterexamples']}")
    print(f"  Sources: {'; '.join(b.get('sources', []))}")


def _print_nearby_block(res: dict, prefix: str = "") -> None:
    if res["status"] != "ok":
        print(f"{prefix}Overpass lookup failed ({res['scope']}): {res['error']}")
        print(f"{prefix}Note: {res['note']}")
        return
    print(f"{prefix}Overpass ({res['scope']}): {res['count']} matching stores/offices found (showing {len(res['places'])})")
    for i, pl in enumerate(res["places"], 1):
        addr = f"  [{pl['address']}]" if pl["address"] else ""
        print(f"{prefix}  {i:02d}. {pl['name']} ({pl['kind']}) — {pl['distance_m']:.0f} m @ {pl['lat']:.5f},{pl['lon']:.5f}{addr}")
    if res["narrowed_bbox"]:
        bb = ",".join(f"{v:.5f}" for v in res["narrowed_bbox"])
        print(f"{prefix}  Narrowed bbox around matches: {bb}")
    print(f"{prefix}  Note: {res['note']}")


def cmd_match(args) -> None:
    r = match(args.items)
    overpass_results = None
    all_places: list[dict] = []

    if args.at or args.bbox:
        overpass_results = nearby_overpass(
            args.items,
            at=args.at,
            bbox=args.bbox,
            radius=args.radius,
            limit=args.nearby_limit,
            proxy=args.proxy,
            cache=args.cache,
        )
        all_places = overpass_results.get("places", [])
    elif args.board:
        overpass_results = narrow_board_candidates(
            args.items,
            args.board,
            candidate_filter=args.candidate,
            radius=args.radius,
            limit=args.nearby_limit,
            proxy=args.proxy,
            cache=args.cache,
        )
        for block in overpass_results:
            all_places.extend(block.get("places", []))

    if overpass_results is not None:
        r["overpass"] = overpass_results
    if args.out and all_places:
        _write_pois(args.out, all_places)
        r["out"] = str(args.out)

    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return

    print(f"Privacy rule: {PRIVACY_RULE}")
    if r["duplicates"]:
        print(f"Repeated observations counted once: {', '.join(r['duplicates'])}")
    if r["observed"]:
        desc = ", ".join(
            f"{s['label']} ({s['strength']}" + (", unverified" if s["unverified"] else "") + ")"
            for s in r["observed"]
        )
        print(f"Matched {len(r['observed'])} catalog items: {desc}")
    if r["unmatched"]:
        print(f"Not in data/brands.json (no country score assigned): {', '.join(r['unmatched'])}")
    if r["ranking"]:
        print(f"Candidate countries (open list, combined brand LR capped at ×{BRAND_CAP:g}; unmentioned countries stay at ×1):")
        for row in r["ranking"][: args.limit]:
            print(f"  {row['code']} {row['name']:24} ×{row['lr']:<5g} (share {row['share']:>5.1%})  {row['explanation']}")
        if len(r["ranking"]) > args.limit:
            print(f"  … {len(r['ranking'])} countries total; raise --limit")
    else:
        print("No country candidates boosted (global/minimal brand or unmatched item).")
    print("  -- every country not listed here ×1 (never excluded) --")

    for s in r["observed"]:
        if s["within"]:
            print(f"  Regional note [{s['id']}]: {s['within']}")
        if s["unverified"]:
            print(f"  Unverified [{s['id']}]: {s['unverified_reason']}")
        print(f"  Counterexamples [{s['id']}]: {s['counterexamples']}")

    if isinstance(overpass_results, dict):
        print()
        _print_nearby_block(overpass_results)
    elif isinstance(overpass_results, list):
        print()
        if not overpass_results:
            print(f"Overpass: no open candidates with coordinates found in {args.board}.")
        for block in overpass_results:
            print(f"Candidate {block['candidate']} ({block['level']}):")
            _print_nearby_block(block, prefix="  ")
    if args.out and all_places:
        print(f"Saved {len(all_places)} POIs -> {args.out}")
    print(f"Limits: {LIMITS_NOTE}")


def cmd_nearby(args) -> None:
    if not (args.at or args.bbox or args.board):
        sys.exit("Provide --at lat,lon, --bbox s,w,n,e, or --board board.json")

    if args.board:
        blocks = narrow_board_candidates(
            args.items,
            args.board,
            candidate_filter=args.candidate,
            radius=args.radius,
            limit=args.limit,
            proxy=args.proxy,
            cache=args.cache,
        )
        all_places = [pl for b in blocks for pl in b.get("places", [])]
        if args.out and all_places:
            _write_pois(args.out, all_places)
        if args.json:
            print(json.dumps({"privacy_rule": PRIVACY_RULE, "limits": LIMITS_NOTE, "candidates": blocks},
                             ensure_ascii=False, indent=1))
            return
        print(f"Privacy rule: {PRIVACY_RULE}")
        if not blocks:
            print(f"No open candidates with coordinates found in {args.board}.")
            return
        for block in blocks:
            print(f"Candidate {block['candidate']} ({block['level']}):")
            _print_nearby_block(block, prefix="  ")
        if args.out and all_places:
            print(f"Saved {len(all_places)} POIs -> {args.out}")
        return

    res = nearby_overpass(
        args.items,
        at=args.at,
        bbox=args.bbox,
        radius=args.radius,
        limit=args.limit,
        proxy=args.proxy,
        cache=args.cache,
    )
    if args.out and res.get("places"):
        _write_pois(args.out, res["places"])
    if args.json:
        print(json.dumps({"privacy_rule": PRIVACY_RULE, "limits": LIMITS_NOTE, **res}, ensure_ascii=False, indent=1))
        if res["status"] != "ok":
            sys.exit(1)
        return
    print(f"Privacy rule: {PRIVACY_RULE}")
    _print_nearby_block(res)
    if args.out and res.get("places"):
        print(f"Saved {len(res['places'])} POIs -> {args.out}")
    if res["status"] != "ok":
        sys.exit(1)


def cmd_country(args) -> None:
    code = patterns.country_code(args.name)
    if not code:
        sys.exit(f"Unknown country '{args.name}': use the ISO code (ES, JP) or the English name")
    print(f"{code} {patterns.country_name(code)}  (brands, models & uniforms)")
    print(f"Privacy rule: {PRIVACY_RULE}")
    for key, label in (("countries", "dominant / core"), ("also", "secondary")):
        rows = []
        for b in brands():
            if code in b.get(key, []):
                rows.append((b["id"], b["name"], b["category"], b["strength"], b.get("unverified", False), b.get("within", "")))
            if key == "countries":
                for m in b.get("models", []):
                    if code in m.get("countries", []) and code not in b.get("countries", []):
                        rows.append((b["id"], f"{b['name']} — {m['name']}", b["category"], m.get("strength", b["strength"]),
                                     b.get("unverified", False), m.get("note", "")))
        if rows:
            print(f"  {label}:")
            for bid, name, cat, st, unv, within in rows:
                flag = ", unverified" if unv else ""
                extra = f"  ({within})" if key == "countries" and within else ""
                print(f"    [{bid}] {name} [{cat}, {st}{flag}]{extra}")


def _neg_coords(argv: list[str]) -> list[str]:
    """Allow negative lat/lon values like -33.86,151.21 without argparse mistaking them for flags."""
    return [" " + a if re.match(r"^-\d[\d.]*(,-?[\d.]+)+$", a) else a for a in argv]


def _parse_at(s: str) -> tuple[float, float]:
    parts = [float(v) for v in s.split(",")]
    if len(parts) != 2 or not (-90 <= parts[0] <= 90 and -180 <= parts[1] <= 180):
        raise argparse.ArgumentTypeError(f"--at must be lat,lon (got {s})")
    return parts[0], parts[1]


def _parse_bbox(s: str) -> tuple[float, float, float, float]:
    parts = [float(v) for v in s.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError(f"--bbox must be south,west,north,east (got {s})")
    return parts[0], parts[1], parts[2], parts[3]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("checklist")
    c.add_argument("--category")

    ls = sub.add_parser("list")
    ls.add_argument("--category")
    ls.add_argument("--unverified-only", action="store_true")

    s = sub.add_parser("search")
    s.add_argument("words", nargs="+")
    s.add_argument("--limit", type=int, default=15)

    sh = sub.add_parser("show")
    sh.add_argument("query", help="brand id, name, alias, or model name")
    sh.add_argument("--json", action="store_true")

    def overpass_opts(sp):
        sp.add_argument("--at", type=_parse_at, help="center coordinates lat,lon for Overpass nearby store/HQ lookup")
        sp.add_argument("--bbox", type=_parse_bbox, help="south,west,north,east for Overpass store/HQ lookup")
        sp.add_argument("--board", type=Path, help="board.json: query Overpass around open candidates that have coordinates")
        sp.add_argument("--candidate", help="with --board, restrict Overpass lookup to one candidate name")
        sp.add_argument("--radius", type=float, default=5000.0, help="search radius in meters around --at or candidate center (default 5000)")
        sp.add_argument("--out", type=Path, help="save Overpass store/HQ hits as {label: [lat, lon]} JSON (compatible with board.py add --from)")
        sp.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)
        sp.add_argument("--cache", type=Path, default=Path(".geo-cache/osm"))

    m = sub.add_parser("match")
    m.add_argument("items", nargs="+", help="observed brand ids, names, models, or uniforms (garments/logos only)")
    m.add_argument("--json", action="store_true")
    m.add_argument("--limit", type=int, default=15)
    m.add_argument("--nearby-limit", type=int, default=15, help="max Overpass store/HQ places per scope")
    overpass_opts(m)

    nb = sub.add_parser("nearby")
    nb.add_argument("items", nargs="+", help="observed brand ids, names, models, or uniforms to search in OSM")
    nb.add_argument("--json", action="store_true")
    nb.add_argument("--limit", type=int, default=20)
    overpass_opts(nb)

    co = sub.add_parser("country")
    co.add_argument("name")

    args = ap.parse_args(_neg_coords(sys.argv[1:]))
    {
        "checklist": cmd_checklist,
        "list": cmd_list,
        "search": cmd_search,
        "show": cmd_show,
        "match": cmd_match,
        "nearby": cmd_nearby,
        "country": cmd_country,
    }[args.cmd](args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
