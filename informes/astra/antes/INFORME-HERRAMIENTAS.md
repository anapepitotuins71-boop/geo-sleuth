# Informe de herramientas de orbis-terrae (2026-12-14)

Cada herramienta se ejecutó de verdad en una carpeta temporal con las fotos de `casos/` (`tools/verify_tools.py`). Se da por buena solo si termina bien, imprime lo esperado y crea los archivos esperados.

**Resumen:** 40 herramientas probadas con datos reales ✅ · 4 que solo arrancan 🟡 · 0 que fallan ⛔ · 0 sin probar ⏭ (de 44 revisadas). Pruebas unitarias: 21/21 archivos en verde, 508 tests.

Leyenda: ✅ ejecutada con datos y verificada · 🟡 solo se comprobó que arranca (`--help`): necesita navegador, ~2 GB de modelos o escribe datos · ⛔ falló · ⏭ no se ejecutó.

## Herramientas revisadas

| # | Herramienta | Para qué sirve | Resultado | Seg. | Evidencia |
|---|---|---|---|---|---|
| 1 | `board.py` | candidate board: init, clue, rank, next, check, report | ✅ OK | 0.8 | Created board.json |
| 2 | `board.py apply / pattern` | lookup tables and visual patterns become candidates and capped evidence | ✅ OK | 0.5 | Created board.json |
| 3 | `clues.py` | calling codes, driving side, overseas territories, plates and area codes | ✅ OK | 0.1 | [calling-code] +594 → 1 matches |
| 4 | `regions.py` | country packs: list, show, lint | ✅ OK | 0.7 | ar  Argentina [community]  lookups: plate, area-code, postal-code  clue entries: 15 |
| 5 | `patterns.py` | visual pattern catalogue: checklist, search, show, match, country (now with walls, floors, ground and light) | ✅ OK | 0.6 | wall-whitewashed-trim                weak   ES, GR, PT + also CY, MA, TN, IT |
| 6 | `exif.py` | metadata, capture time, focal length | ✅ OK | 1.5 | {"file": "photo.jpg", "size": [1600, 1200]} |
| 7 | `imgprep.py` | zoom, edges, variants, grid, piers | ✅ OK | 3.5 | z.png |
| 8 | `geo.py` | coordinates, bearing, destination point, distance from pixels, intersection | ✅ OK | 0.5 | bearing=71.8deg distance=71.3m |
| 9 | `pose.py` | camera position from points of known location: solve | ✅ OK | 9.9 | { |
| 10 | `pose.py check` | score candidate camera positions | ✅ OK | 0.4 | here                     rms    0.0 px  Δchi2      0.0  robust Δchi2      0.0 (all_points)  heading   20.0  pitch  -5.0 |
| 11 | `sun.py pos / ratio / compass` | sun position, shadow ratio, heading from the sun in the frame | ✅ OK | 0.6 | {"utc": "2025-06-21T10:00+00:00", "sun_azimuth": 110.16, "sun_elevation": 56.72, "shadow_len_per_1m": 0.656, "shadow_bearing": 290.2, "subso |
| 12 | `sun.py when / facing / dish` | the sun conditions back to a time of day, a heading, a satellite longitude | ✅ OK | 0.3 | 2025-06-21 17:54–18:12  sun azimuth 268.3°  elevation 39.8°  shadow bearing  88.3°  shadow ratio 1:1.20  elevation angle changes 0.19° per m |
| 13 | `sun.py overlay` | sun, its path (and the solstices) drawn over the photo | ✅ OK | 1.4 | sun at pixel (883, 52): inside the frame, +4° from the heading, elevation 20.2° |
| 14 | `sun.py reflect / panel` | glare in glass, glitter path on water, solar-panel tilt | ✅ OK | 0.3 | Sun azimuth 262.4°, elevation 46.2° (shadow bearing 82.4°) |
| 15 | `season.py table` | month by month: noon elevation, day length, cues | ✅ OK | 0.2 | Latitude 41.6°: temperate band. Day 15 of each month, year 2025. |
| 16 | `season.py date / check` | season from the sun and the vegetation | ✅ OK | 0.3 | Declination -12.9° (noon elevation 35.5° at latitude 41.6°), ±1°: |
| 17 | `measure.py survey` | THE FIRST STEP of every photo: horizon, camera height, focal range, ground distances with assumptions | ✅ OK | 2.2 | FIRST MEASUREMENTS |
| 18 | `measure.py camheight` | camera height from the photographer's stature (1.60 m → ~1.4 m with a phone) | ✅ OK | 0.3 | wrote ch.png |
| 19 | `measure.py ground` | distance to ground points in m / km / ft / mi with an error | ✅ OK | 0.9 | wrote ground.png and ground.json |
| 20 | `measure.py rings` | distance rings over the photo | ✅ OK | 2.1 | wrote rings.png |
| 21 | `measure.py depth` | ground depth map with scale bar | ✅ OK | 2.0 | wrote depth.png |
| 22 | `measure.py scale` | metres per pixel from a reference, then other lengths | ✅ OK | 0.9 | wrote scale.png |
| 23 | `measure.py range / height` | distance from a known height, height from distance, from the ground plane, from a shadow | ✅ OK | 2.2 | wrote range.png |
| 24 | `measure.py horizon` | distance to the horizon and the hidden part of a far target | ✅ OK | 0.4 | wrote horizon.png |
| 25 | `measure.py horizon-find` | horizon row and roll found in the photo (and an honest refusal when it is only a skyline) | ✅ OK | 0.8 | wrote hf.png |
| 26 | `measure.py vanishing` | horizon, roll and focal length from lines parallel in the world | ✅ OK | 0.7 | wrote vp.png |
| 27 | `measure.py bearing` | bearing, elevation, angle between objects and distance from a known width | ✅ OK | 0.9 | wrote bearing.png |
| 28 | `tiles.py fetch / px2ll` | satellite mosaic of a place, pixel → lat/lon | ✅ OK | 0.8 | {"zoom": 17, "origin_tile": [64186, 49421], "center": [40.4168, -3.7038], "source": "google", "size": [768, 768], "m_per_px": 0.909299947755 |
| 29 | `evidence.py` | evidence image: camera, heading wedge and labels on satellite imagery | ✅ OK | 1.6 | {"zoom": 17, "origin_tile": [64186, 49421], "center": [40.4168, -3.7038], "source": "google", "size": [768, 768], "m_per_px": 0.909299947755 |
| 30 | `terrain.py elev / view` | elevation and a rendered skyline from a camera position | ✅ OK | 11.9 | 664 m |
| 31 | `osm.py find` | OpenStreetMap features in a bounding box (Overpass) | ✅ OK | 41.4 | 177 results |
| 32 | `gazetteer.py info` | administrative areas from OpenStreetMap | ✅ OK | 51.2 | {"name": "Madrid", "name_en": "", "osm_id": 1413026, "names": ["Madrid"], "admin_level": 6, "bbox": [4.68014, -74.32871, 4.85961, -74.17276] |
| 33 | `poi.py` | place names to coordinates | ✅ OK | 60.7 | 1 candidates with coordinates (WGS84): |
| 34 | `gsv.py near` | nearest street-view panorama | ✅ OK | 50.7 | { |
| 35 | `doctor.py` | environment self-check | ✅ OK | 1.8 | passed on the 2nd try (1st: exit 1 in `uv run doctor.py --network`: [PASS] Google Street View: Panorama lookup returne) |
| 36 | `ocr.py` | text in the photo (RapidOCR / Tesseract) | ✅ OK | 58.6 | rapidocr+tesseract: 23 items, 54.0s (image 1200×1600) |
| 37 | `intake.py` | metadata + OCR + reverse search in one command (reverse search off here) | ✅ OK | 44.3 | No clues in intake/intake.json: every clue has to come from looking at the image |
| 38 | `sat_scan.py presets` | list the satellite-scan presets (no model download) | ✅ OK | 30.8 | track: |
| 39 | `revimg.py --query` | keyword web search through a real headless browser (text only, no photo is sent) | ✅ OK | 6.6 | passed on the 2nd try (1st: exit 1 in `uv run revimg.py --query "plaza mayor madrid" --text-engines bingintl --out-dir) |
| 40 | `baidu_pano.py near` | nearest Baidu panorama (Beijing) | ✅ OK | 3.3 | {"id": "09002200122301041601221301C", "bdmc": [12959957.0, 4825499.0], "wgs": [39.90439484413449, 116.40736241697034], "road": "台基厂头条"} |
| 41 | `revimg.py` | reverse image search (Baidu, Yandex): the photo-upload mode | 🟡 START | 0.1 | usage: revimg.py [-h] --out-dir OUT_DIR [--engines ENGINES] [--query QUERY] |
| 42 | `sat_scan.py` | rank satellite cells with CLIP | 🟡 START | 0.2 | usage: sat_scan.py [-h] {grid,points,presets} ... |
| 43 | `match.py` | rank street-view images against the photo (DINOv2 + SIFT) | 🟡 START | 16.0 | usage: match.py [-h] [--proxy PROXY] [--cache CACHE] {rank,recall,index} ... |
| 44 | `refresh.py` | rebuild the data tables from their sources | 🟡 START | 0.4 | usage: refresh.py [-h] [--proxy PROXY] [--from-dir FROM_DIR] [table] |

## Pruebas unitarias del repositorio

| Archivo | Tests | Resultado | Seg. |
|---|---|---|---|
| `test_audit.py` | 27 | ✅ OK | 6.1 |
| `test_board.py` | 45 | ✅ OK | 23.2 |
| `test_clues.py` | 9 | ✅ OK | 0.2 |
| `test_gazetteer.py` | 29 | ✅ OK | 0.3 |
| `test_geo.py` | 12 | ✅ OK | 0.1 |
| `test_gsv_sheet.py` | 2 | ✅ OK | 0.3 |
| `test_image.py` | 7 | ✅ OK | 0.6 |
| `test_intake_clues.py` | 50 | ✅ OK | 5.3 |
| `test_match.py` | 13 | ✅ OK | 34.4 |
| `test_measure.py` | 35 | ✅ OK | 8.2 |
| `test_net.py` | 9 | ✅ OK | 0.5 |
| `test_osm.py` | 11 | ✅ OK | 0.1 |
| `test_pack_overlaps.py` | 1 | ✅ OK | 0.3 |
| `test_patterns.py` | 37 | ✅ OK | 4.5 |
| `test_pose.py` | 4 | ✅ OK | 0.6 |
| `test_regions.py` | 50 | ✅ OK | 6.9 |
| `test_runtime.py` | 98 | ✅ OK | 18.2 |
| `test_season.py` | 18 | ✅ OK | 0.6 |
| `test_sun.py` | 20 | ✅ OK | 0.3 |
| `test_terrain.py` | 21 | ✅ OK | 2.5 |
| `test_tiles.py` | 10 | ✅ OK | 0.4 |

## Comandos probados

- **board.py**: `uv run board.py init --photo photo.jpg`; `uv run board.py clue "yellow centre line seen" --kind markings --status observed`; `uv run board.py country es`; `uv run board.py rank`; `uv run board.py next`; `uv run board.py check`; `uv run board.py log`
- **board.py apply / pattern**: `uv run board.py init --photo photo.jpg`; `uv run board.py apply --kind calling-code --value +34`; `uv run board.py pattern plate-mercosur --file photo.jpg`; `uv run board.py rank`
- **clues.py**: `uv run clues.py lookup calling-code +594`; `uv run clues.py lookup territories France --continent "South America"`
- **regions.py**: `uv run regions.py list`; `uv run regions.py show es`; `uv run regions.py lint`
- **patterns.py**: `uv run patterns.py list --category walls`; `uv run patterns.py checklist --category light`; `uv run patterns.py search whitewashed`; `uv run patterns.py show floor-calcada-portuguesa`; `uv run patterns.py match plate-mercosur wall-azulejo-facade`; `uv run patterns.py country pt`
- **exif.py**: `uv run exif.py photo.jpg`
- **imgprep.py**: `uv run imgprep.py zoom photo.jpg --box 400,300,900,600 --scale 2 --out z.png`; `uv run imgprep.py edges photo.jpg --out-dir edges`; `uv run imgprep.py variants photo.jpg --box 300,100,1200,900 --out-dir v`; `uv run imgprep.py grid photo.jpg --rows 2 --cols 2 --out-dir tiles`
- **geo.py**: `uv run geo.py bearing 40.4168,-3.7038 40.4170,-3.7030`; `uv run geo.py dest 40.4168,-3.7038 --bearing 47 --dist 120`; `uv run geo.py range --real 55 --pixels 195 --image-width 1279 --hfov 53`; `uv run geo.py convert --from wgs --to gcj 39.9042 116.4074`
- **pose.py**: `uv run pose.py solve pose_spec.json --search-radius 200`
- **pose.py check**: `uv run pose.py check pose_spec.json --cands pose_cands.json`
- **sun.py pos / ratio / compass**: `uv run sun.py pos --at 40.4,-3.7 --time 2025-06-21T12:00 --tz Europe/Madrid`; `uv run sun.py ratio --shadow 1.2`; `uv run sun.py compass --at 40.4,-3.7 --tz Europe/Madrid --sun-x 2600 --width 4032 --x 1500`
- **sun.py when / facing / dish**: `uv run sun.py when --at 40.4,-3.7 --date 2025-06-21 --tz Europe/Madrid --elev 40 --shadow-bearing 90 --az-tol 15`; `uv run sun.py facing --at 40.4,-3.7 --time 2025-06-21T17:00 --tz Europe/Madrid --lit left --shaded right`; `uv run sun.py dish --at 31.23,121.47 --sat 92.2`
- **sun.py overlay**: `uv run sun.py overlay --image photo.jpg --at 41.65,-1.85 --time 2024-10-12T17:30 --tz Europe/Madrid --heading 235 --hfov 66 --horizon-row 520 --seasons --out overlay.png`
- **sun.py reflect / panel**: `uv run sun.py reflect --at 40.4,-3.7 --time 2025-06-20T17:30 --tz Europe/Madrid --wall-normal 250`; `uv run sun.py reflect --at 36.7,-4.4 --time 2025-08-01T19:40 --tz Europe/Madrid --water`; `uv run sun.py panel --tilt 35 --facing 180`
- **season.py table**: `uv run season.py table --at 41.6,-1.9`
- **season.py date / check**: `uv run season.py date --at 41.6,-1.9 --noon-shadow 1.4 --cue bare-trees`; `uv run season.py date --at 40,0 --day-length 14`; `uv run season.py check --at -34.6,-58.4 --cue snow --cue bare-trees`
- **measure.py survey**: `uv run measure.py survey --image street.jpg --source streetview --horizon-row 760 --out-dir svy`
- **measure.py camheight**: `uv run measure.py camheight --person-height 1.60 --posture phone --out ch.png`
- **measure.py ground**: `uv run measure.py ground --image photo.jpg --hfov 66 --person-height 1.6 --horizon-row 430 --point 800,900 --point 800,650 --out ground.png --json ground.json`
- **measure.py rings**: `uv run measure.py rings --image photo.jpg --hfov 66 --person-height 1.6 --horizon-row 430 --out rings.png`
- **measure.py depth**: `uv run measure.py depth --image photo.jpg --hfov 66 --person-height 1.6 --horizon-row 430 --out depth.png`
- **measure.py scale**: `uv run measure.py scale --image photo.jpg --ref 780,990,1040,990 --ref-m 1.0 --measure 300,820,1300,820 --out scale.png`
- **measure.py range / height**: `uv run measure.py range --image photo.jpg --object-height 1.75 --top 1020,1000 --bottom 1020,1190 --hfov 66 --out range.png`; `uv run measure.py height --image photo.jpg --ground-plane --person-height 1.6 --horizon-row 430 --top 520,505 --bottom 520,540 --out height.png`; `uv run measure.py height --shadow-m 10 --sun-elev 45 --out shadow.png`
- **measure.py horizon**: `uv run measure.py horizon --height 1.7 --target-height 100 --distance 20km --out horizon.png`
- **measure.py horizon-find**: `uv run measure.py horizon-find --image street.jpg --out hf.png`
- **measure.py vanishing**: `uv run measure.py vanishing --image street.jpg --line 340,885,650,797 --line 0,1030,600,830 --out vp.png`
- **measure.py bearing**: `uv run measure.py bearing --image photo.jpg --hfov 66 --heading 245 --horizon-row 430 --point 300,400 --point 1300,420 --known-width 50 --out bearing.png`
- **tiles.py fetch / px2ll**: `uv run tiles.py fetch 40.4168,-3.7038 --zoom 17 --radius 1 --out area.jpg`; `uv run tiles.py px2ll area.jpg --px 100,100`
- **evidence.py**: `uv run tiles.py fetch 40.4168,-3.7038 --zoom 17 --radius 1 --out area.jpg`; `uv run evidence.py ev_spec.json --out evidence.jpg`
- **terrain.py elev / view**: `uv run terrain.py elev --at 40.4168,-3.7038`; `uv run terrain.py view --at 40.9,-4.0 --heading 180 --hfov 60 --range 20000 --out view.png`
- **osm.py find**: `uv run osm.py find --bbox 40.4150,-3.7060,40.4185,-3.7020 "["amenity"]"`
- **gazetteer.py info**: `uv run gazetteer.py info Madrid`
- **poi.py**: `uv run poi.py "Plaza Mayor" --city Madrid --region es --out pois.json`
- **gsv.py near**: `uv run gsv.py near 40.4155,-3.7074 --radius 60`
- **doctor.py**: `uv run doctor.py --network`
- **ocr.py**: `uv run ocr.py street.jpg --out ocr.json`
- **intake.py**: `uv run intake.py photo.jpg --out-dir intake --no-rev --board board.json`
- **sat_scan.py presets**: `uv run sat_scan.py presets`
- **revimg.py --query**: `uv run revimg.py --query "plaza mayor madrid" --text-engines bingintl --out-dir q`
- **baidu_pano.py near**: `uv run baidu_pano.py near 39.9042,116.4074`
- **revimg.py**: `uv run revimg.py --help`
- **sat_scan.py**: `uv run sat_scan.py --help`
- **match.py**: `uv run match.py --help`
- **refresh.py**: `uv run refresh.py --help`
