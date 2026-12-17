# Changelog

## v2.3 (draft)

Judgment rules learnt on three street-view screenshots that resisted (u1, u2, u3; `informes/opus-metodo.md`).

- `board.py clue --group <cause>`: clues with one cause (same climate, same building tradition, the same sign) count once per candidate, the strongest standing for the group; `check` lists the groups it collapsed.
- `board.py clue --depends K…`: a clue is worth no more than the weakest clue it rests on (a capture-date table that only means something with an observed bare tree is capped as observed and can't exclude).
- `board.py falsify` remembers how much support the candidate had when the condition was written; `check` warns when one of the top 2 has no falsification condition, or only conditions written after it already looked right.
- `board.py check` warns when a ranking that found nothing is used as evidence against a candidate and the board has no recall probe; `match.py recall` renders known panoramas of the same index as wide pseudo-queries and reports how many the ranking finds in its top 5.
- `season.py --regime mediterranean`: grass and crop cues follow the winter rains (green Nov–Apr, dry Jun–Oct); new cues `green-grass`, `green-shoots-in-dry-grass`.
- New `references/judgment.md` (short executable Steps 0–3, stop rule, budget by photo type) and `references/no-database.md` (what still works when reverse search and map services give nothing). The watermark year of a Street View screenshot is no longer assumed to be the capture year.
- `tools/make_blind_benchmark.py`: temporary renders (named after the place) go next to the key and are deleted, not into the benchmark folder.
- `tools/make_blind_benchmark.py` no longer lists places: it draws them at build time (OSM place nodes, DEM relief) inside broad regions, checks each render shows the requested class (sky per column, vegetation is not a wall), drops duplicate panoramas and near-duplicate images, refuses a key inside the repo and fails on metadata or names leaking into the output (`informes/opus5-informe.md`; `tools/test_benchmark.py`).
- `gsv.py cover --bbox`: every panorama in a box from the coverage layer, thinned by `--spacing`, as a `match.py` index; a street OSM doesn't map still gets ranked (u1, u2 needed a hand-made crawl).
- `board.py report --merge`: when coordinates are blocked, warns for every live alternative with share ≥15% that the `search_bbox` misses or that has no bbox to check (opus5 t02: the range held only the leader).
- `gsv.py cover --history`: adds every panorama's historical captures (one lookup each) with their dates, so a photo older than the current capture can be ranked against the captures of its date or season.
- `match.py recall --shift-m D`: renders each probe from another panorama about D m away and counts a hit near that camera; the plain probe re-renders an indexed panorama and overstates recall (opus5 t07: the real place ranked 23rd of 528 views with 0 inliers while plain probes pass 5/5).
- `references/judgment.md`: ranges and radii from the opus5 blind benchmark (cover every alternative, zone-sized radius for observation-only answers, one farming pattern is not a country, chains via listings + geocode + `gsv.py cover`).
- `tools/make_blind_benchmark.py --grade` scores range answers (true spot inside `search_bbox`) and blocked points apart; the generator renders at 1024×768 when 1600×1200 fails (it silently dropped every accepted draw), prefers the Overpass server that last answered, and tries the panoramas around a village centre for closed streets.
- `board.py check` / `report --merge`: a **city point** (bbox centre, radius to its corner, ≤25 km, confidence at most `media`) is allowed when coordinates are blocked only for lack of a street match, the top candidate is a city/district/area supported by text read in the photo (with a file), no alternative keeps ≥15% and it has a counter-test; `alta` keeps the street-level rule (opus5: 23/24 answers were ranges; on those boards the rule frees 1, Zadar at 517 m, and no wrong one; `tests/test_board.py` `CityReleaseTests`).
- `poi.py`: OSM results whose name doesn't carry the searched words are listed apart and not written (`--any-name` keeps them); `--with <name>` keeps only places where a second name read in the photo is within `--with-m` (opus5 t05 returned a Wingstop for "Bella Italia"; bench2 t03 matched the wrong "Luxx"; `tests/test_poi.py`).
- `match.py rings --center lat,lon --radii 300,600,1200`: ranks the panoramas around a geocoded point ring by ring and stops at the first ring with ≥ `--min-inliers` (opus5 bench2 t04: the box around "the Bulevar" ended ~800 m short; `tests/test_match.py` `RingTests`).
- `tools/make_blind_benchmark.py` samples the whole world by default: a uniform land point (DEM) snapped to the nearest panorama within `--world-snap` km, no region list in the code (`--regions` only from a file outside the repo); class check by geometry, not pixels: mountains need DEM terrain rising ≥ `--min-horizon`° in the view, narrow streets need OSM buildings on both sides (opus5 control set: 5/8 "mountains" and 6/7 "narrow streets" were not of the class; `tools/test_benchmark.py` `World`, `PhysicalClass`).
- New `scripts/signpost.py`: a direction sign "<destination> <km>" (and its road number) → the settlements at a fitting straight-line distance from every place of that name, optionally near a road whose ref matches; destinations come from Nominatim because a name regex over a whole country timed out on every Overpass mirror (opus6 tanda1 t03, "15 POUILLY-…"; `tests/test_signpost.py`).
- `signpost.py` asks Photon and Nominatim for the destination (Nominatim alone returned 4 of 11 French "Pouilly-" and missed the one on the sign), and a destination whose Overpass query fails is listed as not searched instead of ending the run (exit 1).
- `references/judgment.md`: `signpost.py --road` only with a clearly read road number (opus6: a blurred 'D 2x' was D 38 and the filter dropped the right village, 103 m from one of 199 candidates without it).
- `tools/make_blind_benchmark.py --kinds city,mountain`: build only some classes (narrow streets need Overpass the most; while it was saturated one batch waited 30 min for them).
- `tools/make_blind_benchmark.py`: sea points and land points without coverage are redrawn inside one draw (opus6: up to 136 of 150 draws were lost there; batches now fill in minutes); `--avoid <earlier keys>` keeps a new test away from ones already solved.
- `match.py rings` default radii reach 2400 m (Zadar: the mural was 1485 m from the geocoded street).
- `tools/make_blind_benchmark.py --grade` lists released city points apart ("released and wrong" must be 0); the generator prints why draws were dropped, per kind.
- `geo.py frame --anchor` without `:px=` (or with a field that isn't `key=value`) is a usage error that says what is missing, instead of `KeyError: 'px'` (`tests/test_geo.py` `AnchorWithoutPixel`).
- `geo.py`: `--pt` without coordinates, a malformed `--hfov`, `line --range 100`, `intersect --alignN` without `:` and `--sightN` without `@<bearing>` are usage errors naming the option, not tracebacks (`tests/test_geo.py` `MalformedCliValues`).
- `clues.py lookup driving-side --country` / `territories`: an ISO 3166 code names its own country (`us` returned Australia/left, `de` Bangladesh, `NL` Finland's Åland by substring); names shorter than 4 characters match only exactly (`tests/test_clues.py` `CountryCodes`).
- `sun.py when` / `street` / `compass` (no `--time`) step real instants through the local day: on a clock-change day the wall-clock loop scanned 02:xx and 03:xx as the same instant (spring) or skipped an hour (autumn). `compass --hfov 70` takes one value as a known field of view; a single `--elev` value says it needs `lo:hi` instead of a traceback (`tests/test_sun.py` `ClockChangeDays`, `CompassScalarArgs`).
- `sun.py`: a malformed `--dates` (one date, bad month, end before start), `--date`, `--time`, an unknown `--tz` or a `--bbox` without four numbers is a usage error naming the option, not a traceback (`tests/test_sun.py` `BadInputIsAUsageError`).
- `tiles.py fetch <center>` / `px2ll --px --crop`, `terrain.py --at` and `gsv.py near <latlon>` / `sheet --at`: a coordinate without its comma or with a word in it is a usage error naming the argument, not a `ValueError` traceback (`MalformedCoordinates` in `tests/test_tiles.py`, `test_terrain.py`, `test_gsv_sheet.py`).
- `tiles.py sheet --grid` without four numbers, and `baidu_pano.py scan <center>` / `sheet --within` / `--toward` with the wrong count, are usage errors naming the argument; `baidu_pano.py` checks them before any network call (`tests/test_tiles.py`, `tests/test_runtime.py` `BaiduPanoMalformedCoordinates`).
- Region packs: every `osm.py route` hint now says `--kind road` (51 mentions in 24 packs: ar au br ca de es fr gb id il in it kz mx ph pl pt ru th tr ua us vn za). `route` defaults to bus lines, so `osm.py route --ref A-7` searched buses named A-7 (review finding G10; `tests/test_regions.py` `PackRoadCommands`).
- Intake capture time: when the offset comes from the nearest zone (`gps-zone`) and the camera's local time falls in a clock change, `resolve_utc` says so: a repeated wall time gets `offset_ambiguous` and both UTC readings in the notes (Madrid 2024-10-27 02:30; Lord Howe's 30-minute change), a skipped one a "does not exist" note; it used to pick one offset silently (`tests/test_intake_clues.py`).

### Evidence and service integrity

- `board.py clue --origin` and `provenance [--json]` track SHA-256, flag changed files and count copied evidence or shared facts once.
- `exif.py --check [--text]` reports clock, GPS, shadow, editing and preview conflicts alongside skipped checks.
- `osm.py ocr` builds a bounded multilingual Overpass search from intake text and a board candidate. Review the query offline with `--dry-run`.
- `measure.py survey` withholds automatic ground distances without corroborating perspective directions. Geometry checks cover the date line, solar zenith, local clock changes and invalid camera fits.
- Reject partial service responses, flag stale caches and isolate reused intake outputs. Table refresh requires a complete HTML document when a document header is present.

### Auditoría adversaria y calibración

- A · geo y pose normalizan longitudes y board usa el arco corto para la extensión local.
- A · pose.sanity incluye el balanceo al calcular el horizonte y proyecta los puntos fuera de eje.
- B · pose.solve rechaza controles degenerados, profundidad inválida y focal negativa.
- B · geo.intersect propaga dos errores angulares independientes y señala cruces inestables sin radio finito.
- B · geo.intersect cruza grandes círculos en lugar del plano local y redondea el radio por exceso al centímetro.
- B · audit_mc.py y test_audit.py comprueban cobertura, Astral, GeographicLib y contratos geométricos.
- C · mutation_check.py ejecuta mutaciones deterministas en memoria sobre siete módulos.
- D · El generador resuelve las rutas de salida antes de cambiar de directorio y devuelve error en muestras incompletas.
- E · board.check registra riesgos persistentes y distingue un caso sin resolver de una comprobación superada.
- E · board.report bloquea coordenadas sin respaldo, con contradicciones, riesgos o radio inválido.
- E · Las órdenes de renderizado y hojas de Street View y Baidu rechazan imágenes de sustitución.
- E · Las búsquedas de Baidu y la CLI de POI propagan fallos del servicio.
- E · revimg devuelve error si ninguna consulta concluye con éxito.
- E · tiles.sheet rechaza una celda sin imágenes legibles.
- F · survey exige más apoyo geométrico, filtra bordes, informa del acuerdo y propaga incertidumbre de horizonte y focal estimada.
- F · ground y height propagan las desviaciones de las medidas a intervalos aproximados del 95 %.

## v2.2 (unreleased)

### Intake

Step 1 is more accurate and its clues reach the board on their own.

Metadata and time (`exif.py`, new `scripts/_timeclues.py`)
- Capture time with its UTC offset: from OffsetTimeOriginal, else derived from the GPS clock (rejected when it isn't an offset any time zone used, e.g. a stale fix), else the time zone nearest the GPS point (marked approximate). `capture.utc` is ready for `sun.py`.
- The countries whose clocks showed that offset on that date (daylight saving included), from the IANA zone tables (`tzdata` on Windows).
- Capture/export times hidden in file names: camera names, Pixel, screenshots, WhatsApp, Telegram, Signal, WeChat `mmexport` epoch milliseconds, DJI.
- GPS checks: null island, void fix, non-WGS84 datum, network/Wi-Fi fixes, magnetic image direction; accuracy, speed, track; inside China the GCJ-02 reading is offered for phones that store it.
- XMP and IPTC: typed place names (City/State/Country/Sub-location), captions, keywords; DJI drone telemetry (position, gimbal yaw/pitch, relative altitude); GPano heading.
- Editing software, modification after capture, AI-generation markers (C2PA digital source type, generator names, Stable Diffusion PNG parameters), Content Credentials; the EXIF thumbnail is saved when its shape shows the photo was cropped; recompression and screenshot hints for files without camera metadata.

OCR (`ocr.py`)
- Every line records the passes that saw it and how many read the same text (`agree`); a zoomed reading confirmed by a second pass is no longer just a hypothesis. Tile fragments fold into their line.
- New contrast-enhanced pass; junk readings (punctuation, runs of one character) dropped; accents kept when one backend reads them.
- Tesseract, when installed, reads the requested languages the first backend can't (Cyrillic, Thai, Arabic, Greek, Korean, accented Latin ...); `--backend` picks backends explicitly; Apple Vision gets only languages it supports plus automatic language detection. `doctor.py` lists Tesseract's languages.
- Each line carries its writing system.

Text clues (new `scripts/_textclues.py`)
- From the text read: writing systems (Hangul, Kana, Thai, Georgian ...; Simplified vs Traditional Chinese), language-specific letters (Vietnamese, Polish, Turkish, Ukrainian, Kazakh ...), phone numbers with a calling code, country-code domains and e-mail addresses (generic-use ccTLDs like .io ignored), currencies, the Japanese postal mark, street words, Chinese place names. Each says which countries it points to and how strongly.

Reverse image search (`intake.py`)
- `--engines auto` (default): Chinese/Japanese/Korean text, a GPS fix in China or a WeChat file name → Baidu + Yandex; other text or GPS elsewhere → Yandex, with Baidu on the original when Yandex comes back empty; no hint → Baidu + Yandex as before.
- Search variants cropped around the signs OCR found; better variant order (tight crops, sign crops, flip, then colour fixes).
- Keyword search of the domains and sign names read (`revimg.py --query`, Bing China/Baidu Images for CJK text, international Bing otherwise).
- Country tier in the tag vote, country-code domains of the result pages, a coverage table per image and engine, and what was not searched (Lens, Bing Visual Search, TinEye).

Chronolocation
- Sun check in intake: with position and UTC time, the sun's azimuth and elevation, shadow bearing and length ratio the photo must show (`sun.json`); with a position and a date only, an hourly sun table; with a time but no position, the ready `sun.py locate` command.

Board
- `board.py ingest intake.json` (or `intake.py --board board.json`): records every intake clue with its status, looks up calling codes, applies country hints as evidence capped by status (read hints can create up to three country candidates; nothing is excluded), lists follow-ups (EXIF point to test, place names for `poi.py`). Only strong hints read cleanly (a predominant writing system, country-code domain, postal mark) may create country candidates; street words, letters, currencies and the UTC offset only weigh existing ones. Only closed hints (a predominant writing system, the 〒 mark) lower the countries outside their list; the rest only raise theirs. Calling codes are looked up automatically only when two different OCR readers read the number the same way (passes of one reader share its errors). Recording a clue and applying its evidence are tracked apart, so re-running intake never counts evidence twice, and actions held back by `--clues-only` or a failed lookup run on the next ingest.
- `ocr.py`: each line reports `backends` (independent readers that agree) beside `agree` (passes); `--backend vision` fails outside macOS instead of silently using RapidOCR.
- intake.json gains `clues`, `time`, `sun`, `engines`, `text_search`.

Tests: `tests/test_intake_clues.py` (33 offline tests, including the false positives a cross-review found: prices and times read as phone numbers, "Check.in" as a domain, "Gate"/"via" as street words, "RM 101" as money, French â as Romanian).

### Measurement, surfaces and light

- New `scripts/measure.py` (offline, numpy + pillow): distances, heights and depth in a photo, always in m, km, ft and miles, each command with an annotated PNG and a JSON. `camheight` (camera height from the photographer's stature and posture, or from an object of known height in the frame), `ground` (distance, forward and sideways offset to ground points, with an error from the pixel, horizon and height uncertainty), `rings` (distance rings on the ground plane drawn over the photo), `depth` (ground depth map with colour scale, contours and the sky marked "no ground"), `scale` (metres per pixel from a reference), `range` (`d = f·H/h`), `height` (from distance, from camera height + horizon with no focal length, or from a shadow and the sun elevation), `horizon` (horizon distance, farthest visible target, hidden part, with a schematic), `horizon-find` (horizon row and roll found in the photo, with an agreement score that says when it is only a skyline), and `--roll` for tilted photos. Pinhole camera over a flat plane with the Earth curvature and standard refraction (k = 0.13) of `pose.py`; focal length from `--hfov`, `--focal-px`, `--focal-35mm` or the EXIF. Tests: `tests/test_measure.py` (closed-form geometry, round trips, CLI).
- `sun.py overlay` draws the sun, its path through the day (hourly local labels) and the point the shadows point to on the photo, for a place, time, heading and field of view; `sun.py reflect` turns a glare seen in glass into the direction the glass faces (and back), and a glitter path on water into the camera heading; `sun.py panel` turns the tilt and facing of fixed solar panels into a hemisphere and a latitude band.
- 22 new visual patterns in four new categories: walls (whitewash, azulejo, half-timber, crow-stepped gables, adobe, dry stone, flint, slate, mashrabiya), floors (calçada portuguesa, zellige, cement tiles, clinker paving, tatami), ground (terra rossa, laterite, chernozem, chalk, lava, outback red earth) and light (panels tilted toward the equator). All weak or medium, each with counterexamples. New `references/clues/surfaces.md` and rows in `references/branches.md`.

- Found by the blind tests (`casos/pruebas/`, `casos/entrada/`): `tiles.py fetch` now exits non-zero when every tile fails (it used to write a one-colour JPEG and exit 0, which looked like imagery) and warns on partial failures; `_textclues.py` reads distinctive sign phrases even when OCR glues a banner into one word (`PORTESOBERTES`, `AJUNTAMENT`, `MAIRIE`, `RATHAUS`... → language and country clue `sign-phrase`), after `intake.py` had put 0 clues on the board from a clearly read Catalan banner.

- **Measurement is the first step of every photo.** New `measure.py survey` (horizon found in the photo or given, camera height from `--source`/`--height`/`--person-height`, focal length from EXIF or a stated 65°-110° range, ground distances at four rows in m / km / ft / miles as ranges, the visible horizon distance, and every assumption spelled out; it computes no distances when the horizon is not found instead of inventing them). `intake.py` runs it before anything else (`--source phone|eye|streetview|unknown`) and prints it at the top of `intake.md`; SKILL.md has a new Step 0 "measure first", AGENTS.md and the platform core say the same, the report skeleton starts with **Medidas**, and `board.py check` warns when no `measure` clue was recorded.
- `match.py rank --all` scores every candidate in batches instead of silently dropping those past `--max-candidates` (and the cap now warns how many were NOT searched); found when a town of 2876 candidate views was only searched in its first street.

- `gsv.py sheet` wrote its `.index.json` only after the contact sheets, so a sheet that crashed (a `--limit` of 2000 cells makes a JPEG taller than 65500 px: "broken data stream") lost a 20-minute panorama lookup; the index is now written first and sheets are paged at 450 cells.

- `measure.py survey` finds the horizon by itself when the photo has no open horizon: `detect_vanishing` (OpenCV line segments + RANSAC over the ground-level lines: kerbs, road edges, plinths) gives the vanishing point(s), the horizon row and roll, and the field of view when two perpendicular directions exist. On the street photo u1 it lands at row 528 against a hand estimate of 503-521; on photos with no straight ground lines (a hillside, a street with tangled cables) it says "horizon NOT found" and computes no distances. Tests with a synthetic street scene. Needs `opencv-python-headless` (declared in the script).
- `gsv.py sheet` retries a failed panorama lookup (3 s, 8 s, 20 s) and skips the point instead of ending a lookup of hundreds of points on one "service unavailable".

### Pattern reading

- Pattern reading: `patterns.py` with a catalog of 100+ visual patterns (`data/patterns.json`) that point to countries without reading a word: writing systems and diacritics, plate designs, bollards, warning-sign shapes and stop-sign words, utility poles, road-line colors, post boxes, roof habits. Each entry has strength, counterexamples and a compare image search. `checklist`, `search`, `show`, `match` (several patterns → country ranking), `country` (what a candidate should show).
- `board.py pattern <id> ...`: one observed clue per pattern plus country evidence (observed cap 5, also per category, so related patterns don't stack; closed lists down-weight other country candidates; never excludes; re-running a pattern updates its clue; repeated ids count once; 'also' countries are created too; script patterns down-weight other countries only with `--official` (official/public signage); warns when the board's country isn't listed or is argued against).
- `references/observe.md` section 7b and a Step 1 bullet in SKILL.md.

### Fixes (critical-bug audit, each with a regression test; 231 → 409 tests at release)
- `board.py`: the main answer could be a fine candidate inside a lower-ranked or excluded parent. `next`, `check` and `report` now walk levels coarse to fine.
- `board.py evidence`: `--against A:4` was recorded as support (and `--for A:0.3` as opposition); wrong-direction ratios are now rejected.
- `board.py apply`: ratio clamped to the clue status's cap (hard rule 9); `--lr` must be > 1; running the same lookup twice no longer counts twice; parents typed without their suffix now receive their children's support (old boards too).
- `board.py`: southern-hemisphere `--bbox`/`--covers`/`scan-bbox` values were parsed as options; `--covers` far from a candidate counted as coverage and could exclude it; board.json and result.json are written atomically; admin areas without geometry are no longer dropped by `add --from`; `check` needs verified *support* for the main answer.
- `regions.py`: a `+CC` number matched other countries' area-code tables (+44 20 → Erzurum, +86 10 → Valencia); it is now `not_applicable` there.
- `clues.py`: `territories --continent "North America"` returned nothing for France/US; Spanish continent names; driving-side words in several languages (any non-"l" word meant right); bare calling codes such as +599.
- `pose.py`: the horizon/pitch self-check had the sign inverted and told correct cameras to recalibrate; it now also models sea-horizon dip.
- `geo.py`, `sun.py`: negative coordinates inside compound arguments (`lat,lon:lat,lon`, `@bearing`, elevation ranges) crashed argparse.
- `terrain.py`: DEM bilinear sampling was half a cell off (10–40 m) and disagreed with the mosaic sampler.
- `geo.py`: alignment rays used the bearing at the far object instead of the back-bearing at the near one (meridian convergence).
- `sun.py locate --time-tol`: tolerances under 5 min were ignored and others clipped; `ratio 0` divided by zero. `pose.py check` ignored a fixed roll.
- `tiles.py`: the scan grid dropped the south/east edge strip and returned zero cells for small bboxes (crashing `sat_scan.py`); x wraps across the antimeridian; invalid y near the poles is skipped.
- `tiles.py`, `gsv.py`, `baidu_pano.py`: HTTP error bodies and truncated downloads were cached as valid images and served forever.
- `osm.py intersect` ignored regex and negated tag filters (so crossings were never found); quotes in route queries are escaped; swapped bboxes are rejected instead of returning "nothing found"; truncated cache entries are refetched.
- `gazetteer.py children --out`: same-name siblings overwrote each other (dropped candidates).
- `poi.py`: unnamed results swallowed named ones in dedupe; error JSON objects crashed.
- `match.py`: failed renders (grey placeholders) were ranked as candidates; an empty `--items` crashed.
- `imgprep.py`: boxes past the edge were padded with black (read as content by OCR); now clamped. `ocr.py` keeps the first pass label for identical text, and `--draw` works on palette/CMYK photos.
- `board.py`: candidates whose stored parent isn't on the board (a lookup's "Madrid" with only Spain listed) skipped the coarse-to-fine ranking and became the main answer inside a trailing country; they now sit under their country's candidate, rows of a country that isn't leading leave the running pool, and `apply` adds the match's country (with its ISO code) when countries are being compared (`AK1234BC` no longer answers "województwo mazowieckie" on a Ukraine board).
- `board.py apply`: re-running a lookup kept the evidence of places it no longer names (Polish matches at ×20 after `country ua`); a re-run now replaces that lookup's evidence.
- `board.py pattern` / `ingest`: intake's script and letter clues and script patterns are one observation of the writing; together they stay within the ×5 category cap (Thailand was at ×15).
- `board.py apply`: calling-code matches find a country candidate by ISO code ("España" no longer gets a duplicate "Spain").
- `board.py check`: an admin row created by `apply` with no parent was flagged as sitting "under None" with a `--parent 'None'` hint; level gaps now use the resolved parents.
- `_textclues.py`: a bare 元 counts for CN, TW, HK and MO (×2) instead of China only (人民币/RMB/CNY stay CN); German opening hours with dotted times (`Mo.-Fr. 9.00 - 18.00 Uhr`, `Fr. 9.00-18.00`) are no longer read as Swiss francs.
- KZ pack: area codes written with `+7` or `007` (`+7 727 123 4567`) are looked up instead of answering "another country's international prefix".
- Region data from the final cross-review: IN 682xxx/396xxx no longer read as Lakshadweep/DNH&DD outside their small ranges; UA 49/69 name one oblast each; GB Guernsey/Jersey/Isle of Man postcodes no longer fall back to G/I; ZA plate prefixes NT/NJ corrected and unknown prefixes refused; RU "8 (343)" no longer read as 834 Mordovia; IT Vatican (00120) and San Marino (4789x) postcodes miss; KZ accepts +7.

## v2.1 (2026-12-12)

Fixes
- `references/verify.md` and `references/skyline-fallback.md` were never linked from SKILL.md, so the mandatory confirmation checks were skipped. Both are now linked where they apply (end of Step 2, Step 5, Step 3 branches).
- Step numbers left over from v1 (8 steps) in SKILL.md, `verify.md`, `search.md`, `data-sources.md`, `clues/README.md`, `board.py` and `intake.py` now match the 6-step flow.

New
- Step 0 triage: fast path for named landmarks and legible place text, full path, photo series, chronolocation.
- `references/branches.md`: the Step 3 table moved out of SKILL.md, plus two new rows (chronolocation; several photos with one board) and the skyline-fallback row.
- Reverse search by region: Yandex + Google Lens in the user's browser outside China; `revimg.py --text-engines bingintl` (international Bing).
- `tiles.py --source pnoa` (also in `sat_scan.py`): IGN PNOA official orthophoto of Spain.
- Region pack `es` (Spain): province lookups for postal codes (01–52), landline prefixes (9xx/8xx) and provincial plates (1900–2000, old codes included); 69-item admin table (communities and provinces with co-official and OSM spellings as aliases); clue entries (postal code, landline, plates, national plate letters as an earliest date, co-official languages, road IDs, road-ID box colours, kilometre posts); `search.md` with PNOA current and historical imagery, Catastro facade photos, ETRS89/ED50; 27 lookup tests.
- Report: fixed tier words for Spanish and Chinese, and a report skeleton; final checklist gains the second-place counter-test and imagery dates.
- Frontmatter description: Spanish triggers, shorter.
