#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Visual-environment map matching via OpenStreetMap Overpass.

Given a candidate search area (lat, lon, radius) and a list of visual features observed in a photo
(road type, lane count, T/Y/X junction, curve / S-curve / direction, coastline, railway, river,
roundabout, building type, named visible shops/businesses, and optional road bearing), query
Overpass once, detect where those features co-occur, refine local cluster peaks, and return a
ranked list of distinct map positions with score, matched-feature count, ambiguity metrics, and a
compact schematic vector layer for code-only reasoning diagrams.

OSM data can be incomplete, so results serve as bounded-weight candidate hints (never grounds for
excluding zones). Network requests pass through an LRU disk cache with a hard rolling-window live
request cap, mirror failover, timeout-remark protection, and optional offline cache-only mode.

Examples:
  envmatch.py --at 48.8540,2.3325 --radius 1000 --road-type primary --building-type church --shop "Café de Flore" --out env.json
  envmatch.py --lat 51.5007 --lon -0.1246 --radius 1200 --road-type primary --lanes 4 --river --building-type bridge --building-type tower --out env.json
  envmatch.py --at 40.4168,-3.7038 --radius 800 --features features.json --max-requests 5 --out env.json
  envmatch.py --cache-status --cache .geo-cache/envmatch
"""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import unicodedata
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
from _net import PROXY_HELP  # noqa: E402
import osm  # noqa: E402


# ---------------------------------------------------------------- exceptions & cache with request cap

class RequestLimitError(RuntimeError):
    """Raised when a live Overpass request is needed but the request cap is exhausted or offline mode is active."""


_TRANSIENT_REMARK_RE = re.compile(
    r"(?:timed?\s*out|timeout|out of memory|memory|runtime error|too many requests|rate limit|busy)",
    re.I,
)


class OverpassCache:
    """Persistent LRU Overpass query cache with a rolling-window live-request budget.

    - Cache hits never consume budget; only uncached live network queries count against max_requests.
    - Enforces disk entry/byte caps via LRU eviction (based on mtime refreshed on every hit).
    - Refuses to poison the long-lived cache with truncated Overpass timeout/memory partial payloads.
    - Supports strict offline mode (cache-only, zero network calls).
    """

    def __init__(
        self,
        cache_dir: Path,
        *,
        max_requests: int = 10,
        window_seconds: int = 3600,
        ttl_seconds: int = 7 * 86400,
        min_interval: float = 1.5,
        max_cache_entries: int = 128,
        max_cache_bytes: int = 64 * 1024 * 1024,
        offline: bool = False,
        proxy: str | None = None,
        timeout: int = 120,
        rounds: int = 2,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.max_requests = max(0, int(max_requests))
        self.window_seconds = max(1, int(window_seconds))
        self.ttl_seconds = int(ttl_seconds)
        self.min_interval = max(0.0, float(min_interval))
        self.max_cache_entries = max(1, int(max_cache_entries))
        self.max_cache_bytes = max(4096, int(max_cache_bytes))
        self.offline = bool(offline)
        self.proxy = proxy
        self.timeout = int(timeout)
        self.rounds = max(1, int(rounds))
        self.session_requests = 0
        self.cache_hits = 0
        self.evicted_entries = 0
        self._last_live = 0.0

    @property
    def _budget_path(self) -> Path:
        return self.cache_dir / "request_budget.json"

    def _key_path(self, ql: str) -> Path:
        digest = hashlib.sha1(ql.encode("utf-8")).hexdigest()[:20]
        return self.cache_dir / f"{digest}.json"

    def _read_budget(self, now: float) -> list[float]:
        if not self._budget_path.exists():
            return []
        try:
            raw = json.loads(self._budget_path.read_text(encoding="utf-8"))
            stamps = raw.get("timestamps") if isinstance(raw, dict) else []
            cutoff = now - self.window_seconds
            return [float(t) for t in stamps if isinstance(t, (int, float)) and float(t) >= cutoff]
        except (ValueError, OSError):
            return []

    def _write_budget(self, stamps: list[float]) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = self._budget_path.with_name(f".budget.{os.getpid()}.tmp")
        try:
            tmp.write_text(json.dumps({"timestamps": stamps}, indent=1), encoding="utf-8")
            os.replace(tmp, self._budget_path)
        finally:
            tmp.unlink(missing_ok=True)

    def requests_in_window(self) -> int:
        return len(self._read_budget(time.time()))

    def remaining_requests(self) -> int:
        return max(0, self.max_requests - self.requests_in_window())

    def _cache_files(self) -> list[Path]:
        if not self.cache_dir.exists():
            return []
        out: list[Path] = []
        for entry in self.cache_dir.iterdir():
            if not entry.is_file() or entry.suffix != ".json":
                continue
            if entry.name == self._budget_path.name or entry.name.startswith("."):
                continue
            out.append(entry)
        return out

    def _evict_if_needed(self, keep: Path | None = None) -> int:
        files = self._cache_files()
        if not files:
            return 0
        items: list[tuple[float, int, Path]] = []
        total_bytes = 0
        for fp in files:
            try:
                st = fp.stat()
            except OSError:
                continue
            items.append((st.st_mtime, st.st_size, fp))
            total_bytes += st.st_size
        # Evict least-recently-used (oldest mtime) first while respecting keep
        items.sort(key=lambda t: t[0])
        removed = 0
        remaining = len(items)
        for _, sz, fp in items:
            if remaining <= self.max_cache_entries and total_bytes <= self.max_cache_bytes:
                break
            if keep is not None and fp == keep and remaining > 1:
                continue
            try:
                fp.unlink(missing_ok=True)
                removed += 1
                remaining -= 1
                total_bytes -= sz
            except OSError:
                continue
        self.evicted_entries += removed
        return removed

    def cache_stats(self) -> dict[str, Any]:
        files = self._cache_files()
        total_bytes = 0
        for fp in files:
            try:
                total_bytes += fp.stat().st_size
            except OSError:
                pass
        used = self.requests_in_window()
        return {
            "cache_dir": str(self.cache_dir),
            "entries": len(files),
            "bytes": total_bytes,
            "max_cache_entries": self.max_cache_entries,
            "max_cache_bytes": self.max_cache_bytes,
            "requests_in_window": used,
            "remaining_requests": max(0, self.max_requests - used),
            "max_requests": self.max_requests,
            "window_seconds": self.window_seconds,
            "cache_hits": self.cache_hits,
            "session_requests": self.session_requests,
            "evicted_entries": self.evicted_entries,
            "offline": self.offline,
        }

    def _read_cache(self, path: Path, now: float) -> dict | None:
        if not path.exists():
            return None
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return None
        if not isinstance(raw, dict):
            return None
        if "data" in raw and isinstance(raw["data"], dict):
            ts = float(raw.get("_cached_at") or 0)
            if self.ttl_seconds > 0 and ts > 0 and (now - ts) > self.ttl_seconds:
                return None
            try:
                os.utime(path, (now, now))
            except OSError:
                pass
            return raw["data"]
        if "elements" in raw:
            try:
                os.utime(path, (now, now))
            except OSError:
                pass
            return raw
        return None

    def _write_cache(self, path: Path, data: dict, now: float) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        try:
            payload = {"_cached_at": round(now, 3), "data": data}
            tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
        self._evict_if_needed(keep=path)

    def query(self, ql: str) -> tuple[dict, bool]:
        """Execute Overpass QL, returning (data, cache_hit)."""
        now = time.time()
        key = self._key_path(ql)
        cached = self._read_cache(key, now)
        if cached is not None:
            self.cache_hits += 1
            return cached, True

        if self.offline:
            raise RequestLimitError(
                f"Offline mode enabled and query is not in cache ({self.cache_dir}). "
                "Drop --offline or reuse cached parameters."
            )

        stamps = self._read_budget(now)
        if len(stamps) >= self.max_requests:
            raise RequestLimitError(
                f"Overpass request cap reached ({len(stamps)}/{self.max_requests} live requests "
                f"in the last {self.window_seconds}s). Reuse cached queries or raise --max-requests."
            )

        if self.min_interval > 0 and self._last_live > 0:
            wait = self.min_interval - (time.monotonic() - self._last_live)
            if wait > 0:
                time.sleep(wait)

        stamps.append(now)
        self._write_budget(stamps)
        self.session_requests += 1
        self._last_live = time.monotonic()

        data, is_partial = self._fetch_live(ql)
        # Never poison the long-lived cache with truncated timeout/memory responses
        if not is_partial:
            self._write_cache(key, data, time.time())
        return data, False

    def _fetch_live(self, ql: str) -> tuple[dict, bool]:
        errs: dict[str, str] = {}
        partial_fallback: dict | None = None
        for rnd in range(self.rounds):
            for ep in osm.ENDPOINTS:
                data, err = osm._post(ep, ql, self.proxy, self.timeout)
                if data is None:
                    errs[ep] = err
                    continue
                remark = str(data.get("remark") or "")
                elems = data.get("elements") or []
                if remark and not elems:
                    errs[ep] = f"remark: {remark[:160]}"
                    continue
                if remark and _TRANSIENT_REMARK_RE.search(remark):
                    # Try other mirrors first; keep the richest partial payload only as last resort
                    errs[ep] = f"partial remark: {remark[:160]}"
                    if partial_fallback is None or len(elems) > len(partial_fallback.get("elements") or []):
                        partial_fallback = data
                    continue
                if remark:
                    print(f"Overpass remark: {remark[:180]}", file=sys.stderr)
                return data, False
            if rnd < self.rounds - 1:
                time.sleep(min(20, 8 * (rnd + 1)))
        if partial_fallback is not None:
            print(
                f"Overpass returned only partial data (not cached): {str(partial_fallback.get('remark', ''))[:180]}",
                file=sys.stderr,
            )
            return partial_fallback, True
        last = "; ".join(f"{ep.split('/')[2]} {e}" for ep, e in errs.items())
        raise RuntimeError(f"Overpass query failed on every mirror ({last})")


# ---------------------------------------------------------------- normalization & taxonomies

ROAD_HIERARCHY = [
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "unclassified",
    "residential",
    "living_street",
    "service",
    "pedestrian",
    "footway",
    "track",
]

ROAD_ALIASES: dict[str, set[str]] = {
    "motorway": {"motorway", "motorway_link", "trunk", "trunk_link"},
    "highway": {"motorway", "motorway_link", "trunk", "trunk_link", "primary"},
    "autopista": {"motorway", "motorway_link", "trunk", "trunk_link"},
    "autovia": {"motorway", "motorway_link", "trunk", "trunk_link"},
    "carretera": {"trunk", "primary", "secondary", "tertiary", "unclassified"},
    "trunk": {"trunk", "trunk_link", "motorway", "primary"},
    "arterial": {"trunk", "primary", "primary_link", "secondary", "secondary_link"},
    "avenue": {"primary", "primary_link", "secondary", "secondary_link", "trunk"},
    "avenida": {"primary", "primary_link", "secondary", "secondary_link", "trunk"},
    "boulevard": {"primary", "primary_link", "secondary", "secondary_link", "trunk", "tertiary"},
    "bulevar": {"primary", "primary_link", "secondary", "secondary_link", "trunk", "tertiary"},
    "main": {"primary", "primary_link", "secondary", "secondary_link", "trunk"},
    "principal": {"primary", "primary_link", "secondary", "secondary_link", "trunk"},
    "primary": {"primary", "primary_link"},
    "primaria": {"primary", "primary_link"},
    "secondary": {"secondary", "secondary_link"},
    "secundaria": {"secondary", "secondary_link"},
    "tertiary": {"tertiary", "tertiary_link"},
    "terciaria": {"tertiary", "tertiary_link"},
    "residential": {"residential", "living_street", "unclassified"},
    "residencial": {"residential", "living_street", "unclassified"},
    "street": {"residential", "tertiary", "secondary", "unclassified", "living_street", "pedestrian"},
    "calle": {"residential", "tertiary", "secondary", "unclassified", "living_street", "pedestrian"},
    "pedestrian": {"pedestrian", "footway", "living_street", "steps", "path"},
    "peatonal": {"pedestrian", "footway", "living_street", "steps", "path"},
    "promenade": {"pedestrian", "footway", "path", "cycleway", "living_street"},
    "paseo": {"pedestrian", "footway", "path", "cycleway", "living_street"},
    "paseo_maritimo": {"pedestrian", "footway", "path", "cycleway", "living_street"},
    "service": {"service", "living_street", "unclassified"},
    "servicio": {"service", "living_street", "unclassified"},
    "alley": {"service", "living_street", "pedestrian", "footway"},
    "callejon": {"service", "living_street", "pedestrian", "footway"},
    "track": {"track", "unclassified", "path", "bridleway"},
    "camino": {"track", "unclassified", "path", "bridleway"},
    "sendero": {"path", "footway", "track", "bridleway"},
    "unpaved": {"track", "path", "bridleway", "unclassified"},
    "rural": {"unclassified", "tertiary", "track", "secondary"},
    "cycleway": {"cycleway", "path", "footway"},
    "carril_bici": {"cycleway", "path", "footway"},
    "living_street": {"living_street", "residential", "pedestrian"},
    "unclassified": {"unclassified", "tertiary", "residential"},
    "footway": {"footway", "pedestrian", "path"},
}

ROAD_ADJACENT: dict[str, set[str]] = {
    "motorway": {"trunk", "primary"},
    "trunk": {"motorway", "primary", "secondary"},
    "primary": {"trunk", "secondary", "tertiary"},
    "secondary": {"primary", "tertiary", "trunk", "unclassified"},
    "tertiary": {"secondary", "unclassified", "residential", "primary"},
    "unclassified": {"tertiary", "residential", "secondary", "track"},
    "residential": {"living_street", "tertiary", "unclassified", "pedestrian", "service"},
    "living_street": {"residential", "pedestrian", "service", "footway"},
    "pedestrian": {"living_street", "footway", "residential", "service", "path"},
    "footway": {"pedestrian", "path", "living_street", "cycleway"},
    "service": {"residential", "living_street", "unclassified", "pedestrian"},
    "track": {"unclassified", "path", "service", "bridleway"},
    "cycleway": {"footway", "path", "pedestrian"},
}

DRIVABLE_HIGHWAYS = {
    "motorway", "motorway_link", "trunk", "trunk_link",
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential",
    "living_street", "road",
}

PEDESTRIAN_HIGHWAYS = {"pedestrian", "footway", "living_street", "path", "steps", "cycleway"}
MAJOR_HIGHWAYS = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"}

COMMERCIAL_POI_KEYS = ("shop", "amenity", "tourism", "leisure", "craft", "office", "building", "healthcare")

# Building / landmark semantic classes -> Overpass clauses + Python tag matcher
BUILDING_SPECS: dict[str, dict[str, Any]] = {
    "church": {
        "aliases": {"church", "cathedral", "chapel", "basilica", "mosque", "temple", "shrine",
                    "synagogue", "religious", "iglesia", "catedral", "capilla", "basilica",
                    "templo", "mezquita", "sinagoga", "ermita"},
        "clauses": [
            'nwr["building"~"^(church|cathedral|chapel|basilica|mosque|temple|shrine|synagogue|religious|monastery)$"]{bbox};',
            'nwr["amenity"="place_of_worship"]{bbox};',
        ],
        "building_vals": {"church", "cathedral", "chapel", "basilica", "mosque", "temple", "shrine",
                          "synagogue", "religious", "monastery"},
        "extra_tags": [("amenity", {"place_of_worship"}), ("historic", {"church", "monastery"})],
        "landmark_class": True,
    },
    "tower": {
        "aliases": {"tower", "skyscraper", "highrise", "clocktower", "torre", "rascacielos", "campanario", "minaret"},
        "clauses": [
            'nwr["man_made"="tower"]{bbox};',
            'nwr["building"~"^(tower|skyscraper|office)$"]{bbox};',
            'nwr["building:levels"~"^([89]|[1-9][0-9]+)$"]{bbox};',
            'nwr["tourism"="attraction"]["height"]{bbox};',
        ],
        "building_vals": {"tower", "skyscraper"},
        "extra_tags": [("man_made", {"tower", "communications_tower", "water_tower", "lighthouse"})],
        "min_levels": 8,
        "min_height": 28.0,
        "landmark_class": True,
    },
    "lighthouse": {
        "aliases": {"lighthouse", "faro"},
        "clauses": [
            'nwr["man_made"="lighthouse"]{bbox};',
            'nwr["seamark:type"="light_major"]{bbox};',
        ],
        "building_vals": {"lighthouse"},
        "extra_tags": [("man_made", {"lighthouse"}), ("seamark:type", {"light_major", "light_minor"})],
        "landmark_class": True,
    },
    "historic": {
        "aliases": {"historic", "castle", "palace", "fortress", "monument", "arch", "ruins",
                    "landmark", "castillo", "palacio", "monumento", "historico", "fortaleza", "ruinas", "arco"},
        "clauses": [
            'nwr["historic"~"^(castle|fort|monument|memorial|palace|ruins|arch|city_gate|manor|archaeological_site|tower|building)$"]{bbox};',
            'nwr["building"~"^(castle|palace|civic|public|cathedral)$"]{bbox};',
        ],
        "building_vals": {"castle", "palace", "civic", "public"},
        "extra_tags": [("historic", {"castle", "fort", "monument", "memorial", "palace", "ruins",
                                     "arch", "city_gate", "manor", "archaeological_site", "tower", "building"}),
                       ("tourism", {"attraction"})],
        "landmark_class": True,
    },
    "station": {
        "aliases": {"station", "train_station", "terminal", "estacion", "ferry_terminal"},
        "clauses": [
            'nwr["building"~"^(train_station|transportation|station)$"]{bbox};',
            'nwr["railway"~"^(station|halt)$"]{bbox};',
            'nwr["public_transport"="station"]{bbox};',
            'nwr["amenity"="ferry_terminal"]{bbox};',
        ],
        "building_vals": {"train_station", "transportation", "station"},
        "extra_tags": [("railway", {"station", "halt"}), ("public_transport", {"station"}), ("amenity", {"ferry_terminal"})],
        "landmark_class": True,
    },
    "industrial": {
        "aliases": {"industrial", "factory", "warehouse", "hangar", "fabrica", "nave", "silo", "poligono"},
        "clauses": [
            'nwr["building"~"^(industrial|warehouse|factory|hangar|manufacture|silo|storage_tank)$"]{bbox};',
            'nwr["landuse"="industrial"]{bbox};',
        ],
        "building_vals": {"industrial", "warehouse", "factory", "hangar", "manufacture", "silo"},
        "extra_tags": [("landuse", {"industrial"}), ("man_made", {"works", "silo", "chimney"})],
    },
    "commercial": {
        "aliases": {"commercial", "retail", "mall", "market", "department_store", "comercial", "mercado", "centro_comercial"},
        "clauses": [
            'nwr["building"~"^(commercial|retail|supermarket|kiosk|market)$"]{bbox};',
            'nwr["shop"~"^(mall|department_store|supermarket)$"]{bbox};',
            'nwr["amenity"="marketplace"]{bbox};',
        ],
        "building_vals": {"commercial", "retail", "supermarket", "kiosk", "market"},
        "extra_tags": [("shop", {"mall", "department_store", "supermarket"}), ("amenity", {"marketplace"}), ("landuse", {"retail", "commercial"})],
    },
    "residential": {
        "aliases": {"residential", "apartments", "apartment", "house", "housing", "residencial", "vivienda", "casas"},
        "clauses": [
            'nwr["building"~"^(apartments|residential|house|detached|terrace|semidetached_house|dormitory|bungalow)$"]{bbox};',
            'nwr["landuse"="residential"]{bbox};',
        ],
        "building_vals": {"apartments", "residential", "house", "detached", "terrace", "semidetached_house", "dormitory", "bungalow"},
        "extra_tags": [("landuse", {"residential"})],
    },
    "school": {
        "aliases": {"school", "university", "college", "campus", "escuela", "colegio", "universidad"},
        "clauses": [
            'nwr["building"~"^(school|university|college|kindergarten)$"]{bbox};',
            'nwr["amenity"~"^(school|university|college)$"]{bbox};',
        ],
        "building_vals": {"school", "university", "college", "kindergarten"},
        "extra_tags": [("amenity", {"school", "university", "college"})],
    },
    "hospital": {
        "aliases": {"hospital", "clinic", "clinica"},
        "clauses": [
            'nwr["building"~"^(hospital|clinic)$"]{bbox};',
            'nwr["amenity"~"^(hospital|clinic)$"]{bbox};',
        ],
        "building_vals": {"hospital", "clinic"},
        "extra_tags": [("amenity", {"hospital", "clinic"})],
    },
    "hotel": {
        "aliases": {"hotel", "resort", "hostal"},
        "clauses": [
            'nwr["building"="hotel"]{bbox};',
            'nwr["tourism"~"^(hotel|motel|hostel|resort)$"]{bbox};',
        ],
        "building_vals": {"hotel"},
        "extra_tags": [("tourism", {"hotel", "motel", "hostel", "resort"})],
    },
    "stadium": {
        "aliases": {"stadium", "arena", "sports", "estadio"},
        "clauses": [
            'nwr["building"~"^(stadium|grandstand|sports_hall)$"]{bbox};',
            'nwr["leisure"~"^(stadium|sports_centre)$"]{bbox};',
        ],
        "building_vals": {"stadium", "grandstand", "sports_hall"},
        "extra_tags": [("leisure", {"stadium", "sports_centre"})],
        "landmark_class": True,
    },
    "civic": {
        "aliases": {"civic", "government", "townhall", "museum", "theatre", "theater", "opera", "library",
                    "museo", "teatro", "ayuntamiento", "biblioteca", "gobierno"},
        "clauses": [
            'nwr["building"~"^(civic|public|government|museum|theatre|library)$"]{bbox};',
            'nwr["amenity"~"^(townhall|courthouse|theatre|library|arts_centre|public_building)$"]{bbox};',
            'nwr["tourism"="museum"]{bbox};',
        ],
        "building_vals": {"civic", "public", "government", "museum", "theatre", "library"},
        "extra_tags": [("amenity", {"townhall", "courthouse", "theatre", "library", "arts_centre", "public_building"}),
                       ("tourism", {"museum"})],
        "landmark_class": True,
    },
    "bridge": {
        "aliases": {"bridge", "viaduct", "puente", "viaducto"},
        "clauses": [
            'way["bridge"]["bridge"!="no"]{bbox};',
            'nwr["man_made"="bridge"]{bbox};',
        ],
        "building_vals": {"bridge"},
        "extra_tags": [("man_made", {"bridge"}), ("bridge", {"yes", "viaduct", "aqueduct", "suspension", "movable", "cantilever", "arch", "bascule"})],
        "landmark_class": True,
    },
    "park": {
        "aliases": {"park", "plaza", "square", "garden", "parque", "jardin"},
        "clauses": [
            'nwr["leisure"~"^(park|garden)$"]{bbox};',
            'nwr["place"="square"]{bbox};',
        ],
        "building_vals": set(),
        "extra_tags": [("leisure", {"park", "garden"}), ("place", {"square"})],
    },
    "fuel": {
        "aliases": {"fuel", "gas_station", "petrol", "gasolinera"},
        "clauses": [
            'nwr["amenity"="fuel"]{bbox};',
        ],
        "building_vals": {"service"},
        "extra_tags": [("amenity", {"fuel"})],
    },
}

_ACCENT_CLASSES = {
    "a": "[aáàâäãåā]",
    "e": "[eéèêëē]",
    "i": "[iíìîïī]",
    "o": "[oóòôöõøō]",
    "u": "[uúùûüū]",
    "c": "[cçćč]",
    "n": "[nñń]",
    "s": "[sśšß]",
    "y": "[yýÿ]",
    "z": "[zźž]",
}

_STOP_WORDS = {
    "the", "and", "for", "with", "cafe", "coffee", "shop", "store", "bar", "pub",
    "restaurant", "hotel", "bakery", "market", "del", "las", "los", "una", "uno",
    "des", "les", "aux", "chez", "casa", "el", "la", "le", "de", "du", "da", "do",
    "di", "en", "in", "of", "at", "by", "on", "to", "st", "san", "sao", "santa",
    "plaza", "calle", "rue", "street", "avenue", "road",
}

_BEARING_ALIASES = {
    "n": 0.0, "s": 0.0, "ns": 0.0, "n_s": 0.0, "north_south": 0.0, "norte_sur": 0.0,
    "e": 90.0, "w": 90.0, "ew": 90.0, "e_w": 90.0, "east_west": 90.0, "este_oeste": 90.0,
    "ne": 45.0, "sw": 45.0, "ne_sw": 45.0, "nesw": 45.0,
    "nw": 135.0, "se": 135.0, "nw_se": 135.0, "nwse": 135.0,
}

_NON_RIVER_WATER = {"pool", "swimming_pool", "fountain", "reflecting_pool", "wastewater", "fishpond", "ditch"}


def fold_text(s: str) -> str:
    """Lowercase, strip accents and punctuation, collapse whitespace."""
    nfkd = unicodedata.normalize("NFKD", s or "")
    stripped = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9\u00c0-\u024f\u0400-\u04ff\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]+", " ", stripped.lower())
    return " ".join(cleaned.split())


def _accent_regex(token: str) -> str:
    """Turn a folded token into a case-insensitive Overpass QL regex tolerant of common Latin accents."""
    out = []
    for ch in token:
        low = ch.lower()
        if low in _ACCENT_CLASSES:
            out.append(_ACCENT_CLASSES[low])
        else:
            out.append(re.escape(ch))
    return "".join(out)


def _shop_query_token(shop_name: str) -> str:
    """Pick the most distinctive token from a shop name for fast Overpass filtering."""
    folded = fold_text(shop_name)
    tokens = [t for t in folded.split() if len(t) >= 2]
    if not tokens:
        return shop_name.strip()
    distinctive = [t for t in tokens if t not in _STOP_WORDS and len(t) >= 3]
    if distinctive:
        return max(distinctive, key=len)
    return max(tokens, key=len)


def _building_spec(btype: str) -> tuple[str, dict[str, Any]]:
    norm = fold_text(btype).replace(" ", "_")
    for canon, spec in BUILDING_SPECS.items():
        if norm == canon or norm in spec["aliases"]:
            return canon, spec
    escaped = re.escape(norm)
    return norm, {
        "aliases": {norm},
        "clauses": [
            f'nwr["building"~"{escaped}",i]{{bbox}};',
            f'nwr["amenity"~"{escaped}",i]{{bbox}};',
            f'nwr["historic"~"{escaped}",i]{{bbox}};',
        ],
        "building_vals": {norm},
        "extra_tags": [("amenity", {norm}), ("historic", {norm}), ("tourism", {norm})],
    }


def _parse_lanes_spec(spec: Any) -> tuple[int, int]:
    """Parse lane specification ('4', '>=4', '2-4', '2+', 4) into inclusive (min_lanes, max_lanes)."""
    if isinstance(spec, int):
        return (spec, spec)
    s = str(spec).strip().lower()
    m = re.match(r"^(\d+)\s*[-–:]\s*(\d+)$", s)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return (min(a, b), max(a, b))
    m = re.match(r"^(?:>=|≥)\s*(\d+)$", s) or re.match(r"^(\d+)\+$", s)
    if m:
        return (int(m.group(1)), 20)
    m = re.match(r"^(?:<=|≤)\s*(\d+)$", s)
    if m:
        return (1, int(m.group(1)))
    m = re.search(r"(\d+)", s)
    if m:
        n = int(m.group(1))
        return (n, n)
    raise ValueError(f"Could not parse lanes value: {spec!r}")


def _parse_osm_lanes(tags: dict) -> int | None:
    raw = tags.get("lanes")
    if raw is not None:
        nums = [int(x) for x in re.findall(r"\d+", str(raw)) if 1 <= int(x) <= 20]
        if nums:
            return max(nums)
    # Fallback to lanes:forward + lanes:backward + lanes:both_ways if present
    parts = [tags.get("lanes:forward"), tags.get("lanes:backward"), tags.get("lanes:both_ways")]
    if any(p is not None for p in parts):
        tot = 0
        for part in parts:
            if part is not None:
                m = re.search(r"\d+", str(part))
                if m:
                    tot += int(m.group(0))
        if 1 <= tot <= 20:
            return tot
    return None


def _parse_bearing_spec(spec: Any) -> tuple[float, float]:
    """Parse axial road bearing spec ('45', 'N-S', '60±20', '30+-15') into (axis_deg [0,180), tol_deg)."""
    if isinstance(spec, (int, float)):
        return (float(spec) % 180.0, 22.0)
    raw = str(spec).strip()
    norm = fold_text(raw).replace(" ", "_")
    if norm in _BEARING_ALIASES:
        return (_BEARING_ALIASES[norm], 22.0)
    m = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?)\s*°?\s*$", raw)
    if m:
        return (float(m.group(1)) % 180.0, max(5.0, min(60.0, float(m.group(2)))))
    m = re.search(r"-?\d+(?:\.\d+)?", raw)
    if m:
        return (float(m.group(0)) % 180.0, 22.0)
    raise ValueError(f"Could not parse road_bearing value: {spec!r}")


def _parse_float(val: Any) -> float | None:
    if val is None:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(val))
    return float(m.group(0)) if m else None


def normalize_features(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a raw features dictionary (English or Spanish) into a canonical structure."""
    f: dict[str, Any] = {}
    if raw.get("road_type"):
        f["road_type"] = fold_text(str(raw["road_type"])).replace(" ", "_")
    if raw.get("lanes") not in (None, "", False):
        f["lanes"] = str(raw["lanes"]).strip()
        _parse_lanes_spec(f["lanes"])
    if raw.get("road_bearing") not in (None, "", False):
        ax, tol = _parse_bearing_spec(raw["road_bearing"])
        f["road_bearing"] = f"{ax:.0f}±{tol:.0f}"
    if raw.get("junction"):
        j = fold_text(str(raw["junction"])).replace(" ", "_")
        if j in ("t", "t_junction", "tee", "cruce_t", "cruce_en_t"):
            f["junction"] = "T"
        elif j in ("y", "y_junction", "fork", "bifurcation", "bifurcacion", "cruce_y", "cruce_en_y"):
            f["junction"] = "Y"
        elif j in ("x", "cross", "crossroad", "4way", "four_way", "cruce", "cruce_x", "cruce_en_x", "cuatro_caminos", "intersection"):
            f["junction"] = "X"
        else:
            f["junction"] = j.upper()
    if raw.get("curve") not in (None, False, "", "no", "false"):
        cv = fold_text(str(raw["curve"])).replace(" ", "_")
        curve_map = {
            "true": "any", "1": "any", "yes": "any", "si": "any", "any": "any", "curva": "any",
            "gentle": "gentle", "suave": "gentle", "leve": "gentle", "wide": "gentle",
            "sharp": "sharp", "cerrada": "sharp", "pronunciada": "sharp", "tight": "sharp",
            "hairpin": "hairpin", "horquilla": "hairpin",
            "s_curve": "s_curve", "scurve": "s_curve", "s": "s_curve", "ese": "s_curve",
            "switchback": "s_curve", "switchbacks": "s_curve", "zigzag": "s_curve", "zig_zag": "s_curve", "serpentina": "s_curve",
            "left": "left", "izquierda": "left",
            "right": "right", "derecha": "right",
        }
        f["curve"] = curve_map.get(cv, cv)
    if raw.get("coastline") not in (None, False, "", "no", "false"):
        f["coastline"] = True
    if raw.get("railway") not in (None, False, "", "no", "false"):
        rv = fold_text(str(raw["railway"])).replace(" ", "_")
        rail_map = {
            "true": "any", "1": "any", "yes": "any", "si": "any", "any": "any",
            "tren": "rail", "ferrocarril": "rail", "via_de_tren": "rail",
            "tranvia": "tram", "streetcar": "tram", "cable_car": "tram",
            "metro": "subway", "estacion": "station", "paso_a_nivel": "level_crossing",
        }
        f["railway"] = rail_map.get(rv, rv)
    if raw.get("river") not in (None, False, "", "no", "false"):
        wv = str(raw["river"]).strip()
        wlow = fold_text(wv).replace(" ", "_")
        river_map = {"true": "any", "1": "any", "yes": "any", "si": "any", "any": "any", "rio": "river", "arroyo": "stream"}
        f["river"] = river_map.get(wlow, wv)
    if raw.get("roundabout") not in (None, False, "", "no", "false"):
        f["roundabout"] = True
    bt = raw.get("building_type") or raw.get("building_types")
    if bt:
        if isinstance(bt, str):
            bt = [x.strip() for x in bt.split(",") if x.strip()]
        f["building_type"] = [str(x).strip() for x in bt if str(x).strip()]
    shops = raw.get("shops") or raw.get("shop") or raw.get("businesses")
    if shops:
        if isinstance(shops, str):
            shops = [shops]
        f["shops"] = [str(x).strip() for x in shops if str(x).strip()]
    return f


# ---------------------------------------------------------------- Overpass query builder

def _bbox_for(lat: float, lon: float, radius_m: float, pad_m: float = 0.0) -> tuple[float, float, float, float]:
    r = radius_m + pad_m
    dlat = r / 110574.0
    dlon = r / (111320.0 * max(math.cos(math.radians(lat)), 1e-6))
    return (max(-89.9, lat - dlat), max(-180.0, lon - dlon), min(89.9, lat + dlat), min(180.0, lon + dlon))


def build_query(lat: float, lon: float, radius_m: float, features: dict[str, Any], timeout: int = 120) -> str:
    """Build a single consolidated Overpass QL query fetching only the layers needed for features."""
    pad = min(260.0, max(120.0, radius_m * 0.15))
    s, w, n, e = _bbox_for(lat, lon, radius_m, pad_m=pad)
    bb = f"({s:.6f},{w:.6f},{n:.6f},{e:.6f})"

    line_clauses: list[str] = []
    poi_clauses: list[str] = []
    pre_statements: list[str] = []
    post_statements: list[str] = []

    need_roads = any(k in features for k in ("road_type", "lanes", "road_bearing", "junction", "curve", "roundabout"))
    if need_roads:
        rt = features.get("road_type", "")
        if rt in ("pedestrian", "peatonal", "promenade", "paseo", "paseo_maritimo", "footway", "cycleway", "carril_bici", "alley", "callejon"):
            hw_rx = "^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|unclassified|residential|living_street|pedestrian|footway|path|steps|cycleway|service)$"
        elif rt in ("track", "camino", "sendero", "unpaved", "rural", "service", "servicio"):
            hw_rx = "^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|unclassified|residential|living_street|service|track|path|bridleway)$"
        else:
            hw_rx = "^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|unclassified|residential|living_street|pedestrian|road)$"
        line_clauses.append(f'way["highway"~"{hw_rx}"]{bb};')

    if features.get("roundabout"):
        line_clauses.append(f'way["junction"~"^(roundabout|circular)$"]{bb};')
        poi_clauses.append(f'node["highway"="mini_roundabout"]{bb};')

    if features.get("coastline"):
        line_clauses.append(f'way["natural"~"^(coastline|beach|cliff)$"]{bb};')
        line_clauses.append(f'way["man_made"~"^(pier|breakwater|groyne)$"]{bb};')
        poi_clauses.append(f'nwr["natural"="bay"]{bb};')
        poi_clauses.append(f'nwr["leisure"="marina"]{bb};')

    if features.get("railway"):
        rv = features["railway"]
        if rv == "subway":
            line_clauses.append(f'way["railway"~"^(rail|light_rail|tram|narrow_gauge|monorail|subway|preserved|funicular)$"]{bb};')
        else:
            line_clauses.append(f'way["railway"~"^(rail|light_rail|tram|narrow_gauge|monorail|subway|preserved|funicular)$"]["tunnel"!="yes"]{bb};')
        poi_clauses.append(f'nwr["railway"~"^(station|halt|tram_stop|level_crossing)$"]{bb};')

    if features.get("river"):
        line_clauses.append(f'way["waterway"~"^(river|canal|stream|tidal_channel)$"]["tunnel"!="yes"]{bb};')
        line_clauses.append(f'way["waterway"="riverbank"]{bb};')
        line_clauses.append(
            f'way["natural"="water"]["water"!~"^(pool|swimming_pool|fountain|reflecting_pool|wastewater|fishpond)$"]{bb};'
        )
        # Emit water relation headers (members + name tags) so untagged outer/inner bank ways keep exact membership & river name
        pre_statements.append(
            f'(rel["natural"="water"]["water"!~"^(pool|swimming_pool|fountain|reflecting_pool|wastewater|fishpond)$"]{bb};'
            f'rel["waterway"~"^(river|riverbank|canal)$"]{bb};)->._wrel;'
        )
        line_clauses.append(f'way(r._wrel){bb};')
        post_statements.append("._wrel out body;")

    for bt in features.get("building_type") or []:
        canon, spec = _building_spec(bt)
        if canon == "bridge":
            line_clauses.append(f'way["bridge"]["bridge"!="no"]{bb};')
            poi_clauses.append(f'nwr["man_made"="bridge"]{bb};')
        else:
            for cl in spec["clauses"]:
                poi_clauses.append(cl.format(bbox=bb))

    for shop in features.get("shops") or []:
        tok = _shop_query_token(shop)
        rx = _accent_regex(tok).replace('"', '\\"')
        poi_clauses.append(f'nwr["name"~"{rx}",i]{bb};')
        poi_clauses.append(f'nwr["brand"~"{rx}",i]{bb};')
        poi_clauses.append(f'nwr["name:en"~"{rx}",i]{bb};')

    line_clauses = list(dict.fromkeys(line_clauses))
    poi_clauses = list(dict.fromkeys(poi_clauses))

    parts = [f"[out:json][timeout:{timeout}];"]
    parts.extend(pre_statements)
    if line_clauses:
        parts.append("(" + "".join(line_clauses) + ")->.lines;")
    if poi_clauses:
        parts.append("(" + "".join(poi_clauses) + ")->.pois;")
    if line_clauses:
        parts.append(".lines out geom tags;")
    if poi_clauses:
        parts.append(".pois out center tags;")
    parts.extend(post_statements)
    return "".join(parts)


# ---------------------------------------------------------------- local metric geometry & spatial index

class LocalProj:
    """Fast local equirectangular projection in meters centered at (lat0, lon0)."""

    def __init__(self, lat0: float, lon0: float) -> None:
        self.lat0 = lat0
        self.lon0 = lon0
        self.ky = 110574.0
        self.kx = 111320.0 * max(math.cos(math.radians(lat0)), 1e-6)

    def to_xy(self, lat: float, lon: float) -> tuple[float, float]:
        return ((lon - self.lon0) * self.kx, (lat - self.lat0) * self.ky)

    def to_ll(self, x: float, y: float) -> tuple[float, float]:
        return (self.lat0 + y / self.ky, self.lon0 + x / self.kx)


def _pt_seg_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _pt_seg_closest(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> tuple[float, float, float]:
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 1e-12:
        return (math.hypot(px - ax, py - ay), ax, ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    cx, cy = ax + t * dx, ay + t * dy
    return (math.hypot(px - cx, py - cy), cx, cy)


def _seg_cells(ax: float, ay: float, bx: float, by: float, cell: float) -> list[tuple[int, int]]:
    x0, x1 = (ax, bx) if ax <= bx else (bx, ax)
    y0, y1 = (ay, by) if ay <= by else (by, ay)
    ix0, ix1 = int(math.floor(x0 / cell)), int(math.floor(x1 / cell))
    iy0, iy1 = int(math.floor(y0 / cell)), int(math.floor(y1 / cell))
    if ix1 - ix0 <= 1 and iy1 - iy0 <= 1:
        return [(cx, cy) for cx in range(ix0, ix1 + 1) for cy in range(iy0, iy1 + 1)]
    out: list[tuple[int, int]] = []
    (sx0, sy0), (sx1, sy1) = sorted(((ax, ay), (bx, by)))
    for cx in range(int(math.floor(sx0 / cell)), int(math.floor(sx1 / cell)) + 1):
        xa, xb = max(sx0, cx * cell), min(sx1, (cx + 1) * cell)
        if abs(sx1 - sx0) < 1e-9:
            ya, yb = sy0, sy1
        else:
            ya = sy0 + (sy1 - sy0) * (xa - sx0) / (sx1 - sx0)
            yb = sy0 + (sy1 - sy0) * (xb - sx0) / (sx1 - sx0)
        lo, hi = min(ya, yb), max(ya, yb)
        for cy in range(int(math.floor(lo / cell)), int(math.floor(hi / cell)) + 1):
            out.append((cx, cy))
    return out


class SpatialGrid:
    """2D metric hash grid indexing points and line segments."""

    def __init__(self, cell_m: float = 100.0) -> None:
        self.cell = float(cell_m)
        self._cells: dict[tuple[int, int], list[tuple[str, Any, Any]]] = {}
        self.count = 0

    def add_point(self, x: float, y: float, payload: Any) -> None:
        cx, cy = int(math.floor(x / self.cell)), int(math.floor(y / self.cell))
        self._cells.setdefault((cx, cy), []).append(("pt", (x, y), payload))
        self.count += 1

    def add_segment(self, ax: float, ay: float, bx: float, by: float, payload: Any) -> None:
        item = ("seg", (ax, ay, bx, by), payload)
        for c in _seg_cells(ax, ay, bx, by, self.cell):
            self._cells.setdefault(c, []).append(item)
        self.count += 1

    def query(self, x: float, y: float, max_dist: float) -> list[tuple[float, Any]]:
        if not self._cells:
            return []
        cx0, cy0 = int(math.floor(x / self.cell)), int(math.floor(y / self.cell))
        r = int(math.ceil(max_dist / self.cell))
        seen: set[int] = set()
        hits: list[tuple[float, Any]] = []
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                for item in self._cells.get((cx0 + dx, cy0 + dy), ()):
                    iid = id(item)
                    if iid in seen:
                        continue
                    seen.add(iid)
                    kind, geom, payload = item
                    if kind == "pt":
                        d = math.hypot(x - geom[0], y - geom[1])
                    else:
                        d = _pt_seg_dist(x, y, geom[0], geom[1], geom[2], geom[3])
                    if d <= max_dist:
                        hits.append((d, payload))
        return hits

    def query_with_xy(self, x: float, y: float, max_dist: float) -> list[tuple[float, tuple[float, float], Any]]:
        """Like query(), also returning the closest (cx, cy) point on the matched geometry."""
        if not self._cells:
            return []
        cx0, cy0 = int(math.floor(x / self.cell)), int(math.floor(y / self.cell))
        r = int(math.ceil(max_dist / self.cell))
        seen: set[int] = set()
        hits: list[tuple[float, tuple[float, float], Any]] = []
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                for item in self._cells.get((cx0 + dx, cy0 + dy), ()):
                    iid = id(item)
                    if iid in seen:
                        continue
                    seen.add(iid)
                    kind, geom, payload = item
                    if kind == "pt":
                        d = math.hypot(x - geom[0], y - geom[1])
                        cxy = (geom[0], geom[1])
                    else:
                        d, cx, cy = _pt_seg_closest(x, y, geom[0], geom[1], geom[2], geom[3])
                        cxy = (cx, cy)
                    if d <= max_dist:
                        hits.append((d, cxy, payload))
        return hits

    def nearest(self, x: float, y: float, max_dist: float) -> tuple[float, Any] | None:
        hits = self.query(x, y, max_dist)
        return min(hits, key=lambda t: t[0]) if hits else None

    def covered_cells(self) -> int:
        return len(self._cells)


# ---------------------------------------------------------------- OSM layer extraction & geometric detectors

def _element_center(el: dict) -> tuple[float, float] | None:
    if el.get("type") == "node" and "lat" in el and "lon" in el:
        return (float(el["lat"]), float(el["lon"]))
    c = el.get("center")
    if isinstance(c, dict) and "lat" in c and "lon" in c:
        return (float(c["lat"]), float(c["lon"]))
    geom = el.get("geometry") or []
    if geom:
        lats = [float(p["lat"]) for p in geom if "lat" in p]
        lons = [float(p["lon"]) for p in geom if "lon" in p]
        if lats and lons:
            return (sum(lats) / len(lats), sum(lons) / len(lons))
    return None


def _is_underground(tags: dict) -> bool:
    if tags.get("tunnel") in ("yes", "building_passage", "avalanche_protector", "culvert"):
        return True
    if tags.get("location") == "underground" or tags.get("covered") == "yes":
        return True
    layer = _parse_float(tags.get("layer"))
    if layer is not None and layer < 0:
        return True
    return False


def _bearing_xy(ax: float, ay: float, bx: float, by: float) -> float:
    """Compass bearing in degrees [0, 360) from (ax, ay) to (bx, by)."""
    return math.degrees(math.atan2(bx - ax, by - ay)) % 360.0


def _ang_diff(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _axial_diff(a: float, b: float) -> float:
    """Undirected axis angle difference in [0, 90] degrees."""
    d = abs((a - b) % 180.0)
    return min(d, 180.0 - d)


def _walk_bearing(pts: list[tuple[float, float]], idx: int, step: int, target_m: float = 22.0) -> float | None:
    """Stable outgoing bearing starting at pts[idx] moving in direction step (+1 or -1) over ~target_m."""
    ox, oy = pts[idx]
    acc = 0.0
    i = idx
    last = (ox, oy)
    while 0 <= i + step < len(pts):
        nxt = pts[i + step]
        seg = math.hypot(nxt[0] - last[0], nxt[1] - last[1])
        if acc + seg >= target_m and seg > 1e-6:
            t = (target_m - acc) / seg
            tx = last[0] + (nxt[0] - last[0]) * t
            ty = last[1] + (nxt[1] - last[1]) * t
            return _bearing_xy(ox, oy, tx, ty)
        acc += seg
        last = nxt
        i += step
    if math.hypot(last[0] - ox, last[1] - oy) >= 2.0:
        return _bearing_xy(ox, oy, last[0], last[1])
    return None


def _detect_junctions(road_ways: list[dict], proj: LocalProj, include_pedestrian: bool) -> list[dict]:
    """Detect T, Y, and X road intersections from the OSM road graph."""
    inc: dict[Any, list[tuple[float, str, str, bool]]] = {}
    coords: dict[Any, tuple[float, float]] = {}
    roundabout_keys: set[Any] = set()

    for w in road_ways:
        tags = w.get("tags") or {}
        hw = tags.get("highway", "")
        if tags.get("junction") in ("roundabout", "circular"):
            geom = w.get("geometry") or []
            nodes = w.get("nodes") or []
            for i, g in enumerate(geom):
                k = nodes[i] if i < len(nodes) else (round(float(g["lat"]), 6), round(float(g["lon"]), 6))
                roundabout_keys.add(k)
            continue
        if tags.get("service") in ("parking_aisle", "driveway"):
            continue
        if not include_pedestrian and hw in ("footway", "path", "steps", "cycleway", "bridleway"):
            continue
        geom = w.get("geometry") or []
        if len(geom) < 2:
            continue
        nodes = w.get("nodes") or []
        pts = [proj.to_xy(float(g["lat"]), float(g["lon"])) for g in geom]
        keys = [
            nodes[i] if i < len(nodes) else (round(float(g["lat"]), 6), round(float(g["lon"]), 6))
            for i, g in enumerate(geom)
        ]
        name = tags.get("name") or ""
        oneway = tags.get("oneway") in ("yes", "1", "true", "-1")
        for i, k in enumerate(keys):
            coords[k] = pts[i]
            if i > 0:
                b = _walk_bearing(pts, i, -1)
                if b is not None:
                    inc.setdefault(k, []).append((b, hw, name, oneway))
            if i < len(keys) - 1:
                b = _walk_bearing(pts, i, +1)
                if b is not None:
                    inc.setdefault(k, []).append((b, hw, name, oneway))

    junctions: list[dict] = []
    for k, rays in inc.items():
        if k in roundabout_keys or len(rays) < 3:
            continue
        rays_sorted = sorted(rays, key=lambda r: r[0])
        merged: list[tuple[float, str, str, bool]] = []
        for r in rays_sorted:
            if merged and _ang_diff(r[0], merged[-1][0]) < 14.0:
                continue
            merged.append(r)
        if len(merged) >= 2 and _ang_diff(merged[0][0], merged[-1][0]) < 14.0:
            merged.pop()
        deg = len(merged)
        if deg < 3:
            continue
        bearings = [r[0] for r in merged]
        gaps = sorted((bearings[(i + 1) % deg] - bearings[i]) % 360.0 for i in range(deg))
        names = sorted({r[2] for r in merged if r[2]})
        hws = sorted({r[1] for r in merged if r[1]})
        x, y = coords[k]

        if deg == 3:
            g_min, g_mid, g_max = gaps
            if 145.0 <= g_max <= 215.0 and g_min >= 52.0 and g_mid <= 130.0:
                straight_err = abs(g_max - 180.0) / 35.0
                perp_err = abs(g_mid - g_min) / 70.0
                q = max(0.5, 1.0 - 0.35 * straight_err - 0.25 * perp_err)
                junctions.append({
                    "kind": "T", "x": x, "y": y, "quality": round(min(1.0, q), 3),
                    "gaps": [round(g, 1) for g in gaps], "names": names, "highways": hws,
                })
            is_acute_y = (16.0 <= g_min <= 78.0 and g_mid >= 95.0 and g_max >= 110.0)
            is_sym_y = (g_min >= 80.0 and g_max <= 152.0)
            if is_acute_y or is_sym_y:
                if is_acute_y:
                    same_oneway_split = (g_min < 24.0 and len(names) <= 1 and sum(1 for r in merged if r[3]) >= 2)
                    q = 0.62 if same_oneway_split else max(0.55, 1.0 - abs(g_min - 45.0) / 90.0 - abs(g_max - g_mid) / 140.0)
                else:
                    q = max(0.6, 1.0 - (g_max - g_min) / 120.0)
                junctions.append({
                    "kind": "Y", "x": x, "y": y, "quality": round(min(1.0, q), 3),
                    "gaps": [round(g, 1) for g in gaps], "names": names, "highways": hws,
                })
        elif deg >= 4:
            if gaps[0] >= 42.0 and gaps[-1] <= 145.0:
                q = max(0.55, 1.0 - (gaps[-1] - gaps[0]) / 140.0)
                junctions.append({
                    "kind": "X", "x": x, "y": y, "quality": round(min(1.0, q), 3),
                    "gaps": [round(g, 1) for g in gaps], "names": names, "highways": hws,
                })
            # Diagonal avenue fork crossing another street (e.g. Broadway / 5th Ave acute wedge)
            if 16.0 <= gaps[0] <= 46.0 and gaps[1] >= 55.0:
                q = max(0.55, 0.88 - abs(gaps[0] - 30.0) / 40.0)
                junctions.append({
                    "kind": "Y", "x": x, "y": y, "quality": round(min(0.88, q), 3),
                    "gaps": [round(g, 1) for g in gaps], "names": names, "highways": hws,
                })
    return junctions


def _ring_area_signed(pts: list[tuple[float, float]]) -> float:
    acc = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        acc += x1 * y2 - x2 * y1
    return 0.5 * acc


def _detect_traffic_circles(road_ways: list[dict], proj: LocalProj) -> list[dict]:
    """Detect signalized circular traffic plazas / roundabouts mapped as closed one-way loops without junction=roundabout."""
    vert_ways: dict[tuple[float, float], int] = {}
    parsed: list[tuple[dict, list[tuple[float, float]], list[tuple[float, float]]]] = []
    for w in road_ways:
        tags = w.get("tags") or {}
        hw = tags.get("highway", "")
        if hw not in DRIVABLE_HIGHWAYS:
            continue
        geom = w.get("geometry") or []
        if len(geom) < 2:
            continue
        keys = [(round(float(g["lat"]), 6), round(float(g["lon"]), 6)) for g in geom]
        pts = [proj.to_xy(float(g["lat"]), float(g["lon"])) for g in geom]
        for k in set(keys):
            vert_ways[k] = vert_ways.get(k, 0) + 1
        parsed.append((tags, keys, pts))

    adj: dict[tuple[float, float], list[dict]] = {}
    for tags, keys, pts in parsed:
        ow = tags.get("oneway")
        if ow not in ("yes", "1", "true", "-1"):
            continue
        if ow == "-1":
            keys = list(reversed(keys))
            pts = list(reversed(pts))
        splits = [0] + [i for i in range(1, len(keys) - 1) if vert_ways.get(keys[i], 0) >= 2] + [len(keys) - 1]
        name = tags.get("name") or ""
        hw = tags.get("highway", "")
        for a, b in zip(splits, splits[1:]):
            sub_pts = pts[a : b + 1]
            length = sum(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) for p1, p2 in zip(sub_pts, sub_pts[1:]))
            if 2.0 <= length <= 170.0:
                u, v = keys[a], keys[b]
                adj.setdefault(u, []).append({"u": u, "v": v, "pts": sub_pts, "len": length, "name": name, "hw": hw})

    found_cycles: list[dict] = []
    seen_centers: list[tuple[float, float]] = []
    max_depth = 12
    max_perim = 620.0

    for start in sorted(adj.keys()):
        stack: list[tuple[tuple[float, float], set, list[dict], float]] = [(start, {start}, [], 0.0)]
        while stack:
            cur, visited, edges, dist = stack.pop()
            if len(edges) >= max_depth:
                continue
            for edge in adj.get(cur, ()):
                nxt = edge["v"]
                ndist = dist + edge["len"]
                if ndist > max_perim:
                    continue
                if nxt == start:
                    if len(edges) + 1 < 2 or ndist < 48.0:
                        continue
                    cyc_edges = edges + [edge]
                    ring: list[tuple[float, float]] = []
                    cyc_nodes = set()
                    for e in cyc_edges:
                        cyc_nodes.add(e["u"])
                        ring.extend(e["pts"][:-1])
                    if len(ring) < 6:
                        continue
                    area = abs(_ring_area_signed(ring))
                    compact = (4.0 * math.pi * area) / max(1e-6, ndist * ndist)
                    if compact < 0.65:
                        continue
                    res: list[tuple[float, float]] = []
                    closed = ring + [ring[0]]
                    _append_sampled(res, closed, 6.0)
                    if len(res) < 8:
                        continue
                    cx = sum(p[0] for p in res) / len(res)
                    cy = sum(p[1] for p in res) / len(res)
                    radii = [math.hypot(p[0] - cx, p[1] - cy) for p in res]
                    r_min, r_max, r_mean = min(radii), max(radii), sum(radii) / len(radii)
                    if not (7.0 <= r_mean <= 75.0) or (r_min / max(r_max, 1e-6)) < 0.40:
                        continue
                    segs: list[tuple[float, float]] = []
                    for i in range(len(ring)):
                        pa, pb = ring[i], ring[(i + 1) % len(ring)]
                        seg_l = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
                        if seg_l >= 1.0:
                            segs.append((seg_l, _bearing_xy(pa[0], pa[1], pb[0], pb[1])))
                    if len(segs) < 4:
                        continue
                    signed_turns: list[float] = []
                    max_straight = 0.0
                    sharp_corners = 0
                    for i in range(len(segs)):
                        b_prev = segs[(i - 1) % len(segs)][1]
                        b_cur = segs[i][1]
                        t = (b_cur - b_prev + 180.0) % 360.0 - 180.0
                        signed_turns.append(t)
                        if abs(t) >= 65.0:
                            sharp_corners += 1
                        run = segs[i][0]
                        for j in range(1, len(segs)):
                            sl, sb = segs[(i + j) % len(segs)]
                            if _ang_diff(sb, b_cur) <= 12.0:
                                run += sl
                            else:
                                break
                        if run > max_straight:
                            max_straight = run
                    total_turn = abs(sum(signed_turns))
                    if not (280.0 <= total_turn <= 440.0):
                        continue
                    if sharp_corners > 2:
                        continue
                    if max_straight > 60.0 or (max_straight / ndist) > 0.22:
                        continue
                    radial_arms = sum(max(0, vert_ways.get(n, 0) - 2) for n in cyc_nodes)
                    if radial_arms < 2 and len(cyc_nodes) < 3:
                        continue
                    if any(math.hypot(cx - sx, cy - sy) < 28.0 for sx, sy in seen_centers):
                        continue
                    seen_centers.append((cx, cy))
                    names = [e["name"] for e in cyc_edges if e["name"]]
                    hws = sorted({e["hw"] for e in cyc_edges if e["hw"]})
                    lbl = max(set(names), key=names.count) if names else "traffic circle"
                    # Slightly higher quality for larger multi-arm named plazas vs tiny side loops
                    arm_q = min(0.97, 0.90 + 0.015 * min(4, radial_arms))
                    found_cycles.append({
                        "name": lbl,
                        "center": (cx, cy),
                        "radius_m": round(r_mean, 1),
                        "radial_arms": radial_arms,
                        "highways": hws,
                        "ring": closed,
                        "quality": round(arm_q, 3),
                    })
                elif nxt > start and nxt not in visited:
                    stack.append((nxt, visited | {nxt}, edges + [edge], ndist))
    return found_cycles


def _stitch_polylines(road_ways: list[dict], proj: LocalProj, include_pedestrian: bool) -> list[dict]:
    """Concatenate contiguous road ways sharing degree-2 endpoints with matching highway/name for curve detection."""
    segments: list[dict] = []
    for w in road_ways:
        tags = w.get("tags") or {}
        hw = tags.get("highway", "")
        if tags.get("junction") in ("roundabout", "circular"):
            continue
        if tags.get("service") in ("parking_aisle", "driveway"):
            continue
        if not include_pedestrian and hw in ("footway", "path", "steps", "cycleway", "bridleway"):
            continue
        geom = w.get("geometry") or []
        if len(geom) < 2:
            continue
        nodes = w.get("nodes") or []
        pts = [proj.to_xy(float(g["lat"]), float(g["lon"])) for g in geom]
        k0 = nodes[0] if nodes else (round(float(geom[0]["lat"]), 6), round(float(geom[0]["lon"]), 6))
        k1 = nodes[-1] if len(nodes) == len(geom) else (round(float(geom[-1]["lat"]), 6), round(float(geom[-1]["lon"]), 6))
        segments.append({"pts": pts, "k0": k0, "k1": k1, "hw": hw, "name": tags.get("name") or ""})

    end_map: dict[Any, list[int]] = {}
    for i, s in enumerate(segments):
        end_map.setdefault(s["k0"], []).append(i)
        end_map.setdefault(s["k1"], []).append(i)

    used = [False] * len(segments)
    stitched: list[dict] = []
    for i, s in enumerate(segments):
        if used[i]:
            continue
        used[i] = True
        pts = list(s["pts"])
        k0, k1 = s["k0"], s["k1"]
        hw, name = s["hw"], s["name"]

        for direction in (1, -1):
            while True:
                end_k = k1 if direction == 1 else k0
                cands = [j for j in end_map.get(end_k, ()) if not used[j]]
                if len(cands) != 1 or len(end_map.get(end_k, ())) != 2:
                    break
                j = cands[0]
                other = segments[j]
                if other["hw"] != hw and (not name or other["name"] != name):
                    break
                used[j] = True
                opts = list(other["pts"])
                if direction == 1:
                    if other["k0"] == end_k:
                        pts.extend(opts[1:])
                        k1 = other["k1"]
                    else:
                        pts.extend(list(reversed(opts))[1:])
                        k1 = other["k0"]
                else:
                    if other["k1"] == end_k:
                        pts = opts[:-1] + pts
                        k0 = other["k0"]
                    else:
                        pts = list(reversed(opts))[:-1] + pts
                        k0 = other["k1"]
        stitched.append({"pts": pts, "hw": hw, "name": name})
    return stitched


def _detect_curves(road_ways: list[dict], proj: LocalProj, include_pedestrian: bool) -> list[dict]:
    """Detect road curves along stitched road polylines: signed bends, hairpins, AND S-curves/switchbacks."""
    polylines = _stitch_polylines(road_ways, proj, include_pedestrian)
    curves: list[dict] = []
    for pl in polylines:
        pts = pl["pts"]
        if len(pts) < 3:
            continue
        total_len = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
        if total_len < 18.0:
            continue
        # Finer 8 m sampling on short winding blocks (e.g. Lombard St switchbacks), 12 m on longer roads
        step_m = 8.0 if total_len < 160.0 else 12.0
        res: list[tuple[float, float]] = [pts[0]]
        acc = 0.0
        for a, b in zip(pts, pts[1:]):
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            if seg < 1e-6:
                continue
            d = step_m - acc
            while d <= seg:
                t = d / seg
                res.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                d += step_m
            acc = seg - (d - step_m)
        if math.hypot(pts[-1][0] - res[-1][0], pts[-1][1] - res[-1][1]) > 3.5:
            res.append(pts[-1])
        if len(res) < 4:
            continue

        bearings = [_bearing_xy(a[0], a[1], b[0], b[1]) for a, b in zip(res, res[1:])]
        signed_cum = [0.0]
        abs_cum = [0.0]
        dts: list[float] = []
        for b1, b2 in zip(bearings, bearings[1:]):
            dt = (b2 - b1 + 180.0) % 360.0 - 180.0
            dts.append(dt)
            signed_cum.append(signed_cum[-1] + dt)
            abs_cum.append(abs_cum[-1] + abs(dt))

        best_at: list[tuple[int, float, float, float, float, bool]] = []
        n = len(res)
        for i in range(1, n - 1):
            peak_eff = 0.0
            peak_net = 0.0
            peak_signed = 0.0
            peak_abs = 0.0
            peak_arc = 0.0
            peak_scurve = False
            for half in (3, 5, 8):
                lo = max(0, i - half)
                hi = min(len(signed_cum) - 1, i + half)
                if hi <= lo:
                    continue
                arc = (hi - lo) * step_m
                if arc > 220.0:
                    continue
                s_deg = signed_cum[hi] - signed_cum[lo]
                net_deg = abs(s_deg)
                tot_abs = abs_cum[hi] - abs_cum[lo]
                # Count major direction reversals inside window (identifies S-curves / switchbacks!)
                pos_sum = sum(dt for dt in dts[lo:hi] if dt > 0)
                neg_sum = sum(-dt for dt in dts[lo:hi] if dt < 0)
                is_scurve = (min(pos_sum, neg_sum) >= 26.0 and tot_abs >= 65.0)
                eff_deg = max(net_deg, 0.85 * tot_abs if is_scurve else net_deg)
                if eff_deg > peak_eff:
                    peak_eff = eff_deg
                    peak_net = net_deg
                    peak_signed = s_deg
                    peak_abs = tot_abs
                    peak_arc = arc
                    peak_scurve = is_scurve
            if peak_eff >= 22.0:
                best_at.append((i, peak_eff, peak_signed, peak_abs, peak_arc, peak_scurve))

        last_idx = -10
        for i, eff, s_deg, tot_abs, arc, is_sc in best_at:
            if i - last_idx < 4:
                if curves and eff > curves[-1]["turn_deg"] and curves[-1]["name"] == pl["name"]:
                    curves[-1].update({
                        "x": res[i][0], "y": res[i][1], "turn_deg": round(eff, 1),
                        "signed_deg": round(s_deg, 1), "abs_turn_deg": round(tot_abs, 1),
                        "is_s_curve": is_sc, "arc_m": round(arc, 1),
                    })
                    last_idx = i
                continue
            last_idx = i
            curves.append({
                "x": res[i][0], "y": res[i][1],
                "turn_deg": round(eff, 1),
                "signed_deg": round(s_deg, 1),
                "abs_turn_deg": round(tot_abs, 1),
                "is_s_curve": is_sc,
                "arc_m": round(arc, 1),
                "hw": pl["hw"], "name": pl["name"],
            })
    return curves


def _enrich_dual_carriageways(road_records: list[dict]) -> None:
    """Detect parallel opposite-direction oneway roads within 48 m (e.g. boulevards / tram-median bridges) and record combined effective_lanes."""
    oneways = [r for r in road_records if r["oneway"] and r["hw"] in DRIVABLE_HIGHWAYS]
    if len(oneways) < 2:
        return
    grid = SpatialGrid(cell_m=55.0)
    for r in oneways:
        grid.add_point(r["mx"], r["my"], r)
    for r in oneways:
        if r["lanes"] is None:
            continue
        best_pair = None
        for d, other in grid.query(r["mx"], r["my"], 48.0):
            if other is r or other["way_id"] == r["way_id"]:
                continue
            if _ang_diff(r["bearing"], (other["bearing"] + 180.0) % 360.0) > 35.0:
                continue
            if other["hw"] != r["hw"] and (not r["name"] or other["name"] != r["name"]):
                continue
            if best_pair is None or d < best_pair[0]:
                best_pair = (d, other)
        if best_pair:
            other = best_pair[1]
            other_lanes = other["lanes"] if other["lanes"] is not None else r["lanes"]
            r["effective_lanes"] = r["lanes"] + other_lanes


def _match_building_element(tags: dict, canon: str, spec: dict[str, Any]) -> bool:
    bval = (tags.get("building") or "").lower()
    if bval and bval in spec.get("building_vals", ()):
        return True
    for k, vals in spec.get("extra_tags", ()):
        v = (tags.get(k) or "").lower()
        if v in vals:
            return True
    if "min_levels" in spec:
        lv = _parse_float(tags.get("building:levels"))
        if lv is not None and lv >= spec["min_levels"]:
            return True
    if "min_height" in spec:
        ht = _parse_float(tags.get("height"))
        if ht is not None and ht >= spec["min_height"]:
            return True
    return False


def _token_match_score(qt: str, rt: str) -> float:
    """Strict fuzzy score between two folded tokens; rejects false prefix collisions like 'flore' vs 'florence'."""
    if qt == rt:
        return 1.0
    if len(qt) >= 4 and len(rt) >= 4:
        # Allow minor plural/inflection suffix (+/- 1 char) or single typo
        ratio = SequenceMatcher(None, qt, rt).ratio()
        if ratio >= 0.85 and abs(len(qt) - len(rt)) <= 2:
            return round(0.92 * ratio, 3)
        # Allow compound brand tokens like 'starbucks' inside 'starbuckscoffee' only when length >= 6
        if len(qt) >= 6 and qt in rt:
            return 0.86
    return 0.0


def _score_shop_name(query: str, tags: dict) -> tuple[float, str]:
    """Strict accent-insensitive match quality [0, 1] against an OSM element's name/brand fields.

    Prevents false substring collisions (e.g. 'Café de Flore' matching 'Florence Lefebvre')
    and discounts non-commercial elements (bare roads/bus stops) that happen to share a word.
    """
    qf = fold_text(query)
    if not qf:
        return 0.0, ""
    q_tokens = [t for t in qf.split() if t]
    q_dist = [t for t in q_tokens if t not in _STOP_WORDS] or q_tokens

    # Commercial / POI tag relevance factor
    has_poi_tag = any(tags.get(k) for k in COMMERCIAL_POI_KEYS)
    is_non_poi_road = bool(tags.get("highway") or tags.get("railway") or tags.get("route")) and not has_poi_tag
    poi_mult = 0.65 if is_non_poi_road else 1.0

    best_q = 0.0
    best_label = ""
    fields = [tags.get(k) for k in ("name", "brand", "short_name", "alt_name", "name:en", "int_name", "operator")]
    for raw in fields:
        if not raw:
            continue
        rf = fold_text(str(raw))
        if not rf:
            continue
        score = 0.0
        if qf == rf:
            score = 1.0
        elif len(qf) >= 3 and re.search(rf"(?:^|\s){re.escape(qf)}(?:\s|$)", rf):
            # Exact whole-phrase match inside a slightly longer official name (e.g. 'Starbucks' in 'Starbucks Coffee')
            extra_ratio = len(qf) / max(1, len(rf))
            score = 0.96 if extra_ratio >= 0.45 else 0.88
        elif len(rf) >= 4 and re.search(rf"(?:^|\s){re.escape(rf)}(?:\s|$)", qf):
            extra_ratio = len(rf) / max(1, len(qf))
            score = 0.92 if extra_ratio >= 0.45 else 0.82
        else:
            r_tokens = rf.split()
            r_dist = [t for t in r_tokens if t not in _STOP_WORDS] or r_tokens
            if q_dist and r_tokens:
                tok_scores = [max((_token_match_score(qt, rt) for rt in r_tokens), default=0.0) for qt in q_dist]
                matched_toks = sum(1 for s in tok_scores if s >= 0.78)
                if matched_toks == len(q_dist):
                    avg_ts = sum(tok_scores) / len(tok_scores)
                    # Check precision over distinctive tokens so 'Le Petit Flore' scores lower than exact 'Café de Flore'
                    precision = len(q_dist) / max(len(q_dist), len(r_dist))
                    # Also check if query had non-distinctive genre words ('cafe', 'hotel') that match/miss
                    genre_words = [t for t in q_tokens if t in _STOP_WORDS and len(t) >= 3]
                    genre_bonus = 1.0
                    if genre_words and not any(gw in r_tokens for gw in genre_words) and len(q_tokens) >= 2:
                        # Slightly lower when a multi-word query drops its genre/article structure
                        genre_bonus = 0.84
                    score = round(0.92 * avg_ts * (0.72 + 0.28 * precision) * genre_bonus, 3)
                else:
                    ratio = SequenceMatcher(None, qf, rf).ratio()
                    if ratio >= 0.82:
                        score = round(0.86 * ratio, 3)
                    elif len(q_dist) >= 2 and matched_toks / len(q_dist) >= 0.6:
                        score = round(0.68 * (matched_toks / len(q_dist)), 3)
        score = round(score * poi_mult, 3)
        if score > best_q:
            best_q = score
            best_label = str(raw)
    return best_q, best_label


# ---------------------------------------------------------------- decay & feature evaluation

def _dist_decay(dist_m: float, core_m: float, max_m: float) -> float:
    if dist_m <= 0.0:
        return 1.0
    if dist_m <= core_m:
        # Smooth core slope (1.00 -> 0.86) so tighter co-location cleanly outranks looser matches
        return 1.0 - 0.14 * (dist_m / max(1e-6, core_m))
    if dist_m >= max_m:
        return 0.0
    t = (dist_m - core_m) / max(1e-6, max_m - core_m)
    return 0.43 * (1.0 + math.cos(math.pi * t))


def _road_type_quality(req: str, hw: str) -> float:
    if not hw:
        return 0.0
    base_hw = hw[:-5] if hw.endswith("_link") else hw
    exact_set = ROAD_ALIASES.get(req, {req})
    if hw in exact_set or base_hw in exact_set:
        return 1.0
    adj: set[str] = set()
    for c in exact_set:
        bc = c[:-5] if c.endswith("_link") else c
        adj |= ROAD_ADJACENT.get(bc, set())
    if base_hw in adj:
        return 0.58
    return 0.0


def _lanes_quality(req_min: int, req_max: int, rec: dict) -> tuple[float, str]:
    """Match quality [0, 1] for lane count on a road record, including dual-carriageway effective lanes."""
    cand_vals = []
    if rec["lanes"] is not None:
        cand_vals.append((rec["lanes"], f"{rec['lanes']} lanes"))
    if rec.get("effective_lanes") is not None and rec["effective_lanes"] != rec["lanes"]:
        cand_vals.append((rec["effective_lanes"], f"{rec['effective_lanes']} lanes (dual carriageway)"))
    if cand_vals:
        best_q = 0.0
        best_txt = ""
        for val, txt in cand_vals:
            if req_min <= val <= req_max:
                q = 1.0
            else:
                diff = min(abs(val - req_min), abs(val - req_max))
                q = 0.58 if diff == 1 else (0.25 if diff == 2 else 0.0)
            if q > best_q:
                best_q, best_txt = q, txt
        return best_q, best_txt
    hw = rec["hw"]
    base_hw = hw[:-5] if hw.endswith("_link") else hw
    typical = {
        "motorway": (4, 8), "trunk": (2, 6), "primary": (2, 6), "secondary": (2, 4),
        "tertiary": (2, 2), "unclassified": (1, 2), "residential": (1, 2),
        "living_street": (1, 2), "service": (1, 2), "track": (1, 1),
    }.get(base_hw)
    if typical and not (req_max < typical[0] or req_min > typical[1]):
        return 0.35, f"untagged {base_hw} (typical {typical[0]}–{typical[1]} lanes)"
    return 0.0, ""


def _curve_quality(req: str, cv: dict) -> float:
    req = req.lower()
    turn_deg = float(cv.get("turn_deg", 0.0))
    signed_deg = float(cv.get("signed_deg", turn_deg))
    abs_deg = float(cv.get("abs_turn_deg", turn_deg))
    is_sc = bool(cv.get("is_s_curve"))

    if req == "s_curve":
        if is_sc and abs_deg >= 75.0:
            return 1.0
        if is_sc and abs_deg >= 50.0:
            return 0.65 + 0.35 * ((abs_deg - 50.0) / 25.0)
        return 0.0
    if req == "left":
        if is_sc:
            return 0.0
        if signed_deg <= -38.0:
            return 1.0
        return 0.6 + 0.4 * ((-signed_deg - 22.0) / 16.0) if signed_deg <= -22.0 else 0.0
    if req == "right":
        if is_sc:
            return 0.0
        if signed_deg >= 38.0:
            return 1.0
        return 0.6 + 0.4 * ((signed_deg - 22.0) / 16.0) if signed_deg >= 22.0 else 0.0
    if req == "hairpin":
        if turn_deg >= 120.0:
            return 1.0
        return 0.55 * (turn_deg / 120.0) if turn_deg >= 85.0 else 0.0
    if req == "sharp":
        if turn_deg >= 55.0 or (is_sc and abs_deg >= 75.0):
            return 1.0
        return 0.5 + 0.5 * ((turn_deg - 35.0) / 20.0) if turn_deg >= 35.0 else 0.0
    # gentle / any
    if turn_deg >= 35.0:
        return 1.0
    if turn_deg >= 22.0:
        return 0.65 + 0.35 * ((turn_deg - 22.0) / 13.0)
    return 0.0


# ---------------------------------------------------------------- Douglas-Peucker schematic simplification

def _dp_simplify(pts: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    if len(pts) <= 2:
        return pts
    ax, ay = pts[0]
    bx, by = pts[-1]
    best_d = -1.0
    best_i = 0
    for i in range(1, len(pts) - 1):
        d = _pt_seg_dist(pts[i][0], pts[i][1], ax, ay, bx, by)
        if d > best_d:
            best_d, best_i = d, i
    if best_d > eps:
        left = _dp_simplify(pts[: best_i + 1], eps)
        right = _dp_simplify(pts[best_i:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def _build_schematic_layer(
    proj: LocalProj,
    radius_m: float,
    road_ways: list[dict],
    water_polylines: list[list[tuple[float, float]]],
    coast_polylines: list[list[tuple[float, float]]],
    rail_polylines: list[list[tuple[float, float]]],
    roundabout_polylines: list[list[tuple[float, float]]],
    top_pins: list[dict],
) -> dict[str, Any]:
    """Build a compact simplified vector basemap (in lat/lon) for pure-Python diagram rendering."""
    lim = radius_m * 1.15
    lim2 = lim * lim

    def _pack(lines: list[list[tuple[float, float]]], eps: float, max_lines: int) -> list[list[list[float]]]:
        kept: list[tuple[float, list[tuple[float, float]]]] = []
        for pts in lines:
            # Keep only polylines intersecting the search region
            if not any(x * x + y * y <= lim2 for x, y in pts):
                continue
            length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
            if length < 12.0:
                continue
            simp = _dp_simplify(pts, eps)
            if len(simp) >= 2:
                kept.append((length, simp))
        # Prioritize longer structural lines when truncating to cap payload size
        kept.sort(key=lambda t: -t[0])
        out: list[list[list[float]]] = []
        for _, simp in kept[:max_lines]:
            out.append([[round(lat, 5), round(lon, 5)] for lat, lon in (proj.to_ll(x, y) for x, y in simp)])
        return out

    roads_major: list[list[tuple[float, float]]] = []
    roads_minor: list[list[tuple[float, float]]] = []
    for w in road_ways:
        tags = w.get("tags") or {}
        hw = tags.get("highway", "")
        geom = w.get("geometry") or []
        if len(geom) < 2:
            continue
        pts = [proj.to_xy(float(g["lat"]), float(g["lon"])) for g in geom if "lat" in g and "lon" in g]
        if len(pts) < 2:
            continue
        if hw in MAJOR_HIGHWAYS or tags.get("bridge") not in (None, "no"):
            roads_major.append(pts)
        elif hw in DRIVABLE_HIGHWAYS or hw == "pedestrian":
            roads_minor.append(pts)

    return {
        "roads_major": _pack(roads_major, eps=10.0, max_lines=110),
        "roads_minor": _pack(roads_minor, eps=14.0, max_lines=120),
        "water": _pack(water_polylines, eps=12.0, max_lines=60),
        "coastline": _pack(coast_polylines, eps=12.0, max_lines=40),
        "railways": _pack(rail_polylines, eps=12.0, max_lines=45),
        "roundabouts": _pack(roundabout_polylines, eps=4.0, max_lines=25),
        "top_feature_pins": top_pins[:12],
    }


# ---------------------------------------------------------------- main matcher

FEATURE_BASE_WEIGHT = {
    "shop": 3.4,
    "roundabout": 2.3,
    "coastline": 2.1,
    "railway": 2.0,
    "river": 2.0,
    "junction": 1.9,
    "building_type": 1.9,
    "curve": 1.5,
    "lanes": 1.35,
    "road_bearing": 1.25,
    "road_type": 1.1,
}

MATCH_THRESHOLD = 0.50


def match_environment(
    lat: float,
    lon: float,
    radius_m: float,
    raw_features: dict[str, Any],
    data: dict[str, Any],
    *,
    top: int = 15,
    cluster_radius_m: float | None = None,
    include_schematic: bool = True,
) -> dict[str, Any]:
    """Score map positions against observed visual features using an Overpass JSON payload."""
    features = normalize_features(raw_features)
    if not features:
        raise ValueError("At least one visual feature must be specified.")

    proj = LocalProj(lat, lon)
    elements = data.get("elements") or []
    include_ped = features.get("road_type") in (
        "pedestrian", "peatonal", "promenade", "paseo", "paseo_maritimo", "footway", "cycleway", "carril_bici", "alley", "callejon",
    )

    # Pre-scan water relations so untagged member riverbank ways inherit exact membership & river name
    water_rel_way_names: dict[int, tuple[str, str]] = {}
    for el in elements:
        if el.get("type") != "relation":
            continue
        tags = el.get("tags") or {}
        wval = (tags.get("water") or "").lower()
        is_wrel = (
            (tags.get("natural") == "water" and wval not in _NON_RIVER_WATER)
            or tags.get("waterway") in ("river", "riverbank", "canal")
        )
        if not is_wrel:
            continue
        rname = tags.get("name") or tags.get("waterway") or tags.get("water") or "water"
        rkind = tags.get("waterway") or tags.get("water") or "river"
        for mem in el.get("members") or []:
            if mem.get("type") == "way" and mem.get("ref") is not None:
                water_rel_way_names[int(mem["ref"])] = (rname, rkind)

    # 1. Partition OSM elements into spatial indexes by layer
    road_ways: list[dict] = []
    road_grid = SpatialGrid(cell_m=80.0)
    road_records: list[dict] = []
    roundabout_grid = SpatialGrid(cell_m=100.0)
    roundabout_seeds: list[tuple[float, float]] = []
    roundabout_polylines: list[list[tuple[float, float]]] = []
    coast_grid = SpatialGrid(cell_m=120.0)
    coast_seeds: list[tuple[float, float]] = []
    coast_polylines: list[list[tuple[float, float]]] = []
    rail_grid = SpatialGrid(cell_m=100.0)
    rail_seeds: list[tuple[float, float]] = []
    rail_polylines: list[list[tuple[float, float]]] = []
    river_grid = SpatialGrid(cell_m=120.0)
    river_seeds: list[tuple[float, float]] = []
    water_polylines: list[list[tuple[float, float]]] = []

    req_btypes = features.get("building_type") or []
    btype_specs = {bt: _building_spec(bt) for bt in req_btypes}
    btype_grids: dict[str, SpatialGrid] = {bt: SpatialGrid(cell_m=120.0) for bt in req_btypes}
    btype_seeds: dict[str, list[tuple[float, float]]] = {bt: [] for bt in req_btypes}

    req_shops = features.get("shops") or []
    shop_grids: dict[str, SpatialGrid] = {sh: SpatialGrid(cell_m=100.0) for sh in req_shops}
    shop_seeds: list[tuple[float, float]] = []

    req_rail = features.get("railway")
    req_river = features.get("river")
    req_rt = features.get("road_type")
    river_name_filter = req_river if (req_river and req_river.lower() not in ("any", "river", "canal", "stream", "water")) else None

    for el in elements:
        tags = el.get("tags") or {}
        etype = el.get("type")
        if etype == "relation" and not el.get("center") and not el.get("geometry"):
            continue
        geom = el.get("geometry") or []
        pts = [proj.to_xy(float(g["lat"]), float(g["lon"])) for g in geom if "lat" in g and "lon" in g]
        center_ll = _element_center(el)
        center_xy = proj.to_xy(*center_ll) if center_ll else None

        # Roads
        hw = tags.get("highway")
        if etype == "way" and hw and len(pts) >= 2:
            road_ways.append(el)
            lanes = _parse_osm_lanes(tags)
            oneway = tags.get("oneway") in ("yes", "1", "true", "-1")
            is_bridge = bool(tags.get("bridge") and tags.get("bridge") != "no")
            name = tags.get("name") or tags.get("ref") or ""
            for a, b in zip(pts, pts[1:]):
                if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.2:
                    continue
                rec = {
                    "way_id": el.get("id"), "hw": hw, "lanes": lanes, "effective_lanes": lanes,
                    "oneway": oneway, "is_bridge": is_bridge, "name": name,
                    "bearing": _bearing_xy(a[0], a[1], b[0], b[1]),
                    "mx": (a[0] + b[0]) / 2.0, "my": (a[1] + b[1]) / 2.0,
                }
                road_records.append(rec)
                road_grid.add_segment(a[0], a[1], b[0], b[1], rec)

        # Roundabouts
        if tags.get("junction") in ("roundabout", "circular") and len(pts) >= 2:
            lbl = tags.get("name") or "roundabout"
            meta = {"name": lbl, "quality": 1.0, "hw": hw or "", "named": bool(tags.get("name"))}
            for a, b in zip(pts, pts[1:]):
                roundabout_grid.add_segment(a[0], a[1], b[0], b[1], meta)
            roundabout_polylines.append(pts)
            if center_xy:
                roundabout_seeds.append(center_xy)
            roundabout_seeds.append(pts[0])
        elif hw == "mini_roundabout" and center_xy:
            roundabout_grid.add_point(center_xy[0], center_xy[1], {"name": tags.get("name") or "mini-roundabout", "quality": 0.85, "hw": hw, "named": bool(tags.get("name"))})
            roundabout_seeds.append(center_xy)

        # Coastline
        if (tags.get("natural") in ("coastline", "beach", "cliff") or tags.get("man_made") in ("pier", "breakwater", "groyne")):
            lbl = tags.get("name") or tags.get("natural") or tags.get("man_made") or "coastline"
            if len(pts) >= 2:
                for a, b in zip(pts, pts[1:]):
                    coast_grid.add_segment(a[0], a[1], b[0], b[1], {"name": lbl})
                coast_polylines.append(pts)
                _append_sampled(coast_seeds, pts, 60.0)
            elif center_xy:
                coast_grid.add_point(center_xy[0], center_xy[1], {"name": lbl})
                coast_seeds.append(center_xy)
        elif (tags.get("natural") == "bay" or tags.get("leisure") == "marina") and center_xy:
            lbl = tags.get("name") or tags.get("leisure") or "coast"
            coast_grid.add_point(center_xy[0], center_xy[1], {"name": lbl})
            coast_seeds.append(center_xy)

        # Railway (surface only unless subway explicitly requested)
        rw = tags.get("railway")
        if rw and (req_rail == "subway" or not _is_underground(tags)):
            lbl = tags.get("name") or rw
            if rw in ("rail", "light_rail", "tram", "narrow_gauge", "monorail", "subway", "preserved", "funicular") and len(pts) >= 2:
                for a, b in zip(pts, pts[1:]):
                    rail_grid.add_segment(a[0], a[1], b[0], b[1], {"kind": rw, "name": lbl})
                rail_polylines.append(pts)
                _append_sampled(rail_seeds, pts, 55.0)
            elif rw in ("station", "halt", "tram_stop", "level_crossing") and center_xy:
                rail_grid.add_point(center_xy[0], center_xy[1], {"kind": rw, "name": lbl})
                rail_seeds.append(center_xy)

        # River / canal / riverbank / verified water relation edge
        ww = tags.get("waterway")
        wval = (tags.get("water") or "").lower()
        eid_int = int(el["id"]) if isinstance(el.get("id"), int) else -1
        rel_water_info = water_rel_way_names.get(eid_int) if etype == "way" else None
        # Fallback for legacy mocks that emit untagged member ways without relation headers
        legacy_untagged_water = (etype == "way" and not tags and not water_rel_way_names and len(pts) >= 2)
        is_water_edge = (
            (ww in ("river", "canal", "stream", "tidal_channel", "riverbank") and not _is_underground(tags))
            or (tags.get("natural") == "water" and wval not in _NON_RIVER_WATER)
            or (rel_water_info is not None)
            or legacy_untagged_water
        )
        if is_water_edge and features.get("river"):
            if rel_water_info is not None and not tags.get("name"):
                wname, wkind = rel_water_info
            else:
                wname = tags.get("name") or ww or tags.get("water") or "water"
                wkind = ww or tags.get("water") or "water"
            if len(pts) >= 2:
                for a, b in zip(pts, pts[1:]):
                    river_grid.add_segment(a[0], a[1], b[0], b[1], {"kind": wkind, "name": wname})
                water_polylines.append(pts)
                _append_sampled(river_seeds, pts, 60.0)
            elif center_xy:
                river_grid.add_point(center_xy[0], center_xy[1], {"kind": wkind, "name": wname})
                river_seeds.append(center_xy)

        # Building types
        for bt in req_btypes:
            canon, spec = btype_specs[bt]
            if _match_building_element(tags, canon, spec):
                lbl = tags.get("name") or tags.get("building") or tags.get("historic") or tags.get("amenity") or canon
                is_named = bool(tags.get("name"))
                is_landmark_tag = bool(tags.get("wikidata") or tags.get("wikipedia") or tags.get("tourism") in ("attraction", "museum"))
                # Gentle prominence tie-breaker for landmark classes (0.94 unnamed generic vs 1.00 named/notable)
                base_q = 1.0 if (is_named or is_landmark_tag or not spec.get("landmark_class")) else 0.93
                meta = {
                    "name": lbl, "canon": canon, "hw": hw or "", "base_q": base_q,
                    "is_rail_only": bool(rw and not hw),
                    "man_made_bridge": tags.get("man_made") == "bridge",
                    "lanes": _parse_osm_lanes(tags) if canon == "bridge" else None,
                }
                if len(pts) >= 2:
                    for a, b in zip(pts, pts[1:]):
                        btype_grids[bt].add_segment(a[0], a[1], b[0], b[1], meta)
                    if center_xy:
                        btype_seeds[bt].append(center_xy)
                    if canon == "bridge":
                        _append_sampled(btype_seeds[bt], pts, 30.0)
                elif center_xy:
                    btype_grids[bt].add_point(center_xy[0], center_xy[1], meta)
                    btype_seeds[bt].append(center_xy)

        # Named visible shops / businesses
        if req_shops and center_xy and any(tags.get(k) for k in ("name", "brand", "short_name", "alt_name", "name:en", "int_name", "operator")):
            for sh in req_shops:
                sq, slbl = _score_shop_name(sh, tags)
                if sq >= 0.58:
                    shop_grids[sh].add_point(center_xy[0], center_xy[1], {"name": slbl, "text_q": sq})
                    shop_seeds.append(center_xy)

    if features.get("lanes") and road_records:
        _enrich_dual_carriageways(road_records)

    # Geometric detection of signalized circular traffic plazas mapped as closed one-way loops
    if features.get("roundabout") and road_ways:
        for tc in _detect_traffic_circles(road_ways, proj):
            ring = tc["ring"]
            meta = {"name": tc["name"], "quality": tc["quality"], "highways": tc.get("highways") or [], "named": tc["name"] != "traffic circle"}
            for a, b in zip(ring, ring[1:]):
                roundabout_grid.add_segment(a[0], a[1], b[0], b[1], meta)
            roundabout_polylines.append(ring)
            roundabout_seeds.append(tc["center"])
            _append_sampled(roundabout_seeds, ring, 35.0)

    # 2. Geometric detectors on road graph
    junction_grid = SpatialGrid(cell_m=100.0)
    junction_seeds: list[tuple[float, float]] = []
    if features.get("junction"):
        req_j = features["junction"]
        for j in _detect_junctions(road_ways, proj, include_ped):
            if j["kind"] == req_j:
                junction_grid.add_point(j["x"], j["y"], j)
                junction_seeds.append((j["x"], j["y"]))

    curve_grid = SpatialGrid(cell_m=100.0)
    curve_seeds: list[tuple[float, float]] = []
    if features.get("curve"):
        req_c = features["curve"]
        for cv in _detect_curves(road_ways, proj, include_ped):
            cq = _curve_quality(req_c, cv)
            if cq > 0:
                cv["match_q"] = cq
                curve_grid.add_point(cv["x"], cv["y"], cv)
                curve_seeds.append((cv["x"], cv["y"]))

    # 3. Build candidate seed pool inside search radius
    raw_seeds: list[tuple[float, float]] = []
    raw_seeds.extend(shop_seeds)
    raw_seeds.extend(roundabout_seeds)
    raw_seeds.extend(junction_seeds)
    raw_seeds.extend(curve_seeds)
    for bt in req_btypes:
        raw_seeds.extend(_thin_xy(btype_seeds[bt], 40.0)[:450])
    raw_seeds.extend(_thin_xy(rail_seeds, 55.0)[:400])
    raw_seeds.extend(_thin_xy(river_seeds, 55.0)[:400])
    raw_seeds.extend(_thin_xy(coast_seeds, 60.0)[:400])

    road_step = max(35.0, min(75.0, radius_m / 20.0))
    road_samples: list[tuple[float, float]] = []
    for w in road_ways:
        tags = w.get("tags") or {}
        hw = tags.get("highway", "")
        if req_rt and _road_type_quality(req_rt, hw) <= 0.0:
            continue
        geom = w.get("geometry") or []
        pts = [proj.to_xy(float(g["lat"]), float(g["lon"])) for g in geom if "lat" in g and "lon" in g]
        _append_sampled(road_samples, pts, road_step)
    raw_seeds.extend(_thin_xy(road_samples, 30.0)[:1500])

    seeds = _dedup_seeds(raw_seeds, radius_m, cell_m=25.0)
    if not seeds:
        return {
            "query": {"lat": round(lat, 6), "lon": round(lon, 6), "radius_m": radius_m, "features": features},
            "feature_count": _count_feature_slots(features),
            "ambiguity": {"full_match_clusters": 0, "near_top_clusters": 0, "top1_margin": 0.0, "specificity": 0.0, "level": "none"},
            "stats": {"osm_elements": len(elements), "seeds_evaluated": 0, "clusters_found": 0},
            "candidates": [],
        }

    # 4. Build feature evaluators & adaptive rarity weights
    total_area_cells = max(1.0, math.pi * (radius_m / 100.0) ** 2)

    def rarity_mult(grid: SpatialGrid) -> float:
        cov = min(1.0, max(0.015, grid.covered_cells() / total_area_cells))
        return min(1.85, 1.0 + 0.22 * math.log(1.0 / cov))

    feature_slots: list[tuple[str, str, float]] = []
    if "road_type" in features:
        feature_slots.append((f"road_type:{features['road_type']}", "road_type", FEATURE_BASE_WEIGHT["road_type"]))
    if "lanes" in features:
        feature_slots.append((f"lanes:{features['lanes']}", "lanes", FEATURE_BASE_WEIGHT["lanes"]))
    if "road_bearing" in features:
        feature_slots.append((f"road_bearing:{features['road_bearing']}", "road_bearing", FEATURE_BASE_WEIGHT["road_bearing"]))
    if "junction" in features:
        feature_slots.append((f"junction:{features['junction']}", "junction", FEATURE_BASE_WEIGHT["junction"] * rarity_mult(junction_grid)))
    if "curve" in features:
        feature_slots.append((f"curve:{features['curve']}", "curve", FEATURE_BASE_WEIGHT["curve"] * rarity_mult(curve_grid)))
    if "coastline" in features:
        feature_slots.append(("coastline", "coastline", FEATURE_BASE_WEIGHT["coastline"] * rarity_mult(coast_grid)))
    if "railway" in features:
        feature_slots.append((f"railway:{features['railway']}", "railway", FEATURE_BASE_WEIGHT["railway"] * rarity_mult(rail_grid)))
    if "river" in features:
        feature_slots.append((f"river:{features['river']}", "river", FEATURE_BASE_WEIGHT["river"] * rarity_mult(river_grid)))
    if "roundabout" in features:
        feature_slots.append(("roundabout", "roundabout", FEATURE_BASE_WEIGHT["roundabout"] * rarity_mult(roundabout_grid)))
    for bt in req_btypes:
        feature_slots.append((f"building_type:{bt}", "building_type", FEATURE_BASE_WEIGHT["building_type"] * rarity_mult(btype_grids[bt])))
    for sh in req_shops:
        feature_slots.append((f"shop:{sh}", "shop", FEATURE_BASE_WEIGHT["shop"] * rarity_mult(shop_grids[sh])))

    total_features = len(feature_slots)
    weight_sum = sum(w for _, _, w in feature_slots)
    lanes_range = _parse_lanes_spec(features["lanes"]) if "lanes" in features else None
    bearing_spec = _parse_bearing_spec(features["road_bearing"]) if "road_bearing" in features else None

    def _eval_point(sx: float, sy: float, with_anchors: bool = False) -> dict | None:
        w_score_acc = 0.0
        matched_count = 0
        dist_tie_acc = 0.0
        details: list[dict] = []
        anchors: list[dict] = []
        nearest_road_name = ""

        need_road_lookup = any(k in features for k in ("road_type", "lanes", "road_bearing"))
        nearby_roads = road_grid.query_with_xy(sx, sy, 95.0) if need_road_lookup else []
        if nearby_roads:
            nearby_roads.sort(key=lambda t: t[0])
            for _, _, rec in nearby_roads:
                if rec["name"]:
                    nearest_road_name = rec["name"]
                    break

        for fname, fkind, fweight in feature_slots:
            q = 0.0
            best_d: float | None = None
            best_xy: tuple[float, float] | None = None
            detail_txt = ""

            if fkind == "road_type":
                req = features["road_type"]
                for d, cxy, rec in nearby_roads:
                    rq = _road_type_quality(req, rec["hw"])
                    if rq <= 0:
                        continue
                    cand_q = rq * _dist_decay(d, 35.0, 95.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        rname = f" '{rec['name']}'" if rec["name"] else ""
                        detail_txt = f"{rec['hw']}{rname} ({d:.0f} m)"

            elif fkind == "lanes" and lanes_range is not None:
                lmin, lmax = lanes_range
                for d, cxy, rec in nearby_roads:
                    lq, ltxt = _lanes_quality(lmin, lmax, rec)
                    if lq <= 0:
                        continue
                    # Road-coupling: full weight on exact or adjacent highway class; discount unrelated side roads
                    rt_q = _road_type_quality(req_rt, rec["hw"]) if req_rt else 1.0
                    rt_mult = 1.0 if rt_q > 0 else 0.72
                    cand_q = lq * rt_mult * _dist_decay(d, 40.0, 95.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        rname = f" on {rec['name']}" if rec["name"] else ""
                        detail_txt = f"{ltxt}{rname} ({d:.0f} m)"

            elif fkind == "road_bearing" and bearing_spec is not None:
                req_ax, req_tol = bearing_spec
                for d, cxy, rec in nearby_roads:
                    adiff = _axial_diff(rec["bearing"], req_ax)
                    if adiff > req_tol * 1.5:
                        continue
                    ang_q = 1.0 if adiff <= req_tol * 0.5 else max(0.0, 1.0 - (adiff - req_tol * 0.5) / max(1.0, req_tol))
                    rt_q = _road_type_quality(req_rt, rec["hw"]) if req_rt else 1.0
                    rt_mult = 1.0 if rt_q > 0 else 0.72
                    cand_q = ang_q * rt_mult * _dist_decay(d, 40.0, 95.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        rname = f" on {rec['name']}" if rec["name"] else ""
                        detail_txt = f"bearing {rec['bearing'] % 180:.0f}°{rname} ({d:.0f} m)"

            elif fkind == "junction":
                for d, cxy, j in junction_grid.query_with_xy(sx, sy, 125.0):
                    # Road-coupling: full weight if any intersecting arm is exact/adjacent class
                    if req_rt and j.get("highways"):
                        arm_rt = max((_road_type_quality(req_rt, h) for h in j["highways"]), default=0.0)
                        rt_mult = 1.0 if arm_rt > 0 else 0.74
                    else:
                        rt_mult = 1.0
                    cand_q = j["quality"] * rt_mult * _dist_decay(d, 45.0, 125.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        jnames = " / ".join(j["names"][:2])
                        detail_txt = f"{j['kind']}-junction" + (f" ({jnames}, {d:.0f} m)" if jnames else f" ({d:.0f} m)")

            elif fkind == "curve":
                for d, cxy, cv in curve_grid.query_with_xy(sx, sy, 130.0):
                    if req_rt and cv.get("hw"):
                        cv_rt = _road_type_quality(req_rt, cv["hw"])
                        rt_mult = 1.0 if cv_rt > 0 else 0.70
                    else:
                        rt_mult = 1.0
                    cand_q = cv["match_q"] * rt_mult * _dist_decay(d, 50.0, 130.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        cname = f" on {cv['name']}" if cv["name"] else ""
                        ckind = "S-curve" if cv.get("is_s_curve") else f"{cv['turn_deg']:.0f}° curve"
                        detail_txt = f"{ckind}{cname} ({d:.0f} m)"

            elif fkind == "coastline":
                hits = coast_grid.query_with_xy(sx, sy, 450.0)
                if hits:
                    d, cxy, meta = min(hits, key=lambda t: t[0])
                    q, best_d, best_xy = _dist_decay(d, 130.0, 450.0), d, cxy
                    detail_txt = f"{meta['name']} ({d:.0f} m)"

            elif fkind == "railway":
                for d, cxy, meta in rail_grid.query_with_xy(sx, sy, 260.0):
                    if req_rail in ("any", None):
                        sub_q = 1.0
                    elif meta["kind"] == req_rail or (req_rail == "rail" and meta["kind"] in ("rail", "light_rail", "narrow_gauge")):
                        sub_q = 1.0
                    elif req_rail == "station" and meta["kind"] in ("station", "halt", "tram_stop"):
                        sub_q = 1.0
                    else:
                        sub_q = 0.45
                    cand_q = sub_q * _dist_decay(d, 85.0, 260.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        detail_txt = f"{meta['kind']} '{meta['name']}' ({d:.0f} m)" if meta["name"] != meta["kind"] else f"{meta['kind']} ({d:.0f} m)"

            elif fkind == "river":
                for d, cxy, meta in river_grid.query_with_xy(sx, sy, 320.0):
                    sub_q = 1.0
                    if river_name_filter:
                        nf = fold_text(river_name_filter)
                        mf = fold_text(meta["name"])
                        sub_q = 1.0 if (nf in mf or mf in nf) else 0.45
                    elif req_river and req_river.lower() in ("canal", "stream") and meta["kind"] != req_river.lower():
                        sub_q = 0.7
                    cand_q = sub_q * _dist_decay(d, 100.0, 320.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        detail_txt = f"{meta['name']} ({d:.0f} m)"

            elif fkind == "roundabout":
                for d, cxy, meta in roundabout_grid.query_with_xy(sx, sy, 160.0):
                    hws = meta.get("highways") or ([meta["hw"]] if meta.get("hw") else [])
                    if req_rt and hws:
                        rb_rt = max((_road_type_quality(req_rt, h) for h in hws), default=0.0)
                        rt_mult = 1.0 if rb_rt >= 0.9 else (0.90 if rb_rt > 0 else 0.80)
                    else:
                        rt_mult = 1.0
                    cand_q = float(meta.get("quality", 1.0)) * rt_mult * _dist_decay(d, 55.0, 160.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        detail_txt = f"{meta['name']} ({d:.0f} m)"

            elif fkind == "building_type":
                bt = fname.split(":", 1)[1]
                canon, spec = btype_specs[bt]
                # Tall/monumental landmarks remain clearly visible across plazas & river bridges up to ~360 m
                is_tall_landmark = bool(spec.get("landmark_class")) and canon != "bridge"
                b_max_m = 360.0 if is_tall_landmark else 260.0
                for d, cxy, meta in btype_grids[bt].query_with_xy(sx, sy, b_max_m):
                    bq = float(meta.get("base_q", 1.0))
                    # Road-bridge coupling: when road_type is requested, prefer bridges carrying that road class
                    # over pure railway/metro viaducts or unrelated footbridges
                    if canon == "bridge" and req_rt:
                        if meta.get("hw"):
                            br_rt = _road_type_quality(req_rt, meta["hw"])
                            bq *= 1.0 if br_rt >= 0.9 else (0.95 if br_rt > 0 else 0.72)
                        elif meta.get("is_rail_only"):
                            bq *= 0.68
                        elif meta.get("man_made_bridge"):
                            bq *= 0.94
                    cand_q = bq * _dist_decay(d, 90.0, b_max_m)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        detail_txt = f"{meta['name']} ({d:.0f} m)"

            elif fkind == "shop":
                sh = fname.split(":", 1)[1]
                for d, cxy, meta in shop_grids[sh].query_with_xy(sx, sy, 200.0):
                    cand_q = meta["text_q"] * _dist_decay(d, 65.0, 200.0)
                    if cand_q > q:
                        q, best_d, best_xy = cand_q, d, cxy
                        detail_txt = f"{meta['name']} ({d:.0f} m)"

            matched = q >= MATCH_THRESHOLD
            if matched:
                matched_count += 1
            w_score_acc += fweight * q
            if best_d is not None:
                dist_tie_acc += max(0.0, 1.0 - best_d / 320.0)
            details.append({
                "feature": fname,
                "kind": fkind,
                "matched": matched,
                "quality": round(q, 3),
                "dist_m": round(best_d, 1) if best_d is not None else None,
                "detail": detail_txt,
            })
            if with_anchors and matched and best_xy is not None:
                alat, alon = proj.to_ll(best_xy[0], best_xy[1])
                anchors.append({
                    "feature": fname,
                    "kind": fkind,
                    "label": detail_txt.split(" (")[0].strip("'\" "),
                    "lat": round(alat, 6),
                    "lon": round(alon, 6),
                    "dist_m": round(best_d, 1) if best_d is not None else None,
                })

        if matched_count == 0:
            return None

        weighted_avg = w_score_acc / max(1e-9, weight_sum)
        completeness = matched_count / total_features
        proximity_tie = (dist_tie_acc / total_features) * 0.05
        score = min(1.0, 0.60 * weighted_avg + 0.35 * completeness + proximity_tie)

        clat, clon = proj.to_ll(sx, sy)
        row: dict[str, Any] = {
            "x": sx, "y": sy,
            "lat": round(clat, 6), "lon": round(clon, 6),
            "dist_from_center_m": round(math.hypot(sx, sy), 1),
            "score": round(score, 4),
            "matched_count": matched_count,
            "total_features": total_features,
            "road_name": nearest_road_name,
            "details": details,
        }
        if with_anchors:
            row["anchors"] = anchors
        return row

    # 5. Evaluate every seed point against every requested feature
    scored: list[dict] = []
    for sx, sy in seeds:
        row = _eval_point(sx, sy, with_anchors=False)
        if row is not None:
            scored.append(row)

    # 6. Greedy spatial NMS + local sub-grid peak refinement on top clusters
    scored.sort(key=lambda r: (-r["score"], -r["matched_count"], r["dist_from_center_m"]))
    nms_r = cluster_radius_m if (cluster_radius_m and cluster_radius_m > 0) else max(120.0, min(200.0, radius_m * 0.14))
    picked_raw: list[dict] = []
    for row in scored:
        if any(math.hypot(row["x"] - p["x"], row["y"] - p["y"]) < nms_r for p in picked_raw):
            continue
        picked_raw.append(row)

    # Local peak refinement on top min(len, max(top * 2, 24)) clusters (3x3 offsets at +/-12 m)
    refine_limit = min(len(picked_raw), max(top * 2, 24))
    r2_lim = radius_m * radius_m
    refined: list[dict] = []
    for idx, row in enumerate(picked_raw):
        best_r = row
        if idx < refine_limit:
            ox, oy = row["x"], row["y"]
            for dx in (-14.0, 0.0, 14.0):
                for dy in (-14.0, 0.0, 14.0):
                    if dx == 0.0 and dy == 0.0:
                        continue
                    nx, ny = ox + dx, oy + dy
                    if nx * nx + ny * ny > r2_lim:
                        continue
                    cand = _eval_point(nx, ny, with_anchors=False)
                    if cand is not None and (cand["score"], cand["matched_count"], -cand["dist_from_center_m"]) > (
                        best_r["score"], best_r["matched_count"], -best_r["dist_from_center_m"]
                    ):
                        best_r = cand
        refined.append(best_r)

    # Re-sort and re-apply NMS cleanly after local peak refinement
    refined.sort(key=lambda r: (-r["score"], -r["matched_count"], r["dist_from_center_m"]))
    picked: list[dict] = []
    for row in refined:
        if any(math.hypot(row["x"] - p["x"], row["y"] - p["y"]) < nms_r * 0.85 for p in picked):
            continue
        picked.append(row)

    # Ambiguity & specificity summary (helps board.py dampen overconfident weights in ambiguous urban centers)
    n_full = sum(1 for r in picked if r["matched_count"] == total_features)
    top1_score = picked[0]["score"] if picked else 0.0
    top2_score = picked[1]["score"] if len(picked) >= 2 else 0.0
    near_top = sum(1 for r in picked if (top1_score - r["score"]) <= 0.05)
    margin = max(0.0, top1_score - top2_score)
    # High specificity when 1 clear full match dominates; low when many clusters tie
    if not picked:
        specificity, amb_level = 0.0, "none"
    else:
        count_factor = 1.0 / (1.0 + 0.35 * max(0, near_top - 1))
        margin_factor = min(1.0, 0.55 + 3.5 * margin)
        specificity = max(0.20, min(1.0, count_factor * margin_factor))
        amb_level = "low" if (near_top <= 1 or margin >= 0.06) else ("moderate" if near_top <= 4 else "high")

    # Re-evaluate top-1 with exact matched anchor coordinates for schematic map pins
    top_pins: list[dict] = []
    if picked and include_schematic:
        enriched0 = _eval_point(picked[0]["x"], picked[0]["y"], with_anchors=True)
        if enriched0:
            top_pins = enriched0.get("anchors") or []

    # Build disambiguated candidate list
    seen_base_names: dict[str, int] = {}
    candidates: list[dict] = []
    for rank, row in enumerate(picked[:top], 1):
        matched_list = [d for d in row["details"] if d["matched"]]
        unmatched_list = [d for d in row["details"] if not d["matched"]]
        label = _candidate_label(rank, row, matched_list, seen_base_names)
        candidates.append({
            "rank": rank,
            "name": label,
            "lat": row["lat"],
            "lon": row["lon"],
            "dist_from_center_m": row["dist_from_center_m"],
            "score": row["score"],
            "matched_count": row["matched_count"],
            "total_features": row["total_features"],
            "matched_features": matched_list,
            "unmatched_features": unmatched_list,
        })

    result: dict[str, Any] = {
        "query": {"lat": round(lat, 6), "lon": round(lon, 6), "radius_m": radius_m, "features": features},
        "feature_count": total_features,
        "ambiguity": {
            "full_match_clusters": n_full,
            "near_top_clusters": near_top,
            "top1_margin": round(margin, 4),
            "specificity": round(specificity, 3),
            "level": amb_level,
        },
        "stats": {
            "osm_elements": len(elements),
            "seeds_evaluated": len(seeds),
            "clusters_found": len(picked),
            "cluster_radius_m": round(nms_r, 1),
        },
        "candidates": candidates,
    }
    if include_schematic:
        result["schematic"] = _build_schematic_layer(
            proj, radius_m, road_ways, water_polylines, coast_polylines, rail_polylines, roundabout_polylines, top_pins
        )
    return result


def _candidate_label(rank: int, row: dict, matched: list[dict], seen_bases: dict[str, int]) -> str:
    """Short, disambiguated human-readable label for a candidate spot."""
    primary = ""
    for kind in ("shop", "building_type", "river", "roundabout"):
        for d in matched:
            if d["kind"] == kind and d["detail"]:
                base = d["detail"].split(" (")[0].strip("'\" ")
                if base and base.lower() not in ("yes", "water", "roundabout", "traffic circle"):
                    primary = base
                    break
        if primary:
            break
    road = row.get("road_name") or ""
    if not primary:
        primary = road or f"spot {row['lat']:.4f},{row['lon']:.4f}"

    key = fold_text(primary)
    count = seen_bases.get(key, 0) + 1
    seen_bases[key] = count
    if count > 1:
        # Disambiguate duplicate POI/landmark names using the nearest street or junction
        extra = ""
        if road and fold_text(road) != key:
            extra = road
        else:
            for d in matched:
                if d["kind"] in ("junction", "building_type", "river", "railway") and d["detail"]:
                    part = d["detail"].split(" (")[0].replace("'", "").replace('"', "").strip()
                    pfold = fold_text(part)
                    if part and pfold != key and key not in pfold:
                        extra = part
                        break
        label_body = f"{primary} · {extra}" if extra else f"{primary} ({row['lat']:.4f},{row['lon']:.4f})"
    else:
        label_body = primary
    return f"#{rank} {label_body} ({row['matched_count']}/{row['total_features']})"


def _count_feature_slots(features: dict[str, Any]) -> int:
    n = sum(
        1
        for k in ("road_type", "lanes", "road_bearing", "junction", "curve", "coastline", "railway", "river", "roundabout")
        if k in features
    )
    n += len(features.get("building_type") or [])
    n += len(features.get("shops") or [])
    return n


def _append_sampled(out: list[tuple[float, float]], pts: list[tuple[float, float]], step: float) -> None:
    if not pts:
        return
    out.append(pts[0])
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg < 1e-6:
            continue
        d = step - acc
        while d <= seg:
            t = d / seg
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            d += step
        acc = seg - (d - step)
    out.append(pts[-1])


def _thin_xy(pts: list[tuple[float, float]], cell_m: float) -> list[tuple[float, float]]:
    seen: set[tuple[int, int]] = set()
    out: list[tuple[float, float]] = []
    for x, y in pts:
        key = (int(math.floor(x / cell_m)), int(math.floor(y / cell_m)))
        if key not in seen:
            seen.add(key)
            out.append((x, y))
    return out


def _dedup_seeds(pts: list[tuple[float, float]], radius_m: float, cell_m: float = 25.0) -> list[tuple[float, float]]:
    seen: set[tuple[int, int]] = set()
    out: list[tuple[float, float]] = []
    r2 = radius_m * radius_m
    for x, y in pts:
        if x * x + y * y > r2:
            continue
        key = (int(math.floor(x / cell_m)), int(math.floor(y / cell_m)))
        if key not in seen:
            seen.add(key)
            out.append((x, y))
    return out


# ---------------------------------------------------------------- high-level run API

def run_envmatch(
    lat: float,
    lon: float,
    radius_m: float,
    raw_features: dict[str, Any],
    *,
    cache: OverpassCache | None = None,
    cache_dir: Path = Path(".geo-cache/envmatch"),
    max_requests: int = 10,
    window_seconds: int = 3600,
    ttl_seconds: int = 7 * 86400,
    min_interval: float = 1.5,
    max_cache_entries: int = 128,
    offline: bool = False,
    proxy: str | None = None,
    timeout: int = 120,
    top: int = 15,
    cluster_radius_m: float | None = None,
    include_schematic: bool = True,
) -> dict[str, Any]:
    """Query Overpass (via LRU cache with request cap) and match visual features."""
    features = normalize_features(raw_features)
    if not features:
        raise ValueError(
            "Specify at least one visual feature (road_type, lanes, road_bearing, junction, curve, "
            "coastline, railway, river, roundabout, building_type, shops)."
        )
    ql = build_query(lat, lon, radius_m, features, timeout=timeout)
    client = cache or OverpassCache(
        cache_dir,
        max_requests=max_requests,
        window_seconds=window_seconds,
        ttl_seconds=ttl_seconds,
        min_interval=min_interval,
        max_cache_entries=max_cache_entries,
        offline=offline,
        proxy=proxy,
        timeout=timeout,
    )
    data, cache_hit = client.query(ql)
    res = match_environment(
        lat, lon, radius_m, features, data,
        top=top, cluster_radius_m=cluster_radius_m, include_schematic=include_schematic,
    )
    res["stats"].update({
        "cache_hit": cache_hit,
        "requests_in_window": client.requests_in_window(),
        "max_requests": client.max_requests,
    })
    return res


# ---------------------------------------------------------------- CLI

def _neg_coords(argv: list[str]) -> list[str]:
    return [" " + a if re.match(r"^-\d[\d.]*(,-?[\d.]+)?$", a) else a for a in argv]


def _parse_latlon(args) -> tuple[float, float]:
    if args.at:
        parts = [p.strip() for p in args.at.split(",")]
        if len(parts) != 2:
            sys.exit("--at must be lat,lon (e.g. 48.8540,2.3325)")
        return float(parts[0]), float(parts[1])
    if args.lat is not None and args.lon is not None:
        return float(args.lat), float(args.lon)
    sys.exit("Provide --at lat,lon or both --lat and --lon")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--at", help="candidate center as lat,lon")
    ap.add_argument("--lat", type=float, help="candidate center latitude")
    ap.add_argument("--lon", type=float, help="candidate center longitude")
    ap.add_argument("--radius", type=float, default=1000.0, help="search radius in meters (default 1000)")
    ap.add_argument("--features", type=Path, help="JSON file with observed visual features")
    ap.add_argument("--features-json", help="inline JSON string with observed visual features")

    ap.add_argument("--road-type", help="motorway/primary/secondary/tertiary/residential/pedestrian/service/track/...")
    ap.add_argument("--lanes", help="lane count or range, e.g. 2, 4, >=4, 2-4")
    ap.add_argument("--road-bearing", help="optional road axial heading in degrees (0-180) or N-S/E-W/NE-SW/NW-SE (e.g. 45±20)")
    ap.add_argument("--junction", help="T, Y, or X")
    ap.add_argument("--curve", nargs="?", const="any", help="curve presence/kind: any, gentle, sharp, hairpin, s_curve, left, right")
    ap.add_argument("--coastline", action="store_true", help="coastline / beach / sea edge visible")
    ap.add_argument("--railway", nargs="?", const="any", help="railway visible: any, rail, tram, light_rail, subway, station, level_crossing")
    ap.add_argument("--river", nargs="?", const="any", help="river/canal visible: any, river, canal, stream, or river name")
    ap.add_argument("--roundabout", action="store_true", help="roundabout / traffic circle visible")
    ap.add_argument("--building-type", action="append", default=[], help="building/landmark type (repeatable): church, tower, historic, station, bridge, ...")
    ap.add_argument("--shop", action="append", default=[], help="visible named shop/business/POI (repeatable)")

    ap.add_argument("--top", type=int, default=15, help="maximum distinct positions to return (default 15)")
    ap.add_argument("--cluster-radius", type=float, default=0.0, help="NMS cluster radius in meters (0 = automatic)")
    ap.add_argument("--no-schematic", action="store_true", help="omit simplified vector schematic layer from output JSON")
    ap.add_argument("--cache", type=Path, default=Path(".geo-cache/envmatch"), help="cache directory")
    ap.add_argument("--cache-ttl", type=int, default=7 * 86400, help="cache TTL in seconds (default 604800)")
    ap.add_argument("--max-cache-entries", type=int, default=128, help="max cached Overpass files before LRU eviction (default 128)")
    ap.add_argument("--max-requests", type=int, default=int(os.environ.get("ENVMATCH_MAX_REQUESTS", "10")),
                    help="max live Overpass requests per window (default 10; cache hits are free)")
    ap.add_argument("--window-seconds", type=int, default=3600, help="rolling window in seconds for request cap (default 3600)")
    ap.add_argument("--min-interval", type=float, default=1.5, help="minimum seconds between live Overpass calls (default 1.5)")
    ap.add_argument("--offline", action="store_true", help="use cache only; refuse any live Overpass call")
    ap.add_argument("--cache-status", action="store_true", help="print Overpass cache & request-budget status and exit")
    ap.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)
    ap.add_argument("--timeout", type=int, default=120, help="Overpass query timeout in seconds (default 120)")
    ap.add_argument("--out", type=Path, help="write JSON result to this file (for board.py envmatch)")
    ap.add_argument("--json", action="store_true", help="print full JSON to stdout")
    args = ap.parse_args(_neg_coords(sys.argv[1:]))

    if args.cache_status:
        client = OverpassCache(
            args.cache,
            max_requests=args.max_requests,
            window_seconds=args.window_seconds,
            ttl_seconds=args.cache_ttl,
            max_cache_entries=args.max_cache_entries,
            offline=args.offline,
        )
        print(json.dumps(client.cache_stats(), indent=2))
        return

    lat, lon = _parse_latlon(args)
    if args.radius <= 0:
        sys.exit("--radius must be > 0")

    raw: dict[str, Any] = {}
    if args.features:
        raw.update(json.loads(args.features.read_text(encoding="utf-8")))
    if args.features_json:
        raw.update(json.loads(args.features_json))
    if args.road_type:
        raw["road_type"] = args.road_type
    if args.lanes:
        raw["lanes"] = args.lanes
    if args.road_bearing:
        raw["road_bearing"] = args.road_bearing
    if args.junction:
        raw["junction"] = args.junction
    if args.curve:
        raw["curve"] = args.curve
    if args.coastline:
        raw["coastline"] = True
    if args.railway:
        raw["railway"] = args.railway
    if args.river:
        raw["river"] = args.river
    if args.roundabout:
        raw["roundabout"] = True
    if args.building_type:
        prev = raw.get("building_type") or []
        if isinstance(prev, str):
            prev = [prev]
        raw["building_type"] = list(prev) + list(args.building_type)
    if args.shop:
        prev = raw.get("shops") or []
        if isinstance(prev, str):
            prev = [prev]
        raw["shops"] = list(prev) + list(args.shop)

    try:
        res = run_envmatch(
            lat, lon, args.radius, raw,
            cache_dir=args.cache,
            max_requests=args.max_requests,
            window_seconds=args.window_seconds,
            ttl_seconds=args.cache_ttl,
            min_interval=args.min_interval,
            max_cache_entries=args.max_cache_entries,
            offline=args.offline,
            proxy=args.proxy,
            timeout=args.timeout,
            top=args.top,
            cluster_radius_m=args.cluster_radius or None,
            include_schematic=not args.no_schematic,
        )
    except (ValueError, RequestLimitError, RuntimeError) as exc:
        sys.exit(str(exc))

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    st = res["stats"]
    amb = res.get("ambiguity") or {}
    src_note = (
        "cache hit"
        if st.get("cache_hit")
        else f"live {st.get('requests_in_window')}/{st.get('max_requests')}"
    )
    print(
        f"envmatch around {lat:.5f},{lon:.5f} (r={args.radius:.0f} m): "
        f"{len(res['candidates'])}/{st['clusters_found']} clusters shown "
        f"({st['osm_elements']} OSM elements, {st['seeds_evaluated']} spots evaluated, "
        f"ambiguity={amb.get('level', '?')} spec={amb.get('specificity', 0):.2f}, {src_note})"
    )
    for c in res["candidates"]:
        mf = ", ".join(f"{d['feature']}[{d['detail']}]" for d in c["matched_features"])
        print(
            f"  #{c['rank']:<2} score {c['score']:.3f}  matched {c['matched_count']}/{c['total_features']}  "
            f"{c['lat']:.5f},{c['lon']:.5f}  ({c['dist_from_center_m']:.0f} m)  {mf}"
        )
    if args.out:
        print(f"-> {args.out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
