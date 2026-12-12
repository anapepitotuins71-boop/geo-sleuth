# Changelog

## Unreleased

New
- Pattern reading: `patterns.py` with a catalog of 100+ visual patterns (`data/patterns.json`) that point to countries without reading a word: writing systems and diacritics, plate designs, bollards, warning-sign shapes and stop-sign words, utility poles, road-line colors, post boxes, roof habits. Each entry has strength, counterexamples and a compare image search. `checklist`, `search`, `show`, `match` (several patterns → country ranking), `country` (what a candidate should show).
- `board.py pattern <id> ...`: one observed clue per pattern plus country evidence (observed cap 5, also per category, so related patterns don't stack; closed lists down-weight other country candidates; never excludes; re-running a pattern updates its clue; repeated ids count once; 'also' countries are created too; script patterns down-weight other countries only with `--official` (official/public signage); warns when the board's country isn't listed or is argued against).
- `references/observe.md` section 7b and a Step 1 bullet in SKILL.md.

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
