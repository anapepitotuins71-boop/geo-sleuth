# geo-sleuth v2.2 Improvement Plan

Ranked by **value / effort** within each section. All bugs were directly traced and reproduced against v2.1 (read-only).

---

## 1. Real Bugs

1. **Inverted pitch/horizon sign in mandatory camera self-check** — [pose.py:301,304](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/pose.py#L300-L308) *(Certain)*
   - **Breaks**: `project()` ([L61-73](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/pose.py#L61-L73)) and `sanity()` [L318](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/pose.py#L318) place the true horizon at `H/2 + f*tan(pitch)` (positive `pitch` = looking up), but L301 uses `-` and L304 uses `atan2(H/2 - horizon_row, f)`.
   - **Trigger**: Any non-level shot passed to `pose.py project --horizon <row>` (e.g., `pitch=-10°`, `H=1000`, `f=1000`, true horizon at row `324`) prints a false `20.0°` contradiction telling the agent to flip pitch sign—while L318 prints `expected row 324, off by 0 px`.
   - **Fix**: Change L301 to `H / 2 + f * math.tan(math.radians(pitch))` and L304 to `math.degrees(math.atan2(float(horizon_row) - H / 2, f))`.

2. **EXIF GPS and `DateTime` ignored in `intake.md`** — [intake.py:250-251](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/intake.py#L250-L255) vs [exif.py:59,69](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/exif.py#L58-L70) *(Certain)*
   - **Breaks**: `exif.py` outputs `gps_wgs84`, `gps_gcj02`, and fallback `DateTime`, while `intake.py` checks `gps`/`GPS`/`datetime`/`DateTimeOriginal`.
   - **Trigger**: A photo with GPS EXIF and `DateTime` (or `focal_35mm`) but no `DateTimeOriginal` prints `"No metadata"` with raw JSON truncated to 300 chars.
   - **Fix**: Check `gps_wgs84`, `DateTimeOriginal`, `DateTime`, `focal_35mm`, `make`, and `model`.

3. **Foreign `+CC` area-code collisions & Spain greedy `key_pattern`** — [regions.py:137-149,181](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/regions.py#L131-L189), [es/area_codes.json:11](file:///home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/data/area_codes.json#L11) *(Certain)*
   - **Breaks**: `digits_only` strips `+` before prefix matching; `cn/tr/kz/il/kr/lk` lack `drop_prefix`; `es` uses greedy `^[89]\d{1,2}`.
   - **Trigger**: `clues.py lookup area-code "+90 212 555 12 34"` or `"+7 727 250 1234"` misses TR/KZ and returns China (`0902` Hami / `0772` Liuzhou). `"+34 91 555 12 34"` matches both China (`0349` Shuozhou) and Madrid with a false `"only '91' matched; '5' is not in the table"` warning; `"911"` also matches Madrid.
   - **Fix**: Return `not_applicable` when a leading `+` isn't stripped by `drop_prefix`; add `drop_prefix` to `cn/tr/kz/il/kr/lk`; change `es` `key_pattern` to `^(?:[89][13](?=\d{7}$|$)|[89]\d{2}(?=\d{6}$|$))`.

4. **Accented/co-official names duplicate and self-penalize on the board** — [board.py:400,975](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py#L392-L406), [gazetteer.py:408](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/gazetteer.py#L406-L412) *(Certain)*
   - **Breaks**: `cmd_children` matches OSM names to `admin.json` via `_norm()` only (no aliases/accent folding), leaving `València`/`Catalunya` with `cid=None, country="ES"`. In `apply`, `_ensure()` ([L975](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py#L975)) only folds accents when `not c.get("country")`.
   - **Trigger**: `board.py apply --kind postal-code --value 46001 --country es` on OSM children `València`/`Castelló` creates a bbox-less duplicate `Valencia` (99.5% share) and penalizes real `València` (`lr=1/20` → 0.2%). `gazetteer.py:408` similarly emits ghost no-bbox entries for alias spellings.
   - **Fix**: Resolve via `regions.admin_find()` / `fold_name()` + aliases in `board.py` and `gazetteer.py`.

5. **`osm.py intersect` returns 0 results for regex/negated `--a`** — [osm.py:337-338,596-605](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/osm.py#L596-L605) *(Certain)*
   - **Breaks**: `_match()` parses only `["k"="v"]` and `["k"]`; regex/negation clauses are skipped, returning `True` for every element so `B` becomes `[]`.
   - **Trigger**: `--a '["highway"~"^(motorway|trunk)$"]'` → `B 0 lines: no crossing points possible`.
   - **Fix**: Support `~`, `!=`, `!~` in `_match()` (or fetch `.a` and `.b` separately).

6. **`geo.py frame_predict` inflates ASL heights ~25×** — [geo.py:358-362](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/geo.py#L358-L363) *(Certain)*
   - **Breaks**: [geometry.md:288](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/geometry.md#L288) allows `h` and `--cam-h` in ASL, yet L361 computes `atan2(p["h"], dist)` using raw `p["h"]` and ignores `top <= 0` below-horizon occlusion.
   - **Trigger**: 25 m building in Madrid (`cam_h=650`, `h=675`, 500 m away) yields `53.45°` / `1168 px` (actual: `2.86°` / `43 px`).
   - **Fix**: Accept explicit structure height AGL (or subtract ground elevation) and set `height_px=0` when `top <= 0`.

7. **Permanent HTTP-error cache poisoning in `tiles.py` & `gsv.py`** — [tiles.py:48-54](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/tiles.py#L48-L54), [gsv.py:51-60](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/gsv.py#L51-L60) *(Certain)*
   - **Breaks**: Both omit `curl -f`, atomic writes, and `Image.open` checks (already fixed in [terrain.py:93-103](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/terrain.py#L93-L103)).
   - **Trigger**: Any HTTP 403/429/500 HTML >1 KB is cached forever; `gsv.render` silently returns gray panels scored by `match.py`.
   - **Fix**: Add `curl -f`, validate decoded image bytes, and write atomically via temp file + `os.replace`.

8. **`sun.py compass` crashes on ISO offsets & single `--hfov`/`--elev`** — [sun.py:456,461-462,486](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/sun.py#L450-L487) *(Certain)*
   - **Trigger**: `--time 2025-03-14T18:30+03:00` (`ValueError` on `int("30+03")`) or `--hfov 65` (`ValueError` unpacking `h0, h1`).
   - **Fix**: Parse timestamps with `datetime.fromisoformat()`/`_to_utc()` and accept scalar `--hfov`/`--elev`.

9. **Smaller verified bugs** *(Certain)*:
   - [match.py:283](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/match.py#L283): `and`/`or` precedence causes `IndexError` on empty `--items []` without `--render`.
   - [revimg.py:305](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/revimg.py#L305): hardcodes `locale="zh-CN"` even for `--text-engines bingintl`.
   - [baidu_pano.py:190](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/baidu_pano.py#L189-L191) & [sat_scan.py:160](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/sat_scan.py#L160): crash on empty input lists (`height=0`; `np.concatenate([])`).
   - [ocr.py:80-83](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/ocr.py#L80-L83): `RapidOCRBackend` silently ignores `--langs` (non-macOS users get zh+en with no warning).

---

## 2. Method & Documentation Gaps

1. **Broken road command in 4 packs**: [es/clues.md:48,55,62](file:///home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/clues.md#L48-L62), [es/region.json:54](file:///home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/region.json#L54), [il/clues.md:18](file:///home/pepito/geo-sleuth/skills/geo-sleuth/regions/il/clues.md#L18), [tr/clues.md:39](file:///home/pepito/geo-sleuth/skills/geo-sleuth/regions/tr/clues.md#L39), and [kz/clues.md:48](file:///home/pepito/geo-sleuth/skills/geo-sleuth/regions/kz/clues.md#L48) tell the agent to run `osm.py route --ref <ID>` for highways, but [osm.py:795](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/osm.py#L794-L799) defaults `--kind` to `bus` (omitting `road` from `--help`), returning 0 hits. Support `--kind road` explicitly or switch those docs to `osm.py along --line '["highway"]["ref"="<ID>"]'`.
2. **Stale links & contradictions after v2.1**:
   - [search.md:48](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/search.md#L48) says `revimg.py --query` runs on "Chinese engines only" (contradicts [SKILL.md:65](file:///home/pepito/geo-sleuth/skills/geo-sleuth/SKILL.md#L65) `bingintl`); [search.md:42](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/search.md#L42) cites old v1 "steps 6 and 7".
   - [verify.md:113](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/verify.md#L113) checklist says "All four bearing self-check items passed", dropping items 5–6 of §3 ([L40-42](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/verify.md#L40-L42): bearing-first ID; mirror/sunrise check).
   - [branches.md:16,20](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/branches.md#L16-L20) route `sat_scan.py` and `osm.py buildings` to `search.md` (neither appears there); [L24](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/branches.md#L24) skips [verify.md:86](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/verify.md#L86) ("Historical imagery").
   - [SKILL.md:94](file:///home/pepito/geo-sleuth/skills/geo-sleuth/SKILL.md#L94) points to a non-existent land-cover map; [geometry.md:173-182](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/geometry.md#L173-L182) puts `7.6` before `7.5`; [sky.md:127](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/sky.md#L127) refers to a satellite list in `sun.py` that `--help` never prints and `--sat` doesn't accept by name.
3. **Verification bypasses in `board.py`**: `_covers_ratio()` ([board.py:722-735](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py#L722-L735)) checks only distance between `--covers` endpoints, never whether they intersect the candidate's `bbox`. `cmd_check()` ([L850-867](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py#L850-L867)) doesn't warn when `falsify` conditions or second-place counter-tests are absent. Multi-photo series ([SKILL.md:48](file:///home/pepito/geo-sleuth/skills/geo-sleuth/SKILL.md#L48)) have no `--photo` field on clues/evidence.
4. **Agent cognitive load**: [SKILL.md:33](file:///home/pepito/geo-sleuth/skills/geo-sleuth/SKILL.md#L33) packs 6 rules into one ~250-word paragraph (split into bullets). [geometry.md](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/geometry.md) (298 lines) mixes core tools with a ~90-line viaduct+mountain pipeline (extract to `skyline-fit.md`). [clues/global.md](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/clues/global.md) gives Central Asia a third of the file while omitting high-ROI non-text global discriminators (script matrix, EU blue-band plates, yellow vs white centerlines, bollards, utility poles).
5. **Missing techniques**: chronolocation tooling (Esri Wayback tile dates, Open-Meteo archive weather check, date-range summary in `sun.py when`); non-Google street-level sources (Panoramax for France/EU, Mapillary, Yandex Panoramas for post-Soviet/TR); social/camera filename timezone patterns (WhatsApp `IMG-YYYYMMDD-WAxxxx`, Pixel UTC `PXL_...`).

---

## 3. Region Packs

### Factual Errors & Omissions in Existing Packs
- [regions/es/data/area_codes.json:171-212,556-597](file:///home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/data/area_codes.json#L171-L212): Under Spain's CNMC *Plan Nacional de Numeración Telefónica*, Ceuta shares Cádiz's geographic zone (`956`, `856`) and Melilla shares Málaga's (`952`, `951`, `852`, `851`). The table omits Ceuta from `856`, omits Melilla from `951`/`851`/`852`, wrongly marks Ceuta (`956`) and Melilla (`952`) `"unverified": true`, and corrupts `91`/`81`/`93`/`83` lookups via greedy `key_pattern`.
- [regions/es/data/plates.json](file:///home/pepito/geo-sleuth/skills/geo-sleuth/regions/es/data/plates.json): Lists pre-1926 obsolete codes (`ALB`, `CAC`, `CAS`, `SEG`, `TER`, `PA`, pre-1926 `TE`), but omits `ME` (Melilla/Ceuta 1917–1926 before splitting into `ML`/`CE`, Real Decreto 16 June 1926).
- Plus the `osm.py route` road errors (`es`, `il`, `tr`, `kz`) and missing `drop_prefix` (`cn`, `tr`, `kz`, `il`, `kr`, `lk`) above.

### Highest-Value Packs Next
1. **Promote high-traffic stubs (`mx`, `us`, `jp`) to full tables**: Currently 5/17 packs (`us`, `ca`, `mx`, `jp`, `mm`) have no tables or `admin.json`. Adding LADA/CP/plates for **`mx`**, NANP/3-digit ZIP/Interstates for **`us`**, and kanji plate offices/`0X` area codes/postal prefixes for **`jp`** yields immediate wins.
2. **Western/Central Europe (`pt`, `fr`, `de`, `it`, `gb`)**: **`pt`** first for Iberian disambiguation with `es` (4+3 CP, `2xx` area codes, yellow date band on plates); **`fr`** (2-digit *département* across plates/postcodes + IGN Géoportail + Panoramax); **`de`** (ultra-granular *Kfz-Kennzeichen* + PLZ + Vorwahlen); **`it`** (2-letter province plates + CAP); **`gb`** (postcodes + DVLA memory tags).
3. **Latin America (`ar`, `co`, `br`, `cl`)**: **`co`** (municipality printed directly on plates + 6-digit postal), **`ar`** (24 provinces, area codes, CPA letter, RN/RP routes), **`br`** (27 states, 2-digit DDD, CEP prefixes), **`cl`** (regions, Ruta 5 km posts).
4. **Russia (`ru`)**: 2/3-digit plate region codes (`01–99`/`1xx`/`7xx`) and Cyrillic disambiguation against the existing 5 Central Asia packs.

---

## 4. Missing Tests for Riskiest Code

1. **`pose.py` (0 math tests)**: Add `test_pose.py` for `project()`/`sanity()` horizon sign (`pitch < 0` and `> 0`), `solve()`, `check()`, `mc_radius()`, and `leave_one_out()`.
2. **`geo.py` (0 tests)**: Add `test_geo.py` for `frame_predict()` (ASL vs AGL, below-horizon `top <= 0`), `convert()` WGS↔GCJ round-trip, `intersect_with_error()`, `occluders()`, and `spacing()` wrap across North.
3. **`tiles.py` & `gsv.py` / `baidu_pano.py`**: Regression tests verifying HTTP 403/429/500 HTML replies are never cached and `baidu_pano.sheet([])` doesn't crash.
4. **[test_regions.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/tests/test_regions.py)**: Cross-country `+CC` area-code lookups (`+34`, `+90`, `+7`, `+82`, `+972`) asserting zero Chinese false positives and clean `note` on Madrid/Barcelona numbers.
5. **[test_board.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/tests/test_board.py)**: `children` + `apply` round-trip with accented/co-official names (`València`/`Catalunya`), `exclude --covers` outside-bbox rejection, and `cmd_check`.
6. **[test_runtime.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/tests/test_runtime.py)**: Assert `intake.md` renders `gps_wgs84` and `DateTime` from `exif.py`.
7. **[test_osm.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/tests/test_osm.py), [test_sun.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/tests/test_sun.py), [test_match.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/tests/test_match.py)**: `_match()` with `~`/`!=`/`!~`; `sun.py compass` ISO offsets, single `--hfov`, and NOAA reference checks; `match.py` empty `--items []`.

---

## Top 10 for v2.2

1. Fix inverted horizon pitch sign in [pose.py:301,304](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/pose.py#L300-L308) and add `test_pose.py`.
2. Fix [intake.py:250-251](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/intake.py#L250-L255) EXIF `gps_wgs84`/`DateTime` keys and add a regression test.
3. Fix unstripped `+CC` handling in [regions.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/regions.py#L131-L189), add `drop_prefix` to `cn/tr/kz/il/kr/lk`, and fix `es` `area_codes.json` (`key_pattern` + Ceuta/Melilla).
4. Fix `osm.py` road corridors (`--kind road` + docs in `es/il/tr/kz`) and `_match()` regex/negation in `intersect`.
5. Fix alias/accent deduplication in [board.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/board.py#L392-L406)/[gazetteer.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/gazetteer.py#L406-L412) and validate `--covers` intersects candidate `bbox`.
6. Prevent HTTP-error cache poisoning in [tiles.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/tiles.py#L48-L54) and [gsv.py](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/gsv.py#L51-L60) (`curl -f`, decode check, atomic replace), plus empty-list crashes in `match.py`/`baidu_pano.py`.
7. Fix [geo.py:358-362](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/geo.py#L358-L363) ASL height bug and [sun.py:456-486](file:///home/pepito/geo-sleuth/skills/geo-sleuth/scripts/sun.py#L450-L487) `compass` parsing; add `test_geo.py` and `sun.py` tests.
8. Reconcile v2.1 doc drift (`search.md`, `verify.md`, `branches.md`, `SKILL.md:33,94`, `geometry.md`, `sky.md`) and fix `revimg.py:305` `bingintl` locale.
9. Upgrade `mx`, `us`, and `jp` stubs to full table-backed packs, then add `pt`, `fr`, `de`, and `ar`/`co`.
10. Expand [clues/global.md](file:///home/pepito/geo-sleuth/skills/geo-sleuth/references/clues/global.md) with non-text visual discriminators and add chronolocation helpers (date-range summary in `sun.py when`, Wayback/Open-Meteo workflow).
