---
name: "orbis-terrae"
description: Geolocate or chronolocate one or more photos with tool-verified reasoning. intake.py runs metadata, OCR and reverse image search in one command; a candidate board (board.py) ranks clues and gives the next step; region packs look up plates, area codes and postal codes; machine ranking for satellite and street view (CLIP, DINOv2+SIFT); sun and shadow math, OSM and DEM skylines. Output is coordinates with error radius, evidence images and tiered confidence. Use when the user shares a photo and asks where or when it was taken - geolocate this / where was this taken / dónde se tomó esta foto / geolocaliza esta imagen / dónde es esto / cuándo se hizo / 这是哪 / 在哪拍的 / 帮我定位这张照片 / 网络迷踪 / 图寻 / 几点拍的.
---

# Orbis Terrae (v2.2)

Goal: find a location that **holds up under checking**. Every conclusion must point to the clue it used, the command it ran and the file it produced.

> `${CLAUDE_SKILL_DIR}` in commands means the directory containing this SKILL.md (the same for commands in references). Claude Code substitutes it automatically; in other agents, first `export CLAUDE_SKILL_DIR=<absolute path of this directory>` before running (if the shell doesn't keep variables between commands, prefix every command with it), or replace it with that path directly.

The work is split into three layers. Remember this first, then read the flow:

| Layer | Who | Tools |
|---|---|---|
| Decision: which candidates exist, how evidence is scored, whether a candidate can be excluded, what to scan next | **Script** (candidate board) | `board.py` |
| Perception: measuring (`measure.py survey`, always first), reading text, table lookups, finding targets in satellite imagery, street-view matching | **Scripts compute and rank first; you look only at the top few** | `intake.py` `ocr.py` `clues.py` `sat_scan.py` `match.py` `geo.py bearings` |
| Judgment: pulling clues out of the image, proposing hypotheses when the tables have nothing, deciding among the machine's top few | **You** | — |

The method comes from breaking down 14 photo-geolocation (网络迷踪) creator videos and 22 puzzles, plus several rounds of blind-test comparisons; the breakdown notes are not published with the repo. The lesson of v1: rules written as prose don't get executed, and two runs of the same skill version gave very different results; so v2 puts every rule that can be written as code into `board.py`.

## Hard rules (always in force; ★ = enforced by board.py, just follow it)

0. If the user says the photo isn't theirs, or the image shows a private residence or minors, ask once what it's for before continuing; when the prompt already states the source or purpose (an evaluation puzzle, a puzzle setter's hint, the user says they took it), don't ask, and go to the finest level as usual.
1. **Don't fabricate verification.** "Measured on the map", "matched street view", "±10 m" must correspond to commands actually run and files actually produced in this session. If you didn't run it, write "unverified".
2. **Precision needs a source**: an error radius ≤100 m requires the intersection of two independent constraints, or a ground-level match on ≥3 invariant features. Before reporting a camera position, run a self-check: `pose.py project --horizon <sea-horizon row>` computes what the pitch should be and each feature's "expected row" for the current camera position; reconcile that with the photo (the depression angle to a target ≠ the camera's pitch; look up the camera position's elevation with `terrain.py elev` — if the height difference doesn't match the depression angles in the image, the camera position is wrong).
3. **Once you have a unique anchor, close the loop**: all later search and geometry starts from the anchor; don't go back to generic features like "blue-green lake water" or "tropical park" and pick the most famous place of that kind.
4. **Compute bearings first, then identify structures**: which block in satellite imagery is the tower or chimney in the photo is itself an interpretation. First compute its true bearing in the image with `sun.py compass` or a confirmed landmark, then use `geo.py bearings` to see which outline around the candidate camera position falls on that bearing; when nothing fits, first try both templates ("original/mirrored", "sunrise/sunset"); if not verified, only lower the tier, don't exclude.
5. ★ **List the whole category before inferring**: when inferring a region from "hill city", "tropical", "IP in a municipality", use `board.py children` to add all subordinate admin divisions as candidates, then rank them with evidence. Don't default to the main urban district, don't pick by population.
6. **Metadata and hints are hypotheses**: when EXIF, IP location, location tags or the puzzle setter's words conflict with the image, the image wins; don't invent a story to reconcile them. IP says country A but the hint or the regulation designs (plates, signs) point to another continent: intersect with `clues.py lookup territories <country A> --continent <continent>`.
7. **Self-consistency**: redo each key judgment once with a different crop or keyword set; if the two results differ by tens of kilometers or more, lower the tier.
8. ★ **If you can't pin a point, give a range + what information is missing**; when the candidates are a few discrete ones, don't take the midpoint: the main answer of `board.py report` is always the top-ranked candidate; the rest go into alternatives with discriminating tests.
9. ★ **Exclusion and confirmation use the same standard**: `board.py exclude` only accepts read/computed clues + a computed file (output of `geo.py frame`, `terrain.py`, etc.); observed and inferred clues can only down-weight via `evidence --against`, with the likelihood ratio clamped to 1/3–3 (inferred) or 1/5–5 (observed). Generating candidates from "there's an X nearby" is also filtering, and X must be something confirmed in the image. Fine-level candidates such as campuses, residential compounds and street segments must go on the board too: add a batch at once with `board.py add --from candidates.json --level area` or `board.py add --from roads.geojson --level road`, don't hand-pick; when you drop one, write `evidence --against` with a comparison image, and `check` lists candidates without a single piece of evidence (meaning nobody looked at them); a finer candidate goes under the one that contains it (a point under its street segment: `--parent`, or `board.py move`), so its support counts in that level's ranking, and `check` fails when it skips a level; labels from third-party data (tree species in a municipal inventory, an exact school-name match) can only down-weight, never justify exclusion (in two cases the ground truth was skipped by hand exactly this way). **The excluded extent must be ≤ the evidence extent**: for candidates with extent, such as districts, areas and roads, `exclude` needs `--covers lat,lon[:lat,lon]` stating which stretch the evidence covers; the script rejects coverage below half (excluding a whole road after looking at one point on it failed in two cases).
10. ★ **Population and fame are not evidence**; scan order follows "share ÷ pages" (`board.py next`): finish the small districts first, put large districts last with a page cap.

## Flow

Every step's output goes on the candidate board.

### Step 0: measure first (before triage, before anything else)

The first command on every photo is the measurement, because every later judgment (how far is that tower, how tall is that wall, from how high was it taken, is the shadow consistent) needs numbers with their uncertainty:

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/measure.py survey --image photo.jpg --source phone|eye|streetview|unknown --out-dir measure/
```

`intake.py` (Step 1) runs it as its very first step and puts the result at the top of `intake.md` (pass `--source` when you know how the photo was taken). It gives the camera height, the horizon row, the field of view (from EXIF, or a stated range) and a table of ground distances in m, km, ft and miles, **each with the assumptions it rests on**. Then:

- Inspect the selected line before trusting distances. A single vanishing direction, an interface bar or a roof edge cannot establish level ground. The support fraction measures line agreement. The approximate 95% intervals assume independent Gaussian inputs, fixed roll and a valid camera model. Verify the effective field of view after cropping.
- Put the numbers in your report, with their ranges; say which are assumptions. Never quote a single distance when the field of view or the camera height was assumed.
- When the survey says "horizon NOT found" it computes no distances: get the horizon with `measure.py vanishing` (road edges, facade lines, kerbs) or by eye and rerun with `--horizon-row`.
- Tighten as soon as the photo allows: a car, a door or a person of known size → `measure.py camheight`; two groups of perpendicular lines → `vanishing` gives the focal length; a known-size object → `range` / `height` / `scale`; a known bearing → `bearing`; shadows → `height --shadow-m`.
- Record them: `board.py clue "<what the numbers say>" --kind measure --status computed --file measure/survey.json` (`board.py check` warns when nothing was measured).

### Step 0b: triage after measurement

Decide which path the photo needs; say which one you took at the top of the work.

| The photo shows | Path |
|---|---|
| A named or famous landmark, or legible text that names the place (shop with address, station sign, plate of a street) | **Fast path**: Step 1 → if reverse search or the text names the place, go straight to Step 5 (confirm) and Step 6 (camera position and report). The board is still used: `init`, the clues, the candidate, its evidence, `check`, `report` |
| A generic scene (street, landscape, interior with a window) | **Full path**: Steps 1–6 in order |
| Several photos | Full path with one board for the set: the "photo series" row of `references/branches.md` |
| The question is *when*, not *where* | Locate first if the place is unknown (shadows and dated imagery need it), then the "chronolocation" row of `references/branches.md` |

The fast path never skips confirmation: a famous landmark has copies (replicas, theme parks, film sets, same chain), so Step 5 still needs ≥2 independent invariant features for a road and ≥3 for a building.

**Short executable form of Steps 0–3** (hypotheses with priors, falsify before searching, cheapest decisive test first, stop rule and budget per photo type): `references/judgment.md`. When reverse search finds nothing and the place seems to be in no database: `references/no-database.md`.

For generic streets with sparse clues, read `references/streets.md` before Step 1 and apply it throughout the full path. Compare street layout and small fixtures, account for correlated clues, and report street status separately from region confidence.

### Step 1: metadata, OCR and reverse search in one command

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py init --photo photo.jpg
uv run ${CLAUDE_SKILL_DIR}/scripts/intake.py photo.jpg --out-dir intake/ --board board.json [--box x0,y0,x1,y1 ...]
```

`--board` runs `board.py ingest intake/intake.json` at the end: every clue intake found goes on the board with an honest status (metadata and image-search tags inferred, text read cleanly read, the sun check computed), calling codes that two OCR readers read the same way are looked up (one reader's number is listed as a follow-up to check by eye), and country hints (writing system, country-code domain, currency, the UTC offset of the capture time) become capped evidence on the country candidates. Nothing is excluded by it. Without `--board`, run `board.py ingest intake/intake.json` yourself (`--clues-only` records the clues without evidence; a later ingest applies what it held back, once).

**Engines**: `--engines auto` (default) picks them from the text read and the GPS fix, following this table; name them yourself when you know better:

| Likely region | `intake.py --engines` | Also do |
|---|---|---|
| China, or unknown with Chinese text | `baidu,yandex` (default) | — |
| Europe, the Americas, rest of the world | `yandex` (add `baidu` only for its similar-image sheet when Yandex finds nothing) | **Google Lens in the user's browser** when a browser tool is in the session (built-in browser or Claude in Chrome): open `https://lens.google.com`, upload the photo and each tight crop, screenshot the "Visual matches" and "Exact matches" results; log hits like any other reverse-search result. Keyword searches: `revimg.py --query "<scene words in the local language>" --text-engines bingintl` |
| Unknown | `baidu,yandex`, then Lens as above if both come back thin | — |

Google Lens and Bing international cover Western sources (TripAdvisor, Google Maps photos, Flickr, local news, real-estate listings) that Baidu barely indexes. When no browser tool is available, say that Lens was skipped; it is not the same as "searched, nothing found".

`intake.py` usually takes 1–2 minutes, longer on the first run because it installs dependencies: give the command a generous timeout (10+ minutes) or run it in the background. If a command timeout interrupts it, the reverse-image-search subprocesses may still be writing into `rev/`, but `intake.md` won't be generated; don't treat it as finished.

`intake.md` contains: metadata (GPS with its warnings, XMP/IPTC place fields, drone telemetry, editing and AI-generation traces, the EXIF thumbnail when the photo was cropped); the capture time with its UTC offset and where that offset came from, the countries whose clocks showed it that day, the time hidden in the file name, and the **sun check** (where the sun and the shadows had to be if the metadata is true: compare with the photo, a mismatch means the clock, the time zone or the position is wrong); OCR text with the number of passes and backends that agree (pass=up/tile with agree 1 is a hypothesis) and what the text points to (writing system, language letters, calling codes, country-code domains, currency, street words, place names); Baidu similar images (source-site counts + numbered contact sheet); reverse-image-search labels with tiered vote counts (country, city, place) and the country-code domains of the result pages; keyword-search results for the domains and sign names read; a coverage table (which image went to which engine; what was not searched); the clue list for the board; the list of edge crops, and failed items. Search variants are the tight crops, then crops around the signs OCR found, then the flipped image. Then you do four things:

- Run `exif.py photo.jpg --check` when clocks, GPS or editing matter. Add `--shadow-bearing DEG` only for a measured ground direction from base to tip relative to true north. Report skipped checks.
- **Look at the image**: go through every crop in `edges/` (four edges, four corners); run through the checklist in `references/observe.md`; log each clue with `board.py clue "<text>" --kind <kind> --status observed|read|inferred|computed --file <zoomed crop>`. Be honest about status: text you read is read; "the building is probably 8 floors", "the road goes uphill" are inferred.
- **Read the patterns** while the country is open: `patterns.py checklist` lists designs you can recognize without reading a word (letters and diacritics, plate design, roadside bollards, warning-sign shape, stop-sign word, utility poles, road-line colors, post boxes, roof habits). Go through it with the crops, then `patterns.py search <words>` for an id and `patterns.py show <id>` for its counterexamples. Record only what you clearly see: `board.py pattern <id> [<id> ...] --file <zoomed crop>` adds one observed clue per pattern and country evidence (capped at 5, never excludes). Add `--official` only when the writing is on official/public signs or repeated across the scene: then a script pattern also down-weights the other countries (a Japanese restaurant abroad shows kana too). `patterns.py match <ids>` ranks countries before the board has any; `patterns.py country <cc>` lists what a candidate country should show, for falsification conditions; `patterns.py contrast <cc> <cc>` lists what would tell two or three leading candidates apart (rural, no text: `references/judgment.md` "Rural scenes with no text").
- When a computed result actually tests an earlier clue, link it with `clue "<result>" --kind <kind> --status computed --file <output> --resolves K1` (repeat `--resolves` for multiple clues). An unrelated computation does not resolve a pending infrastructure clue; this link records the test, not support for a location.
- **Lookup tables**: calling codes, driving side, overseas territories are global; plates, area codes, postal codes and other country tables come from region packs → `clues.py lookup <kind> <value> [--country <cc>]` (without `--country`, every pack is searched and matches from several countries are all returned). For those that resolve to an admin division, use `board.py apply --kind plate --value <plate prefix> --file <zoomed crop>` directly (adds candidates and evidence automatically; the other candidates at the same level are only down-weighted, not excluded).
- **Reverse-image-search results**: when Baidu ran, first open `rev/<name>_baidu_similar.jpg` (the top-left tile is the query image) and look for near-duplicates of the same object or the same scene; if there are any, go by number to `similar[i].from` in the JSON to see the source page; compound, development or hotel names in the labels → `poi.py "<name>" --city <city> --out pois.json` to get coordinates; for same-name hits (several campuses, several branches) put them all on the board with `board.py add --from pois.json --level area`, then check; always open the screenshots, and once a post hits, look through the rest of its photo set. Choose where to search by object type (`references/search.md`; Lens procedure there too), and the region pack's own search doc once the country is a candidate (`regions/cn/search.md`, `regions/es/search.md`).
- **Hints and metadata**: log each as an inferred clue and state how credible it is; IP location only says where the person was when posting, and the posting time is not the capture time.
- **Country-specific material**: while the country is still open, check `references/clues/global.md` (clues that separate countries). Country-specific clues, tables, preferred services and tips are in region packs (`regions/<cc>/`). Once a country is a candidate, run `regions.py show <cc>`: it prints the pack's lookups, services and a one-line index of its clue entries with line numbers; read only the entries you need. When the country is settled, `board.py country <cc>` and stop consulting `global.md`. `regions.py list` shows which packs exist; with no pack, use the global tools.

### Step 2: list all candidates, score evidence, check the next step

Give derived clues the same `board.py clue --origin ID` and attach the real file. Run `board.py provenance` before ranking. Check any changed files and count shared causes once.

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py children <parent admin area>          # municipality → all districts; country → first-level admin divisions (gazetteer.py queries OSM, with bbox)
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py evidence --clue K1 --for <candidate A>:5 --for <candidate B>:2 --against <candidate C>:0.3 --why "…" --file <comparison image>
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py rank
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py next
```

`next` only ever says one of two things:
- **Can't separate**: run discriminating tests from cheap to expensive, each one on all candidates at once — lookup tables → terrain (plain vs. hill city, `tiles.py fetch --zoom 13` or `terrain.py`) → vehicle livery (image search for "<city> <color> bus" in the local language; read route signs from the result images, compare the stripe along the bus rear by district) → street fixtures (street view per candidate built-up area) → river/road-network templates. Still can't separate after all of them: don't stop; scan in the "share ÷ pages" order it gives. `next` replaces these lines with the region pack's tips when the board's country is known.
- **Ready to narrow**: first narrow the extent to the built-up area with `board.py urban <candidate>` (or give it by hand with `scan-bbox`), then write 2–3 falsification conditions with `board.py falsify <candidate> --text "…"` (how to write them so they don't kill the right answer: `references/verify.md` section 1), then go to Step 3.

The coarse environmental-location rules still apply: terrain before river width and building color; phenology must be paired with the month; take the intersection of rare facility combinations; use species to rank regions and keep alternative habitats in play; when all you have is a land type, first narrow to that type of land with a land-cover map (`references/clues/`).

### Step 3: pick a branch to narrow down

For OCR signs, review `osm.py ocr intake/intake.json --candidate NAME --dry-run` before sending text. Remove `--dry-run` to search within the board box. See [search](references/search.md).

Open `references/branches.md` and pick every row that matches the photo; each row names its commands and the reference to read. The rows, so you know when to open it:

- unique anchor → sight-line geometry · distant mountains or skyline → `terrain.py view` · shadows or sun → `sun.py` · route numbers, rails, power lines, rivers → corridors · two or three infrastructure types → `osm.py near/intersect` · infrastructure + unnamed mountains → `terrain.py scan/ridge/fit` (ridge detector failing on cloud or snow → `references/skyline-fallback.md`) · street layout only → `osm.py street-scan` · scene elements only → `sat_scan.py grid --query` · ≥4 known points → `pose.py solve` · "X should be visible" → `geo.py frame` first · unnamed building of a known class → `osm.py find` + `gsv.py targets` + `match.py` · industrial facility type → `osm.py buildings` + `sat_scan.py points` · chain store → press releases + store locator · aerial or drone → `references/aerial.md` · how far / how tall / how deep (person, car or door of known size; camera height) → `measure.py` · walls, floors, soil, solar panels, glare, glitter paths → `patterns.py checklist --category walls|floors|ground|light`, `sun.py overlay/reflect/panel` · **when was it taken** → chronolocation row · **several photos** → photo-series row

### Step 4: finding the spot in satellite imagery — the machine ranks first

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/sat_scan.py grid --bbox <scan_bbox> --zoom 17 --preset track --multi-scale --top 30 --out sat.json --sheet sat_top.jpg --heat heat.jpg
uv run ${CLAUDE_SKILL_DIR}/scripts/poi.py "<district> <school, in the local language>" --city <city> --region <cc> --out schools.json      # seeds: --seeds schools.json boosts nearby cells
uv run ${CLAUDE_SKILL_DIR}/scripts/sat_scan.py points --points big.json --preset factory --out r.json --sheet r.jpg   # rank candidate points from osm.py buildings / poi.py
```

- Presets: track (running tracks), stadium, factory, silo, dam, bridge, quarry, solar, greenhouse, port; custom `--query`. In tests: across 300-odd cells of an urban area, more than half of the OSM-mapped running tracks made the top 30; in an old town in China where OSM is blank, a school's sports field still ranked first. **It ranks, it doesn't decide**: look at the thumbnails of the top 20–30 cells, then check them against the bearing and shape in the photo.
- Translate the image description into top-down features before looking: curved buildings, octagonal pavilion roofs, sports courts, parking spaces perpendicular to a railway; for tall buildings look at the base; imagery has a date.
- With many candidates, make a candidate table: one row per point, one column per criterion directly visible in the photo.
- Nothing in the top 30 matches: first go back to the "candidates down-weighted by inference" listed by `board.py check` and to the falsification conditions, then switch preset or go to z18, and only then widen the area.
- Imagery source: `--source google` (default) or `esri` work worldwide. Where the region card names an official orthophoto source (Spain: `--source pnoa`, IGN PNOA, often newer and sharper than Google outside cities), use it for the z18 confirmation crop and say which source and date you used. When Google and the official source disagree (a building present in one only), the dates explain it: compare with the photo's era, don't pick the one that fits.

### Step 5: confirmation — street view is ranked first too

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/baidu_pano.py scan <lat,lon> --radius 300 --out panos.json                     # the street-view script the region card names (CN: baidu_pano.py); otherwise gsv.py
uv run ${CLAUDE_SKILL_DIR}/scripts/match.py rank --query photo.jpg --panos panos.json --toward <landmark lat,lon> --spread 15 --refine sift --top 10 --out m.json --sheet m.jpg
uv run ${CLAUDE_SKILL_DIR}/scripts/match.py rank --query photo.jpg --items around.index.json --render gsv --spread-headings -30,0,30 --out m.json --sheet m.jpg
```

- `match.py` coarse-ranks by DINOv2 global similarity and fine-ranks by SIFT inliers; in tests, ground-truth street views of the same place from different years all made the top 4. Open only the top 10 and compare **invariant features** (building outline, window positions, balconies, pole positions, curbs, ridgelines), not vehicles, signs or foliage. ≥2 features for road level, ≥3 for building level. Not a single image with ≥15 inliers **doesn't mean it's wrong**: with a change of season, an old capture, or the photo taken from the sidewalk while street view was shot from the middle of the road, the ground truth had only 5 and 0–8 inliers in tests (two cases); first open the top 10 and compare invariant features, and only if none fit change `--spread-headings` or widen `--within`. The global score gets dominated by season (a blossom-season capture ranks high wherever it is), so compare against a historical capture from the same season as the photo when you can (`gsv.py sheet --date`).
- With many panorama points, group by date and road; `sheet --road <road name> --spread 60` shows one road only; older captures have a more open view.
- No street view doesn't mean you can't confirm: compare ridgelines with `terrain.py view --photo`; find a name for the candidate facility (OSM name, nearby place name + the facility-type word in the local language) and search news, encyclopedias and official-site photos to compare facade details.
- When street view is many years older than the photo, go by old buildings and permanent structures.
- Official ground-level sources count as street view where the region card lists them (Spain: the Catastro facade photo of each building). Same rules: invariant features, ≥2 for road level, ≥3 for building level.
- **Before moving on, run the checks in `references/verify.md`** (mandatory): what to compare and what not to, independence of features, the self-check of falsification conditions, and the counter-test of looking for a second place that also fits.

### Step 6: fix the camera position and write the output

Before releasing a point, record each unresolved risk with `board.py check --risk mirror --risk clock` (repeat as needed). Check for a reflected image, replica, homonym, synthetic scene, screenshot UI, crop or zoom, night or backlight, ambiguous hemisphere, absent horizon, wrong clock and false GPS. These flags persist on the board. The command cannot detect them from pixels. If later resolved, document the counter-evidence and remove only the resolved entries from the board's `risks` array.

A share measures rank among listed candidates. It cannot establish confidence. Use positive, independent observations and a counter-test. `report --merge` clears the top-level point and radius on a blocked result, with `confidence: unlocated`. Supply a defensible `search_bbox` (south, west, north, east) or leave the worldwide default. Report “sin ubicar” in Spanish. Only an explicit `CITY POINT ALLOWED` permits a labelled city extent with its radius, at most `media`. See [judgment](references/judgment.md). Check for remaining failures in `check` separately. File existence alone cannot establish independence.


- Look back: at the matching street-view point, turn 180° and see what's on the photographer's side.
- A camera position needs two independent constraints (`geo.py intersect` sight-line intersection, `geo.py line` alignment line, `pose.py` multi-point solve, camera height, reverse street view); with only one, building-level confidence is at most "medium".
- When there's no measurable shadow, use lit faces for the heading: `sun.py facing --at <lat,lon> --time <ISO-with-offset> --lit left --shaded camera`. For photos taken from a car, boat or train, state the direction of travel.

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py check                      # before concluding: do exclusions have files, does the main answer have verified evidence, which clues went unused
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py report --merge result.json # main answer = top-ranked; alternatives, exclusions and unused clues are written into result.json automatically
uv run ${CLAUDE_SKILL_DIR}/scripts/evidence.py spec.json --out evidence.jpg
```

Show `evidence.jpg` to the user together with the answer, without waiting to be asked. A road-level claim from satellite imagery needs a ≥z18 crop, not a z17 glance.

Output:
1. One-sentence conclusion: place + camera position + heading (+ direction of travel and capture time, where applicable)
2. Coordinates: WGS84, plus the local datum when the region card names one and it differs from WGS84 by more than the error radius (`geo.py convert`), **with error radius**
3. Evidence image (satellite image marking the camera position and heading wedge + comparison images)
4. Reasoning chain: clue → inference → **commands actually run and files produced** → extent
5. Tiered confidence (table below). **Rate each level separately; the tier you report is the finest level rated "medium" or above**: a low building level doesn't drag down a high area level
6. Excluded candidates and reasons, alternatives and discriminating tests, clues not used or not resolved (generated by `board.py report`)
7. When you can't pin a point: which level is settled + what information is still needed

Use English for tool messages and generated labels. Preserve source text (OCR, place names, service responses) verbatim as evidence; explain or translate it for the reader. Write the agent's final report, its headings included, in the user's language, with these fixed terms so tiers read the same in every report:

| Language | high / medium / low | city / area / road / building / floor | unverified |
|---|---|---|---|
| Chinese | 高 / 中 / 低 | 城市 / 片区 / 路 / 楼 / 楼层 | 未验证 |
| Spanish | alta / media / baja | ciudad / zona / calle / edificio / planta | sin verificar |
| Other | translate once at the top of the report and keep the same words throughout | | |

Report skeleton (in the user's language; Spanish shown):

```
**Medidas:** altura de cámara <m>, horizonte, distancias clave en m/km/ft/mi con su rango y qué se supuso
**Conclusión:** <lugar>, cámara en <punto>, mirando al <rumbo>° (<hora/fecha si aplica>)
**Coordenadas:** <lat, lon> WGS84 ± <radio> m
**Confianza:** ciudad alta · zona alta · calle media · edificio baja → nivel reportado: calle
**Cadena de razonamiento:** pista → inferencia → comando y archivo → alcance (una línea por paso)
**Descartados y alternativas:** <de board.py report>
**Qué falta para afinar:** <la prueba que separaría las alternativas>
```

| Level | High | Medium | Low |
|---|---|---|---|
| City | Text, plates, area codes or a confirmed anchor | Several independent weak clues agree | A single weak clue, or only the hint |
| Area | A unique facility or landmark matches ≥3 top-down features in satellite imagery (whole candidate area checked, no second match) | The most similar spot in the candidate area, with candidates still unchecked | Inferred |
| Road | Ground-level match on ≥2 unique features | Layout consistent, 1 unique feature; **when there is no ground-level imagery at all**: area level high + bearing self-check passed | Satellite layout only |
| Building | Two independent constraints + ground-level match on ≥3 features | One of the two | Inferred |
| Floor | Two kinds of reference agree | A single reference | Don't give |

## Budget and stopping conditions

- `intake.py` counts as one call; after three distinct keyword sets without useful hits, leave that branch and try a different clue.
- **While candidates still can't be separated, don't scan any point one by one** (when `board.py next` says "can't separate", do the discriminating tests first); if they still can't be separated after the cheap tests, scan in the order it gives, the first 3 pages of each candidate's built-up area first.
- Scanning and confirmation always rank first: look at the top 30 cells from `sat_scan.py` and the top 10 images from `match.py`; widen only when all of the top ones are wrong, instead of paging through.
- Run `osm.py coverage` before enumerating candidates with OSM: districts with sparse data get silently excluded; switch to `sat_scan.py grid` and say so in the conclusion.
- Scan panoramas in batches of at most 500 points per area. When a batch or several areas yield no match, review candidate generation, search coverage and down-weighted candidates; then change the approach or widen the justified search scope. A fixed number of unmatched areas is not a reason to end the investigation.
- A failed or unavailable service blocks that route, not the whole investigation. Consider other feasible sources or methods; do not repeat unchanged failing requests.
- Before stopping, `board.py check`: go back through the top 20 candidates, in ranking order, that were down-weighted by inference but not excluded.
- Conclude when evidence supports the requested location level, the user asks to stop or a user-set budget is reached, or no remaining feasible action is likely to distinguish the candidates. If unresolved, use `board.py report` to state the supported level, actual search coverage, attempted routes, blockers and missing evidence; do not invent a coordinate or precision to finish.

## Runtime environment

- Python 3.10+, `uv`, and `curl`. Always use `uv run ${CLAUDE_SKILL_DIR}/scripts/xxx.py`; each script declares its dependencies. `scripts/` in references is relative to this skill directory.
- On first setup or after a runtime failure, run `uv run ${CLAUDE_SKILL_DIR}/scripts/doctor.py`; add `--network` to check service reachability. Read the English checks and fixes before starting an expensive scan. It uploads no photos and does not load ML models.
- Reverse image search uses local Google Chrome, with automatic fallback to Playwright Chromium (`uvx playwright install chromium`). If neither starts, use `intake.py --no-rev` and report the skipped search. OCR prefers Apple Vision on macOS and uses RapidOCR elsewhere or as a fallback; when Tesseract is installed it reads the languages the first backend can't (Cyrillic, Thai, Arabic, Greek, Korean, accented Latin): `doctor.py` lists its languages.
- `match.py` and `sat_scan.py` install ML dependencies and download model weights on first use. Allow extra time and disk space.
- Cache goes to `.geo-cache/` in the current directory; the candidate board is `board.json` in the current directory. Script list and data sources: `references/data-sources.md`.
- macOS has no `timeout` command; in zsh `$var` doesn't word-split, so use `bash -c` or `${=var}` in loops. A province-wide Overpass query can take several minutes; run it in the background.
