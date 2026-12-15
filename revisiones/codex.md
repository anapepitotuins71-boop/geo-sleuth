## 1. Real bugs

High confidence in each finding. I reproduced the failures with read-only CLI calls or in-memory fixtures. The full `uv` suite was outside this read-only review.

| Value / effort | Finding, trigger, and fix |
|---|---|
| Critical / medium | **Exclusion accepts evidence from elsewhere.** A road with bbox `40,-4,40.01,-3.99` gets 99.5% “coverage” from `41,-4:41.01,-3.99`. The calculation compares lengths without testing overlap, and a missing bbox bypasses the threshold. Intersect verified coverage with candidate geometry and require full coverage for whole-candidate exclusion. [board.py:548](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py:548), [coverage calculation](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py:722) |
| Critical / medium | **`geo.py frame` can exclude a valid viewpoint.** With heading 0°, HFOV 60°, width 1000, camera height 100 m and `--pt Shed:0.0001,0:h=2:w=2` from `0,0`, it says “fully in frame” and “absence can exclude.” A level camera sees the shed far below the image. Require vertical bounds and pitch before allowing absence-based exclusion. Return unknown when visibility cannot be established. [geo.py:339](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/geo.py:339), [exclusion verdict](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/geo.py:942) |
| High / low | **`board.py check` can pass without supporting evidence.** One city with a read clue at LR 0.5 and `--file missing.jpg` passes. It counts refutation as verification and ignores the missing file. A board that prints `FAIL` also exits 0. Require positive, file-backed verification and return nonzero on failure. [board.py:179](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py:179), [check](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py:827) |
| High / low | **Pose horizon check reverses pitch.** At +10° pitch, zero roll, 800 px image height and 500 px focal length, the projector puts the horizon at row 488. The self-check predicts 312 and diagnoses a 20° error. Use the projector’s sign convention and reuse its projection for feature rows. [pose.py:293](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/pose.py:293) |
| High / medium | **Intake reuses evidence from an earlier photo.** Reuse `--out-dir` with a different photo, a failed OCR run and an old reverse-search JSON. The new report includes the old OCR text and city votes. Collect artifacts from a per-run directory or manifest. Also recognize `gps_wgs84`, which currently produces “No metadata” on GPS-only photos. [intake.py:205](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/intake.py:205), [GPS check](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/intake.py:249) |
| Medium / low | **Small scans vanish.** At z17 with 320 px cells, bbox `40,-4,40.0001,-3.9999` produces zero centers. Generate at least one center per axis for every valid nonempty bbox, cover the trailing edges, and validate spacing. [tiles.py:173](/home/pepito/geo-sleuth/skills/geo-sleuth/scripts/tiles.py:173) |

## 2. Method gaps

- **High / low — Put one verification gate on both paths.** Fast triage jumps past Step 2’s pre-registered falsification. Step 6 runs `check` before generating the image it requires. The final checklist says four bearing checks while §3 has six. Generate evidence first, then gate the claimed tier on applicable checks, independent support, and a runner-up test with recorded search extent. Give horizonless shots an explicit calibration route. [SKILL.md:40](/home/pepito/geo-sleuth/skills/geo-sleuth/SKILL.md:40), [Step 6](/home/pepito/geo-sleuth/skills/geo-sleuth/SKILL.md:131), [verify.md:109](/home/pepito/geo-sleuth/skills/geo-sleuth/references/verify.md:109)
- **High / low — Make examples executable.** Step 5 implies `gsv.py scan` exists and presents Baidu-only `--road`/`--spread` without qualification. Use `gsv.py targets` → `.index.json` → `match.py --items --render gsv`. Add missing `--out-dir` to Bing and `--out` to PNOA examples. Make the 6,100-word geometry guide load by linked subsection. [SKILL.md:119](/home/pepito/geo-sleuth/skills/geo-sleuth/SKILL.md:119), [Spain search.md:8](/home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/search.md:8)
- **High / medium — Record provenance and time intervals.** For an exact reverse hit, trace reposts to the earliest verifiable publication or archive snapshot and use it as an upper bound. Combine it with a documented opening or construction lower bound. Record capture, imagery, and publication dates separately. For series, track pose and time per photo and link locations only after testing shared landmarks or route continuity. [branches.md:24](/home/pepito/geo-sleuth/skills/geo-sleuth/references/branches.md:24)

## 3. Region packs

- **High / low–medium — Correct Spain.** `50686` returns Zaragoza despite Petilla de Aragón being in Navarra. Preserve full-code exceptions before province-prefix fallback. `CC 50 24` returns Cáceres even though it is an official example of a green consular plate. Preserve plate layout and colour where available and return ambiguity for bare `CC` plus digits. The road clue wrongly groups AP-1/AP-2/AP-4 among Madrid radials. Update the 8xx caveat for the 2026 removal of geographic nomadic numbering. [Postal table:14](/home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/data/postal_codes.json:14), [plate table:8](/home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/data/plates.json:8), [Spain clues:18](/home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/clues.md:18), [Navarra](https://administracionelectronica.navarra.es/IDECAL.OpenData.Web/Detalle.aspx?codigo=2030000), [vehicle regulation](https://www.boe.es/biblioteca_juridica/codigos/pdf/418_Reglamentacion_de_Vehiculos.pdf#page=195), [Transport Ministry](https://boletinestadistico.transportes.gob.es/?orden=06000000), [numbering resolution](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-9431)
- **High / medium — Expand Mexico first**, starting with LADA and postal lookups plus dated plate examples. **Portugal second** for Iberian disambiguation and historical orthophotos, then **France** for dated IGN imagery. Follow with **Argentina and Colombia**, prioritizing road references, address conventions and official map sources. This order reflects Spanish-language coverage and source availability. [Mexico numbering](https://www.ift.org.mx/comunicacion-y-medios/marcacion-a-10-digitos), [Portugal DGT](https://www.dgterritorio.gov.pt/Portugal-Visto-do-Ceu), [France IGN](https://remonterletemps.ign.fr/faq), [Argentina IGN](https://www.ign.gob.ar/AreaServicios/Argenmap/introduccion), [Colombia IGAC](https://sigi.igac.gov.co/colombia-mapas/como-descargar-e-imprimir-un-mapa/index.html)

## 4. Missing tests

- **Critical / low–medium.** CLI regressions for off-site coverage, missing extent, negative-only evidence, and failure exit status. Add synthetic geometry cases for vertical clipping, occlusion, and positive and negative pitch.
- **High / low.** Reuse one intake directory across two photos with a failed second OCR/search. Assert zero stale evidence and correct reporting of GPS-only metadata. Check tiny and edge-aligned scan extents.
- **High / medium.** Run documented commands against mocked providers. Include valid PNOA JPEGs, XML errors, blank cells, and a fast-path case with a plausible replica that must reach the counter-test.

## Top 10 for v2.2

1. Require spatially valid exclusion coverage.
2. Disable frame-based exclusion without verified visibility.
3. Make board verification enforceable by callers.
4. Isolate intake artifacts by run.
5. Correct pose horizon math.
6. Unify verification gates and repair command examples.
7. Fix scan-grid coverage and add offline regressions.
8. Correct Spain’s lookup data and road guidance.
9. Add archived-source date bounds and per-photo tracking.
10. Upgrade Mexico, then add Portugal and France.