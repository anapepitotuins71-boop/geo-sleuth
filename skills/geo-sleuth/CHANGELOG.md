# Changelog

## Unreleased

New
- Pattern reading: `patterns.py` with a catalog of 100+ visual patterns (`data/patterns.json`) that point to countries without reading a word: writing systems and diacritics, plate designs, bollards, warning-sign shapes and stop-sign words, utility poles, road-line colors, post boxes, roof habits. Each entry has strength, counterexamples and a compare image search. `checklist`, `search`, `show`, `match` (several patterns → country ranking), `country` (what a candidate should show).
- `board.py pattern <id> ...`: one observed clue per pattern plus country evidence (observed cap 5; closed lists down-weight other country candidates; never excludes; warns when the board's country isn't listed).
- `references/observe.md` section 7b and a Step 1 bullet in SKILL.md.

Fixes (critical-bug audit, each with a regression test; 231 → 328 tests)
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
