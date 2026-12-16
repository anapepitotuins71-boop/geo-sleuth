#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Geographic prior engine: turn visual, environmental, road and solar clues into a calibrated planetary probability distribution.

Bridges "what is visible in the photo" and "where on Earth is worth scanning" when there is no readable sign, landmark,
Street View match or unique OSM co-occurrence. Operates 100% offline over `data/geoprior/geoprior_025.npz` (0.25-deg cells).

Statistical model:
  - Base prior P_0(i) is proportional to terrestrial cell area (km^2). Population never enters P_0 (Hard Rule 10).
  - Each clue k is formalized as a bounded compatibility likelihood s_k(i) in [eps_k, 1.0] with explicit uncertainty
    and outlier floor eps_k > 0 (so no observation or inference ever hard-excludes a place: Hard Rule 9).
  - Correlated clues are partitioned into 8 physical/institutional groups (admin_country, road_convention, road_network,
    bioclimate_flora, phenology_season, solar_sky, topography_survey, lithology_architecture) and pooled within each
    group by ordered diminishing-returns log-pooling:
        ell_g(i) = sum_{m=1}^{K_g} (1 - rho)^(m - 1) * log s_{g,(m)}(i)
    ordered by prior KL information I_k = D_KL(P_k || P_0). This prevents naive-Bayes double-counting of redundant
    clues while guaranteeing that adding a compatible clue never widens the credible area.
  - Global joint satisfiability S_max = max_i exp(sum_g ell_g(i)) detects contradictory clues: when clues are mutually
    inconsistent (S_max < tau_compat), heavy-tailed floors place mass on the union of supported regions rather than a
    fake midpoint ("no inventan"), and adaptive conflict tempering beta(S_max) < 1 widens the posterior ("ensanchan").

Subcommands (default when omitted is `compute`):
  compute   evaluate clues (CLI flags and/or --board board.json) -> JSON report + heatmap PNG/JPG + discriminating tests
  inspect   show all offline covariates for a coordinate (`prior.py inspect 41.6,-1.9`)
  catalog   list supported clue flags, tags and layer ablation names

Examples:
  prior.py --flora olive --flora stone-pine --flora orchard-young --pylon lattice --guardrail metal-w-beam \
           --road-type rural --driving-side right --relief rolling --out prior.json --heatmap heat.png
  prior.py --board board.json --month 2 --phenology green-crops --sun-elev 34 --out prior.json --heatmap heat.png
  prior.py inspect 41.65,-0.88
  prior.py catalog
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent / "data"
GEOPRIOR_DIR = DATA_DIR / "geoprior"

sys.path.insert(0, str(HERE))
import clues as clues_mod  # noqa: E402
import patterns as patterns_mod  # noqa: E402
import regions as regions_mod  # noqa: E402
import season as season_mod  # noqa: E402
import sun as sun_mod  # noqa: E402

EARTH_R_KM = 6371.0088
COMPAT_TAU = 0.45       # joint satisfiability threshold below which inter-clue conflict damping activates
CONFLICT_GAMMA = 0.65   # conflict tempering strength

CORRELATION_GROUPS = (
    "admin_country",
    "driving_side",
    "road_markings",
    "road_signs_bollards",
    "poles_guardrails",
    "road_network",
    "bioclimate_flora",
    "phenology_season",
    "solar_sky",
    "topography_survey",
    "lithology_architecture",
)

ABLATION_LAYERS = (
    "climate",
    "landcover",
    "biome",
    "relief",
    "lithology",
    "soil",
    "roads",
    "patterns",
    "admin",
    "solar",
)

CONTINENT_COUNTRIES = {
    "europe": {
        "AD", "AL", "AT", "BA", "BE", "BG", "BY", "CH", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FO", "FR", "GB",
        "GI", "GR", "HR", "HU", "IE", "IM", "IS", "IT", "JE", "LI", "LT", "LU", "LV", "MC", "MD", "ME", "MK", "MT",
        "NL", "NO", "PL", "PT", "RO", "RS", "RU", "SE", "SI", "SJ", "SK", "SM", "TR", "UA", "VA", "XK",
    },
    "asia": {
        "AE", "AF", "AM", "AZ", "BD", "BH", "BN", "BT", "CN", "GE", "HK", "ID", "IL", "IN", "IQ", "IR", "JO", "JP",
        "KG", "KH", "KP", "KR", "KW", "KZ", "LA", "LB", "LK", "MM", "MN", "MO", "MV", "MY", "NP", "OM", "PH", "PK",
        "PS", "QA", "RU", "SA", "SG", "SY", "TH", "TJ", "TL", "TM", "TR", "TW", "UZ", "VN", "YE",
    },
    "north-america": {
        "AG", "AI", "AW", "BB", "BL", "BM", "BS", "BZ", "CA", "CR", "CU", "CW", "DM", "DO", "GD", "GL", "GP", "GT",
        "HN", "HT", "JM", "KN", "KY", "LC", "MF", "MQ", "MS", "MX", "NI", "PA", "PM", "PR", "SV", "SX", "TC", "TT",
        "US", "VC", "VG", "VI",
    },
    "south-america": {
        "AR", "BO", "BR", "CL", "CO", "EC", "FK", "GF", "GY", "PE", "PY", "SR", "UY", "VE",
    },
    "africa": {
        "AO", "BF", "BI", "BJ", "BW", "CD", "CF", "CG", "CI", "CM", "CV", "DJ", "DZ", "EG", "EH", "ER", "ET", "GA",
        "GH", "GM", "GN", "GQ", "GW", "KE", "KM", "LR", "LS", "LY", "MA", "MG", "ML", "MR", "MU", "MW", "MZ", "NA",
        "NE", "NG", "RE", "RW", "SC", "SD", "SH", "SL", "SN", "SO", "SS", "ST", "SZ", "TD", "TG", "TN", "TZ", "UG",
        "YT", "ZA", "ZM", "ZW",
    },
    "oceania": {
        "AS", "AU", "CK", "FJ", "FM", "GU", "KI", "MH", "MP", "NC", "NF", "NR", "NU", "NZ", "PF", "PG", "PN", "PW",
        "SB", "TK", "TO", "TV", "VU", "WF", "WS",
    },
}
CONTINENT_COUNTRIES["americas"] = CONTINENT_COUNTRIES["north-america"] | CONTINENT_COUNTRIES["south-america"]


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in s if not unicodedata.combining(ch)).lower())


# ---------------------------------------------------------------- Data Container

@dataclass
class GeopriorData:
    grid_deg: float
    n_rows: int
    n_cols: int
    row: np.ndarray            # uint16[N]
    col: np.ndarray            # uint16[N]
    lat: np.ndarray            # float32[N]
    lon: np.ndarray            # float32[N]
    area_km2: np.ndarray       # float64[N] terrestrial area
    land_frac: np.ndarray      # float32[N] 0..1
    kg_dom: np.ndarray         # uint8[N]
    kg_sec: np.ndarray         # uint8[N]
    kg_sec_frac: np.ndarray    # float32[N] 0..1
    elev_mean: np.ndarray      # float32[N] m
    elev_relief: np.ndarray    # float32[N] m
    elev_tri: np.ndarray       # float32[N] m
    lith_dom: np.ndarray       # uint8[N]
    lith_sec: np.ndarray       # uint8[N]
    soil_soc: np.ndarray       # float32[N] g/kg
    soil_ph: np.ndarray        # float32[N] pH
    soil_clay: np.ndarray      # float32[N] %
    soil_sand: np.ndarray      # float32[N] %
    soil_cfvo: np.ndarray      # float32[N] %
    road_total: np.ndarray     # float32[N] m/km2
    road_max: np.ndarray       # float32[N] m/km2
    road_hwy_frac: np.ndarray  # float32[N] 0..1
    road_sec_frac: np.ndarray  # float32[N] 0..1
    road_local_frac: np.ndarray# float32[N] 0..1
    country_id: np.ndarray     # uint16[N]
    admin1_id: np.ndarray      # uint16[N]
    realm_id: np.ndarray       # uint8[N]
    biome_id: np.ndarray       # uint8[N]
    tz_offset_q: np.ndarray    # int8[N]
    tz_dst: np.ndarray         # uint8[N]
    pop_log: np.ndarray        # float32[N] 0..1
    coast_km: np.ndarray       # float32[N] km
    sv_tier: np.ndarray        # uint8[N]
    lc: dict[str, np.ndarray]  # float32[N] 0..1 per land-cover channel
    meta: dict


_CACHED_DATA: GeopriorData | None = None


def load_geoprior(data_dir: Path = GEOPRIOR_DIR) -> GeopriorData:
    global _CACHED_DATA
    if _CACHED_DATA is not None and data_dir == GEOPRIOR_DIR:
        return _CACHED_DATA
    npz_path = data_dir / "geoprior_025.npz"
    meta_path = data_dir / "meta.json"
    if not npz_path.exists() or not meta_path.exists():
        sys.exit(f"Geoprior data missing in {data_dir}: run `uv run tools/build_geoprior.py` first")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    z = np.load(npz_path)
    gdeg = float(meta["_meta"]["grid_deg"])
    nr = int(meta["_meta"]["n_rows"])
    nc = int(meta["_meta"]["n_cols"])
    row = z["row"].astype(np.uint16)
    col = z["col"].astype(np.uint16)
    lat = (90.0 - (row.astype(np.float32) + 0.5) * gdeg).astype(np.float32)
    lon = (-180.0 + (col.astype(np.float32) + 0.5) * gdeg).astype(np.float32)
    land_frac = z["land_frac"].astype(np.float32) / 255.0

    d_rad = math.radians(gdeg)
    cell_box_km2 = (EARTH_R_KM * d_rad) * (EARTH_R_KM * d_rad * np.maximum(np.cos(np.radians(lat.astype(np.float64))), 1e-4))
    # True sub-cell land fraction; tiny islands with country_id > 0 but 0 in 15" sample get 0.005 (~3 km2), pure ocean fringe gets 0
    has_admin = (z["country_id"] > 0) | (z["admin1_id"] > 0)
    eff_land = np.where(land_frac > 0, land_frac.astype(np.float64), np.where(has_admin, 0.005, 0.0))
    area_km2 = cell_box_km2 * eff_land

    lc_keys = (
        "lc_broad_ev", "lc_broad_dec", "lc_needle_ev", "lc_needle_dec", "lc_tree_open",
        "lc_shrub", "lc_herb", "lc_sparse", "lc_crop", "lc_paddy", "lc_crop_mosaic",
        "lc_mangrove", "lc_wetland", "lc_bare_rock", "lc_bare_sand", "lc_urban", "lc_snow",
    )
    lc = {k: z[k].astype(np.float32) / 255.0 for k in lc_keys}

    gd = GeopriorData(
        grid_deg=gdeg,
        n_rows=nr,
        n_cols=nc,
        row=row,
        col=col,
        lat=lat,
        lon=lon,
        area_km2=area_km2,
        land_frac=land_frac,
        kg_dom=z["kg_dom"],
        kg_sec=z["kg_sec"],
        kg_sec_frac=z["kg_sec_frac"].astype(np.float32) / 255.0,
        elev_mean=z["elev_mean"].astype(np.float32),
        elev_relief=z["elev_relief"].astype(np.float32),
        elev_tri=z["elev_tri"].astype(np.float32),
        lith_dom=z["lith_dom"],
        lith_sec=z["lith_sec"],
        soil_soc=z["soil_soc"].astype(np.float32) * 0.4,
        soil_ph=z["soil_ph"].astype(np.float32) * 0.1,
        soil_clay=z["soil_clay"].astype(np.float32),
        soil_sand=z["soil_sand"].astype(np.float32),
        soil_cfvo=z["soil_cfvo"].astype(np.float32),
        road_total=z["road_total"].astype(np.float32),
        road_max=z["road_max"].astype(np.float32),
        road_hwy_frac=z["road_hwy_frac"].astype(np.float32) / 255.0,
        road_sec_frac=z["road_sec_frac"].astype(np.float32) / 255.0,
        road_local_frac=z["road_local_frac"].astype(np.float32) / 255.0,
        country_id=z["country_id"],
        admin1_id=z["admin1_id"],
        realm_id=z["realm_id"],
        biome_id=z["biome_id"],
        tz_offset_q=z["tz_offset_q"],
        tz_dst=z["tz_dst"],
        pop_log=z["pop_log"].astype(np.float32) / 255.0,
        coast_km=z["coast_km"].astype(np.float32),
        sv_tier=z["sv_tier"],
        lc=lc,
        meta=meta,
    )
    if data_dir == GEOPRIOR_DIR:
        _CACHED_DATA = gd
    return gd


# ---------------------------------------------------------------- Likelihood Helpers

@dataclass
class ClueTerm:
    id: str
    label: str
    group: str
    layer: str              # which ablation layer(s) it relies on (comma-separated if composite)
    compat: np.ndarray      # float64[N] in [eps, 1.0], peak = 1.0
    eps: float
    status: str = "observed"


def _cauchy_band(x: np.ndarray, lo: float, hi: float, sigma: float, eps: float = 0.08) -> np.ndarray:
    """Flat-top Cauchy likelihood: 1.0 inside [lo, hi], heavy-tailed 1/(1 + (d/sigma)^2) outside, mixed with floor eps."""
    dist = np.where(x < lo, lo - x, np.where(x > hi, x - hi, 0.0))
    g = 1.0 / (1.0 + (dist / max(sigma, 1e-6)) ** 2)
    s = (1.0 - eps) * g + eps
    mx = float(np.max(s))
    return (s / mx) if mx > 0 else np.ones_like(s, dtype=np.float64)


def _ang_diff_arr(a: np.ndarray | float, b: np.ndarray | float) -> np.ndarray:
    return np.abs(((np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64) + 180.0) % 360.0) - 180.0)


def _sym_declination_deg(month: float) -> float:
    """Exact N/S + 6-month anti-symmetric solar declination: decl(m + 6) == -decl(m) to machine precision."""
    # Peak +23.44 near June solstice (m ~ 6.33), -23.44 near Dec solstice (m ~ 12.33)
    return -23.44 * math.cos(2.0 * math.pi * ((month - 0.333333333333) / 12.0))


def _kg_match(gd: GeopriorData, primary_codes: set[str], also_codes: set[str] | None = None) -> np.ndarray:
    """Smooth climate match in [0, 1] accounting for primary class, secondary transition class, and also_codes."""
    kg_names = gd.meta["kg_classes"]
    p_ids = {i for i, n in enumerate(kg_names) if n in primary_codes}
    a_ids = {i for i, n in enumerate(kg_names) if n in (also_codes or set())}
    dom_score = np.where(np.isin(gd.kg_dom, list(p_ids)), 1.0, np.where(np.isin(gd.kg_dom, list(a_ids)), 0.55, 0.0))
    sec_score = np.where(np.isin(gd.kg_sec, list(p_ids)), 1.0, np.where(np.isin(gd.kg_sec, list(a_ids)), 0.55, 0.0))
    w_sec = np.clip(gd.kg_sec_frac.astype(np.float64), 0.0, 0.5)
    return np.maximum(dom_score, (1.0 - w_sec) * dom_score + w_sec * sec_score)


def _lith_match(gd: GeopriorData, primary: set[str], also: set[str] | None = None) -> np.ndarray:
    names = gd.meta["glim_classes"]
    p_ids = [i for i, n in enumerate(names) if n in primary]
    a_ids = [i for i, n in enumerate(names) if n in (also or set())]
    d = np.where(np.isin(gd.lith_dom, p_ids), 1.0, np.where(np.isin(gd.lith_dom, a_ids), 0.55, 0.0))
    s = np.where(np.isin(gd.lith_sec, p_ids), 0.65, np.where(np.isin(gd.lith_sec, a_ids), 0.35, 0.0))
    return np.maximum(d, s)


def _norm_compat(raw: np.ndarray, eps: float) -> np.ndarray:
    raw64 = np.clip(np.asarray(raw, dtype=np.float64), 0.0, 1.0)
    mx = float(np.max(raw64))
    if mx <= 1e-9:
        return np.ones_like(raw64, dtype=np.float64)
    normed = raw64 / mx
    return (1.0 - eps) * normed + eps


# ---------------------------------------------------------------- Catalogs of Flora, Relief, Lithology, Roads

FLORA_SPECS = {
    "olive": {
        "desc": "Olive trees / groves (Olea europaea): Mediterranean Csa/Csb + warm BSk fringe, lowland/foothill <1000 m",
        "kg_p": {"Csa", "Csb"},
        "kg_a": {"BSk", "BSh"},
        "biomes": {12},
        "realms_p": {"Palearctic"},
        "realms_a": {"Nearctic", "Neotropic", "Afrotropic", "Australasia"},
        "lc_fn": lambda lc: np.clip((lc["lc_crop"] + lc["lc_crop_mosaic"] + 0.7 * lc["lc_shrub"] + 0.7 * lc["lc_tree_open"]) / 0.18, 0.15, 1.0),
        "elev": (-100.0, 950.0, 350.0),
        "lat_abs": (27.0, 46.5, 4.0),
        "eps": 0.008,
    },
    "stone-pine": {
        "desc": "Mediterranean stone/Aleppo/maritime pines (Pinus pinea, P. halepensis, P. pinaster)",
        "kg_p": {"Csa", "Csb"},
        "kg_a": {"BSk", "Cfb"},
        "biomes": {12},
        "realms_p": {"Palearctic"},
        "realms_a": {"Afrotropic", "Australasia", "Nearctic", "Neotropic"},
        "lc_fn": lambda lc: np.clip((lc["lc_needle_ev"] + lc["lc_tree_open"] + lc["lc_crop_mosaic"] + 0.6 * lc["lc_shrub"]) / 0.14, 0.2, 1.0),
        "elev": (-50.0, 1100.0, 400.0),
        "lat_abs": (28.0, 46.5, 4.5),
        "eps": 0.010,
    },
    "mediterranean-pine": "stone-pine",
    "vineyard": {
        "desc": "Vineyards / grapevines in rows or terraces",
        "kg_p": {"Csa", "Csb", "Cfb", "Cfa", "BSk"},
        "kg_a": {"Dfb", "Dfa", "BWk"},
        "biomes": {12, 4, 8},
        "realms_p": {"Palearctic", "Nearctic", "Neotropic", "Afrotropic", "Australasia"},
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_crop"] + lc["lc_crop_mosaic"]) / 0.15, 0.15, 1.0),
        "elev": (-50.0, 1150.0, 400.0),
        "lat_abs": (26.0, 51.0, 4.5),
        "eps": 0.018,
    },
    "orchard-young": {
        "desc": "Young tree plantation / orchard rows (stakes/tree-guards on cleared agricultural parcels)",
        "kg_p": {"Csa", "Csb", "Cfa", "Cfb", "BSk", "Cwa", "Dfa", "Dfb"},
        "kg_a": {"Aw", "BSh", "Cwb", "Dwa"},
        "biomes": {12, 4, 8, 2, 1},
        "realms_p": set(),
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_crop"] + 1.2 * lc["lc_crop_mosaic"] + 0.4 * lc["lc_herb"]) / 0.16, 0.12, 1.0),
        "elev": (-100.0, 1500.0, 500.0),
        "lat_abs": (0.0, 58.0, 6.0),
        "eps": 0.04,
    },
    "plantation-young": "orchard-young",
    "sclerophyll-scrub": {
        "desc": "Mediterranean / xeric evergreen scrub (garrigue, maquis, matorral, chaparral, fynbos)",
        "kg_p": {"Csa", "Csb", "BSk"},
        "kg_a": {"BSh", "Cfb"},
        "biomes": {12, 13},
        "realms_p": set(),
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_shrub"] + 0.8 * lc["lc_tree_open"] + 0.5 * lc["lc_crop_mosaic"] + 0.4 * lc["lc_herb"]) / 0.15, 0.18, 1.0),
        "elev": (-50.0, 1800.0, 500.0),
        "lat_abs": (24.0, 47.0, 5.0),
        "eps": 0.018,
    },
    "cereal-dryland": {
        "desc": "Open dryland cereal / arable fields",
        "kg_p": {"BSk", "Csa", "Csb", "Cfa", "Cfb", "Dfa", "Dfb", "Cwa", "Dwa"},
        "kg_a": {"BSh", "Dwb", "Dfc"},
        "biomes": {4, 8, 12},
        "realms_p": set(),
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_crop"] + 0.7 * lc["lc_crop_mosaic"] + 0.3 * lc["lc_herb"]) / 0.20, 0.10, 1.0),
        "elev": (-100.0, 2400.0, 700.0),
        "lat_abs": (15.0, 60.0, 6.0),
        "eps": 0.04,
    },
    "paddy-rice": {
        "desc": "Flooded or bunded paddy rice fields",
        "kg_p": {"Cfa", "Cwa", "Am", "Aw", "Af"},
        "kg_a": {"Csa", "Dwa", "Cwb"},
        "biomes": {1, 2, 4},
        "realms_p": {"Indomalayan", "Palearctic"},
        "realms_a": {"Afrotropic", "Neotropic", "Nearctic"},
        "lc_fn": lambda lc: np.clip((2.0 * lc["lc_paddy"] + 0.5 * lc["lc_crop"]) / 0.15, 0.08, 1.0),
        "elev": (-50.0, 1600.0, 500.0),
        "lat_abs": (0.0, 46.0, 5.0),
        "eps": 0.012,
    },
    "palm": {
        "desc": "Palms (tropical native or warm-subtropical coastal/ornamental)",
        "kg_p": {"Af", "Am", "Aw", "BWh", "BSh", "Cfa", "Csa"},
        "kg_a": {"Cwa", "Csb"},
        "biomes": {1, 2, 7, 12, 13, 14},
        "realms_p": set(),
        "realms_a": set(),
        "lc_fn": None,
        "elev": (-100.0, 900.0, 400.0),
        "lat_abs": (0.0, 43.8, 3.5),
        "eps": 0.012,
    },
    "tropical-broadleaf": {
        "desc": "Humid tropical broadleaf evergreen forest / jungle",
        "kg_p": {"Af", "Am"},
        "kg_a": {"Aw", "Cfa", "Cwa"},
        "biomes": {1, 14},
        "realms_p": {"Neotropic", "Afrotropic", "Indomalayan", "Australasia", "Oceania"},
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_broad_ev"] + 0.6 * lc["lc_tree_open"] + 0.5 * lc["lc_crop_mosaic"]) / 0.25, 0.10, 1.0),
        "elev": (0.0, 2200.0, 600.0),
        "lat_abs": (0.0, 25.5, 4.0),
        "eps": 0.008,
    },
    "temperate-deciduous": {
        "desc": "Temperate deciduous broadleaf or mixed forest (oak, beech, maple, birch, chestnut)",
        "kg_p": {"Cfb", "Cfa", "Dfb", "Dfa"},
        "kg_a": {"Csb", "Csa", "Dwa", "Dwb", "Cwb"},
        "biomes": {4, 5, 12},
        "realms_p": {"Palearctic", "Nearctic"},
        "realms_a": {"Neotropic", "Australasia"},
        "lc_fn": lambda lc: np.clip((lc["lc_broad_dec"] + lc["lc_needle_dec"] + 0.6 * lc["lc_tree_open"] + 0.4 * lc["lc_crop_mosaic"]) / 0.15, 0.15, 1.0),
        "elev": (-50.0, 2200.0, 600.0),
        "lat_abs": (28.0, 63.0, 5.0),
        "eps": 0.020,
    },
    "boreal-conifer": {
        "desc": "Boreal or montane conifer forest (spruce, fir, larch, mountain pine)",
        "kg_p": {"Dfc", "Dfb", "Dfd", "Dsc", "Dsb", "Dwc", "Cfc"},
        "kg_a": {"Cfb", "Csb", "Csa", "BSk", "ET"},
        "biomes": {6, 5, 10, 4},
        "realms_p": {"Palearctic", "Nearctic"},
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_needle_ev"] + lc["lc_needle_dec"] + 0.6 * lc["lc_tree_open"] + 0.4 * lc["lc_shrub"]) / 0.15, 0.15, 1.0),
        "elev": (0.0, 3800.0, 700.0),
        "lat_abs": (34.0, 71.0, 5.0),
        "eps": 0.015,
    },
    "alpine-conifer": "boreal-conifer",
    "eucalyptus": {
        "desc": "Eucalyptus stands (native Australasia or plantations in Iberia, Chile, Brazil, South Africa, California)",
        "kg_p": {"Csa", "Csb", "Cfa", "Cfb", "Cwa", "Cwb", "Aw", "BSh"},
        "kg_a": {"BSk"},
        "biomes": {12, 4, 1, 2, 7, 8},
        "realms_p": {"Australasia"},
        "realms_a": {"Palearctic", "Neotropic", "Afrotropic", "Nearctic", "Indomalayan"},
        "lc_fn": lambda lc: np.clip((lc["lc_broad_ev"] + lc["lc_needle_ev"] + lc["lc_tree_open"] + lc["lc_crop_mosaic"]) / 0.15, 0.2, 1.0),
        "elev": (0.0, 2400.0, 600.0),
        "lat_abs": (0.0, 45.0, 4.0),
        "eps": 0.018,
    },
    "steppe-grass": {
        "desc": "Open treeless grassland, steppe, pampa or prairie",
        "kg_p": {"BSk", "BSh", "Dfb", "Dfa", "Dwb", "Cfa"},
        "kg_a": {"BWk", "Csa", "ET"},
        "biomes": {8, 10, 7, 13},
        "realms_p": set(),
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_herb"] + 0.7 * lc["lc_sparse"] + 0.5 * lc["lc_crop"]) / 0.22, 0.12, 1.0),
        "elev": (-100.0, 4500.0, 800.0),
        "lat_abs": (10.0, 62.0, 6.0),
        "eps": 0.025,
    },
    "desert-xeric": {
        "desc": "Arid desert or hyper-xeric bare/sparse scrub landscape",
        "kg_p": {"BWh", "BWk"},
        "kg_a": {"BSh", "BSk"},
        "biomes": {13},
        "realms_p": set(),
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_bare_sand"] + lc["lc_bare_rock"] + lc["lc_sparse"] + 0.5 * lc["lc_shrub"]) / 0.25, 0.10, 1.0),
        "elev": (-450.0, 4500.0, 900.0),
        "lat_abs": (5.0, 52.0, 6.0),
        "eps": 0.010,
    },
    "tundra-heath": {
        "desc": "Treeless tundra, subpolar moorland or high-alpine heath",
        "kg_p": {"ET", "Cfc", "Dfc", "Dsc"},
        "kg_a": {"EF", "Cfb"},
        "biomes": {11, 10, 6},
        "realms_p": set(),
        "realms_a": set(),
        "lc_fn": lambda lc: np.clip((lc["lc_herb"] + lc["lc_sparse"] + lc["lc_bare_rock"] + lc["lc_snow"]) / 0.25, 0.12, 1.0),
        "elev": (0.0, 6000.0, 1000.0),
        "lat_abs": (28.0, 85.0, 6.0),
        "eps": 0.010,
    },
}

RELIEF_SPECS = {
    # (relief_lo, relief_hi, relief_sigma, tri_lo, tri_hi, tri_sigma)
    "flat": (0.0, 95.0, 75.0, 0.0, 18.0, 15.0),
    "rolling": (45.0, 340.0, 140.0, 6.0, 65.0, 35.0),
    "hilly": (140.0, 650.0, 200.0, 18.0, 130.0, 55.0),
    "mountain": (380.0, 5500.0, 220.0, 45.0, 2500.0, 40.0),
    "gorge": (260.0, 4500.0, 180.0, 35.0, 2500.0, 35.0),
    "plateau": (0.0, 220.0, 110.0, 0.0, 35.0, 22.0),  # combined with elev >= 450 m below
}

LITH_SPECS = {
    "limestone": ({"sc"}, {"sm", "ev"}, lambda gd: _cauchy_band(gd.soil_ph, 7.0, 9.2, 0.8, 0.25)),
    "carbonate": "limestone",
    "karst": "limestone",
    "slate": ({"mt"}, {"ss", "sm"}, lambda gd: _cauchy_band(gd.soil_cfvo, 14.0, 90.0, 10.0, 0.25)),
    "metamorphic": "slate",
    "granite": ({"pa"}, {"pi", "mt"}, lambda gd: _cauchy_band(gd.soil_ph, 4.2, 6.7, 0.9, 0.25)),
    "plutonic": "granite",
    "volcanic": ({"vb", "va", "vi", "py"}, {"pb"}, None),
    "basalt": ({"vb"}, {"vi", "py", "pb"}, None),
    "tuff": ({"py", "va", "vi"}, {"vb", "sc"}, None),
    "sandstone": ({"ss"}, {"sm", "su"}, lambda gd: _cauchy_band(gd.soil_sand, 35.0, 98.0, 18.0, 0.3)),
    "evaporite": ({"ev"}, {"sm", "sc"}, lambda gd: _cauchy_band(gd.soil_ph, 7.4, 9.5, 0.7, 0.25)),
    "gypsum": "evaporite",
}

SOIL_SPECS = {
    "terra-rossa": lambda gd: 0.55 * _lith_match(gd, {"sc"}, {"sm"}) + 0.45 * _cauchy_band(gd.soil_clay, 22.0, 75.0, 12.0, 0.1) * _cauchy_band(gd.soil_ph, 6.6, 8.6, 0.9, 0.2),
    "red-soil": lambda gd: np.maximum(
        _cauchy_band(gd.soil_clay, 24.0, 85.0, 14.0, 0.15) * _cauchy_band(np.abs(gd.lat), 0.0, 45.0, 8.0, 0.15),
        0.75 * _lith_match(gd, {"sc", "ss"}, {"sm", "ev"}),
    ),
    "laterite": lambda gd: _cauchy_band(gd.soil_clay, 25.0, 90.0, 14.0, 0.1) * _cauchy_band(gd.soil_ph, 3.8, 6.2, 0.8, 0.15) * _cauchy_band(np.abs(gd.lat), 0.0, 26.0, 5.0, 0.1),
    "chernozem": lambda gd: _cauchy_band(gd.soil_soc, 24.0, 120.0, 10.0, 0.1) * _cauchy_band(gd.soil_ph, 6.0, 8.3, 0.9, 0.2) * _cauchy_band(gd.elev_relief, 0.0, 180.0, 90.0, 0.2),
    "black-soil": "chernozem",
    "white-chalk": lambda gd: 0.6 * _lith_match(gd, {"sc", "ev"}, {"sm"}) + 0.4 * _cauchy_band(gd.soil_ph, 7.3, 9.5, 0.7, 0.15),
    "calcareous": "white-chalk",
    "sandy": lambda gd: _cauchy_band(gd.soil_sand, 50.0, 100.0, 16.0, 0.15),
    "stony": lambda gd: _cauchy_band(gd.soil_cfvo, 18.0, 100.0, 12.0, 0.15),
}


# ---------------------------------------------------------------- PriorEngine

class PriorEngine:
    def __init__(self, data: GeopriorData | None = None):
        self.gd = data or load_geoprior()
        self._cc_to_cid = {cc: i for i, cc in enumerate(self.gd.meta["countries"]) if cc}
        self._driving_map: dict[str, str] | None = None

    def _driving_sides(self) -> dict[str, str]:
        """ISO alpha-2 -> 'left' | 'right' from data/driving_side.json."""
        if self._driving_map is None:
            out: dict[str, str] = {}
            f = DATA_DIR / "driving_side.json"
            if f.exists():
                d = json.loads(f.read_text(encoding="utf-8"))
                for name, v in d.items():
                    if name == "_meta" or not isinstance(v, dict):
                        continue
                    cc = patterns_mod.country_code(name)
                    if cc:
                        out[cc] = v.get("side", "right")
            self._driving_map = out
        return self._driving_map

    def country_mask(self, codes: set[str]) -> np.ndarray:
        cids = [self._cc_to_cid[c.upper()] for c in codes if c.upper() in self._cc_to_cid]
        if not cids:
            return np.zeros(len(self.gd.row), dtype=bool)
        return np.isin(self.gd.country_id, cids)

    # ---- Individual Clue Builders ----

    def clue_country(self, codes: list[str], status: str = "observed", label: str = "") -> ClueTerm:
        cap = {"inferred": 3.0, "observed": 5.0, "read": 50.0, "computed": 50.0}.get(status, 5.0)
        eps = 1.0 / cap
        mask = self.country_mask({c.upper() for c in codes})
        s = np.where(mask, 1.0, eps)
        return ClueTerm(f"country:{','.join(sorted(codes))}", label or f"country in {codes} ({status})", "admin_country", "admin", s, eps, status)

    def clue_admin1(self, names_or_codes: list[str], country: str | None = None, status: str = "read") -> ClueTerm:
        cap = {"inferred": 3.0, "observed": 5.0, "read": 50.0, "computed": 50.0}.get(status, 25.0)
        eps = 1.0 / cap
        targets = {_fold(x) for x in names_or_codes if x}
        want_cc = country.upper() if country else None
        hit_ids = []
        for idx, m in enumerate(self.gd.meta["admin1"]):
            if idx == 0:
                continue
            if want_cc and m.get("country") != want_cc:
                continue
            cand_tokens = {_fold(m.get("name", "")), _fold(m.get("code", ""))}
            for alt in (m.get("alt") or "").split("|"):
                if alt:
                    cand_tokens.add(_fold(alt))
            if targets & cand_tokens or any(any(t and len(t) >= 4 and t in ct for ct in cand_tokens) for t in targets):
                hit_ids.append(idx)
        mask = np.isin(self.gd.admin1_id, hit_ids) if hit_ids else np.zeros(len(self.gd.row), dtype=bool)
        s = np.where(mask, 1.0, eps) if np.any(mask) else np.ones(len(self.gd.row), dtype=np.float64)
        return ClueTerm(f"admin1:{','.join(names_or_codes)}", f"admin1 {names_or_codes} ({status})", "admin_country", "admin", s, eps, status)

    def clue_continent(self, cont: str, status: str = "observed") -> ClueTerm:
        key = cont.strip().lower().replace("_", "-").replace(" ", "-")
        codes = CONTINENT_COUNTRIES.get(key)
        if not codes:
            sys.exit(f"Unknown continent '{cont}'; choose from {', '.join(sorted(CONTINENT_COUNTRIES))}")
        cap = {"inferred": 3.0, "observed": 8.0, "read": 30.0, "computed": 30.0}.get(status, 8.0)
        eps = 1.0 / cap
        s = np.where(self.country_mask(codes), 1.0, eps)
        return ClueTerm(f"continent:{key}", f"continent {key}", "admin_country", "admin", s, eps, status)

    def clue_hemisphere(self, hemi: str, status: str = "observed") -> ClueTerm:
        h = hemi.strip().lower()
        if h not in ("north", "south", "n", "s"):
            sys.exit("--hemisphere must be north or south")
        is_n = h.startswith("n")
        # Smooth 3-deg equatorial transition (near equator sun/panels are ambiguous)
        signed_lat = self.gd.lat if is_n else -self.gd.lat
        eps = 0.08
        g = 1.0 / (1.0 + np.exp(-signed_lat / 2.0))
        return ClueTerm(f"hemisphere:{'north' if is_n else 'south'}", f"hemisphere {'north' if is_n else 'south'}", "solar_sky", "solar", _norm_compat(g, eps), eps, status)

    def clue_driving_side(self, side: str, status: str = "observed") -> ClueTerm:
        sd = clues_mod._side(side)
        if not sd:
            sys.exit(f"Invalid --driving-side '{side}'; use left or right")
        dmap = self._driving_sides()
        match_codes = {cc for cc, s in dmap.items() if s == sd}
        # Mirroring / parked-car ambiguity keeps an honest 0.12 floor
        eps = 0.12 if status == "observed" else (0.25 if status == "inferred" else 0.04)
        mask = self.country_mask(match_codes)
        # Unmapped territories stay neutral (0.55)
        known_mask = self.country_mask(set(dmap))
        raw = np.where(mask, 1.0, np.where(known_mask, 0.0, 0.5))
        return ClueTerm(f"driving-side:{sd}", f"driving side {sd}", "driving_side", "patterns", _norm_compat(raw, eps), eps, status)

    def clue_pattern(self, pid: str, official: bool = False) -> ClueTerm:
        pt = patterns_mod.get(pid)
        all_codes = {cc for cc in self.gd.meta["countries"] if cc}
        w_map = patterns_mod.weights(pt, universe=all_codes, official=official)
        # Default country weight is 1.0 unless closed or listed in against
        default_w = (1.0 / patterns_mod.LR_AGAINST[pt["strength"]]) if patterns_mod.closed(pt, official) else 1.0
        lut = np.full(len(self.gd.meta["countries"]), default_w, dtype=np.float64)
        for cc, lr in w_map.items():
            cid = self._cc_to_cid.get(cc)
            if cid is not None:
                lut[cid] = lr
        cell_lr = lut[self.gd.country_id]
        mx = float(np.max(cell_lr))
        s = cell_lr / mx if mx > 0 else np.ones_like(cell_lr)
        eps = float(np.min(s))
        cat = pt["category"]
        grp = (
            "admin_country" if cat in ("script", "plates")
            else ("road_markings" if cat == "markings"
                  else ("poles_guardrails" if cat == "poles"
                        else ("lithology_architecture" if cat in ("walls", "floors", "ground", "architecture")
                              else ("solar_sky" if cat == "light" else "road_signs_bollards"))))
        )
        return ClueTerm(f"pattern:{pid}", f"pattern {pid} ({pt['strength']})", grp, "patterns", s, max(eps, 0.02), "observed")

    def clue_flora(self, tag: str) -> ClueTerm:
        key = tag.strip().lower().replace("_", "-")
        spec = FLORA_SPECS.get(key)
        if isinstance(spec, str):
            key = spec
            spec = FLORA_SPECS[key]
        if not spec:
            sys.exit(f"Unknown --flora '{tag}'; run `prior.py catalog` to list valid tags")
        eps = spec["eps"]
        # Clean biophysical suitability envelope in [0, 1]; outlier/microclimate floor `eps` is mixed once by _norm_compat!
        factors = []
        layers_used = []
        if spec["kg_p"]:
            factors.append(0.02 + 0.98 * _kg_match(self.gd, spec["kg_p"], spec["kg_a"]))
            layers_used.append("climate")
        if spec["biomes"] or spec["realms_p"]:
            b_ok = np.isin(self.gd.biome_id, list(spec["biomes"])) if spec["biomes"] else np.ones(len(self.gd.row), dtype=bool)
            b_score = np.where(b_ok, 1.0, 0.14)
            if spec["realms_p"]:
                r_names = self.gd.meta["realms"]
                rp = [i for i, n in enumerate(r_names) if n in spec["realms_p"]]
                ra = [i for i, n in enumerate(r_names) if n in spec["realms_a"]]
                r_score = np.where(np.isin(self.gd.realm_id, rp), 1.0, np.where(np.isin(self.gd.realm_id, ra), 0.28, 0.05))
                b_score = b_score * r_score
            factors.append(b_score)
            layers_used.append("biome")
        if spec["lc_fn"] is not None:
            factors.append(spec["lc_fn"](self.gd.lc))
            layers_used.append("landcover")
        lo_e, hi_e, sig_e = spec["elev"]
        factors.append(_cauchy_band(self.gd.elev_mean, lo_e, hi_e, sig_e, 0.04))
        layers_used.append("relief")
        lo_l, hi_l, sig_l = spec["lat_abs"]
        factors.append(_cauchy_band(np.abs(self.gd.lat), lo_l, hi_l, sig_l, 0.03))

        raw = np.ones(len(self.gd.row), dtype=np.float64)
        for f in factors:
            raw *= f
        return ClueTerm(f"flora:{key}", f"flora {key}", "bioclimate_flora", ",".join(layers_used), _norm_compat(raw, eps), eps, "observed")

    def clue_climate(self, codes_csv: str) -> ClueTerm:
        tokens = [t.strip() for t in codes_csv.split(",") if t.strip()]
        all_kg = set(self.gd.meta["kg_classes"]) - {"none"}
        primary = set()
        for t in tokens:
            if t in all_kg:
                primary.add(t)
            else:
                matches = {k for k in all_kg if k.upper().startswith(t.upper())}
                if not matches:
                    sys.exit(f"Unknown --climate '{t}'; valid Koppen codes: {', '.join(sorted(all_kg))}")
                primary |= matches
        # Neighboring temperature sub-classes get minor transition credit
        eps = 0.08
        raw = _kg_match(self.gd, primary)
        return ClueTerm(f"climate:{','.join(sorted(primary))}", f"climate {','.join(sorted(primary))}", "bioclimate_flora", "climate", _norm_compat(raw, eps), eps, "inferred")

    def clue_phenology(self, cue: str, month: int | None, season_word: str | None) -> ClueTerm:
        c = cue.strip().lower().replace("_", "-")
        if c == "dormant-vines-orchard":
            c_base = "bare-trees"
        elif c in season_mod.CUES:
            c_base = c
        else:
            sys.exit(f"Unknown --phenology '{cue}'; choose from {', '.join([*season_mod.CUES, 'dormant-vines-orchard'])}")
        if month is None and not season_word:
            # Without a capture month/season, phenology only mildly disfavors regions where that phenophase never occurs (e.g., bare-trees in Af)
            if c_base in ("snow", "bare-trees", "autumn-colour"):
                raw = _cauchy_band(np.abs(self.gd.lat) + self.gd.elev_mean / 220.0, 25.0, 88.0, 6.0, 0.20)
                return ClueTerm(f"phenology:{c}", f"phenology {c} (no date)", "phenology_season", "climate,relief", _norm_compat(raw, 0.20), 0.20, "observed")
            return ClueTerm(f"phenology:{c}", f"phenology {c} (uninformative without month)", "phenology_season", "climate", np.ones(len(self.gd.row)), 1.0, "observed")

        months = [month] if month is not None else {
            "winter": [12, 1, 2], "spring": [3, 4, 5], "summer": [6, 7, 8], "autumn": [9, 10, 11], "fall": [9, 10, 11],
        }[season_word.lower()]

        # Exact N/S hemisphere + 6-month symmetric phenology across every cell, with lapse-rate altitude adjustment
        alat = np.abs(self.gd.lat).astype(np.float64)
        # Effective thermal latitude increases ~1 deg per 140 m above 500 m for cold cues (snow, bare-trees, leaf-out)
        elev_shift = np.maximum(0.0, self.gd.elev_mean.astype(np.float64) - 500.0) / 140.0
        eff_alat = alat + (elev_shift if c_base in ("snow", "bare-trees", "leaf-out", "blossom", "autumn-colour") else 0.3 * elev_shift)

        likely_n, poss_n, _ = season_mod.CUES[c_base]
        bor_lik, bor_pos = season_mod.BOREAL[c_base]

        best = np.zeros(len(self.gd.row), dtype=np.float64)
        is_north = self.gd.lat >= 0.0
        for m in months:
            m_south = (m + 5) % 12 + 1
            m_eff = np.where(is_north, m, m_south)

            # Temperate / subtropical score
            sc_temp = np.where(
                np.isin(m_eff, likely_n), 1.0,
                np.where(np.isin(m_eff, poss_n), 0.55, 0.08),
            )
            if c_base == "green-crops":
                med_win = (eff_alat >= 28.0) & (eff_alat < 45.0) & np.isin(m_eff, (11, 12, 1, 2, 3))
                sc_temp = np.where(med_win, np.maximum(sc_temp, 0.75), sc_temp)
            # Dry-grass requires dry summer (not humid monsoon summer)
            if c_base == "dry-grass":
                dry_clim = _kg_match(self.gd, {"Csa", "Csb", "BSk", "BSh", "BWh", "BWk", "Aw"}, {"Cfa", "Cfb"})
                sc_temp = sc_temp * (0.3 + 0.7 * dry_clim)

            # Boreal score (eff_alat >= 55)
            sc_bor = np.where(
                np.isin(m_eff, bor_lik), 1.0,
                np.where(np.isin(m_eff, bor_pos), 0.55, 0.08),
            )
            # Smooth blend across tropical (<23.5: uninformative 0.45 unless high altitude), temperate, boreal
            w_trop = 1.0 / (1.0 + np.exp((eff_alat - 23.5) / 2.5))
            w_bor = 1.0 / (1.0 + np.exp(-(eff_alat - 55.0) / 2.5))
            trop_base = 0.05 if c_base == "snow" else (0.20 if c_base in ("bare-trees", "autumn-colour") else 0.50)
            sc = w_trop * trop_base + (1.0 - w_trop) * ((1.0 - w_bor) * sc_temp + w_bor * sc_bor)
            best = np.maximum(best, sc)

        eps = 0.10
        tag_t = f"m={month}" if month else f"season={season_word}"
        return ClueTerm(f"phenology:{c}@{tag_t}", f"phenology {c} ({tag_t})", "phenology_season", "solar,climate,relief", _norm_compat(best, eps), eps, "inferred")

    def clue_sun(
        self,
        sun_elev: float | None,
        sun_elev_sigma: float,
        sun_az: float | None,
        sun_az_sigma: float,
        utc_iso: str | None,
        month: int | None,
        local_time: str | None,
        utc_offset: str | None,
    ) -> list[ClueTerm]:
        terms: list[ClueTerm] = []
        lat_r = np.radians(self.gd.lat.astype(np.float64))

        # Case A: Exact UTC timestamp known -> exact solar elevation & azimuth at every (lat, lon) on Earth!
        if utc_iso:
            dt = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            dt_utc = dt.astimezone(timezone.utc)
            decl_deg, eqt_min = sun_mod._sun_core(dt_utc)
            decl_r = math.radians(decl_deg)
            mins = dt_utc.hour * 60.0 + dt_utc.minute + dt_utc.second / 60.0
            tst = (mins + eqt_min + 4.0 * self.gd.lon.astype(np.float64)) % 1440.0
            ha_deg = tst / 4.0 - 180.0
            ha_r = np.radians(ha_deg)
            cz = np.clip(np.sin(lat_r) * math.sin(decl_r) + np.cos(lat_r) * math.cos(decl_r) * np.cos(ha_r), -1.0, 1.0)
            zen_r = np.arccos(cz)
            el_deg = 90.0 - np.degrees(zen_r)
            if sun_elev is not None:
                s_el = _cauchy_band(el_deg, sun_elev - 0.5, sun_elev + 0.5, sun_elev_sigma, 0.04)
                terms.append(ClueTerm("sun:elev-utc", f"sun elev {sun_elev:g}±{sun_elev_sigma:g}° @ UTC", "solar_sky", "solar", s_el, 0.04, "computed"))
            if sun_az is not None:
                denom = np.maximum(np.cos(lat_r) * np.sin(zen_r), 1e-9)
                ca = np.clip((np.sin(lat_r) * cz - math.sin(decl_r)) / denom, -1.0, 1.0)
                aco = np.degrees(np.arccos(ca))
                az_deg = np.where(ha_deg > 0, (aco + 180.0) % 360.0, (540.0 - aco) % 360.0)
                adiff = _ang_diff_arr(az_deg, sun_az)
                s_az = _cauchy_band(adiff, 0.0, 1.5, sun_az_sigma, 0.05)
                terms.append(ClueTerm("sun:az-utc", f"sun az {sun_az:g}±{sun_az_sigma:g}° @ UTC", "solar_sky", "solar", s_az, 0.05, "computed"))
            return terms

        # Case B: UTC offset clue (from EXIF OffsetTimeOriginal or clock) -> timezone match
        if utc_offset:
            m = re.match(r"^\s*([+\-−])?(\d{1,2})(?::?(\d{2}))?\s*$", utc_offset)
            if m:
                sgn = -1 if (m.group(1) or "+") in "-−" else 1
                off_q = sgn * (int(m.group(2)) * 4 + int(m.group(3) or 0) // 15)
                # Account for standard OR DST (+4 quarter-hours when tz_dst > 0)
                std_q = self.gd.tz_offset_q.astype(np.int16)
                dst_q = std_q + np.where(self.gd.tz_dst > 0, 4, 0)
                diff_q = np.minimum(np.abs(std_q - off_q), np.abs(dst_q - off_q))
                # Camera clock left on home timezone -> 0.10 floor
                s_tz = _cauchy_band(diff_q.astype(np.float64), 0.0, 0.5, 2.0, 0.10)
                terms.append(ClueTerm(f"tz:{utc_offset}", f"UTC offset {utc_offset}", "solar_sky", "solar", s_tz, 0.10, "inferred"))

        # Case C: Sun elevation and/or azimuth WITHOUT UTC time (with or without month & local_time!)
        if sun_elev is not None or sun_az is not None:
            # Evaluate feasible solar (declination, hour_angle) grid!
            if month is not None:
                # Exact anti-symmetric monthly declination ±3.5 deg within-month spread
                d_center = _sym_declination_deg(float(month))
                decls = np.linspace(max(-23.44, d_center - 3.2), min(23.44, d_center + 3.2), 5)
            else:
                decls = np.linspace(-23.44, 23.44, 13)

            if local_time:
                hm = [float(x) for x in local_time.split(":")[:2]]
                lh = hm[0] + (hm[1] / 60.0 if len(hm) > 1 else 0.0)
                # Political timezones shift solar noon by up to ±1.5 h (Spain solar noon ~14:15 in summer!)
                # Compute cell-specific solar hour angle from cell longitude vs cell timezone meridian!
                tz_lon = self.gd.tz_offset_q.astype(np.float64) * 3.75
                # Include +1h DST possibility when tz_dst > 0
                ha_std = (lh - 12.0) * 15.0 + (self.gd.lon.astype(np.float64) - tz_lon)
                ha_shifts = (-8.0, 0.0, 8.0, -15.0)
            else:
                ha_std = None
                ha_shifts = tuple(np.linspace(-105.0, 105.0, 29))

            best_fit = np.zeros(len(self.gd.row), dtype=np.float64)
            sin_lat = np.sin(lat_r)
            cos_lat = np.cos(lat_r)

            for d_deg in decls:
                dr = math.radians(float(d_deg))
                sin_d, cos_d = math.sin(dr), math.cos(dr)
                if sun_az is None and ha_std is None and sun_elev is not None:
                    # Analytic envelope! Over all hour angles, sun elevation at (lat, decl) spans [min_el, 90 - |lat - decl|]
                    max_el = 90.0 - np.abs(self.gd.lat.astype(np.float64) - d_deg)
                    min_el = np.degrees(np.arcsin(np.clip(sin_lat * sin_d - cos_lat * cos_d, -1.0, 1.0)))
                    # Must be achievable during daytime: sun_elev <= max_el and >= min_el
                    dist = np.where(sun_elev > max_el, sun_elev - max_el, np.where(sun_elev < min_el, min_el - sun_elev, 0.0))
                    fit = 1.0 / (1.0 + (dist / max(sun_elev_sigma, 1.0)) ** 2)
                    best_fit = np.maximum(best_fit, fit)
                    continue

                for sh in ha_shifts:
                    ha_deg = (ha_std + sh) if ha_std is not None else np.full(len(self.gd.row), float(sh))
                    ha_r = np.radians(ha_deg)
                    cz = np.clip(sin_lat * sin_d + cos_lat * cos_d * np.cos(ha_r), -1.0, 1.0)
                    zen_r = np.arccos(cz)
                    el_deg = 90.0 - np.degrees(zen_r)
                    fit = np.where(el_deg > -1.0, 1.0, 0.02)
                    if sun_elev is not None:
                        fit = fit * (1.0 / (1.0 + ((el_deg - sun_elev) / max(sun_elev_sigma, 1.0)) ** 2))
                    if sun_az is not None:
                        denom = np.maximum(cos_lat * np.sin(zen_r), 1e-9)
                        ca = np.clip((sin_lat * cz - sin_d) / denom, -1.0, 1.0)
                        aco = np.degrees(np.arccos(ca))
                        az_deg = np.where(ha_deg > 0, (aco + 180.0) % 360.0, (540.0 - aco) % 360.0)
                        adiff = _ang_diff_arr(az_deg, sun_az)
                        fit = fit * (1.0 / (1.0 + (adiff / max(sun_az_sigma, 2.0)) ** 2))
                    best_fit = np.maximum(best_fit, fit)

            eps = 0.06
            desc = ", ".join(x for x in (
                f"elev={sun_elev:g}°" if sun_elev is not None else "",
                f"az={sun_az:g}°" if sun_az is not None else "",
                f"m={month}" if month else "",
                f"local={local_time}" if local_time else "",
            ) if x)
            terms.append(ClueTerm(f"sun:{desc}", f"sun ({desc})", "solar_sky", "solar", _norm_compat(best_fit, eps), eps, "computed"))
        return terms

    def clue_panel(self, facing_deg: float | None, tilt_deg: float | None) -> ClueTerm:
        """Solar panel / collector tilt & equator-facing bearing -> exact N/S symmetric latitude likelihood."""
        eps = 0.12
        raw = np.ones(len(self.gd.row), dtype=np.float64)
        if facing_deg is not None:
            # Facing south (~180 deg) -> Northern hemisphere; facing north (~0/360 deg) -> Southern hemisphere
            south_ness = math.cos(math.radians(facing_deg - 180.0))  # +1 due south, -1 due north
            # Smooth logistic on south_ness * lat, flat near equator (|lat| < 15)
            raw *= 1.0 / (1.0 + np.exp(-south_ness * self.gd.lat.astype(np.float64) / 7.0))
        if tilt_deg is not None:
            # Optimal fixed tilt ~ 0.87 * |lat| + 3 deg, with ±12 deg roof-pitch tolerance
            opt_lat = max(0.0, (tilt_deg - 2.0) / 0.88)
            raw *= _cauchy_band(np.abs(self.gd.lat), max(0.0, opt_lat - 6.0), opt_lat + 6.0, 11.0, 0.15)
        return ClueTerm(f"panel:{facing_deg},{tilt_deg}", f"solar panel facing={facing_deg} tilt={tilt_deg}", "solar_sky", "solar", _norm_compat(raw, eps), eps, "observed")

    def clue_relief(self, kind: str) -> ClueTerm:
        k = kind.strip().lower()
        if k not in RELIEF_SPECS:
            sys.exit(f"Unknown --relief '{kind}'; choose from {', '.join(RELIEF_SPECS)}")
        r_lo, r_hi, r_sig, t_lo, t_hi, t_sig = RELIEF_SPECS[k]
        eps = 0.08
        s_rel = _cauchy_band(self.gd.elev_relief, r_lo, r_hi, r_sig, 0.08)
        s_tri = _cauchy_band(self.gd.elev_tri, t_lo, t_hi, t_sig, 0.08)
        raw = np.sqrt(s_rel * s_tri)
        if k == "plateau":
            raw *= _cauchy_band(self.gd.elev_mean, 450.0, 5200.0, 200.0, 0.10)
        return ClueTerm(f"relief:{k}", f"terrain relief {k}", "topography_survey", "relief", _norm_compat(raw, eps), eps, "observed")

    def clue_elev_range(self, spec: str) -> ClueTerm:
        lo, hi = (float(x) for x in spec.split(":"))
        eps = 0.07
        raw = _cauchy_band(self.gd.elev_mean, lo, hi, max(120.0, 0.2 * (hi - lo)), eps)
        return ClueTerm(f"elev:{lo:g}:{hi:g}", f"elevation {lo:g}..{hi:g} m", "topography_survey", "relief", _norm_compat(raw, eps), eps, "inferred")

    def clue_coastal(self, max_km: float = 35.0) -> ClueTerm:
        eps = 0.05
        raw = _cauchy_band(self.gd.coast_km, 0.0, max_km, max(15.0, 0.5 * max_km), eps)
        return ClueTerm(f"coastal:<={max_km:g}km", f"coastal (<= {max_km:g} km)", "topography_survey", "relief", _norm_compat(raw, eps), eps, "observed")

    def clue_inland(self, min_km: float = 40.0) -> ClueTerm:
        eps = 0.10
        raw = _cauchy_band(self.gd.coast_km, min_km, 6000.0, 20.0, eps)
        return ClueTerm(f"inland:>={min_km:g}km", f"inland (>= {min_km:g} km)", "topography_survey", "relief", _norm_compat(raw, eps), eps, "inferred")

    def clue_survey(self, survey_path: Path) -> ClueTerm | None:
        """Ingest `measure.py survey` JSON: open far horizon vs enclosed street/mountain horizon."""
        if not survey_path.is_file():
            return None
        try:
            sv = json.loads(survey_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return None
        h_found = bool(sv.get("horizon_found") or sv.get("horizon_row") is not None)
        # Check maximum tabulated or visible ground distance if unobstructed open plain/sea horizon was detected
        src = str(sv.get("horizon_source") or sv.get("method") or "").lower()
        if h_found and ("auto" in src or "horizon-find" in src or sv.get("sea_horizon")):
            # Auto horizon detector succeeded -> open horizon (flat/rolling plain or sea coast!)
            flat_open = _cauchy_band(self.gd.elev_relief, 0.0, 280.0, 180.0, 0.20)
            coast_open = _cauchy_band(self.gd.coast_km, 0.0, 25.0, 20.0, 0.20)
            raw = np.maximum(flat_open, coast_open)
            return ClueTerm("survey:open-horizon", "measure.py survey: open visible horizon", "topography_survey", "relief", _norm_compat(raw, 0.20), 0.20, "computed")
        return None

    def clue_lithology(self, tag: str) -> ClueTerm:
        k = tag.strip().lower().replace("_", "-")
        spec = LITH_SPECS.get(k)
        if isinstance(spec, str):
            k = spec
            spec = LITH_SPECS[k]
        if not spec:
            sys.exit(f"Unknown --lithology '{tag}'; choose from {', '.join(LITH_SPECS)}")
        prim, also, soil_fn = spec
        eps = 0.10
        raw = _lith_match(self.gd, prim, also)
        layers = "lithology"
        if soil_fn is not None:
            raw = 0.70 * raw + 0.30 * soil_fn(self.gd)
            layers = "lithology,soil"
        return ClueTerm(f"lithology:{k}", f"lithology {k}", "lithology_architecture", layers, _norm_compat(raw, eps), eps, "observed")

    def clue_soil(self, tag: str) -> ClueTerm:
        k = tag.strip().lower().replace("_", "-")
        fn = SOIL_SPECS.get(k)
        if isinstance(fn, str):
            k = fn
            fn = SOIL_SPECS[k]
        if not fn:
            sys.exit(f"Unknown --soil-color '{tag}'; choose from {', '.join(SOIL_SPECS)}")
        eps = 0.10
        raw = fn(self.gd)
        return ClueTerm(f"soil:{k}", f"soil/ground {k}", "lithology_architecture", "soil,lithology", _norm_compat(raw, eps), eps, "observed")

    def clue_road_type(self, rtype: str) -> ClueTerm:
        k = rtype.strip().lower().replace("_", "-")
        rmax = self.gd.road_max
        rtot = self.gd.road_total
        eps = 0.08
        if k in ("highway", "motorway", "autovia"):
            raw = np.clip(np.log1p(rmax) / 7.5, 0.0, 1.0) * (0.25 + 0.75 * np.clip(self.gd.road_hwy_frac / 0.20, 0.0, 1.0))
        elif k == "primary":
            raw = np.clip(np.log1p(rmax) / 7.0, 0.0, 1.0) * (0.30 + 0.70 * np.clip((self.gd.road_hwy_frac + self.gd.road_sec_frac) / 0.25, 0.0, 1.0))
        elif k in ("secondary", "rural", "paved"):
            # Rural paved road (like u3.jpg): needs a road present (rmax > 15 m/km2), favors moderate rural/secondary density over hyper-urban core or roadless ice/desert
            has_rd = 1.0 - np.exp(-rmax / 35.0)
            not_megacity = _cauchy_band(self.gd.lc["lc_urban"], 0.0, 0.35, 0.25, 0.25)
            raw = has_rd * not_megacity * (0.4 + 0.6 * np.clip(self.gd.road_sec_frac + self.gd.road_local_frac, 0.0, 1.0))
        elif k == "mountain-road":
            has_rd = 1.0 - np.exp(-np.maximum(rmax, 10.0 * (self.gd.land_frac > 0.1)) / 25.0)
            mtn = _cauchy_band(self.gd.elev_relief, 250.0, 4500.0, 160.0, 0.10)
            raw = has_rd * mtn
        elif k in ("urban-street", "city-street"):
            has_rd = 1.0 - np.exp(-rtot / 80.0)
            urb = np.clip((self.gd.lc["lc_urban"] * 3.0 + self.gd.pop_log) / 1.1, 0.05, 1.0)
            raw = has_rd * urb
        elif k in ("unpaved-track", "dirt"):
            raw = _cauchy_band(rtot, 0.0, 450.0, 350.0, 0.20)
        else:
            sys.exit(f"Unknown --road-type '{rtype}'; choose highway|primary|secondary|rural|paved|mountain-road|urban-street|unpaved-track")
        return ClueTerm(f"road:{k}", f"road type {k}", "road_network", "roads", _norm_compat(raw, eps), eps, "observed")

    def clue_setting(self, setting: str) -> ClueTerm:
        k = setting.strip().lower()
        urb = self.gd.lc["lc_urban"]
        pop = self.gd.pop_log
        rmax = self.gd.road_max
        eps = 0.09
        if k == "urban":
            raw = np.clip(0.6 * np.minimum(1.0, urb / 0.12) + 0.4 * pop, 0.02, 1.0)
        elif k in ("town", "old-town", "village"):
            # Populated settlement with roads, from small historic towns (pop_log ~ 0.15..0.85) to mid-sized cities
            has_rd = 1.0 - np.exp(-np.maximum(rmax, 15.0) / 35.0)
            settled = _cauchy_band(pop, 0.12, 0.92, 0.14, 0.15)
            raw = has_rd * settled
        elif k == "rural":
            not_core = _cauchy_band(urb, 0.0, 0.20, 0.18, 0.20)
            inhab = 1.0 - 0.75 * (self.gd.lc["lc_snow"] > 0.6)
            raw = not_core * inhab
        elif k == "wilderness":
            raw = _cauchy_band(urb, 0.0, 0.01, 0.03, 0.10) * _cauchy_band(self.gd.road_total, 0.0, 40.0, 60.0, 0.15)
        else:
            sys.exit(f"Unknown --setting '{setting}'; choose urban|town|old-town|village|rural|wilderness")
        return ClueTerm(f"setting:{k}", f"setting {k}", "road_network", "roads,landcover", _norm_compat(raw, eps), eps, "observed")

    def clue_source(self, source: str) -> ClueTerm | None:
        k = (source or "").strip().lower()
        if k != "streetview":
            return None
        # Street View capture: favors countries with dense/partial GSV (or Baidu) AND cells with roads, keeping a 0.05 floor for newly added coverage / treks
        gsv_t = self.gd.sv_tier & 0x03
        bd_t = (self.gd.sv_tier >> 2) & 0x01
        sv_cov = np.where(gsv_t == 3, 1.0, np.where((gsv_t == 2) | (bd_t == 1), 0.65, np.where(gsv_t == 1, 0.25, 0.05)))
        rd_cov = 0.20 + 0.80 * (1.0 - np.exp(-np.maximum(self.gd.road_max, 5.0) / 25.0))
        eps = 0.05
        return ClueTerm("source:streetview", "capture source streetview (road + SV coverage)", "road_network", "roads", _norm_compat(sv_cov * rd_cov, eps), eps, "inferred")

    def clue_guardrail(self, kind: str) -> ClueTerm:
        k = kind.strip().lower().replace("_", "-")
        has_rd = 0.25 + 0.75 * (1.0 - np.exp(-self.gd.road_max / 30.0))
        eps = 0.15
        if k in ("metal-w-beam", "w-beam", "european-a-profile", "b-profile"):
            raw = has_rd
        elif k == "wood":
            raw = has_rd * (0.4 + 0.6 * np.clip(self.gd.lc["lc_needle_ev"] + self.gd.lc["lc_broad_dec"] + self.gd.lc["lc_tree_open"], 0.0, 1.0))
        elif k == "stone-parapet":
            raw = has_rd * _cauchy_band(self.gd.elev_relief, 120.0, 4500.0, 150.0, 0.20)
        elif k == "cable":
            nordic_na = self.country_mask({"SE", "NO", "FI", "US", "CA", "AU", "GB"})
            raw = has_rd * np.where(nordic_na, 1.0, 0.35)
        else:
            sys.exit(f"Unknown --guardrail '{kind}'; choose metal-w-beam|wood|stone-parapet|cable")
        return ClueTerm(f"guardrail:{k}", f"guardrail {k}", "poles_guardrails", "roads,patterns", _norm_compat(raw, eps), eps, "observed")

    def clue_pylon(self, kind: str) -> ClueTerm:
        k = kind.strip().lower().replace("_", "-")
        if k == "concrete-holes":
            return self.clue_pattern("pole-holes")
        if k == "concrete-a-frame":
            return self.clue_pattern("pole-a-frame")
        if k == "wood-pole":
            return self.clue_pattern("pole-wood-can-transformer")
        eps = 0.18
        # Lattice distribution/transmission pylons across agricultural/semi-urban corridors (common in ES, FR, IT, CN, TR...)
        electrified = 0.20 + 0.80 * (1.0 - np.exp(-(self.gd.road_max + 200.0 * self.gd.pop_log) / 45.0))
        if k == "lattice":
            lat_c = self.country_mask({"ES", "IT", "FR", "PT", "GR", "TR", "CH", "AT", "DE", "BE", "NL", "GB", "CN", "JP", "KR", "IN", "RU", "UA", "ZA", "AR", "MX"})
            raw = electrified * np.where(lat_c, 1.0, 0.55)
        elif k == "tubular":
            raw = electrified
        else:
            sys.exit(f"Unknown --pylon '{kind}'; choose lattice|tubular|wood-pole|concrete-holes|concrete-a-frame")
        return ClueTerm(f"pylon:{k}", f"utility/power pole {k}", "poles_guardrails", "roads,patterns", _norm_compat(raw, eps), eps, "observed")

    # ---- Board Ingestion ----

    def clues_from_board(self, board_path: Path) -> tuple[list[ClueTerm], list[str]]:
        b = json.loads(board_path.read_text(encoding="utf-8"))
        terms: list[ClueTerm] = []
        notes: list[str] = []

        if b.get("country"):
            has_ver = any(
                c.get("status") in ("read", "computed") and c.get("used")
                for c in (b.get("clues") or {}).values()
            )
            st = "read" if has_ver else "observed"
            terms.append(self.clue_country([b["country"]], status=st, label=f"board country={b['country']} ({st})"))
            notes.append(f"board country={b['country']} ({st})")
        else:
            # Open country candidates with board evidence
            open_cc = []
            for name, c in (b.get("candidates") or {}).items():
                if c.get("level") == "country" and c.get("status") != "excluded":
                    cc = c.get("country") or patterns_mod.country_code(name.split(" (")[0])
                    if cc:
                        open_cc.append((name, cc))
            if open_cc and b.get("evidence"):
                lut = np.ones(len(self.gd.meta["countries"]), dtype=np.float64)
                for name, cc in open_cc:
                    cid = self._cc_to_cid.get(cc)
                    if cid is None:
                        continue
                    lr = 1.0
                    for e in b["evidence"]:
                        if e.get("candidate") == name:
                            lr *= float(e.get("lr", 1.0))
                    lut[cid] = max(1e-3, min(1e3, lr))
                cell_lr = lut[self.gd.country_id]
                mx = float(np.max(cell_lr))
                if mx > 0 and float(np.min(cell_lr)) < mx * 0.999:
                    s = np.maximum(cell_lr / mx, 0.02)
                    terms.append(ClueTerm("board:country-ev", "board country-level evidence", "admin_country", "admin", s, float(np.min(s)), "observed"))
                    notes.append(f"board country evidence across {len(open_cc)} country candidates")

        # Parse individual clues on board.json
        KEYWORD_MAP = [
            (r"\b(olive|olivo|olivar)\b", lambda: self.clue_flora("olive")),
            (r"\b(stone pine|pino pi[ñn]onero|aleppo pine|pino carrasco|mediterranean pine)\b", lambda: self.clue_flora("stone-pine")),
            (r"\b(vineyard|vi[ñn]a|vi[ñn]edo|grapevine)\b", lambda: self.clue_flora("vineyard")),
            (r"\b(young plantation|young orchard|plantaci[óo]n joven|tree guard)\b", lambda: self.clue_flora("orchard-young")),
            (r"\b(paddy|rice field|arrozal)\b", lambda: self.clue_flora("paddy-rice")),
            (r"\b(palm|palmera)\b", lambda: self.clue_flora("palm")),
            (r"\b(eucalyptus|eucalipto)\b", lambda: self.clue_flora("eucalyptus")),
            (r"\b(slate|pizarra|esquisto|schist)\b", lambda: self.clue_lithology("slate")),
            (r"\b(limestone|caliza|karst|dolomite)\b", lambda: self.clue_lithology("limestone")),
            (r"\b(granite|granito)\b", lambda: self.clue_lithology("granite")),
            (r"\b(basalt|basalto|lava|tuff|toba volc[áa]nica)\b", lambda: self.clue_lithology("volcanic")),
            (r"\b(terra rossa)\b", lambda: self.clue_soil("terra-rossa")),
            (r"\b(laterite|laterita)\b", lambda: self.clue_soil("laterite")),
            (r"\b(chernozem|black earth|tierra negra)\b", lambda: self.clue_soil("chernozem")),
            (r"\b(lattice pylon|lattice tower|pilona de celos[íi]a|torre de celos[íi]a)\b", lambda: self.clue_pylon("lattice")),
            (r"\b(guardrail|quitamiedos|bionda)\b", lambda: self.clue_guardrail("metal-w-beam")),
        ]
        seen_ids: set[str] = {t.id for t in terms}

        for kid, cl in (b.get("clues") or {}).items():
            kind = (cl.get("kind") or "").lower()
            txt = cl.get("text") or ""
            st = cl.get("status") or "observed"
            if kind == "pattern" and txt.startswith("pattern "):
                pid = txt.split(":", 1)[0][len("pattern "):].strip()
                if patterns_mod.get_or_none(pid) and f"pattern:{pid}" not in seen_ids:
                    t = self.clue_pattern(pid)
                    terms.append(t)
                    seen_ids.add(t.id)
                    notes.append(f"{kid} -> {t.id}")
                continue
            if kind == "driving-side":
                val = txt.replace("driving-side", "").strip()
                sd = clues_mod._side(val)
                if sd and f"driving-side:{sd}" not in seen_ids:
                    t = self.clue_driving_side(sd, status=st)
                    terms.append(t)
                    seen_ids.add(t.id)
                    notes.append(f"{kid} -> {t.id}")
                continue
            if kind == "measure" and cl.get("file"):
                fp = Path(cl["file"])
                if not fp.is_absolute():
                    fp = board_path.parent / fp
                t = self.clue_survey(fp)
                if t and t.id not in seen_ids:
                    terms.append(t)
                    seen_ids.add(t.id)
                    notes.append(f"{kid} -> {t.id}")
            for rx, builder in KEYWORD_MAP:
                if re.search(rx, txt, flags=re.I):
                    t = builder()
                    if t.id not in seen_ids:
                        terms.append(t)
                        seen_ids.add(t.id)
                        notes.append(f"{kid} ('{txt[:40]}') -> {t.id}")
        return terms, notes

    # ---- Core Bayesian Posterior Inference ----

    def evaluate(
        self,
        terms: list[ClueTerm],
        rho: float = 0.65,
        ablate: set[str] | None = None,
        scope_mask: np.ndarray | None = None,
        compute_sensitivity: bool = True,
    ) -> dict:
        ablate = ablate or set()
        N = len(self.gd.row)
        mask = scope_mask if scope_mask is not None else np.ones(N, dtype=bool)
        if not np.any(mask):
            sys.exit("Scope mask leaves 0 active cells")

        # Base area prior P_0(i)
        p0 = np.where(mask, self.gd.area_km2, 0.0)
        total_area_km2 = float(np.sum(p0))
        world_area_km2 = float(np.sum(self.gd.area_km2))
        p0 = p0 / total_area_km2

        # Filter ablated layers & exact duplicate clue IDs
        active_terms: list[ClueTerm] = []
        seen_ids: set[str] = set()
        ablated_skipped: list[str] = []
        for t in terms:
            t_layers = {x.strip() for x in t.layer.split(",") if x.strip()}
            if t_layers and (t_layers <= ablate or (t_layers & ablate and len(t_layers) == 1)):
                ablated_skipped.append(f"{t.id} (layer {t.layer})")
                continue
            if t.id in seen_ids:
                continue
            seen_ids.add(t.id)
            # Re-normalize peak inside scope_mask so compat in scope peaks at 1.0 (unless universally flat)
            c_scoped = np.where(mask, t.compat, t.eps)
            mx = float(np.max(c_scoped[mask]))
            if mx > 1e-9:
                c_scoped = np.clip(c_scoped / mx, t.eps, 1.0)
            active_terms.append(ClueTerm(t.id, t.label, t.group, t.layer, c_scoped, t.eps, t.status))

        # Compute prior KL information I_k = D_KL(P_k || P_0) for ordering within each correlation group
        term_info: dict[str, float] = {}
        for t in active_terms:
            unnorm = p0 * t.compat
            z_k = float(np.sum(unnorm))
            if z_k > 1e-15:
                pk = unnorm / z_k
                nz = (pk > 1e-18) & (p0 > 1e-18)
                kl = float(np.sum(pk[nz] * np.log(pk[nz] / p0[nz])))
            else:
                kl = 0.0
            term_info[t.id] = max(0.0, kl)

        def _posterior_for(rho_v: float, beta_mult: float = 1.0):
            group_logs: dict[str, np.ndarray] = {}
            term_weights: dict[str, float] = {}
            for grp in CORRELATION_GROUPS:
                g_terms = [t for t in active_terms if t.group == grp]
                if not g_terms:
                    continue
                # Sort by decreasing information I_k (tie-break by id for determinism)
                g_terms.sort(key=lambda t: (-term_info[t.id], t.id))
                acc = np.zeros(N, dtype=np.float64)
                for m_idx, t in enumerate(g_terms):
                    w = (1.0 - rho_v) ** m_idx
                    term_weights[t.id] = w
                    acc += w * np.log(np.maximum(t.compat, 1e-12))
                group_logs[grp] = acc

            if group_logs:
                tot_ell = np.sum(list(group_logs.values()), axis=0)
                s_max = float(np.exp(np.max(tot_ell[mask])))
            else:
                tot_ell = np.zeros(N, dtype=np.float64)
                s_max = 1.0

            if s_max >= COMPAT_TAU:
                beta = 1.0
            else:
                beta = 1.0 / (1.0 + CONFLICT_GAMMA * math.log(COMPAT_TAU / max(s_max, 1e-9)))
            beta_eff = max(0.15, min(1.25, beta * beta_mult))

            log_p = np.where(mask, np.log(np.maximum(p0, 1e-300)) + beta_eff * tot_ell, -1e300)
            m_lp = float(np.max(log_p[mask]))
            un = np.where(mask, np.exp(log_p - m_lp), 0.0)
            post = un / float(np.sum(un))
            return post, group_logs, term_weights, s_max, beta

        post, _group_logs, term_weights, s_max, beta = _posterior_for(rho, 1.0)

        # Pairwise conflict attribution when s_max < COMPAT_TAU
        conflicting_pairs = []
        if s_max < COMPAT_TAU and len(active_terms) >= 2:
            for i in range(len(active_terms)):
                for j in range(i + 1, len(active_terms)):
                    ti, tj = active_terms[i], active_terms[j]
                    pair_max = float(np.max((ti.compat * tj.compat)[mask]))
                    if pair_max < COMPAT_TAU:
                        conflicting_pairs.append({
                            "clue_a": ti.id,
                            "clue_b": tj.id,
                            "joint_peak": round(pair_max, 4),
                        })
            conflicting_pairs.sort(key=lambda d: d["joint_peak"])

        # Sensitivity ensemble for honest [prob_low, prob_high] intervals on region probabilities
        sens_posts = [post]
        if compute_sensitivity and active_terms:
            for r_alt in (0.40, 0.85):
                for b_alt in (0.80, 1.0, 1.15):
                    p_alt, *_ = _posterior_for(r_alt, b_alt)
                    sens_posts.append(p_alt)

        # Credible sets (HPD at 50%, 80%, 95% sorted by posterior density P(i) / area_i)
        density = np.where(mask & (self.gd.area_km2 > 0), post / self.gd.area_km2, -1.0)
        ord_idx = np.argsort(-density)
        cum_prob = np.cumsum(post[ord_idx])
        cum_area = np.cumsum(self.gd.area_km2[ord_idx])

        credible_sets = {}
        hpd80_mask = np.zeros(N, dtype=bool)
        for alpha, key in ((0.50, "hpd_50"), (0.80, "hpd_80"), (0.95, "hpd_95")):
            k_cut = int(np.searchsorted(cum_prob, alpha, side="left"))
            k_cut = min(k_cut + 1, int(np.sum(mask)))
            sel = ord_idx[:k_cut]
            area_a = float(cum_area[k_cut - 1]) if k_cut > 0 else 0.0
            mass_a = float(cum_prob[k_cut - 1]) if k_cut > 0 else 0.0
            credible_sets[key] = {
                "level": alpha,
                "prob_mass": round(mass_a, 4),
                "cells": int(k_cut),
                "area_km2": round(area_a, 1),
                "world_land_fraction": round(area_a / world_area_km2, 5),
                "scope_land_fraction": round(area_a / total_area_km2, 5),
            }
            if key == "hpd_80":
                hpd80_mask[sel] = True

        modes_80 = self._connected_modes(hpd80_mask, post)
        credible_sets["hpd_80_modes"] = modes_80

        return {
            "posterior": post,
            "prior": p0,
            "mask": mask,
            "active_terms": active_terms,
            "term_weights": term_weights,
            "term_info": term_info,
            "ablated_skipped": ablated_skipped,
            "sens_posts": sens_posts,
            "credible_sets": credible_sets,
            "world_area_km2": world_area_km2,
            "scope_area_km2": total_area_km2,
            "conflict": {
                "joint_satisfiability": round(s_max, 4),
                "conflict_detected": bool(s_max < COMPAT_TAU),
                "damping_beta": round(beta, 4),
                "conflicting_pairs": conflicting_pairs[:6],
            },
        }

    def _connected_modes(self, hpd_mask: np.ndarray, post: np.ndarray, max_modes: int = 6) -> list[dict]:
        """Connected spatial components on 1.0-deg macro-grid so multimodal posteriors never collapse to a midpoint."""
        sel = np.nonzero(hpd_mask)[0]
        if len(sel) == 0:
            return []
        # Group into 1.0-deg blocks (row // 4, col // 4) and run 8-connected BFS
        mr = (self.gd.row[sel] // 4).astype(np.int32)
        mc = (self.gd.col[sel] // 4).astype(np.int32)
        nc_macro = self.gd.n_cols // 4
        block_to_cells: dict[tuple[int, int], list[int]] = {}
        for idx, r4, c4 in zip(sel.tolist(), mr.tolist(), mc.tolist()):
            block_to_cells.setdefault((r4, c4), []).append(idx)

        visited: set[tuple[int, int]] = set()
        comps: list[list[int]] = []
        for b0 in block_to_cells:
            if b0 in visited:
                continue
            visited.add(b0)
            stack = [b0]
            cells_c = []
            while stack:
                br, bc = stack.pop()
                cells_c.extend(block_to_cells[(br, bc)])
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nb = (br + dr, (bc + dc) % nc_macro)
                        if nb in block_to_cells and nb not in visited:
                            visited.add(nb)
                            stack.append(nb)
            comps.append(cells_c)

        modes = []
        for cells_c in comps:
            arr_i = np.array(cells_c, dtype=np.int32)
            p_c = post[arr_i]
            mass = float(np.sum(p_c))
            if mass <= 0:
                continue
            w = p_c / mass
            peak_i = int(arr_i[int(np.argmax(p_c / np.maximum(self.gd.area_km2[arr_i], 1e-3)))])
            lats = self.gd.lat[arr_i]
            lons = self.gd.lon[arr_i]
            # Weighted 5th and 95th percentiles within this connected mode
            o_la = np.argsort(lats)
            c_la = np.cumsum(w[o_la])
            la_05 = float(lats[o_la[min(len(lats) - 1, int(np.searchsorted(c_la, 0.05)))]])
            la_95 = float(lats[o_la[min(len(lats) - 1, int(np.searchsorted(c_la, 0.95)))]])

            # Unwrap longitudes around peak_lon to handle antimeridian cleanly
            pk_lon = float(self.gd.lon[peak_i])
            dlon = ((lons - pk_lon + 180.0) % 360.0) - 180.0
            o_lo = np.argsort(dlon)
            c_lo = np.cumsum(w[o_lo])
            lo_05 = ((pk_lon + float(dlon[o_lo[min(len(lons) - 1, int(np.searchsorted(c_lo, 0.05)))]]) + 180.0) % 360.0) - 180.0
            lo_95 = ((pk_lon + float(dlon[o_lo[min(len(lons) - 1, int(np.searchsorted(c_lo, 0.95)))]]) + 180.0) % 360.0) - 180.0

            # Top countries in this mode
            cids, c_weights = self.gd.country_id[arr_i], p_c
            cc_mass: dict[str, float] = {}
            for cid, pw in zip(cids.tolist(), c_weights.tolist()):
                cc = self.gd.meta["countries"][cid] if cid < len(self.gd.meta["countries"]) else ""
                if cc:
                    cc_mass[cc] = cc_mass.get(cc, 0.0) + pw
            top_ccs = [k for k, _ in sorted(cc_mass.items(), key=lambda kv: -kv[1])[:4]]
            modes.append({
                "prob": round(mass, 4),
                "area_km2": round(float(np.sum(self.gd.area_km2[arr_i])), 1),
                "cells": len(arr_i),
                "peak_latlon": [round(float(self.gd.lat[peak_i]), 4), round(pk_lon, 4)],
                "lat_interval_90": [round(la_05, 3), round(la_95, 3)],
                "lon_interval_90": [round(lo_05, 3), round(lo_95, 3)],
                "countries": top_ccs,
            })
        modes.sort(key=lambda m: -m["prob"])
        return modes[:max_modes]

    # ---- Regional Aggregation, Per-Clue Audit & Expected Information Gain ----

    def summarize_regions(self, ev: dict, group_by: str = "admin1", top_n: int = 15) -> list[dict]:
        post = ev["posterior"]
        p0 = ev["prior"]
        sens = ev["sens_posts"]
        beta = ev["conflict"]["damping_beta"]

        if group_by == "country":
            g_ids = self.gd.country_id.astype(np.int32)
            max_id = len(self.gd.meta["countries"])
        elif group_by == "admin1":
            g_ids = self.gd.admin1_id.astype(np.int32)
            max_id = len(self.gd.meta["admin1"])
        elif group_by == "macro1deg":
            nc4 = self.gd.n_cols // 4
            g_ids = ((self.gd.row.astype(np.int32) // 4) * nc4 + (self.gd.col.astype(np.int32) // 4)) + 1
            max_id = (self.gd.n_rows // 4) * nc4 + 1
        else:
            sys.exit(f"Invalid group_by '{group_by}'")

        reg_post = np.bincount(g_ids, weights=post, minlength=max_id)
        reg_p0 = np.bincount(g_ids, weights=p0, minlength=max_id)
        reg_area = np.bincount(g_ids, weights=np.where(ev["mask"], self.gd.area_km2, 0.0), minlength=max_id)
        sens_reg = np.vstack([np.bincount(g_ids, weights=sp, minlength=max_id) for sp in sens])

        valid_ids = np.nonzero((np.arange(max_id) > 0) & (reg_p0 > 0) & (reg_post > 0))[0]
        order = valid_ids[np.argsort(-reg_post[valid_ids])][:top_n]

        out = []
        half = self.gd.grid_deg / 2.0
        for rank, rid in enumerate(order.tolist(), start=1):
            rmask = (g_ids == rid) & ev["mask"]
            r_cells = np.nonzero(rmask)[0]
            if len(r_cells) == 0:
                continue
            pr = float(reg_post[rid])
            pr0 = float(reg_p0[rid])
            p_lo = float(np.min(sens_reg[:, rid]))
            p_hi = float(np.max(sens_reg[:, rid]))
            dens_ratio = pr / max(pr0, 1e-12)
            odds_post = pr / max(1.0 - pr, 1e-9)
            odds_p0 = pr0 / max(1.0 - pr0, 1e-9)
            odds_lr = odds_post / max(odds_p0, 1e-12)

            peak_local = int(r_cells[int(np.argmax(post[r_cells] / np.maximum(self.gd.area_km2[r_cells], 1e-3)))])
            pk_lat = float(self.gd.lat[peak_local])
            pk_lon = float(self.gd.lon[peak_local])

            if group_by == "country":
                cc = self.gd.meta["countries"][rid]
                name = patterns_mod.country_name(cc)
                code = cc
                lats, lons = self.gd.lat[r_cells], self.gd.lon[r_cells]
                bbox = [round(float(np.min(lats) - half), 4), round(float(np.min(lons) - half), 4),
                        round(float(np.max(lats) + half), 4), round(float(np.max(lons) + half), 4)]
            elif group_by == "admin1":
                m = self.gd.meta["admin1"][rid]
                cc = m["country"]
                name = f"{cc} / {m['name']}" if cc else m["name"]
                code = m["code"] or name
                bbox = m.get("bbox")
                if not bbox:
                    lats, lons = self.gd.lat[r_cells], self.gd.lon[r_cells]
                    bbox = [round(float(np.min(lats) - half), 4), round(float(np.min(lons) - half), 4),
                            round(float(np.max(lats) + half), 4), round(float(np.max(lons) + half), 4)]
            else:
                nc4 = self.gd.n_cols // 4
                b_idx = rid - 1
                r4, c4 = b_idx // nc4, b_idx % nc4
                lat_n = 90.0 - r4 * 1.0
                lon_w = -180.0 + c4 * 1.0
                bbox = [round(lat_n - 1.0, 4), round(lon_w, 4), round(lat_n, 4), round(lon_w + 1.0, 4)]
                cc = self.gd.meta["countries"][int(self.gd.country_id[peak_local])]
                name = f"block {lat_n-0.5:+.1f},{lon_w+0.5:+.1f} ({cc or 'sea'})"
                code = f"B_{r4:03d}_{c4:03d}"

            # Per-clue audit contribution on region R: prior-area-weighted effective log-Bayes-factor vs global expectation
            w_r0 = p0[r_cells] / max(pr0, 1e-15)
            contribs = []
            for t in ev["active_terms"]:
                ug = ev["term_weights"].get(t.id, 1.0)
                eff_w = beta * ug
                # Effective likelihood factor of clue t at each cell
                lk_eff = np.power(np.maximum(t.compat, 1e-12), eff_w)
                r_mean = float(np.sum(w_r0 * lk_eff[r_cells]))
                g_mean = float(np.sum(p0 * lk_eff))
                bf = r_mean / max(g_mean, 1e-12)
                contribs.append({
                    "clue": t.id,
                    "group": t.group,
                    "group_weight": round(ug, 3),
                    "bayes_factor": round(bf, 3),
                    "log_bf": round(math.log(max(bf, 1e-9)), 3),
                })
            contribs.sort(key=lambda d: -abs(d["log_bf"]))

            sv_v = int(np.max(self.gd.sv_tier[r_cells]))
            out.append({
                "rank": rank,
                "id": int(rid),
                "code": code,
                "name": name,
                "country": cc,
                "prob": round(pr, 5),
                "cred_interval": [round(p_lo, 5), round(p_hi, 5)],
                "prior_prob": round(pr0, 6),
                "density_ratio": round(dens_ratio, 2),
                "odds_lr": round(odds_lr, 3),
                "area_km2": round(float(reg_area[rid]), 1),
                "cells": int(len(r_cells)),
                "bbox": bbox,
                "peak_latlon": [round(pk_lat, 4), round(pk_lon, 4)],
                "gsv_tier": sv_v & 0x03,
                "baidu_pano": bool((sv_v >> 2) & 0x01),
                "contributions": contribs,
                "_mask": rmask,
            })
        return out

    def top_cells(self, ev: dict, top_n: int = 25) -> list[dict]:
        post = ev["posterior"]
        p0 = ev["prior"]
        dens = np.where(ev["mask"] & (p0 > 0), post / p0, -1.0)
        # Rank cells by posterior probability (or density)
        order = np.argsort(-post)[:top_n]
        half = self.gd.grid_deg / 2.0
        rows = []
        for k, idx in enumerate(order.tolist(), start=1):
            pr = float(post[idx])
            if pr <= 0:
                break
            la = float(self.gd.lat[idx])
            lo = float(self.gd.lon[idx])
            cc = self.gd.meta["countries"][int(self.gd.country_id[idx])]
            a1 = self.gd.meta["admin1"][int(self.gd.admin1_id[idx])]["name"]
            kg = self.gd.meta["kg_classes"][int(self.gd.kg_dom[idx])]
            lith = self.gd.meta["glim_classes"][int(self.gd.lith_dom[idx])]
            rows.append({
                "rank": k,
                "cell_index": int(idx),
                "row": int(self.gd.row[idx]),
                "col": int(self.gd.col[idx]),
                "lat": round(la, 4),
                "lon": round(lo, 4),
                "bbox": [round(la - half, 4), round(lo - half, 4), round(la + half, 4), round(lo + half, 4)],
                "prob": round(pr, 6),
                "density_ratio": round(float(dens[idx]), 2),
                "area_km2": round(float(self.gd.area_km2[idx]), 1),
                "country": cc,
                "admin1": a1,
                "koppen": kg,
                "lithology": lith,
                "elev_m": int(round(float(self.gd.elev_mean[idx]))),
                "relief_m": int(round(float(self.gd.elev_relief[idx]))),
                "road_max_m_km2": int(round(float(self.gd.road_max[idx]))),
                "gsv_tier": int(self.gd.sv_tier[idx] & 0x03),
            })
        return rows

    def expected_information_gain(self, ev: dict, top_regions: list[dict]) -> list[dict]:
        """Compute expected Shannon mutual information (bits) of unobserved tests for separating Region #1 vs Region #2."""
        if len(top_regions) < 2:
            return []
        r1, r2 = top_regions[0], top_regions[1]
        p1, p2 = float(r1["prob"]), float(r2["prob"])
        if p1 + p2 <= 1e-12:
            return []
        q1 = p1 / (p1 + p2)
        q2 = 1.0 - q1
        if q1 <= 1e-9 or q2 <= 1e-9:
            return []
        h0 = -(q1 * math.log2(q1) + q2 * math.log2(q2))

        post = ev["posterior"]
        m1 = r1["_mask"]
        m2 = r2["_mask"]
        w1 = post[m1] / max(float(np.sum(post[m1])), 1e-15)
        w2 = post[m2] / max(float(np.sum(post[m2])), 1e-15)
        idx1 = np.nonzero(m1)[0]
        idx2 = np.nonzero(m2)[0]
        used_ids = {t.id for t in ev["active_terms"]}

        # Candidate observable tests: discrete distribution over outcomes o1..oK in R1 and R2 (with 8% observation noise)
        candidates: list[tuple[str, str, list[str], np.ndarray]] = []

        # 1. Driving side
        if not any(u.startswith("driving-side:") for u in used_ids):
            dmap = self._driving_sides()
            lht = self.country_mask({cc for cc, s in dmap.items() if s == "left"}).astype(np.int32)
            candidates.append(("driving-side", "Check driving side / vehicle traffic hand", ["right-hand", "left-hand"], lht))

        # 2. Relief tier (flat <100m, rolling/hilly 100-400m, mountain >400m)
        if not any(u.startswith("relief:") for u in used_ids):
            rel_cat = np.where(self.gd.elev_relief < 100.0, 0, np.where(self.gd.elev_relief < 400.0, 1, 2))
            candidates.append(("terrain-relief", "Check horizon relief (`terrain.py view` or background slopes)", ["flat (<100m)", "rolling/hilly (100-400m)", "mountain (>400m)"], rel_cat))

        # 3. Coastal proximity (<=30 km vs inland)
        if not any(u.startswith(("coastal:", "inland:")) for u in used_ids):
            c_cat = np.where(self.gd.coast_km <= 30.0, 0, 1)
            candidates.append(("coastal-proximity", "Check maritime/coastal influence, sea horizon or coastal flora", ["coastal (<=30 km)", "inland (>30 km)"], c_cat))

        # 4. Rock / Soil lithology family (carbonate/chalk vs slate/granite vs volcanic vs alluvial/sandstone)
        if not any(u.startswith(("lithology:", "soil:")) for u in used_ids):
            gl = self.gd.meta["glim_classes"]
            c_ids = [i for i, n in enumerate(gl) if n in ("sc", "ev")]
            m_ids = [i for i, n in enumerate(gl) if n in ("mt", "pa", "pi")]
            v_ids = [i for i, n in enumerate(gl) if n in ("vb", "va", "vi", "py")]
            l_cat = np.where(np.isin(self.gd.lith_dom, c_ids), 0,
                             np.where(np.isin(self.gd.lith_dom, m_ids), 1,
                                      np.where(np.isin(self.gd.lith_dom, v_ids), 2, 3)))
            candidates.append(("rock-soil-substrate", "Inspect road cuts, field stones and old stone walls (`patterns.py checklist --category ground|walls`)",
                               ["pale limestone/chalk/terra-rossa", "dark slate/granite", "volcanic basalt/tuff", "alluvial/sandstone"], l_cat))

        # 5. Forest leaf habit (conifer-dominated vs deciduous-dominated vs open crop/scrub)
        con_f = self.gd.lc["lc_needle_ev"] + 0.5 * self.gd.lc["lc_needle_dec"]
        dec_f = self.gd.lc["lc_broad_dec"] + 0.5 * self.gd.lc["lc_needle_dec"]
        br_ev = self.gd.lc["lc_broad_ev"]
        veg_cat = np.where((con_f > 0.12) & (con_f >= dec_f), 0,
                           np.where((dec_f > 0.12) & (dec_f > con_f), 1,
                                    np.where(br_ev > 0.15, 2, 3)))
        candidates.append(("tree-canopy-habit", "Compare tree canopy type on slopes and field borders",
                           ["evergreen conifer/pine", "temperate deciduous", "broadleaf evergreen", "open crop/scrub/steppe"], veg_cat))

        # 6. Hemisphere / Noon sun side (North vs South)
        if not any(u.startswith(("hemisphere:", "panel:", "sun:")) for u in used_ids):
            hemi_cat = np.where(self.gd.lat >= 0.0, 0, 1)
            candidates.append(("sun-panel-hemisphere", "Check solar panel tilt direction or midday shadow bearing (`sun.py panel`)",
                               ["northern hemisphere (panels face south)", "southern hemisphere (panels face north)"], hemi_cat))

        # 7. Elevation band (<300m lowland, 300-800m upland/meseta, >800m highland)
        el_cat = np.where(self.gd.elev_mean < 300.0, 0, np.where(self.gd.elev_mean < 800.0, 1, 2))
        candidates.append(("altitude-band", "Check altitude cues (upland plateau vs coastal lowland)",
                           ["lowland (<300 m)", "upland/plateau (300-800 m)", "highland (>800 m)"], el_cat))

        # 8. Country-separating visual patterns from patterns.json when R1 and R2 are in different countries!
        if r1["country"] and r2["country"] and r1["country"] != r2["country"]:
            cc1, cc2 = r1["country"], r2["country"]
            for pt in patterns_mod.patterns():
                if f"pattern:{pt['id']}" in used_ids:
                    continue
                in1 = cc1 in pt["countries"]
                in2 = cc2 in pt["countries"]
                ag1 = cc1 in pt["against"] or (pt.get("closed") and cc1 not in pt["countries"] + pt["also"])
                ag2 = cc2 in pt["against"] or (pt.get("closed") and cc2 not in pt["countries"] + pt["also"])
                if (in1 and not in2 and (ag2 or cc2 not in pt["also"])) or (in2 and not in1 and (ag1 or cc1 not in pt["also"])):
                    p_mask = self.country_mask(set(pt["countries"])).astype(np.int32)
                    candidates.append((
                        f"pattern:{pt['id']}",
                        f"Look for [{pt['id']}] {pt['name']}: {pt['look_for']}",
                        [f"absent", f"present ({pt['name']})"],
                        p_mask,
                    ))

        results = []
        noise = 0.06  # 6% observation error keeps EIG honest (never claims 1.000 bits from noisy visual features)
        for tid, how, labels, cat_arr in candidates:
            K = len(labels)
            dist1 = np.bincount(cat_arr[idx1], weights=w1, minlength=K).astype(np.float64)
            dist2 = np.bincount(cat_arr[idx2], weights=w2, minlength=K).astype(np.float64)
            dist1 = (1.0 - noise) * (dist1 / max(float(np.sum(dist1)), 1e-12)) + noise / K
            dist2 = (1.0 - noise) * (dist2 / max(float(np.sum(dist2)), 1e-12)) + noise / K

            p_out = q1 * dist1 + q2 * dist2
            cond_h = 0.0
            for k_o in range(K):
                po = float(p_out[k_o])
                if po <= 1e-12:
                    continue
                post1 = float(q1 * dist1[k_o]) / po
                post2 = 1.0 - post1
                hk = 0.0
                if post1 > 1e-12:
                    hk -= post1 * math.log2(post1)
                if post2 > 1e-12:
                    hk -= post2 * math.log2(post2)
                cond_h += po * hk
            eig = max(0.0, h0 - cond_h)
            if eig < 0.015:
                continue
            b1 = int(np.argmax(dist1))
            b2 = int(np.argmax(dist2))
            results.append({
                "test": tid,
                "expected_info_bits": round(eig, 3),
                "pair_entropy_bits": round(h0, 3),
                "how": how,
                "expect_in_top1": f"{r1['name']}: {labels[b1]} ({dist1[b1]:.0%})",
                "expect_in_top2": f"{r2['name']}: {labels[b2]} ({dist2[b2]:.0%})",
            })
        results.sort(key=lambda d: -d["expected_info_bits"])
        # Deduplicate to at most 2 pattern:* tests so physical + road tests both show up
        final, n_pat = [], 0
        for r in results:
            if r["test"].startswith("pattern:"):
                if n_pat >= 2:
                    continue
                n_pat += 1
            final.append(r)
            if len(final) >= 6:
                break
        return final

    # ---- Heatmap Renderer ----

    def render_heatmap(self, ev: dict, top_regions: list[dict], out_path: Path) -> None:
        """Render global (or auto-zoomed regional + global inset) posterior density heatmap with 80% HPD outline."""
        nr, nc = self.gd.n_rows, self.gd.n_cols
        canvas = np.zeros((nr, nc, 3), dtype=np.uint8)
        canvas[:, :] = (14, 22, 36)  # deep ocean

        r_idx = self.gd.row
        c_idx = self.gd.col
        land_vis = self.gd.land_frac > 0.02
        # Base landmass tint (only true terrestrial pixels, no ocean dilation halo)
        canvas[r_idx[land_vis], c_idx[land_vis]] = (42, 48, 58)

        post = ev["posterior"]
        p0 = ev["prior"]
        active_m = ev["mask"] & (post > 0) & (p0 > 0)
        ratio = np.zeros(len(r_idx), dtype=np.float64)
        ratio[active_m] = np.log10(np.maximum(post[active_m] / np.maximum(p0[active_m], 1e-18), 1e-4))
        # Map log10(density_ratio) in [-0.5, max(1.5, p99.5)] to plasma/inferno ramp
        pos_vals = ratio[active_m]
        hi = max(1.2, float(np.percentile(pos_vals, 99.7)) if len(pos_vals) else 1.5)
        lo = -0.3
        t = np.clip((ratio - lo) / max(hi - lo, 1e-6), 0.0, 1.0)

        # Perceptual dark-purple -> crimson -> orange -> bright-yellow colormap
        red = np.clip(np.where(t < 0.45, 45 + t / 0.45 * 175, 220 + (t - 0.45) / 0.55 * 35), 0, 255).astype(np.uint8)
        grn = np.clip(np.where(t < 0.40, 35 * (t / 0.40), np.where(t < 0.78, 35 + (t - 0.40) / 0.38 * 145, 180 + (t - 0.78) / 0.22 * 72)), 0, 255).astype(np.uint8)
        blu = np.clip(np.where(t < 0.35, 55 + t / 0.35 * 75, np.where(t < 0.75, 130 * (1.0 - (t - 0.35) / 0.40), (t - 0.75) / 0.25 * 130)), 0, 255).astype(np.uint8)

        vis = active_m & (t > 0.02)
        canvas[r_idx[vis], c_idx[vis], 0] = red[vis]
        canvas[r_idx[vis], c_idx[vis], 1] = grn[vis]
        canvas[r_idx[vis], c_idx[vis], 2] = blu[vis]

        # Faint country borders from country_id grid
        cid_grid = np.zeros((nr, nc), dtype=np.uint16)
        cid_grid[r_idx, c_idx] = self.gd.country_id
        bdr = (cid_grid != np.roll(cid_grid, 1, axis=1)) | (cid_grid != np.vstack([cid_grid[1:], cid_grid[-1:]]))
        bdr &= cid_grid > 0
        canvas[bdr] = np.clip(canvas[bdr].astype(np.int16) * 0.65 + 45, 0, 255).astype(np.uint8)

        # Draw 80% HPD contour outline in cyan
        dens = np.where(ev["mask"] & (self.gd.area_km2 > 0), post / self.gd.area_km2, -1.0)
        ord_i = np.argsort(-dens)
        k80 = min(len(ord_i), int(np.searchsorted(np.cumsum(post[ord_i]), 0.80)) + 1)
        h80 = np.zeros((nr, nc), dtype=bool)
        h80[r_idx[ord_i[:k80]], c_idx[ord_i[:k80]]] = True
        edge80 = h80 & (
            ~np.roll(h80, 1, axis=1) | ~np.roll(h80, -1, axis=1)
            | ~np.vstack([np.zeros((1, nc), bool), h80[:-1]])
            | ~np.vstack([h80[1:], np.zeros((1, nc), bool)])
        )
        canvas[edge80] = (0, 240, 255)

        # Auto-zoom if 80% HPD fits within a compact window (< 90 deg span) and keep global inset!
        rs80, cs80 = np.nonzero(h80)
        im = Image.fromarray(canvas, mode="RGB")
        if len(rs80) > 0 and (rs80.max() - rs80.min()) < 260 and (cs80.max() - cs80.min()) < 380:
            pad_r, pad_c = 28, 40
            r0 = max(0, int(rs80.min()) - pad_r)
            r1 = min(nr, int(rs80.max()) + pad_r)
            c0 = max(0, int(cs80.min()) - pad_c)
            c1 = min(nc, int(cs80.max()) + pad_c)
            crop = im.crop((c0, r0, c1, r1))
            scale = max(2, min(6, int(1280 / max(c1 - c0, 1))))
            main_im = crop.resize(((c1 - c0) * scale, (r1 - r0) * scale), Image.NEAREST)
            # Paste global thumbnail in bottom-right corner
            gw, gh = 320, 160
            glob_thumb = im.resize((gw, gh), Image.BILINEAR)
            gd_dr = ImageDraw.Draw(glob_thumb)
            gd_dr.rectangle([int(c0 / nc * gw), int(r0 / nr * gh), int(c1 / nc * gw), int(r1 / nr * gh)], outline="cyan", width=2)
            gd_dr.rectangle([0, 0, gw - 1, gh - 1], outline="white", width=1)
            if main_im.width >= gw + 40 and main_im.height >= gh + 50:
                main_im.paste(glob_thumb, (main_im.width - gw - 10, main_im.height - gh - 10))
            draw = ImageDraw.Draw(main_im)
            for reg in top_regions[:5]:
                la, lo = reg["peak_latlon"]
                rr = (90.0 - la) / self.gd.grid_deg - r0
                cc = (lo + 180.0) / self.gd.grid_deg - c0
                px, py = int(cc * scale), int(rr * scale)
                if 0 <= px < main_im.width and 0 <= py < main_im.height:
                    draw.ellipse([px - 6, py - 6, px + 6, py + 6], outline="cyan", width=2)
                    draw.text((px + 8, py - 6), f"#{reg['rank']} {reg['name']} ({reg['prob']:.0%})", fill="white")
            out_im = main_im
        else:
            out_im = im.resize((1440, 720), Image.NEAREST)
            draw = ImageDraw.Draw(out_im)
            for reg in top_regions[:5]:
                la, lo = reg["peak_latlon"]
                px = int((lo + 180.0) / 360.0 * 1440)
                py = int((90.0 - la) / 180.0 * 720)
                draw.ellipse([px - 6, py - 6, px + 6, py + 6], outline="cyan", width=2)
                draw.text((px + 8, py - 6), f"#{reg['rank']} {reg['name']} ({reg['prob']:.0%})", fill="white")

        h80_info = ev["credible_sets"]["hpd_80"]
        hdr = (f"Geographic Prior  |  80% HPD: {h80_info['area_km2']:,.0f} km2 "
               f"({h80_info['world_land_fraction']*100:.2f}% world land)  |  cyan = 80% credible contour")
        draw.rectangle([0, 0, out_im.width, 22], fill=(10, 14, 22))
        draw.text((8, 5), hdr, fill="yellow")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_im.save(out_path)


# ---------------------------------------------------------------- CLI Commands

def build_terms_from_args(eng: PriorEngine, args) -> tuple[list[ClueTerm], np.ndarray | None, list[str]]:
    terms: list[ClueTerm] = []
    notes: list[str] = []
    scope_mask: np.ndarray | None = None

    if getattr(args, "bbox", None):
        s, w, n, e = (float(v) for v in args.bbox.split(","))
        scope_mask = (eng.gd.lat >= s) & (eng.gd.lat <= n) & (eng.gd.lon >= w) & (eng.gd.lon <= e)

    if getattr(args, "board", None):
        b_terms, b_notes = eng.clues_from_board(Path(args.board))
        terms.extend(b_terms)
        notes.extend(b_notes)

    if getattr(args, "country", None):
        ccs = [c.strip().upper() for part in args.country for c in part.split(",") if c.strip()]
        resolved = []
        for c in ccs:
            code = patterns_mod.country_code(c) or (regions_mod.resolve(c) or {}).get("code")
            if not code:
                sys.exit(f"Unknown country '{c}'")
            resolved.append(code.upper())
        if args.restrict_country:
            cm = eng.country_mask(set(resolved))
            scope_mask = cm if scope_mask is None else (scope_mask & cm)
        else:
            terms.append(eng.clue_country(resolved, status=args.country_status))

    if getattr(args, "admin1", None):
        cc0 = None
        if args.country:
            first_c = args.country[0].split(",")[0].strip()
            cc0 = patterns_mod.country_code(first_c) or (regions_mod.resolve(first_c) or {}).get("code")
        for a1 in args.admin1:
            terms.append(eng.clue_admin1([x.strip() for x in a1.split(",") if x.strip()], country=cc0, status="observed"))

    if getattr(args, "continent", None):
        terms.append(eng.clue_continent(args.continent))

    if getattr(args, "hemisphere", None):
        terms.append(eng.clue_hemisphere(args.hemisphere))

    if getattr(args, "driving_side", None):
        terms.append(eng.clue_driving_side(args.driving_side))

    for pid in getattr(args, "pattern", None) or []:
        for sub_id in pid.split(","):
            if sub_id.strip():
                terms.append(eng.clue_pattern(sub_id.strip(), official=bool(args.official)))

    for fl in getattr(args, "flora", None) or []:
        for sub_f in fl.split(","):
            if sub_f.strip():
                terms.append(eng.clue_flora(sub_f.strip()))

    for cl in getattr(args, "climate", None) or []:
        terms.append(eng.clue_climate(cl))

    month = getattr(args, "month", None)
    if getattr(args, "date", None) and month is None:
        month = int(args.date.split("-")[1])

    for ph in getattr(args, "phenology", None) or []:
        for sub_p in ph.split(","):
            if sub_p.strip():
                terms.append(eng.clue_phenology(sub_p.strip(), month, getattr(args, "season", None)))

    terms.extend(eng.clue_sun(
        getattr(args, "sun_elev", None),
        getattr(args, "sun_elev_sigma", 4.0),
        getattr(args, "sun_az", None),
        getattr(args, "sun_az_sigma", 12.0),
        getattr(args, "utc", None),
        month,
        getattr(args, "local_time", None),
        getattr(args, "utc_offset", None),
    ))

    if getattr(args, "panel_facing", None) is not None or getattr(args, "panel_tilt", None) is not None:
        terms.append(eng.clue_panel(args.panel_facing, args.panel_tilt))

    if getattr(args, "relief", None):
        terms.append(eng.clue_relief(args.relief))

    if getattr(args, "elev_range", None):
        terms.append(eng.clue_elev_range(args.elev_range))

    if getattr(args, "coastal", False):
        terms.append(eng.clue_coastal(args.coast_max_km or 35.0))
    elif getattr(args, "coast_max_km", None) is not None:
        terms.append(eng.clue_coastal(args.coast_max_km))

    if getattr(args, "inland_min_km", None) is not None:
        terms.append(eng.clue_inland(args.inland_min_km))

    if getattr(args, "survey", None):
        t_sv = eng.clue_survey(Path(args.survey))
        if t_sv:
            terms.append(t_sv)

    for li in getattr(args, "lithology", None) or []:
        for sub_l in li.split(","):
            if sub_l.strip():
                terms.append(eng.clue_lithology(sub_l.strip()))

    for sc in getattr(args, "soil_color", None) or []:
        for sub_s in sc.split(","):
            if sub_s.strip():
                terms.append(eng.clue_soil(sub_s.strip()))

    if getattr(args, "road_type", None):
        terms.append(eng.clue_road_type(args.road_type))

    if getattr(args, "guardrail", None):
        terms.append(eng.clue_guardrail(args.guardrail))

    if getattr(args, "pylon", None):
        terms.append(eng.clue_pylon(args.pylon))

    if getattr(args, "setting", None):
        terms.append(eng.clue_setting(args.setting))

    if getattr(args, "source", None):
        t_src = eng.clue_source(args.source)
        if t_src:
            terms.append(t_src)

    return terms, scope_mask, notes


def cmd_compute(args) -> dict:
    eng = PriorEngine()
    terms, scope_mask, board_notes = build_terms_from_args(eng, args)
    ablate = {x.strip().lower() for part in (args.ablate or []) for x in part.split(",") if x.strip()}
    bad_ab = ablate - set(ABLATION_LAYERS)
    if bad_ab:
        sys.exit(f"Unknown --ablate layer {sorted(bad_ab)}; choose from {', '.join(ABLATION_LAYERS)}")

    ev = eng.evaluate(terms, rho=args.within_group_corr, ablate=ablate, scope_mask=scope_mask)
    top_countries = eng.summarize_regions(ev, group_by="country", top_n=args.top)
    top_admin1 = eng.summarize_regions(ev, group_by="admin1", top_n=args.top)

    if args.group_by == "auto":
        primary_level = "admin1" if (top_countries and top_countries[0]["prob"] >= 0.35) else "country"
    else:
        primary_level = args.group_by
    primary_regions = top_admin1 if primary_level == "admin1" else (
        top_countries if primary_level == "country" else eng.summarize_regions(ev, group_by="macro1deg", top_n=args.top)
    )

    eig = eng.expected_information_gain(ev, primary_regions)
    cells = eng.top_cells(ev, top_n=min(max(args.top, 25), 100))

    if args.heatmap:
        eng.render_heatmap(ev, primary_regions, Path(args.heatmap))

    def _clean(regs: list[dict]) -> list[dict]:
        return [{k: v for k, v in r.items() if not k.startswith("_")} for r in regs]

    payload = {
        "grid_deg": eng.gd.grid_deg,
        "primary_level": primary_level,
        "within_group_corr": args.within_group_corr,
        "ablated_layers": sorted(ablate),
        "ablated_clues_skipped": ev["ablated_skipped"],
        "board_notes": board_notes,
        "clues_evaluated": [
            {
                "id": t.id,
                "label": t.label,
                "group": t.group,
                "layer": t.layer,
                "status": t.status,
                "group_weight": round(ev["term_weights"].get(t.id, 1.0), 3),
                "prior_kl_nats": round(ev["term_info"].get(t.id, 0.0), 3),
                "floor_eps": round(t.eps, 4),
            }
            for t in ev["active_terms"]
        ],
        "conflict": ev["conflict"],
        "credible_sets": ev["credible_sets"],
        "top_regions": _clean(primary_regions),
        "top_countries": _clean(top_countries[:10]),
        "top_admin1": _clean(top_admin1[: args.top]),
        "top_cells": cells,
        "next_discriminating_clues": eig,
        "heatmap": str(args.heatmap) if args.heatmap else None,
    }

    if args.out:
        op = Path(args.out)
        op.parent.mkdir(parents=True, exist_ok=True)
        cells_npz = op.with_suffix(".cells.npz")
        nz = np.nonzero(ev["posterior"] > 0)[0]
        np.savez_compressed(
            cells_npz,
            cell_index=nz.astype(np.int32),
            prob=ev["posterior"][nz].astype(np.float64),
            prior=ev["prior"][nz].astype(np.float64),
        )
        payload["cells_npz"] = str(cells_npz.name)
        op.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return payload

    cs80 = payload["credible_sets"]["hpd_80"]
    cs95 = payload["credible_sets"]["hpd_95"]
    print(f"Geographic Prior ({len(payload['clues_evaluated'])} clues across {len({c['group'] for c in payload['clues_evaluated']})} correlation groups, rho={args.within_group_corr:g})")
    if board_notes:
        print(f"  Board clues parsed: {', '.join(board_notes[:8])}" + (f" (+{len(board_notes)-8} more)" if len(board_notes) > 8 else ""))
    if ablate:
        print(f"  Ablated layers: {', '.join(sorted(ablate))} (skipped: {', '.join(ev['ablated_skipped']) or 'none'})")
    cf = payload["conflict"]
    if cf["conflict_detected"]:
        pairs_s = "; ".join(f"{p['clue_a']} vs {p['clue_b']} (peak {p['joint_peak']:.2f})" for p in cf["conflicting_pairs"][:3])
        print(f"  CONFLICT WARNING: joint satisfiability {cf['joint_satisfiability']:.3f} < {COMPAT_TAU} -> posterior widened (beta={cf['damping_beta']:.2f}). Pairs: {pairs_s}")
    print(f"  80% HPD credible set: {cs80['area_km2']:,.0f} km² ({cs80['cells']:,} cells, {cs80['world_land_fraction']*100:.2f}% of world land, {len(payload['credible_sets']['hpd_80_modes'])} spatial mode(s))")
    print(f"  95% HPD credible set: {cs95['area_km2']:,.0f} km² ({cs95['cells']:,} cells, {cs95['world_land_fraction']*100:.2f}% of world land)")

    print(f"\nTop {primary_level} regions:")
    print(f"  {'#':>2}  {'region':<30} {'prob':>7} {'[cred interval]':>17} {'lift':>7} {'area km²':>10}  top supporting clues")
    for r in payload["top_regions"][: min(args.top, 12)]:
        lo_p, hi_p = r["cred_interval"]
        sup = ", ".join(f"{c['clue'].split(':')[0]}({c['clue'].split(':',1)[-1][:14]})×{c['bayes_factor']:.2g}"
                        for c in r["contributions"][:3] if c["bayes_factor"] > 1.05)
        print(f"  {r['rank']:>2}  {r['name'][:30]:<30} {r['prob']:>6.1%} [{lo_p:>5.1%}..{hi_p:>5.1%}] {r['density_ratio']:>6.1f}× {r['area_km2']:>10,.0f}  {sup}")

    if eig:
        r1n = payload["top_regions"][0]["name"]
        r2n = payload["top_regions"][1]["name"]
        print(f"\nMost informative next clues to separate #1 ({r1n}) vs #2 ({r2n}):")
        for d in eig[:4]:
            print(f"  +{d['expected_info_bits']:.3f} bits  [{d['test']}] {d['how']}")
            print(f"               #1 {d['expect_in_top1']}  |  #2 {d['expect_in_top2']}")
    if args.out:
        print(f"\n-> {args.out}")
    if args.heatmap:
        print(f"-> {args.heatmap}")
    return payload


def cmd_inspect(args) -> None:
    gd = load_geoprior()
    lat, lon = (float(x) for x in args.latlon.replace(" ", "").split(","))
    r = min(gd.n_rows - 1, max(0, int((90.0 - lat) / gd.grid_deg)))
    c = min(gd.n_cols - 1, max(0, int((lon + 180.0) / gd.grid_deg)))
    hits = np.nonzero((gd.row == r) & (gd.col == c))[0]
    if len(hits) == 0:
        print(json.dumps({"lat": lat, "lon": lon, "row": r, "col": c, "active": False, "note": "open ocean cell"}))
        return
    i = int(hits[0])
    cc = gd.meta["countries"][int(gd.country_id[i])]
    a1 = gd.meta["admin1"][int(gd.admin1_id[i])]
    info = {
        "query": [lat, lon],
        "cell_center": [round(float(gd.lat[i]), 4), round(float(gd.lon[i]), 4)],
        "row_col": [int(r), int(c)],
        "area_km2": round(float(gd.area_km2[i]), 1),
        "land_frac": round(float(gd.land_frac[i]), 3),
        "country": cc,
        "admin1": a1["name"],
        "admin1_code": a1["code"],
        "koppen_primary": gd.meta["kg_classes"][int(gd.kg_dom[i])],
        "koppen_secondary": gd.meta["kg_classes"][int(gd.kg_sec[i])],
        "koppen_sec_frac": round(float(gd.kg_sec_frac[i]), 3),
        "realm": gd.meta["realms"][int(gd.realm_id[i])],
        "biome": gd.meta["biomes"][int(gd.biome_id[i])],
        "elev_mean_m": int(round(float(gd.elev_mean[i]))),
        "elev_relief_m": int(round(float(gd.elev_relief[i]))),
        "elev_tri_m": int(round(float(gd.elev_tri[i]))),
        "coast_km": int(round(float(gd.coast_km[i]))),
        "lithology_primary": gd.meta["glim_classes"][int(gd.lith_dom[i])],
        "lithology_secondary": gd.meta["glim_classes"][int(gd.lith_sec[i])],
        "topsoil": {
            "soc_g_kg": round(float(gd.soil_soc[i]), 1),
            "ph": round(float(gd.soil_ph[i]), 1),
            "clay_pct": int(round(float(gd.soil_clay[i]))),
            "sand_pct": int(round(float(gd.soil_sand[i]))),
            "coarse_frag_pct": int(round(float(gd.soil_cfvo[i]))),
        },
        "roads": {
            "mean_m_km2": int(round(float(gd.road_total[i]))),
            "max_5min_m_km2": int(round(float(gd.road_max[i]))),
            "highway_primary_share": round(float(gd.road_hwy_frac[i]), 2),
            "secondary_share": round(float(gd.road_sec_frac[i]), 2),
            "local_rural_share": round(float(gd.road_local_frac[i]), 2),
        },
        "tz_std_utc_hours": float(gd.tz_offset_q[i]) / 4.0,
        "tz_dst_mode": int(gd.tz_dst[i]),
        "gsv_tier": int(gd.sv_tier[i] & 0x03),
        "baidu_pano": bool((gd.sv_tier[i] >> 2) & 0x01),
        "landcover_fractions": {k: round(float(v[i]), 3) for k, v in gd.lc.items() if float(v[i]) >= 0.01},
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))


def cmd_catalog(_args) -> None:
    print("Supported clue flags & vocabulary:")
    print("  --flora:       " + ", ".join(sorted(FLORA_SPECS)))
    print("  --phenology:   " + ", ".join([*season_mod.CUES, "dormant-vines-orchard"]))
    print("  --relief:      " + ", ".join(RELIEF_SPECS))
    print("  --lithology:   " + ", ".join(sorted(LITH_SPECS)))
    print("  --soil-color:  " + ", ".join(sorted(SOIL_SPECS)))
    print("  --road-type:   highway, primary, secondary, rural, paved, mountain-road, urban-street, unpaved-track")
    print("  --guardrail:   metal-w-beam, wood, stone-parapet, cable")
    print("  --pylon:       lattice, tubular, wood-pole, concrete-holes, concrete-a-frame")
    print("  --setting:     urban, town, old-town, village, rural, wilderness")
    print("  --ablate:      " + ", ".join(ABLATION_LAYERS))
    print("  --pattern:     any of the 123 ids in `patterns.py list`")


def _add_compute_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--board", help="ingest clues and country context from board.json")
    p.add_argument("--survey", help="ingest horizon diagnostics from `measure.py survey` JSON")
    p.add_argument("--country", action="append", help="ISO code or name (comma-separated or repeatable)")
    p.add_argument("--country-status", choices=["inferred", "observed", "read", "computed"], default="observed")
    p.add_argument("--restrict-country", action="store_true", help="restrict the search space strictly to --country")
    p.add_argument("--admin1", action="append", help="state/province/region name or ISO 3166-2 code")
    p.add_argument("--continent", help="europe|asia|americas|north-america|south-america|africa|oceania")
    p.add_argument("--hemisphere", choices=["north", "south", "n", "s"])
    p.add_argument("--bbox", help="restrict scope to s,w,n,e")
    p.add_argument("--driving-side", help="left or right")
    p.add_argument("--pattern", action="append", help="pattern id from patterns.py (repeatable or comma-separated)")
    p.add_argument("--official", action="store_true", help="official/public signage for script patterns")
    p.add_argument("--flora", action="append", help="vegetation/crop form (see `prior.py catalog`)")
    p.add_argument("--climate", action="append", help="Koppen-Geiger class or prefix (e.g. Csa,Csb or Cs)")
    p.add_argument("--month", type=int, choices=range(1, 13), help="capture month 1..12")
    p.add_argument("--date", help="capture date YYYY-MM-DD")
    p.add_argument("--season", choices=["winter", "spring", "summer", "autumn", "fall"])
    p.add_argument("--phenology", action="append", help="seasonal cue (bare-trees, full-leaf, blossom, green-crops, dry-grass, snow…)")
    p.add_argument("--sun-elev", type=float, help="measured sun elevation angle in degrees")
    p.add_argument("--sun-elev-sigma", type=float, default=4.0)
    p.add_argument("--sun-az", type=float, help="measured sun compass azimuth in degrees (0=N, 90=E, 180=S, 270=W)")
    p.add_argument("--sun-az-sigma", type=float, default=12.0)
    p.add_argument("--utc", help="capture UTC timestamp (ISO 8601)")
    p.add_argument("--local-time", help="local capture clock HH:MM")
    p.add_argument("--utc-offset", help="camera UTC offset (+02:00, -05:00)")
    p.add_argument("--panel-facing", type=float, help="compass bearing fixed solar panels face (0..360)")
    p.add_argument("--panel-tilt", type=float, help="tilt angle of fixed solar panels in degrees")
    p.add_argument("--relief", choices=list(RELIEF_SPECS))
    p.add_argument("--elev-range", help="min_m:max_m elevation band")
    p.add_argument("--coastal", action="store_true", help="near marine coast (default <=35 km)")
    p.add_argument("--coast-max-km", type=float)
    p.add_argument("--inland-min-km", type=float)
    p.add_argument("--lithology", action="append", help="rock substrate (limestone, slate, granite, volcanic, sandstone, evaporite)")
    p.add_argument("--soil-color", action="append", help="soil cue (terra-rossa, red-soil, laterite, chernozem, white-chalk, sandy, stony)")
    p.add_argument("--road-type", help="highway|primary|secondary|rural|paved|mountain-road|urban-street|unpaved-track")
    p.add_argument("--guardrail", help="metal-w-beam|wood|stone-parapet|cable")
    p.add_argument("--pylon", help="lattice|tubular|wood-pole|concrete-holes|concrete-a-frame")
    p.add_argument("--setting", help="urban|town|old-town|village|rural|wilderness")
    p.add_argument("--source", choices=["streetview", "phone", "eye", "aerial", "unknown"])
    p.add_argument("--within-group-corr", type=float, default=0.65, help="within-group correlation rho in [0,1] (default 0.65)")
    p.add_argument("--ablate", action="append", help="disable layer(s) for ablation study: " + ",".join(ABLATION_LAYERS))
    p.add_argument("--group-by", choices=["auto", "admin1", "country", "macro1deg"], default="auto")
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--out", help="write full JSON posterior report")
    p.add_argument("--heatmap", help="write posterior heatmap PNG/JPG")
    p.add_argument("--json", action="store_true", help="print JSON to stdout")


def _neg_coords(argv: list[str]) -> list[str]:
    return [" " + a if re.match(r"^-\d[\d.]*([,:-]-?[\d.]+)*$", a) else a for a in argv]


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    cp = sub.add_parser("compute", help="evaluate geographic prior from clues")
    _add_compute_args(cp)

    ins = sub.add_parser("inspect", help="inspect all offline layers at lat,lon")
    ins.add_argument("latlon", help="lat,lon")

    sub.add_parser("catalog", help="list supported clue vocabulary and layers")
    return ap


def main() -> None:
    raw_argv = sys.argv[1:]
    if not raw_argv or raw_argv[0] in ("-h", "--help"):
        build_parser().parse_args(raw_argv)
        return
    if raw_argv[0] not in ("compute", "inspect", "catalog"):
        raw_argv = ["compute", *raw_argv]
    args = build_parser().parse_args(_neg_coords(raw_argv))
    if args.cmd == "inspect":
        cmd_inspect(args)
    elif args.cmd == "catalog":
        cmd_catalog(args)
    else:
        cmd_compute(args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
