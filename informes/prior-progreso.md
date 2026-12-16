# Progreso: Motor de Prior Geográfico y Búsqueda Grueso→Fino

## Punto de control 1 — Auditoría y selección de fuentes abiertas
- **Auditoría del repositorio**:
  - Revisados `SKILL.md`, `board.py`, `patterns.py`, `sat_scan.py`, `match.py`, `tiles.py`, `season.py`, `sun.py`, `measure.py`, `verify_tools.py`, `make_blind_benchmark.py` y `test_platform_packs.py`.
  - Hallazgo crítico de empaquetado: `tools/build_platform_packs.py` empaqueta todo `skills/orbis-terrae/` en `orbis-terrae-offline.zip` y `test_platform_packs.py` verifica que ningún `.md`, `.py` o `.json` dentro del skill contenga el nombre antiguo del repositorio. Además, mantener `data/geoprior/` muy por debajo del límite de 30 MB acelera también el empaquetado offline.
- **Fuentes evaluadas y descartadas**:
  - **Descartada WorldClim v2.1**: aunque agregadores de terceros la citan erróneamente como CC BY, la licencia oficial de `worldclim.org` prohíbe redistribución y uso comercial sin permiso escrito ("non-commercial use only"). Descartada por incumplir la regla de licencias abiertas.
  - **Descartado EarthEnv (`data.earthenv.org`)**: devuelve `HTTP 403 Forbidden` en descarga directa automatizada sin sesión; sustituido por GLCNMO v3 (CC BY 4.0, descarga directa verificada, 15 arc-seg, 20 clases FAO LCCS).
  - **Descartada copia offline de teselas `photometa`/`svv` de Google Street View**: datos propietarios bajo ToS restrictivos de Google. Sustituida en offline por densidad viaria abierta por clase (GRIP4, CC BY 4.0) + indicador abierto de disponibilidad por país/territorio (Wikipedia CC BY-SA 4.0), dejando la consulta en vivo a `gsv.py`/`baidu_pano.py` solo para las celdas candidatas finales en `plan_search.py`.
- **Fuentes seleccionadas y verificadas (HTTP 200, sin registro, licencias libres)**:
  1. Clima Köppen–Geiger: Beck et al. (2018/2023, *Scientific Data*, Figshare `12407516` / `42602809`), CC BY 4.0.
  2. Cobertura vegetal y usos del suelo (fracciones sub-celda): GLCNMO v3 (`globalmaps/gm_lc_v3`, Geospatial Information Authority of Japan), CC BY 4.0.
  3. Biomas y reinos biogeográficos: RESOLVE Ecoregions 2017 (Dinerstein et al. 2017, *BioScience*), CC BY 4.0.
  4. Relieve, altitud y rugosidad (TRI): mosaico global AWS/Mapzen Terrarium z5 (SRTM/GMTED2010/ETOPO1), Dominio Público / Open Data.
  5. Litología y propiedades del suelo superficial: GLiM 0.5° (Hartmann & Moosdorf 2012, PANGAEA `788537`, CC BY 3.0) + ISRIC SoilGrids v2.0 5 km (`soc`, `phh2o`, `clay`, `sand`, `cfvo`, Poggio et al. 2021, CC BY 4.0).
  6. Red viaria por jerarquía: GRIP4 5 arc-min (`total`, `tp1`..`tp5`, Meijer et al. 2018, PBL Netherlands), CC BY 4.0.
  7. Fronteras (país + admin1), áreas urbanas, población, husos horarios y costa: Natural Earth 1:10m, CC0 1.0 Dominio Público.
  8. Convenciones viales, patrones visuales y conducción: `data/patterns.json`, `data/driving_side.json`, `data/calling_codes.json`, `data/territories.json`.

