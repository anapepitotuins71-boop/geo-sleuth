#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Build the compact offline 0.25-degree global geographic prior dataset (`data/geoprior/`).

Downloads (or reads from `--cache-dir`) open, registration-free scientific datasets:
  1. Climate (Koppen-Geiger 5' 1986-2010 + 0.5 deg ASCII): Rubel et al. (2017) / Kottek et al. (2006), CC BY 4.0
  2. Land cover fractions (GLCNMO v3 15"): Geospatial Information Authority of Japan & Chiba Univ., open attribution
  3. Terrestrial Biomes & Biogeographic Realms (RESOLVE Ecoregions 2017): Dinerstein et al. (2017), CC BY 4.0
  4. Global Elevation, Relief & Roughness (AWS/Mapzen Terrarium z5): SRTM/GMTED2010/ETOPO1, Public Domain
  5. Surface Lithology (GLiM 0.5 deg): Hartmann & Moosdorf (2012), PANGAEA 788537, CC BY 3.0
  6. Topsoil Properties (ISRIC SoilGrids v2.0 5000m): Poggio et al. (2021), CC BY 4.0
  7. Global Road Network Density by Class (GRIP4 5'): Meijer et al. (2018), PBL Netherlands, CC BY 4.0
  8. Countries, Admin-1, Urban Areas, Populated Places, Timezones & Coastline: Natural Earth 1:10m, CC0 1.0

Only Python stdlib, `numpy`, and `pillow` are required. Output size is ~5-8 MB (budget <= 30 MB).

Usage:
  uv run tools/build_geoprior.py [--cache-dir /tmp/geoprior_raw] [--out-dir skills/orbis-terrae/data/geoprior]
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import time
import zipfile
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "orbis-terrae"
DEFAULT_OUT = SKILL / "data" / "geoprior"

N_ROWS = 720    # 0.25 deg latitude: +89.875 down to -89.875
N_COLS = 1440   # 0.25 deg longitude: -179.875 up to +179.875
UA = "Mozilla/5.0 (compatible; OrbisTerraeGeopriorBuilder/1.0)"

UPSTREAM_FILES = {
    "Global_1986-2010_KG_5m.kmz.zip": {
        "url": "http://koeppen-geiger.vu-wien.ac.at/kmz/Global_1986-2010_KG_5m.kmz.zip",
        "license": "CC BY 4.0",
        "citation": "Rubel, F., Brugger, K., Haslinger, K., & Auer, I. (2017). The climate of the European Alps: Shift of very high resolution Koppen-Geiger climate zones 1800-2100. Meteorologische Zeitschrift, 26(2), 115-125.",
    },
    "Koeppen-Geiger-ASCII.txt": {
        "url": "http://koeppen-geiger.vu-wien.ac.at/data/Koeppen-Geiger-ASCII.txt",
        "license": "CC BY 4.0",
        "citation": "Kottek, M., Grieser, J., Beck, C., Rudolf, B., & Rubel, F. (2006). World Map of the Koppen-Geiger climate classification updated. Meteorologische Zeitschrift, 15(3), 259-263.",
    },
    "gm_lc_v3_1_1.zip": {
        "url": "https://raw.githubusercontent.com/globalmaps/gm_lc_v3/master/gm_lc_v3_1_1.zip",
        "license": "Open attribution (GLCNMO v3 © Geospatial Information Authority of Japan, Chiba University and Collaborating Organizations)",
        "citation": "Kobayashi, T., Tateishi, R., Alsaaideh, B., et al. (2017). Production of Global Land Cover Data - GLCNMO2013. Sustainability, 9(8), 1419.",
    },
    "gm_lc_v3_1_2.zip": {
        "url": "https://raw.githubusercontent.com/globalmaps/gm_lc_v3/master/gm_lc_v3_1_2.zip",
        "license": "Open attribution (GLCNMO v3 © Geospatial Information Authority of Japan, Chiba University and Collaborating Organizations)",
        "citation": "Kobayashi et al. (2017) GLCNMO Version 3.",
    },
    "gm_lc_v3_2_1.zip": {
        "url": "https://raw.githubusercontent.com/globalmaps/gm_lc_v3/master/gm_lc_v3_2_1.zip",
        "license": "Open attribution (GLCNMO v3 © Geospatial Information Authority of Japan, Chiba University and Collaborating Organizations)",
        "citation": "Kobayashi et al. (2017) GLCNMO Version 3.",
    },
    "gm_lc_v3_2_2.zip": {
        "url": "https://raw.githubusercontent.com/globalmaps/gm_lc_v3/master/gm_lc_v3_2_2.zip",
        "license": "Open attribution (GLCNMO v3 © Geospatial Information Authority of Japan, Chiba University and Collaborating Organizations)",
        "citation": "Kobayashi et al. (2017) GLCNMO Version 3.",
    },
    "Ecoregions2017.zip": {
        "url": "https://storage.googleapis.com/teow2016/Ecoregions2017.zip",
        "license": "CC BY 4.0",
        "citation": "Dinerstein, E., Olson, D., Joshi, A., et al. (2017). An Ecoregion-Based Approach to Protecting Half the Terrestrial Realm. BioScience, 67(6), 534-545.",
    },
    "glim_0p5.zip": {
        "url": "https://hdl.handle.net/10013/epic.39939.d001",
        "license": "CC BY 3.0",
        "citation": "Hartmann, J., & Moosdorf, N. (2012). Global Lithological Map Database v1.0 (gridded to 0.5 deg spatial resolution). PANGAEA, https://doi.org/10.1594/PANGAEA.788537",
    },
    "soc_0-5cm_mean_5000.tif": {
        "url": "https://files.isric.org/soilgrids/latest/data_aggregated/5000m/soc/soc_0-5cm_mean_5000.tif",
        "license": "CC BY 4.0",
        "citation": "Poggio, L., de Sousa, L. M., Batjes, N. H., et al. (2021). SoilGrids 2.0: producing soil information for the globe with quantified spatial uncertainty. SOIL, 7, 217-240.",
    },
    "phh2o_0-5cm_mean_5000.tif": {
        "url": "https://files.isric.org/soilgrids/latest/data_aggregated/5000m/phh2o/phh2o_0-5cm_mean_5000.tif",
        "license": "CC BY 4.0",
        "citation": "Poggio et al. (2021) ISRIC SoilGrids 2.0.",
    },
    "clay_0-5cm_mean_5000.tif": {
        "url": "https://files.isric.org/soilgrids/latest/data_aggregated/5000m/clay/clay_0-5cm_mean_5000.tif",
        "license": "CC BY 4.0",
        "citation": "Poggio et al. (2021) ISRIC SoilGrids 2.0.",
    },
    "sand_0-5cm_mean_5000.tif": {
        "url": "https://files.isric.org/soilgrids/latest/data_aggregated/5000m/sand/sand_0-5cm_mean_5000.tif",
        "license": "CC BY 4.0",
        "citation": "Poggio et al. (2021) ISRIC SoilGrids 2.0.",
    },
    "cfvo_0-5cm_mean_5000.tif": {
        "url": "https://files.isric.org/soilgrids/latest/data_aggregated/5000m/cfvo/cfvo_0-5cm_mean_5000.tif",
        "license": "CC BY 4.0",
        "citation": "Poggio et al. (2021) ISRIC SoilGrids 2.0.",
    },
    "GRIP4_density_total.zip": {
        "url": "https://dataportaal.pbl.nl/data/GRIP4/GRIP4_density_total.zip",
        "license": "CC BY 4.0",
        "citation": "Meijer, J. R., Huijbregts, M. A. J., Schotten, K. C. G. J., & Schipper, A. M. (2018). Global patterns of current and future road infrastructure. Environmental Research Letters, 13(6), 064006.",
    },
    "GRIP4_density_tp1.zip": {"url": "https://dataportaal.pbl.nl/data/GRIP4/GRIP4_density_tp1.zip", "license": "CC BY 4.0", "citation": "Meijer et al. (2018) GRIP4."},
    "GRIP4_density_tp2.zip": {"url": "https://dataportaal.pbl.nl/data/GRIP4/GRIP4_density_tp2.zip", "license": "CC BY 4.0", "citation": "Meijer et al. (2018) GRIP4."},
    "GRIP4_density_tp3.zip": {"url": "https://dataportaal.pbl.nl/data/GRIP4/GRIP4_density_tp3.zip", "license": "CC BY 4.0", "citation": "Meijer et al. (2018) GRIP4."},
    "GRIP4_density_tp4.zip": {"url": "https://dataportaal.pbl.nl/data/GRIP4/GRIP4_density_tp4.zip", "license": "CC BY 4.0", "citation": "Meijer et al. (2018) GRIP4."},
    "GRIP4_density_tp5.zip": {"url": "https://dataportaal.pbl.nl/data/GRIP4/GRIP4_density_tp5.zip", "license": "CC BY 4.0", "citation": "Meijer et al. (2018) GRIP4."},
    "ne_10m_admin_0_countries.zip": {
        "url": "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip",
        "license": "CC0 1.0 Public Domain",
        "citation": "Natural Earth 1:10m Cultural Vectors (Admin 0 Countries).",
    },
    "ne_10m_admin_1_states_provinces.zip": {
        "url": "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_1_states_provinces.zip",
        "license": "CC0 1.0 Public Domain",
        "citation": "Natural Earth 1:10m Cultural Vectors (Admin 1 States and Provinces).",
    },
    "ne_10m_urban_areas.zip": {
        "url": "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_urban_areas.zip",
        "license": "CC0 1.0 Public Domain",
        "citation": "Natural Earth 1:10m Cultural Vectors (Urban Areas).",
    },
    "ne_10m_populated_places_simple.zip": {
        "url": "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_populated_places_simple.zip",
        "license": "CC0 1.0 Public Domain",
        "citation": "Natural Earth 1:10m Cultural Vectors (Populated Places).",
    },
    "ne_10m_time_zones.zip": {
        "url": "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_time_zones.zip",
        "license": "CC0 1.0 Public Domain",
        "citation": "Natural Earth 1:10m Cultural Vectors (Time Zones).",
    },
    "ne_10m_coastline.zip": {
        "url": "https://naciscdn.org/naturalearth/10m/physical/ne_10m_coastline.zip",
        "license": "CC0 1.0 Public Domain",
        "citation": "Natural Earth 1:10m Physical Vectors (Coastline).",
    },
}

# Exact 31 Koppen-Geiger classes (1..31) and their lossless RGB palette in KG_1986-2010.png
KG_CLASSES = [
    "none",
    "Af", "Am", "As", "Aw",
    "BSh", "BSk", "BWh", "BWk",
    "Cfa", "Cfb", "Cfc", "Csa", "Csb", "Csc", "Cwa", "Cwb", "Cwc",
    "Dfa", "Dfb", "Dfc", "Dfd", "Dsa", "Dsb", "Dsc", "Dsd", "Dwa", "Dwb", "Dwc", "Dwd",
    "EF", "ET",
]
KG_RGB_TO_ID = {
    (150, 0, 0): 1,     # Af
    (245, 0, 0): 2,     # Am
    (255, 90, 90): 3,   # As
    (255, 178, 178): 4, # Aw
    (207, 144, 31): 5,  # BSh
    (204, 165, 74): 6,  # BSk
    (242, 195, 20): 7,  # BWh
    (255, 253, 96): 8,  # BWk
    (30, 136, 12): 9,   # Cfa
    (0, 88, 0): 10,     # Cfb
    (0, 50, 0): 11,     # Cfc
    (136, 236, 0): 12,  # Csa
    (27, 222, 0): 13,   # Csb
    (5, 170, 0): 14,    # Csc
    (178, 188, 0): 15,  # Cwa
    (147, 147, 0): 16,  # Cwb
    (89, 84, 5): 17,    # Cwc
    (85, 2, 82): 18,    # Dfa
    (124, 0, 124): 19,  # Dfb
    (205, 10, 205): 20, # Dfc
    (254, 109, 254): 21,# Dfd
    (114, 100, 114): 22,# Dsa
    (146, 146, 146): 23,# Dsb
    (191, 191, 191): 24,# Dsc
    (227, 227, 227): 25,# Dsd
    (120, 49, 190): 26, # Dwa
    (181, 103, 250): 27,# Dwb
    (199, 153, 250): 28,# Dwc
    (210, 210, 255): 29,# Dwd
    (240, 255, 255): 30,# EF
    (100, 255, 255): 31,# ET
}

GLIM_CLASSES = [
    "none",
    "su", # 1: Unconsolidated sediments
    "vb", # 2: Basic volcanic rocks (basalt)
    "ss", # 3: Siliciclastic sedimentary rocks (sandstone, mudstone)
    "pb", # 4: Basic plutonic rocks (gabbro)
    "sm", # 5: Mixed sedimentary rocks
    "sc", # 6: Carbonate sedimentary rocks (limestone, dolomite, chalk)
    "va", # 7: Acid volcanic rocks (rhyolite, dacite)
    "mt", # 8: Metamorphic rocks (slate, schist, gneiss)
    "pa", # 9: Acid plutonic rocks (granite)
    "vi", # 10: Intermediate volcanic rocks (andesite)
    "wb", # 11: Water bodies
    "py", # 12: Pyroclastics (tuff, ignimbrite)
    "pi", # 13: Intermediate plutonic rocks (diorite)
    "ev", # 14: Evaporites (gypsum, anhydrite, halite)
    "nd", # 15: No data
    "ig", # 16: Ice and glaciers
]

REALMS = [
    "none",
    "Palearctic",
    "Nearctic",
    "Neotropic",
    "Afrotropic",
    "Indomalayan",
    "Australasia",
    "Oceania",
    "Antarctica",
]

BIOMES = [
    "none",
    "Tropical & Subtropical Moist Broadleaf Forests",       # 1
    "Tropical & Subtropical Dry Broadleaf Forests",         # 2
    "Tropical & Subtropical Coniferous Forests",            # 3
    "Temperate Broadleaf & Mixed Forests",                  # 4
    "Temperate Conifer Forests",                            # 5
    "Boreal Forests/Taiga",                                 # 6
    "Tropical & Subtropical Grasslands, Savannas & Shrub",  # 7
    "Temperate Grasslands, Savannas & Shrublands",          # 8
    "Flooded Grasslands & Savannas",                        # 9
    "Montane Grasslands & Shrublands",                      # 10
    "Tundra",                                               # 11
    "Mediterranean Forests, Woodlands & Scrub",             # 12
    "Deserts & Xeric Shrublands",                           # 13
    "Mangroves",                                            # 14
]

# Open country-level Google Street View / Baidu Panorama official coverage tiers
# Source: Wikipedia "Coverage of Google Street View" (CC BY-SA 4.0) + region pack manifests.
# gsv_tier: 3 = dense nationwide road coverage, 2 = broad primary/urban + partial rural,
#           1 = limited/capital/select cities/treks, 0 = virtually no official car coverage.
# Packed into uint8: gsv_tier (bits 0..1) | (baidu_tier << 2)
GSV_DENSE = {
    "AD", "AR", "AT", "AU", "BE", "BG", "BR", "BT", "BW", "CA", "CH", "CL", "CO", "CZ", "DE", "DK",
    "DO", "EC", "EE", "ES", "FI", "FO", "FR", "GB", "GF", "GI", "GP", "GR", "GT", "HK", "HR", "HU",
    "ID", "IE", "IL", "IM", "IS", "IT", "JE", "JP", "KG", "KH", "KR", "LT", "LU", "LV", "MC", "ME",
    "MK", "MN", "MQ", "MT", "MX", "MY", "NL", "NO", "NZ", "PA", "PE", "PH", "PL", "PM", "PR", "PT",
    "RE", "RO", "RS", "RU", "SE", "SG", "SI", "SK", "SM", "SZ", "TH", "TN", "TR", "TW", "UA", "US",
    "UY", "VI", "ZA",
}
GSV_PARTIAL = {
    "AE", "AL", "BA", "BD", "BO", "CR", "CW", "GH", "GL", "GU", "IN", "JO", "KE", "KZ", "LA", "LB",
    "LK", "LS", "MA", "MD", "MP", "NA", "NG", "NP", "OM", "PK", "PS", "PY", "QA", "RW", "SA", "SN",
    "TZ", "UG", "VN",
}
BAIDU_PANO = {"CN", "HK", "MO"}


# ---------------------------------------------------------------- Download / Cache

def ensure_raw_files(cache_dir: Path) -> dict[str, dict]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest = {}

    def fetch_one(item: tuple[str, dict]) -> tuple[str, dict]:
        name, meta = item
        dst = cache_dir / name
        if not (dst.exists() and dst.stat().st_size > 200):
            tmp = dst.with_suffix(dst.suffix + ".part")
            r = subprocess.run(
                ["curl", "-q", "-sSL", "--fail", "--retry", "3", "-m", "300", "-A", UA, "-o", str(tmp), meta["url"]],
                capture_output=True, text=True,
            )
            if r.returncode != 0 or not tmp.exists() or tmp.stat().st_size <= 200:
                tmp.unlink(missing_ok=True)
                raise RuntimeError(f"Failed to fetch {name} from {meta['url']}: {r.stderr.strip()}")
            tmp.replace(dst)
        raw_bytes = dst.read_bytes()
        return name, {
            **meta,
            "bytes": len(raw_bytes),
            "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        }

    with ThreadPoolExecutor(6) as ex:
        for name, rec in ex.map(fetch_one, UPSTREAM_FILES.items()):
            manifest[name] = rec

    tdir = cache_dir / "terrarium_z5"
    tdir.mkdir(exist_ok=True)
    jobs = [(x, y) for x in range(32) for y in range(32)]

    def fetch_tile(xy: tuple[int, int]) -> bool:
        x, y = xy
        p = tdir / f"5_{x}_{y}.png"
        if p.exists() and p.stat().st_size > 100:
            return True
        tmp = p.with_suffix(".part")
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/5/{x}/{y}.png"
        r = subprocess.run(["curl", "-q", "-sSL", "--fail", "--retry", "2", "-m", "30", "-o", str(tmp), url])
        if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 100:
            tmp.replace(p)
            return True
        tmp.unlink(missing_ok=True)
        return False

    with ThreadPoolExecutor(24) as ex:
        ok_tiles = sum(1 for ok in ex.map(fetch_tile, jobs) if ok)
    if ok_tiles != len(jobs):
        raise RuntimeError(f"Terrarium z5 incomplete: {ok_tiles}/{len(jobs)} tiles")
    manifest["terrarium_z5"] = {
        "url": "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/5/{x}/{y}.png",
        "license": "Public Domain / Open Data (Mapzen/AWS Terrain Tiles: SRTM, GMTED2010, ETOPO1)",
        "tiles": len(jobs),
    }
    return manifest


# ---------------------------------------------------------------- Minimal Shapefile (.shp + .dbf) Reader

def read_dbf(data: bytes) -> list[dict[str, str]]:
    nrec, hlen, rlen = struct.unpack("<IHH", data[4:12])
    fields = []
    pos = 32
    while pos < hlen - 1 and data[pos] != 0x0D:
        fname = data[pos : pos + 11].split(b"\x00", 1)[0].decode("ascii", "replace")
        flen = data[pos + 16]
        fields.append((fname, flen))
        pos += 32
    rows = []
    for i in range(nrec):
        off = hlen + i * rlen
        if off >= len(data):
            break
        deleted = data[off] == 0x2A
        off += 1
        rec = {}
        for fname, flen in fields:
            raw = data[off : off + flen].split(b"\x00", 1)[0]
            rec[fname] = raw.decode("utf-8", "replace").strip()
            off += flen
        if not deleted:
            rows.append(rec)
    return rows


def iter_shp_geoms(shp_bytes: bytes):
    """Yield (shape_type, bbox, parts_of_lonlat_lists) for each record in a .shp byte buffer."""
    pos = 100
    n = len(shp_bytes)
    while pos + 8 <= n:
        _rec_num, content_words = struct.unpack(">II", shp_bytes[pos : pos + 8])
        pos += 8
        end = pos + content_words * 2
        if end > n or content_words < 2:
            break
        stype = struct.unpack("<I", shp_bytes[pos : pos + 4])[0]
        if stype == 0:
            yield 0, None, []
        elif stype in (1, 11, 21):  # Point
            x, y = struct.unpack("<2d", shp_bytes[pos + 4 : pos + 20])
            yield 1, (x, y, x, y), [[(x, y)]]
        elif stype in (3, 5, 13, 15, 23, 25):  # PolyLine (3) or Polygon (5)
            xmin, ymin, xmax, ymax, nparts, npts = struct.unpack("<4dII", shp_bytes[pos + 4 : pos + 44])
            p_off = pos + 44
            parts_idx = struct.unpack(f"<{nparts}I", shp_bytes[p_off : p_off + 4 * nparts])
            xy_off = p_off + 4 * nparts
            coords = np.frombuffer(shp_bytes, dtype="<f8", count=2 * npts, offset=xy_off).reshape(npts, 2)
            rings = []
            for k in range(nparts):
                i0 = parts_idx[k]
                i1 = parts_idx[k + 1] if k + 1 < nparts else npts
                rings.append(coords[i0:i1])
            yield (3 if stype in (3, 13, 23) else 5), (xmin, ymin, xmax, ymax), rings
        else:
            yield stype, None, []
        pos = end


def _ring_signed_area(pts: np.ndarray) -> float:
    x, y = pts[:, 0], pts[:, 1]
    return 0.5 * float(np.sum(x[:-1] * y[1:] - x[1:] * y[:-1]))


def _simplify_ring(pts: np.ndarray, min_deg: float = 0.025) -> np.ndarray:
    """Drop consecutive vertices closer than min_deg (sub-pixel at 0.125 deg), keeping ring endpoints."""
    if len(pts) <= 16:
        return pts
    d = np.abs(np.diff(pts[:, 0])) + np.abs(np.diff(pts[:, 1]))
    keep = np.empty(len(pts), dtype=bool)
    keep[0] = True
    keep[-1] = True
    keep[1:-1] = d[:-1] >= min_deg
    out = pts[keep]
    if len(out) > 2500:
        step = max(1, len(out) // 2000)
        out = np.vstack([out[::step], out[-1:]])
    return out


def rasterize_polygons(
    zip_path: Path,
    shp_stem: str,
    value_fn,
    scale: int = 2,
) -> np.ndarray:
    """Rasterize shapefile polygons to (720*scale, 1440*scale) int32 IDs, handling exterior rings and holes."""
    H, W = N_ROWS * scale, N_COLS * scale
    img = Image.new("I", (W, H), 0)
    draw = ImageDraw.Draw(img)
    with zipfile.ZipFile(zip_path) as zf:
        dbf_rows = read_dbf(zf.read(f"{shp_stem}.dbf"))
        shp_bytes = zf.read(f"{shp_stem}.shp")

    kx = W / 360.0
    ky = H / 180.0
    min_deg = 0.25 / (scale * 3.0)
    for rec, (stype, _bb, rings) in zip(dbf_rows, iter_shp_geoms(shp_bytes)):
        if stype != 5 or not rings:
            continue
        val = int(value_fn(rec))
        if val <= 0:
            continue
        exteriors, holes = [], []
        for pts in rings:
            if len(pts) < 3:
                continue
            pts_s = _simplify_ring(pts, min_deg)
            if len(pts_s) < 3:
                continue
            sa = _ring_signed_area(pts_s)
            px = np.empty_like(pts_s, dtype=np.float32)
            px[:, 0] = (pts_s[:, 0] + 180.0) * kx
            px[:, 1] = (90.0 - pts_s[:, 1]) * ky
            flat = px.ravel().tolist()
            if len(flat) >= 6:
                (exteriors if sa <= 0 else holes).append(flat)
        if not exteriors and holes:
            exteriors, holes = holes, []
        for seq in exteriors:
            draw.polygon(seq, fill=val)
        for seq in holes:
            draw.polygon(seq, fill=0)
    arr = np.asarray(img, dtype=np.int32)
    if scale == 1:
        return arr
    blocks = arr.reshape(N_ROWS, scale, N_COLS, scale).transpose(0, 2, 1, 3).reshape(N_ROWS, N_COLS, scale * scale)
    out = blocks[:, :, 0].copy()
    for s in range(1, scale * scale):
        cand = blocks[:, :, s]
        out = np.where(out > 0, out, cand)
    return out


def dilate_nonzero(grid: np.ndarray, steps: int = 2) -> np.ndarray:
    """Fill coastal 0-cells within `steps` 0.25-deg cells from nearest non-zero neighbor (wrapping longitude)."""
    out = grid.copy()
    for _ in range(steps):
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            shifted = np.roll(out, shift=dc, axis=1)
            if dr == -1:
                nb = np.vstack([shifted[1:, :], np.zeros((1, N_COLS), dtype=out.dtype)])
            elif dr == 1:
                nb = np.vstack([np.zeros((1, N_COLS), dtype=out.dtype), shifted[:-1, :]])
            else:
                nb = shifted
            out = np.where(out > 0, out, nb)
    return out


# ---------------------------------------------------------------- Layer Builders

def build_glcnmo(cache_dir: Path) -> dict[str, np.ndarray]:
    """Aggregate 4 GLCNMO v3 15-arcsec tiles (86400 x 172800) into 0.25-deg fractional covers (uint8 0..255)."""
    print("  [1/7] Aggregating GLCNMO v3 15-arcsecond land cover (1.49B pixels)...", flush=True)
    t0 = time.time()
    counts = np.zeros((21, N_ROWS, N_COLS), dtype=np.uint16)
    quads = [
        ("1_1", 0, 0),
        ("1_2", 0, 720),
        ("2_1", 360, 0),
        ("2_2", 360, 720),
    ]
    for tag, r_off, c_off in quads:
        with zipfile.ZipFile(cache_dir / f"gm_lc_v3_{tag}.zip") as zf:
            with zf.open(f"gm_lc_v3_{tag}.tif") as f:
                im = Image.open(f)
                # Process in strips of 30 output rows = 1800 input rows
                for rb in range(0, 360, 30):
                    y0 = rb * 60
                    strip = np.asarray(im.crop((0, y0, 43200, y0 + 1800)), dtype=np.uint8)
                    # Map nodata (>20 or 0) to 20 (water/nodata)
                    strip = np.where((strip >= 1) & (strip <= 20), strip, 20)
                    blocks = strip.reshape(30, 60, 720, 60).transpose(0, 2, 1, 3).reshape(30, 720, 3600)
                    for code in range(1, 21):
                        counts[code, r_off + rb : r_off + rb + 30, c_off : c_off + 720] = np.sum(blocks == code, axis=2, dtype=np.uint16)

    def to_u8(c_sum: np.ndarray, denom: np.ndarray) -> np.ndarray:
        return np.clip(np.rint(255.0 * c_sum / np.maximum(denom, 1.0)), 0, 255).astype(np.uint8)

    total = np.full((N_ROWS, N_COLS), 3600.0, dtype=np.float32)
    land_px = (3600 - counts[20]).astype(np.float32)
    land_frac = to_u8(land_px, total)
    # Express terrestrial land-cover fractions as share of LAND area inside each cell (so coastal islands keep 100% vegetation sum!)
    out = {
        "land_frac": land_frac,
        "lc_broad_ev": to_u8(counts[1], land_px),
        "lc_broad_dec": to_u8(counts[2], land_px),
        "lc_needle_ev": to_u8(counts[3], land_px),
        "lc_needle_dec": to_u8(counts[4] + counts[5], land_px),
        "lc_tree_open": to_u8(counts[6], land_px),
        "lc_shrub": to_u8(counts[7], land_px),
        "lc_herb": to_u8(counts[8] + counts[9], land_px),
        "lc_sparse": to_u8(counts[10], land_px),
        "lc_crop": to_u8(counts[11], land_px),
        "lc_paddy": to_u8(counts[12], land_px),
        "lc_crop_mosaic": to_u8(counts[13], land_px),
        "lc_mangrove": to_u8(counts[14], land_px),
        "lc_wetland": to_u8(counts[15], land_px),
        "lc_bare_rock": to_u8(counts[16], land_px),
        "lc_bare_sand": to_u8(counts[17], land_px),
        "lc_urban": to_u8(counts[18], land_px),
        "lc_snow": to_u8(counts[19], land_px),
    }
    print(f"        done in {time.time() - t0:.1f}s", flush=True)
    return out


def build_koppen(cache_dir: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Extract primary & secondary Koppen-Geiger climate classes from 5-arcmin (6480 x 12960) Rubel et al. grid."""
    print("  [2/7] Aggregating 5-arcminute Koppen-Geiger climate zones...", flush=True)
    t0 = time.time()
    with zipfile.ZipFile(cache_dir / "Global_1986-2010_KG_5m.kmz.zip") as zf:
        kmz_bytes = zf.read("Global_1986-2010_KG_5m.kmz")
    with zipfile.ZipFile(io.BytesIO(kmz_bytes)) as kmz:
        rgba = np.asarray(Image.open(io.BytesIO(kmz.read("KG_1986-2010.png"))).convert("RGBA"), dtype=np.uint32)

    packed = (rgba[..., 0] << 16) | (rgba[..., 1] << 8) | rgba[..., 2]
    alpha = rgba[..., 3]
    cls_grid = np.zeros(packed.shape, dtype=np.uint8)
    for (r, g, b), cid in KG_RGB_TO_ID.items():
        code24 = (r << 16) | (g << 8) | b
        cls_grid[(packed == code24) & (alpha == 255)] = cid

    # Each 0.25-deg cell has 9 x 9 = 81 subpixels
    blocks = cls_grid.reshape(N_ROWS, 9, N_COLS, 9).transpose(0, 2, 1, 3).reshape(N_ROWS, N_COLS, 81)
    hist = np.zeros((32, N_ROWS, N_COLS), dtype=np.uint16)
    for cid in range(1, 32):
        hist[cid] = np.sum(blocks == cid, axis=2, dtype=np.uint16)

    # Also fold in 4-neighbor climate awareness (weight 9 vs 81 own) so sharp 0.25-deg borders record the adjacent zone in kg_sec
    hist_nb = hist.astype(np.float32) * 1.0
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        sh = np.roll(hist, shift=dc, axis=2).astype(np.float32)
        if dr == -1:
            sh = np.concatenate([sh[:, 1:, :], np.zeros((32, 1, N_COLS), dtype=np.float32)], axis=1)
        elif dr == 1:
            sh = np.concatenate([np.zeros((32, 1, N_COLS), dtype=np.float32), sh[:, :-1, :]], axis=1)
        hist_nb += 0.12 * sh

    order = np.argsort(hist_nb[1:], axis=0)  # ascending, 0..30 -> class 1..31
    top1_idx = order[-1] + 1
    top2_idx = order[-2] + 1
    top1_val = np.take_along_axis(hist_nb, top1_idx[None, ...], axis=0)[0]
    top2_val = np.take_along_axis(hist_nb, top2_idx[None, ...], axis=0)[0]
    tot_val = np.sum(hist_nb[1:], axis=0)

    kg_dom = np.where(tot_val > 0, top1_idx, 0).astype(np.uint8)
    kg_sec = np.where(top2_val > 0, top2_idx, 0).astype(np.uint8)
    kg_sec_frac = np.where(tot_val > 0, np.clip(np.rint(255.0 * top2_val / np.maximum(tot_val, 1e-6)), 0, 255), 0).astype(np.uint8)

    # Backfill small islands from Kottek 0.5-deg ASCII + 2-cell coastal dilation
    cls_name_to_id = {n: i for i, n in enumerate(KG_CLASSES)}
    for line in (cache_dir / "Koeppen-Geiger-ASCII.txt").read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
        parts = line.split()
        if len(parts) != 3:
            continue
        lat, lon, cname = float(parts[0]), float(parts[1]), parts[2]
        cid = cls_name_to_id.get(cname, 0)
        if not cid:
            continue
        r0 = int((90.0 - (lat + 0.25)) / 0.25)
        c0 = int(((lon - 0.25) + 180.0) / 0.25)
        for dr in (0, 1):
            for dc in (0, 1):
                rr, cc = r0 + dr, c0 + dc
                if 0 <= rr < N_ROWS and 0 <= cc < N_COLS and kg_dom[rr, cc] == 0:
                    kg_dom[rr, cc] = cid
    kg_dom = dilate_nonzero(kg_dom, steps=2)
    print(f"        done in {time.time() - t0:.1f}s", flush=True)
    return kg_dom, kg_sec, kg_sec_frac


def build_terrarium_dem(cache_dir: Path, land_frac: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Assemble global z5 Terrarium DEM (8192 x 8192) and compute mean elevation, p95-p05 relief and TRI per 0.25-deg cell."""
    print("  [3/7] Building global DEM relief & TRI from 1,024 Terrarium z5 tiles...", flush=True)
    t0 = time.time()
    tdir = cache_dir / "terrarium_z5"
    N_PX = 32 * 256  # 8192
    dem = np.zeros((N_PX, N_PX), dtype=np.float32)
    for tx in range(32):
        for ty in range(32):
            rgb = np.asarray(Image.open(tdir / f"5_{tx}_{ty}.png").convert("RGB"), dtype=np.float32)
            elev = (rgb[..., 0] * 256.0 + rgb[..., 1] + rgb[..., 2] / 256.0) - 32768.0
            dem[ty * 256 : (ty + 1) * 256, tx * 256 : (tx + 1) * 256] = elev

    # Pixel-level Terrain Ruggedness Index (mean abs difference to E and S neighbors)
    dx = np.abs(dem - np.roll(dem, -1, axis=1))
    dy = np.abs(dem - np.vstack([dem[1:, :], dem[-1:, :]]))
    tri_px = 0.5 * (dx + dy)

    elev_mean = np.zeros((N_ROWS, N_COLS), dtype=np.int16)
    elev_relief = np.zeros((N_ROWS, N_COLS), dtype=np.uint16)
    elev_tri = np.zeros((N_ROWS, N_COLS), dtype=np.uint16)

    def lat_to_y(lat_deg: float) -> int:
        lat_c = max(-85.0511, min(85.0511, lat_deg))
        s = math.sin(math.radians(lat_c))
        y = (0.5 - math.log((1.0 + s) / (1.0 - s)) / (4.0 * math.pi)) * N_PX
        return max(0, min(N_PX - 1, int(round(y))))

    # Resample horizontally from 8192 to 1440 * 6 = 8640 (6 sub-columns per 0.25-deg cell) for vectorized block reduction
    x_idx = np.clip(np.rint(np.linspace(0, N_PX - 1, N_COLS * 6)).astype(np.int32), 0, N_PX - 1)
    dem_w = dem[:, x_idx]      # (8192, 8640)
    tri_w = tri_px[:, x_idx]   # (8192, 8640)

    for r in range(N_ROWS):
        lat_n = 90.0 - r * 0.25
        lat_s = lat_n - 0.25
        if lat_n <= -85.0:
            elev_mean[r, :] = 2200
            elev_relief[r, :] = 150
            elev_tri[r, :] = 25
            continue
        if lat_s >= 85.0:
            continue
        y0 = max(0, lat_to_y(lat_n) - 1)
        y1 = min(N_PX, max(y0 + 1, lat_to_y(lat_s) + 1))
        h = y1 - y0
        # Shape: (N_COLS, h * 6)
        patches = dem_w[y0:y1, :].reshape(h, N_COLS, 6).transpose(1, 0, 2).reshape(N_COLS, h * 6)
        tpatches = tri_w[y0:y1, :].reshape(h, N_COLS, 6).transpose(1, 0, 2).reshape(N_COLS, h * 6)

        pos = patches > 0.5
        n_pos = np.sum(pos, axis=1)
        has_pos = n_pos > 0
        is_land = land_frac[r] > 15

        # Mean over positive pixels; fallback to clamped patch mean for below-sea-level land basins
        pos_sum = np.sum(np.where(pos, patches, 0.0), axis=1)
        tpos_sum = np.sum(np.where(pos, tpatches, 0.0), axis=1)
        mean_pos = pos_sum / np.maximum(n_pos, 1)
        tmean_pos = tpos_sum / np.maximum(n_pos, 1)

        low_land = np.mean(np.maximum(patches, -450.0), axis=1)
        tlow_land = np.mean(tpatches, axis=1)

        em = np.where(has_pos, mean_pos, np.where(is_land, low_land, 0.0))
        et = np.where(has_pos, tmean_pos, np.where(is_land, tlow_land, 0.0))
        elev_mean[r, :] = np.clip(np.rint(em), -500, 9000).astype(np.int16)
        elev_tri[r, :] = np.clip(np.rint(et), 0, 4000).astype(np.uint16)

        # Vectorized p95 - p05 relief via sorted columns (masked ocean pixels filled with mean_pos so they sit in the middle!)
        fill_v = np.where(has_pos, mean_pos, low_land)[:, None]
        clean = np.where(pos | (~has_pos[:, None] & is_land[:, None]), np.maximum(patches, -450.0), fill_v)
        s_clean = np.sort(clean, axis=1)
        k_lo = max(0, int(0.05 * (h * 6 - 1)))
        k_hi = min(h * 6 - 1, int(math.ceil(0.95 * (h * 6 - 1))))
        rel = np.where(has_pos | is_land, np.maximum(0.0, s_clean[:, k_hi] - s_clean[:, k_lo]), 0.0)
        elev_relief[r, :] = np.clip(np.rint(rel), 0, 8848).astype(np.uint16)

    print(f"        done in {time.time() - t0:.1f}s", flush=True)
    return elev_mean, elev_relief, elev_tri


def build_lith_and_soil(cache_dir: Path) -> dict[str, np.ndarray]:
    """Read GLiM 0.5-deg lithology and reproject ISRIC SoilGrids v2.0 5000m from Interrupted Goode Homolosine."""
    print("  [4/7] Building GLiM lithology & SoilGrids 5km topsoil layers...", flush=True)
    t0 = time.time()
    # 1. GLiM 0.5 deg (360 x 720)
    with zipfile.ZipFile(cache_dir / "glim_0p5.zip") as zf:
        lines = zf.read("glim_wgs84_0point5deg.txt.asc").decode("ascii", "replace").splitlines()[6:]
    glim_05 = np.loadtxt(lines, dtype=np.int16)  # (360, 720)
    glim_05 = np.where((glim_05 >= 1) & (glim_05 <= 16) & (glim_05 != 11) & (glim_05 != 15), glim_05, 0).astype(np.uint8)
    lith_dom = np.repeat(np.repeat(glim_05, 2, axis=0), 2, axis=1)
    lith_dom = dilate_nonzero(lith_dom, steps=2)
    # Secondary lithology in 4-connected 0.25-deg neighborhood
    lith_sec = np.zeros_like(lith_dom)
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0), (0, -2), (0, 2)):
        sh = np.roll(lith_dom, shift=dc, axis=1)
        if dr < 0:
            sh = np.vstack([sh[-dr:, :], np.zeros((-dr, N_COLS), dtype=np.uint8)])
        elif dr > 0:
            sh = np.vstack([np.zeros((dr, N_COLS), dtype=np.uint8), sh[:-dr, :]])
        mask = (lith_sec == 0) & (sh > 0) & (sh != lith_dom)
        lith_sec = np.where(mask, sh, lith_sec)

    # 2. Vectorized Interrupted Goode Homolosine (R_authalic = 6371007.181 m) for all 720 x 1440 cell centers
    R = 6371007.181
    LAT_SPLIT = 0.7109879899933343
    Y_CORR = 0.0528035274542

    lats = 89.875 - 0.25 * np.arange(N_ROWS, dtype=np.float64)
    lons = -179.875 + 0.25 * np.arange(N_COLS, dtype=np.float64)
    lat2d, lon2d = np.meshgrid(lats, lons, indexing="ij")
    phi = np.radians(lat2d)
    lam = np.radians(lon2d)
    lam0_deg = np.where(
        lat2d >= 0.0,
        np.where(lon2d < -40.0, -100.0, 30.0),
        np.where(lon2d < -100.0, -160.0, np.where(lon2d < -20.0, -60.0, np.where(lon2d < 80.0, 20.0, 140.0))),
    )
    lam0 = np.radians(lam0_deg)
    aphi = np.abs(phi)

    # Newton-Raphson for Mollweide auxiliary angle theta
    theta = aphi.copy()
    target = np.pi * np.sin(aphi)
    for _ in range(8):
        theta -= (2.0 * theta + np.sin(2.0 * theta) - target) / (2.0 + 2.0 * np.cos(2.0 * theta) + 1e-12)

    low = aphi <= LAT_SPLIT
    x = np.where(
        low,
        R * ((lam - lam0) * np.cos(phi) + lam0),
        R * ((math.sqrt(8.0) / math.pi) * (lam - lam0) * np.cos(theta) + lam0),
    )
    y_abs = R * (math.sqrt(2.0) * np.sin(theta) - Y_CORR)
    y = np.where(low, R * phi, np.where(phi >= 0.0, y_abs, -y_abs))

    col_igh = np.rint((x - (-19949750.0)) / 5000.0).astype(np.int32)
    row_igh = np.rint((8361000.0 - y) / 5000.0).astype(np.int32)

    def sample_soil(tif_name: str, scale_div: float, max_val: int) -> np.ndarray:
        arr = np.asarray(Image.open(cache_dir / tif_name), dtype=np.int32)
        H_s, W_s = arr.shape
        acc = np.zeros((N_ROWS, N_COLS), dtype=np.float32)
        cnt = np.zeros((N_ROWS, N_COLS), dtype=np.float32)
        # 5x5 neighborhood average around cell center fills urban/river masks cleanly
        for dr in (-2, -1, 0, 1, 2):
            for dc in (-2, -1, 0, 1, 2):
                w = 3.0 if (dr == 0 and dc == 0) else (1.5 if abs(dr) + abs(dc) <= 1 else 0.7)
                rr = np.clip(row_igh + dr, 0, H_s - 1)
                cc = np.clip(col_igh + dc, 0, W_s - 1)
                in_bounds = (row_igh + dr >= 0) & (row_igh + dr < H_s) & (col_igh + dc >= 0) & (col_igh + dc < W_s)
                v = arr[rr, cc]
                valid = in_bounds & (v > -32768) & (v >= 0)
                acc += np.where(valid, v * w, 0.0)
                cnt += np.where(valid, w, 0.0)
        mean_v = np.where(cnt > 0, acc / np.maximum(cnt, 1e-6), 0.0)
        q = np.where(cnt > 0, np.clip(np.rint(mean_v / scale_div), 1, max_val), 0).astype(np.uint8)
        return dilate_nonzero(q, steps=1)

    out = {
        "lith_dom": lith_dom,
        "lith_sec": lith_sec,
        "soil_soc": sample_soil("soc_0-5cm_mean_5000.tif", 4.0, 255),      # 1 unit = 0.4 g/kg SOC
        "soil_ph": sample_soil("phh2o_0-5cm_mean_5000.tif", 1.0, 110),     # pH * 10 (e.g. 75 = pH 7.5)
        "soil_clay": sample_soil("clay_0-5cm_mean_5000.tif", 10.0, 100),   # % clay (0..100)
        "soil_sand": sample_soil("sand_0-5cm_mean_5000.tif", 10.0, 100),   # % sand (0..100)
        "soil_cfvo": sample_soil("cfvo_0-5cm_mean_5000.tif", 10.0, 100),   # % coarse rock fragments (0..100)
    }
    print(f"        done in {time.time() - t0:.1f}s", flush=True)
    return out


def build_grip4_roads(cache_dir: Path) -> dict[str, np.ndarray]:
    """Aggregate GRIP4 5-arcmin (2160 x 4320) road densities by road class into 0.25-deg mean, max and class shares."""
    print("  [5/7] Aggregating GRIP4 5-arcminute road network density (6 classes)...", flush=True)
    t0 = time.time()

    def load_asc(zname: str, member: str) -> np.ndarray:
        with zipfile.ZipFile(cache_dir / zname) as zf:
            raw = zf.read(member).decode("ascii", "replace")
        # Skip 6-line Esri ASCII header; parse 2160 x 4320 floats cleanly with np.fromstring
        nl = 0
        for _ in range(6):
            nl = raw.index("\n", nl) + 1
        arr = np.fromstring(raw[nl:], dtype=np.float32, sep=" ").reshape(2160, 4320)
        return np.maximum(arr, 0.0)

    tot = load_asc("GRIP4_density_total.zip", "grip4_total_dens_m_km2.asc")
    tp1 = load_asc("GRIP4_density_tp1.zip", "grip4_tp1_dens_m_km2.asc")
    tp2 = load_asc("GRIP4_density_tp2.zip", "grip4_tp2_dens_m_km2.asc")
    tp3 = load_asc("GRIP4_density_tp3.zip", "grip4_tp3_dens_m_km2.asc")
    tp4 = load_asc("GRIP4_density_tp4.zip", "grip4_tp4_dens_m_km2.asc")
    tp5 = load_asc("GRIP4_density_tp5.zip", "grip4_tp5_dens_m_km2.asc")

    def blk(a: np.ndarray) -> np.ndarray:
        return a.reshape(N_ROWS, 3, N_COLS, 3).transpose(0, 2, 1, 3).reshape(N_ROWS, N_COLS, 9)

    b_tot = blk(tot)
    road_mean = np.clip(np.rint(np.mean(b_tot, axis=2)), 0, 65535).astype(np.uint16)
    road_max = np.clip(np.rint(np.max(b_tot, axis=2)), 0, 65535).astype(np.uint16)

    s_hwy = np.sum(blk(tp1 + tp2), axis=2)
    s_sec = np.sum(blk(tp3), axis=2)
    s_loc = np.sum(blk(tp4 + tp5), axis=2)
    s_all = np.maximum(s_hwy + s_sec + s_loc, 1e-6)
    has_rd = (s_hwy + s_sec + s_loc) > 1.0

    out = {
        "road_total": road_mean,
        "road_max": road_max,
        "road_hwy_frac": np.where(has_rd, np.clip(np.rint(255.0 * s_hwy / s_all), 0, 255), 0).astype(np.uint8),
        "road_sec_frac": np.where(has_rd, np.clip(np.rint(255.0 * s_sec / s_all), 0, 255), 0).astype(np.uint8),
        "road_local_frac": np.where(has_rd, np.clip(np.rint(255.0 * s_loc / s_all), 0, 255), 0).astype(np.uint8),
    }
    print(f"        done in {time.time() - t0:.1f}s", flush=True)
    return out


def build_vectors(cache_dir: Path, lc_urban: np.ndarray) -> tuple[dict[str, np.ndarray], dict]:
    """Rasterize Natural Earth 1:10m (countries, admin1, urban, populated places, timezones, coastline) & RESOLVE biomes."""
    print("  [6/7] Rasterizing Natural Earth 1:10m & RESOLVE Ecoregions 2017 vectors...", flush=True)
    t0 = time.time()
    sys.path.insert(0, str(SKILL / "scripts"))
    import patterns  # noqa: E402

    # 1. Countries (index 0 = none/ocean; 1..K = ISO alpha-2)
    countries = [""]
    cc_to_id: dict[str, int] = {}

    def get_cc_id(cc: str) -> int:
        cc = cc.upper().strip()
        if not cc or len(cc) != 2 or not cc.isalpha():
            return 0
        if cc not in cc_to_id:
            cc_to_id[cc] = len(countries)
            countries.append(cc)
        return cc_to_id[cc]

    def country_val(rec: dict[str, str]) -> int:
        for fld in ("ISO_A2_EH", "ISO_A2", "WB_A2"):
            v = rec.get(fld, "").strip().upper()
            if len(v) == 2 and v.isalpha():
                return get_cc_id(v)
        for fld in ("ADMIN", "NAME", "SOVEREIGNT"):
            cc = patterns.country_code(rec.get(fld, ""))
            if cc:
                return get_cc_id(cc)
        return 0

    country_grid = rasterize_polygons(cache_dir / "ne_10m_admin_0_countries.zip", "ne_10m_admin_0_countries", country_val, scale=3)

    # 2. Admin-1 states/provinces (~4,596 polygons)
    admin1_meta = [{"code": "", "country": "", "name": "", "alt": "", "bbox": None}]

    def admin1_val(rec: dict[str, str]) -> int:
        cc = rec.get("iso_a2", "").strip().upper()
        if len(cc) != 2 or not cc.isalpha():
            iso2 = rec.get("iso_3166_2", "").strip().upper()
            if "-" in iso2 and len(iso2.split("-")[0]) == 2:
                cc = iso2.split("-")[0]
        get_cc_id(cc)
        idx = len(admin1_meta)
        admin1_meta.append({
            "code": rec.get("iso_3166_2", "") or rec.get("adm1_code", ""),
            "country": cc,
            "name": rec.get("name", "") or rec.get("name_local", ""),
            "alt": "|".join(x for x in (rec.get("name_alt", ""), rec.get("name_local", "")) if x),
        })
        return idx

    admin1_grid = rasterize_polygons(cache_dir / "ne_10m_admin_1_states_provinces.zip", "ne_10m_admin_1_states_provinces", admin1_val, scale=2)
    # Fill country_id from admin1_id where admin1 resolved a coastal/island pixel
    a1_cc = np.array([cc_to_id.get(m["country"], 0) for m in admin1_meta], dtype=np.int32)
    country_grid = np.where(country_grid > 0, country_grid, a1_cc[admin1_grid])
    country_grid = dilate_nonzero(country_grid, steps=2).astype(np.uint16)
    admin1_grid = dilate_nonzero(admin1_grid, steps=1).astype(np.uint16)

    # Compute exact bounding box [s, w, n, e] of each admin1 unit from shapefile geometries
    with zipfile.ZipFile(cache_dir / "ne_10m_admin_1_states_provinces.zip") as zf:
        shp_a1 = zf.read("ne_10m_admin_1_states_provinces.shp")
    for idx, (stype, bb, _) in enumerate(iter_shp_geoms(shp_a1), start=1):
        if idx < len(admin1_meta) and stype == 5 and bb:
            xmin, ymin, xmax, ymax = bb
            admin1_meta[idx]["bbox"] = [round(ymin, 4), round(xmin, 4), round(ymax, 4), round(xmax, 4)]

    # 3. RESOLVE Ecoregions 2017 -> realm_id (0..8) and biome_id (0..14) in ONE single pass!
    realm_lookup = {n.lower(): i for i, n in enumerate(REALMS)}

    def eco_packed_val(rec: dict[str, str]) -> int:
        rl = realm_lookup.get(rec.get("REALM", "").strip().lower(), 0)
        try:
            b = int(round(float(rec.get("BIOME_NUM") or 0)))
            b = b if 1 <= b <= 14 else 0
        except ValueError:
            b = 0
        return (rl << 8) | b

    eco_packed = rasterize_polygons(cache_dir / "Ecoregions2017.zip", "Ecoregions2017", eco_packed_val, scale=2)
    realm_grid = dilate_nonzero((eco_packed >> 8).astype(np.uint8), steps=2)
    biome_grid = dilate_nonzero((eco_packed & 0xFF).astype(np.uint8), steps=2)

    # 4. Time zones -> standard UTC offset in quarter-hours (-48..+56) + DST mode (0=none, 1=north DST, 2=south DST)
    tz_records = [(0, 0)]  # index 0 = fallback solar longitude

    def tz_val(rec: dict[str, str]) -> int:
        try:
            z = float(rec.get("zone") or 0.0)
        except ValueError:
            z = 0.0
        off_q = int(round(z * 4.0))
        dst_mode = 0
        tz_name = rec.get("tz_name1st", "").strip()
        if tz_name:
            try:
                zi = ZoneInfo(tz_name)
                jan = int(datetime(2025, 1, 15, 12, tzinfo=timezone.utc).astimezone(zi).utcoffset().total_seconds() // 900)
                jul = int(datetime(2025, 7, 15, 12, tzinfo=timezone.utc).astimezone(zi).utcoffset().total_seconds() // 900)
                if jul > jan:
                    dst_mode = 1
                    off_q = jan
                elif jan > jul:
                    dst_mode = 2
                    off_q = jul
                else:
                    off_q = jan
            except Exception:  # noqa: BLE001
                pass
        idx = len(tz_records)
        tz_records.append((max(-56, min(56, off_q)), dst_mode))
        return idx

    tz_idx_grid = dilate_nonzero(rasterize_polygons(cache_dir / "ne_10m_time_zones.zip", "ne_10m_time_zones", tz_val, scale=2), steps=2)
    tz_off_arr = np.array([t[0] for t in tz_records], dtype=np.int8)
    tz_dst_arr = np.array([t[1] for t in tz_records], dtype=np.uint8)
    lons = -179.875 + 0.25 * np.arange(N_COLS, dtype=np.float32)
    solar_q = np.rint(lons / 15.0 * 4.0).astype(np.int8)[None, :]
    tz_offset_q = np.where(tz_idx_grid > 0, tz_off_arr[tz_idx_grid], solar_q).astype(np.int8)
    tz_dst = tz_dst_arr[tz_idx_grid]

    # 5. Urban areas + Populated Places -> pop_log (0..255) & reinforce lc_urban
    # Count fraction of 4x4 subpixels inside NE urban polygons
    H4, W4 = N_ROWS * 4, N_COLS * 4
    img_u = Image.new("L", (W4, H4), 0)
    draw_u = ImageDraw.Draw(img_u)
    with zipfile.ZipFile(cache_dir / "ne_10m_urban_areas.zip") as zf:
        for stype, _bb, rings in iter_shp_geoms(zf.read("ne_10m_urban_areas.shp")):
            if stype == 5:
                for pts in rings:
                    if len(pts) >= 3:
                        pts_s = _simplify_ring(pts, 0.015)
                        if len(pts_s) >= 3:
                            px = np.empty_like(pts_s, dtype=np.float32)
                            px[:, 0] = (pts_s[:, 0] + 180.0) * (W4 / 360.0)
                            px[:, 1] = (90.0 - pts_s[:, 1]) * (H4 / 180.0)
                            draw_u.polygon(px.ravel().tolist(), fill=1)
    u_frac = np.asarray(img_u, dtype=np.uint16).reshape(N_ROWS, 4, N_COLS, 4).sum(axis=(1, 3))  # 0..16
    lc_urban_merged = np.maximum(lc_urban, np.clip((u_frac * 255) // 16, 0, 255).astype(np.uint8))

    pop_grid = np.zeros((N_ROWS, N_COLS), dtype=np.float32)
    with zipfile.ZipFile(cache_dir / "ne_10m_populated_places_simple.zip") as zf:
        pop_rows = read_dbf(zf.read("ne_10m_populated_places_simple.dbf"))
    for rec in pop_rows:
        try:
            la = float(rec.get("latitude") or 0.0)
            lo = float(rec.get("longitude") or 0.0)
            pm = max(0.0, float(rec.get("pop_max") or 0.0))
        except ValueError:
            continue
        r = min(N_ROWS - 1, max(0, int((90.0 - la) / 0.25)))
        c = min(N_COLS - 1, max(0, int((lo + 180.0) / 0.25)))
        pop_grid[r, c] += pm
    # Smooth slightly into 1-cell neighbors (suburban spill) + built-up baseline
    pop_sm = pop_grid + 0.2 * (
        np.roll(pop_grid, 1, axis=1) + np.roll(pop_grid, -1, axis=1)
        + np.vstack([np.zeros((1, N_COLS), np.float32), pop_grid[:-1]])
        + np.vstack([pop_grid[1:], np.zeros((1, N_COLS), np.float32)])
    ) + lc_urban_merged.astype(np.float32) * 400.0
    pop_log = np.clip(np.rint(np.log10(1.0 + pop_sm) * 34.0), 0, 255).astype(np.uint8)

    # 6. Coastline geodesic distance (km)
    print("  [7/7] Computing exact spherical distance to Natural Earth 1:10m coastline...", flush=True)
    coast_pts = []
    with zipfile.ZipFile(cache_dir / "ne_10m_coastline.zip") as zf:
        for stype, _bb, rings in iter_shp_geoms(zf.read("ne_10m_coastline.shp")):
            if stype == 3:
                for pts in rings:
                    # Subsample to ~0.12 deg spacing (~12-15k global points -> exact within ~5 km, fast vectorized 3D dot product)
                    if len(pts) <= 2:
                        coast_pts.append(pts)
                    else:
                        diffs = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
                        cum = np.concatenate([[0.0], np.cumsum(diffs)])
                        n_keep = max(2, int(cum[-1] / 0.12) + 1)
                        targets = np.linspace(0.0, cum[-1], n_keep)
                        idx = np.searchsorted(cum, targets)
                        coast_pts.append(pts[np.clip(idx, 0, len(pts) - 1)])
    c_ll = np.vstack(coast_pts)
    # Deduplicate to one representative vertex per 0.20-deg bin (~9,000 points globally -> ~5 km accuracy in <0.5s!)
    c_bins = (np.rint((c_ll[:, 1] + 90.0) / 0.20).astype(np.int32) * 4000) + np.rint((c_ll[:, 0] + 180.0) / 0.20).astype(np.int32)
    _, uniq_idx = np.unique(c_bins, return_index=True)
    c_ll = c_ll[uniq_idx]
    c_lat = np.radians(c_ll[:, 1]).astype(np.float32)
    c_lon = np.radians(c_ll[:, 0]).astype(np.float32)
    c_xyz = np.column_stack((np.cos(c_lat) * np.cos(c_lon), np.cos(c_lat) * np.sin(c_lon), np.sin(c_lat)))  # (M, 3)

    lats_r = np.radians(89.875 - 0.25 * np.arange(N_ROWS, dtype=np.float32))
    lons_r = np.radians(-179.875 + 0.25 * np.arange(N_COLS, dtype=np.float32))
    coast_km = np.zeros((N_ROWS, N_COLS), dtype=np.uint16)
    # Process 30 latitude rows at a time: (30*1440, 3) @ (3, M) in float32 BLAS!
    c_xyz_T = c_xyz.T
    for r0 in range(0, N_ROWS, 30):
        la2, lo2 = np.meshgrid(lats_r[r0 : r0 + 30], lons_r, indexing="ij")
        q_xyz = np.column_stack((
            (np.cos(la2) * np.cos(lo2)).ravel(),
            (np.cos(la2) * np.sin(lo2)).ravel(),
            np.sin(la2).ravel(),
        ))
        max_dot = np.max(q_xyz @ c_xyz_T, axis=1)
        ang = np.arccos(np.clip(max_dot, -1.0, 1.0))
        km = np.clip(np.rint(6371.0 * ang), 0, 5000).astype(np.uint16)
        coast_km[r0 : r0 + 30, :] = km.reshape(-1, N_COLS)

    # 7. Street-view open coverage tier from country_id
    sv_lut = np.zeros(len(countries), dtype=np.uint8)
    for i, cc in enumerate(countries):
        if not cc:
            continue
        gsv = 3 if cc in GSV_DENSE else (2 if cc in GSV_PARTIAL else 0)
        bd = 1 if cc in BAIDU_PANO else 0
        sv_lut[i] = gsv | (bd << 2)
    sv_tier = sv_lut[country_grid]

    print(f"        done in {time.time() - t0:.1f}s ({len(countries)-1} countries, {len(admin1_meta)-1} admin1 divisions, {len(c_ll)} coast pts)", flush=True)
    layers = {
        "country_id": country_grid,
        "admin1_id": admin1_grid,
        "realm_id": realm_grid,
        "biome_id": biome_grid,
        "tz_offset_q": tz_offset_q,
        "tz_dst": tz_dst,
        "lc_urban": lc_urban_merged,
        "pop_log": pop_log,
        "coast_km": coast_km,
        "sv_tier": sv_tier,
    }
    meta_vec = {
        "countries": countries,
        "admin1": admin1_meta,
    }
    return layers, meta_vec


def build_all(cache_dir: Path, out_dir: Path) -> None:
    t0 = time.time()
    print(f"Building offline geoprior 0.25-deg dataset -> {out_dir}", flush=True)
    raw_manifest = ensure_raw_files(cache_dir)

    lc = build_glcnmo(cache_dir)
    kg_dom, kg_sec, kg_sec_frac = build_koppen(cache_dir)
    elev_mean, elev_relief, elev_tri = build_terrarium_dem(cache_dir, lc["land_frac"])
    lith_soil = build_lith_and_soil(cache_dir)
    roads = build_grip4_roads(cache_dir)
    vec_layers, vec_meta = build_vectors(cache_dir, lc["lc_urban"])
    lc["lc_urban"] = vec_layers.pop("lc_urban")

    # Active terrestrial/coastal mask: keep every 0.25-deg cell with land, country/admin1 polygon, climate or road
    active = (
        (lc["land_frac"] > 0)
        | (vec_layers["country_id"] > 0)
        | (vec_layers["admin1_id"] > 0)
        | (roads["road_max"] > 0)
    )
    rows, cols = np.nonzero(active)
    rows_u16 = rows.astype(np.uint16)
    cols_u16 = cols.astype(np.uint16)

    arrays: dict[str, np.ndarray] = {
        "row": rows_u16,
        "col": cols_u16,
        "kg_dom": kg_dom[active],
        "kg_sec": kg_sec[active],
        "kg_sec_frac": kg_sec_frac[active],
        "elev_mean": elev_mean[active],
        "elev_relief": elev_relief[active],
        "elev_tri": elev_tri[active],
    }
    for d in (lc, lith_soil, roads, vec_layers):
        for k, arr in d.items():
            arrays[k] = arr[active]

    out_dir.mkdir(parents=True, exist_ok=True)
    npz_path = out_dir / "geoprior_025.npz"
    np.savez_compressed(npz_path, **arrays)

    meta = {
        "_meta": {
            "kind": "geoprior_025",
            "grid_deg": 0.25,
            "n_rows": N_ROWS,
            "n_cols": N_COLS,
            "active_cells": int(len(rows_u16)),
            "built": date.today().isoformat(),
            "builder": "tools/build_geoprior.py",
            "license": "Derived compilation under CC BY 4.0 / CC BY-SA 4.0 / CC0 1.0 / Open attribution (see sources and README.md)",
            "sources": raw_manifest,
        },
        "kg_classes": KG_CLASSES,
        "glim_classes": GLIM_CLASSES,
        "realms": REALMS,
        "biomes": BIOMES,
        "countries": vec_meta["countries"],
        "admin1": vec_meta["admin1"],
    }
    meta_path = out_dir / "meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    npz_mb = npz_path.stat().st_size / 1e6
    meta_mb = meta_path.stat().st_size / 1e6
    tot_mb = sum(f.stat().st_size for f in out_dir.iterdir() if f.is_file()) / 1e6
    print(f"\nBuilt {len(rows_u16):,} active 0.25-deg cells in {time.time() - t0:.1f}s:")
    print(f"  {npz_path.name}: {npz_mb:.2f} MB")
    print(f"  {meta_path.name}: {meta_mb:.2f} MB")
    print(f"  Total data/geoprior/: {tot_mb:.2f} MB (budget <= 30.00 MB)")
    if tot_mb > 30.0:
        sys.exit(f"ERROR: total size {tot_mb:.2f} MB exceeds 30 MB budget!")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache-dir", type=Path, default=Path("/tmp/geoprior_raw"), help="folder for raw upstream archives")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT, help="output folder (default: skills/orbis-terrae/data/geoprior)")
    args = ap.parse_args()
    build_all(args.cache_dir, args.out_dir)


if __name__ == "__main__":
    main()
