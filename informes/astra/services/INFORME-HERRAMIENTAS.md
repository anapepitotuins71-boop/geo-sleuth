# Informe de herramientas de orbis-terrae (2026-12-14)

Cada herramienta se ejecutó de verdad en una carpeta temporal con las fotos de `casos/` (`tools/verify_tools.py`). Se da por buena solo si termina bien, imprime lo esperado y crea los archivos esperados.

**Resumen:** 8 herramientas probadas con datos reales ✅ · 0 que solo arrancan 🟡 · 0 que fallan ⛔ · 0 sin probar ⏭ (de 8 revisadas). Pruebas unitarias: 0/0 archivos en verde, 0 tests.

Leyenda: ✅ ejecutada con datos y verificada · 🟡 solo se comprobó que arranca (`--help`): necesita navegador, ~2 GB de modelos o escribe datos · ⛔ falló · ⏭ no se ejecutó.

## Herramientas revisadas

| # | Herramienta | Para qué sirve | Resultado | Seg. | Evidencia |
|---|---|---|---|---|---|
| 1 | `tiles.py fetch / px2ll` | satellite mosaic of a place, pixel → lat/lon | ✅ OK | 1.0 | {"zoom": 17, "origin_tile": [64186, 49421], "center": [40.4168, -3.7038], "source": "google", "size": [768, 768], "m_per_px": 0.909299947755 |
| 2 | `terrain.py elev / view` | elevation and a rendered skyline from a camera position | ✅ OK | 12.2 | 664 m |
| 3 | `osm.py find` | OpenStreetMap features in a bounding box (Overpass) | ✅ OK | 42.7 | 177 results |
| 4 | `gazetteer.py info` | administrative areas from OpenStreetMap | ✅ OK | 33.8 | {"name": "Madrid", "name_en": "", "osm_id": 1413026, "names": ["Madrid"], "admin_level": 6, "bbox": [4.68014, -74.32871, 4.85961, -74.17276] |
| 5 | `poi.py` | place names to coordinates | ✅ OK | 6.7 | 1 candidates with coordinates (WGS84): |
| 6 | `gsv.py near` | nearest street-view panorama | ✅ OK | 0.5 | { |
| 7 | `revimg.py --query` | keyword web search through a real headless browser (text only, no photo is sent) | ✅ OK | 6.8 | [bingintl] plaza mayor madrid  screenshot q/q01_bingintl.png |
| 8 | `baidu_pano.py near` | nearest Baidu panorama (Beijing) | ✅ OK | 2.6 | {"id": "09002200122301041601221301C", "bdmc": [12959957.0, 4825499.0], "wgs": [39.90439484413449, 116.40736241697034], "road": "台基厂头条"} |

## Pruebas unitarias del repositorio

| Archivo | Tests | Resultado | Seg. |
|---|---|---|---|

## Comandos probados

- **tiles.py fetch / px2ll**: `uv run tiles.py fetch 40.4168,-3.7038 --zoom 17 --radius 1 --out area.jpg`; `uv run tiles.py px2ll area.jpg --px 100,100`
- **terrain.py elev / view**: `uv run terrain.py elev --at 40.4168,-3.7038`; `uv run terrain.py view --at 40.9,-4.0 --heading 180 --hfov 60 --range 20000 --out view.png`
- **osm.py find**: `uv run osm.py find --bbox 40.4150,-3.7060,40.4185,-3.7020 "["amenity"]"`
- **gazetteer.py info**: `uv run gazetteer.py info Madrid`
- **poi.py**: `uv run poi.py "Plaza Mayor" --city Madrid --region es --out pois.json`
- **gsv.py near**: `uv run gsv.py near 40.4155,-3.7074 --radius 60`
- **revimg.py --query**: `uv run revimg.py --query "plaza mayor madrid" --text-engines bingintl --out-dir q`
- **baidu_pano.py near**: `uv run baidu_pano.py near 39.9042,116.4074`
