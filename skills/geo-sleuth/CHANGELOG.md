# Changelog

## v2.2 (unreleased): intake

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
