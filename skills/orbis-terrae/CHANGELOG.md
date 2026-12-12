# Changelog

## v2.2 (unreleased)

### Indoor mode

Photos taken inside homes, rooms and shops, and views out of a window.

- `scripts/indoor.py` and `data/indoor.json`: about 90 indoor clues in 11 categories (sockets, switches, bulbs, certification marks, heating, windows and doors, floors, bathroom and kitchen, brands, view). Weak by design: ×1.3–2.5 per clue, ×3 per category, ×4 in all per country, never below ÷3.
- `board.py indoor --mode private|window|public|street` and `board.py indoor <id>`; `next` and `check` know the mode.
- Privacy limit in code: a private interior or window view stops at the neighbourhood. The board refuses finer candidates, `report` answers from the district level or coarser, rounds coordinates, widens the radius and writes the privacy line.
- `references/indoor.md`, SKILL.md rule 11 and the indoor path in Step 0, `KNOWN_LIMITS.md` section 8, `tests/test_indoor.py`.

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
