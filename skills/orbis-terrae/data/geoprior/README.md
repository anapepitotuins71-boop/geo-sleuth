# Geographic Prior Offline Layers (`data/geoprior/`)

Compact global 0.25° × 0.25° gridded covariates (`geoprior_025.npz` + `meta.json`) powering `scripts/prior.py` and `scripts/plan_search.py`. Every array is rebuilt deterministically from open, registration-free upstream scientific datasets by `tools/build_geoprior.py`.

## Spatial Grid and Hierarchy

- **Base grid**: `0.25° × 0.25°` (`720 × 1440` global WGS84 cells; cell center `lat = 89.875 - 0.25 * row`, `lon = -179.875 + 0.25 * col`).
- **Sparse land/coastal storage**: Only cells with positive land fraction or coastal proximity are stored (~280k–300k cells out of 1,036,800), keeping the total bundle well below 10 MB (budget ≤ 30 MB).
- **Sub-cell distributional preservation**: Finer upstream grids (`15"` = `0.00417°` land cover, `5'` = `0.0833°` climate and roads, `~3.5 km` DEM, `5 km` topsoil) are aggregated into **within-cell fractions, maxima, and relief ranges** rather than modal point samples, so heterogeneous cells (mountain-pass roads, coastal foothills, orchard-woodland mosaics) retain all sub-environments.
- **Hierarchical roll-up & refinement**:
  1. `1.0° × 1.0°` macro-blocks (`row // 4`, `col // 4`) and `country_id` / `admin1_id` (~4,600 states/provinces) for regional roll-up and `board.py` candidate scoring.
  2. `0.25° × 0.25°` meso-cells for global Bayesian inference (`prior.py`).
  3. Multi-zoom tile pyramid (`z12/z13 → z16/z17`) inside top surviving cells for `plan_search.py` + `sat_scan.py`.

## Upstream Sources and Licenses

| Layer | Variables in `geoprior_025.npz` | Upstream Dataset & URL | Resolution | Fetched | License |
|---|---|---|---|---|---|
| **Climate (Köppen–Geiger)** | `kg_dom`, `kg_sec`, `kg_sec_frac` (31 classes, primary + transition class) | Rubel, Brugger, Haslinger & Auer (2017) / Kottek et al. (2006), *World Maps of the Köppen-Geiger Climate Classification* (`http://koeppen-geiger.vu-wien.ac.at/present.htm`, `Global_1986-2010_KG_5m.kmz.zip` + `Koeppen-Geiger-ASCII.txt`) | 5 arc-min (`0.0833°`) & `0.5°` | 2026-12-13 | CC BY 4.0 |
| **Vegetation & Land Cover** | 15 fractional channels (`lc_broad_ev`, `lc_broad_dec`, `lc_needle_ev`, `lc_needle_dec`, `lc_tree_open`, `lc_shrub`, `lc_herb`, `lc_sparse`, `lc_crop`, `lc_paddy`, `lc_mangrove`, `lc_wetland`, `lc_bare_rock`, `lc_bare_sand`, `lc_urban`, `lc_snow`) + `land_frac` | *Global Land Cover by National Mapping Organizations (GLCNMO) Version 3* (`https://github.com/globalmaps/gm_lc_v3`) — credit: *"GLCNMO Version 3 © Geospatial Information Authority of Japan, Chiba University and Collaborating Organizations"* | 15 arc-sec (`0.00417°`, 3,600 px/cell) | 2026-12-13 | Open attribution (GSI Japan / Chiba Univ.) |
| **Biomes & Biogeographic Realms** | `realm_id` (8 realms), `biome_id` (14 terrestrial biomes) | Dinerstein et al. (2017), *RESOLVE Ecoregions 2017* (`https://storage.googleapis.com/teow2016/Ecoregions2017.zip`) | Vector polygons | 2026-12-13 | CC BY 4.0 |
| **Elevation, Relief & Roughness** | `elev_mean` (m), `elev_relief` (`p95 - p05` m), `elev_tri` (Terrain Ruggedness Index m) | AWS / Mapzen Terrain Tiles Terrarium z5 (`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/5/{x}/{y}.png`, compiled from SRTM, GMTED2010, ETOPO1) | z5 (`8192 × 8192`, ~3.5 km) | 2026-12-13 | Public Domain / Open Data |
| **Lithology** | `lith_dom`, `lith_sec` (16 GLiM rock classes: carbonate, metamorphic/slate, acid plutonic/granite, volcanic, siliciclastic, evaporite…) | Hartmann & Moosdorf (2012), *Global Lithological Map Database v1.0 (GLiM)* (`https://doi.org/10.1594/PANGAEA.788537`) | `0.5°` | 2026-12-13 | CC BY 3.0 |
| **Topsoil Substrate & Color Proxies** | `soil_soc` (organic carbon), `soil_ph` (pH×10), `soil_clay` (%), `soil_sand` (%), `soil_cfvo` (coarse fragments %) | Poggio et al. (2021), *ISRIC SoilGrids v2.0 5000m Aggregated* (`https://files.isric.org/soilgrids/latest/data_aggregated/5000m/`) | 5 km (Interrupted Goode Homolosine) | 2026-12-13 | CC BY 4.0 |
| **Road Network Density by Class** | `road_total` (m/km²), `road_max` (max 5' sub-cell m/km²), `road_hwy_frac` (`tp1+tp2`), `road_sec_frac` (`tp3`), `road_local_frac` (`tp4+tp5`) | Meijer et al. (2018), *Global Roads Inventory Project (GRIP4)* (`https://dataportaal.pbl.nl/data/GRIP4/`) | 5 arc-min (`0.0833°`, 9 px/cell) | 2026-12-13 | CC BY 4.0 |
| **Admin, Urban, Population, Timezones & Coast** | `country_id`, `admin1_id`, `tz_offset_q`, `coast_km`, `pop_log` | *Natural Earth 1:10m Cultural & Physical* (`https://naciscdn.org/naturalearth/10m/`) | 1:10m vector | 2026-12-13 | CC0 1.0 Public Domain |
| **Road Conventions & Street Imagery Tier** | Runtime join via `country_id` + `sv_tier` | `data/patterns.json`, `data/driving_side.json`, `regions/*/region.json`, and Wikipedia *Coverage of Google Street View* | Country / Admin1 | 2026-12-13 | MIT / CC BY-SA 4.0 |

## Rejected / Excluded Sources

- **WorldClim v2.1**: Rejected due to non-commercial restriction (`worldclim.org` prohibits redistribution and commercial use without permission).
- **NASA MODIS MCD12C1 (LP DAAC)**: Rejected for automated builds because NASA Earthdata requires account registration/login.
- **Raw Google Street View coverage tiles (`photometa`/`svv`)**: Not bundled offline due to proprietary Google Maps Terms of Service; `sv_tier` uses only open public country/region facts, and live panorama checks run on-demand via `gsv.py` / `baidu_pano.py`.

## Rebuilding

```bash
uv run tools/build_geoprior.py --cache-dir /tmp/geoprior_raw --out-dir skills/orbis-terrae/data/geoprior
```

