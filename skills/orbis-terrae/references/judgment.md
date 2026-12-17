# Judgment layer, short form (Steps 0–3)

The executable version of SKILL.md Steps 0–3 for photos where tables and reverse search give nothing. Each line is a command or a decision you can check afterwards on the board. Learnt on three street-view screenshots that resisted (u1 Aragón village, u2 Catalan town entrance, u3 Mediterranean rural road): see `informes/opus-metodo.md` in the repository.

## The loop

1. **Measure** — `measure.py survey` (horizon from `vanishing` when the survey says "NOT found"), then whatever the frame allows: `camheight` from a car, `height`/`scale` from a door, `ground` for distances. One `board.py clue --kind measure --status computed`.
2. **Observe before naming** — ≥30 micro-clues, each with its status (`read` / `observed` / `inferred`) and a zoomed crop (`imgprep.py zoom`). Include negatives ("no palms", "no mountains above the roofs"). Clues from one cause get the same `--group` (climate, building tradition, one sign); a clue that only means something together with another gets `--depends` (a date coverage table + a bare tree).
3. **Hypotheses** — ≥5 rivals on the board with honest `--prior` (they are normalised, so write them to sum to 1): the owner's hint, the boring alternative ("another town of the same region"), a "same name elsewhere", and a "not what it seems" (owner wrong, replica, user upload, mirrored). A hint is one hypothesis among them, never the frame (hard rule 6).
4. **Falsify first** — `board.py falsify` 2–3 conditions for each of the top 2 **before** their first search (`check` warns when one was written after support appeared). Write them from the photo alone: layout order of facades, which side of the road, the season a capture must have.
5. **Cheapest decisive test first** — before each command, one line: which hypotheses it separates and what it costs. Order: lookups and dates (seconds) → coverage and capture dates (`gsv.py near` → `dates_seen`) → OSM/cadastre filters (minutes) → street-view ranking of a whole town (tens of minutes: `gsv.py cover --bbox <town> --spacing 25` lists every panorama, OSM-mapped or not, then `match.py rank --all`; ~750 panoramas per small town, ~8000 for a city of 130 000) → model-based scans (`sat_scan.py`, first run downloads ~2 GB).
6. **A negative image ranking needs a recall probe on the same pool** — `match.py recall --items <same index>`: if known panoramas of that index are not found in the top 5, "nothing matched" is not evidence. The plain probe re-renders an indexed panorama and overstates recall: add `--shift-m 20` (query from another panorama 20 m away; La Almunia 3/5 against 5/5 plain) and weigh "no match" by that figure. Record it as `--kind recall` (`check` warns otherwise).
7. **Two passes** — repeat the key judgment with another crop, another source or another tool (street view vs cadastre vs satellite). If they disagree by tens of km, lower the tier (hard rule 7).
8. **Pre-mortem** — before concluding, list why you could be wrong and test the most likely one.

## Stop rule

Apply the user’s budget and stopping instructions. Run `board.py check` and `report` before concluding.

- **Done**: the requested level has the evidence the tier table asks for.
- **Exhausted**: two consecutive tests from different families (e.g. street-view ranking and cadastre pattern) added no distinguishing evidence, and the next untried test costs more than the budget left. Report the leading hypotheses, the test that would separate the first two and its cost.
- **Blocked**: all feasible alternatives are exhausted and the decisive information is outside the photo (an uncropped screenshot, the original file, the date) — ask for it once, with what it would settle.

## Ranges and radii (opus5 benchmark, 12 blind photos)

When `check` blocks coordinates the answer is a range, and a range is a claim too:

- **It covers every live alternative with share ≥ 15%**, not only the leader. Give country and region candidates a `--bbox` so `report --merge` can check it (it warns `search_bbox misses …`). t02: the range held Mexico (35%) and left out Spain (35%); the photo was in Murcia.
- **Observation-only answers get the zone's radius, not a guess's.** With vegetation or architecture alone, a 250–300 km circle around a hunch missed twice (t10, t12: the spot was 320 and 430 km away, inside the right climatic zone). Use the extent of the zone the clues define.
- **One agricultural or vegetation pattern is not a country**: arched macro-tunnels are Mexican berry country *and* Murcia/Huelva (t02). Record it as observed with LR ≤ 2 and keep its rivals in the range.
- **Climate look-alikes go on the board before the first search**: a scene with only vegetation and rural road furniture gets one candidate per matching climate on every continent, each with a `--bbox`. Mediterranean scrub: Iberia, Italy/Greece, California, central Chile, Cape, SW Australia. Eucalyptus, timber poles and bus shelters: Iberia, central Chile, Uruguay, Australia, South Africa. Twice the miss was a look-alike that never became a candidate (t02 Murcia read as Mexico; bench2 t06 central Chile read as SW Iberia, with "media" confidence). `report` can only flag rivals that are on the board.
- **Chains and businesses**: OSM lists chain branches incompletely (1 of 3 central-Manchester branches) and a name search can return an unrelated place. Take the addresses from listings or the company's site, geocode them, and run `gsv.py cover` around each (t05: found at rank 1 with 365 inliers; t07: a site trailer's company page gave the city).
- Reverse image search found nothing for 12/12 street-view renders: on screenshots of map imagery it is a single cheap pass, not a route to retry.

## Points between street and range (opus6)

- **City point**: when `check` prints `CITY POINT ALLOWED`, give it (`report --merge` writes the bbox centre and its radius, confidence `media` at most). It needs text read in the photo that names the city (`--status read` with the zoomed file), no alternative ≥15% and a counter-test; a mobile sign (a site trailer, a van, a lorry) names the company's town, not the spot: keep "another town nearby" as a candidate with its share (opus5 t07). `alta` still needs the street-level evidence.
- **Name → place**: `poi.py` drops OSM results not named what you searched; with two names read in the photo use `--with`. When OSM doesn't have the business, take the address from listings or the company's site (opus5 bench2 t03: neither "Luxx" nor "Sibella Shisha" of the photo were in OSM).
- **Direction signs** ("15 POUILLY-S-L", "Zaragoza 42"): `signpost.py --to <regex> --km <n> [--road <regex>]` lists the settlements that fit; each is a candidate, then rank their panoramas. The sign names a place 15 km away, not this one. Pass `--road` only when the road number is read clearly: a blurred cartouche read as 'D 2x' was really D 38, and the filter dropped the right village (opus6 tanda1 t03: without `--road`, the spot was 103 m from one of the 199 candidates).
- **A whole-town ranking that finds nothing**: check first that the box covers the whole built-up area. u1 was 50 m outside the box opus5 ranked; the same ranking over a wider box found it at rank 1 with 259 inliers.
- **Address → panoramas**: rank around the geocoded point with `match.py rings` (rings up to 2400 m) instead of one hand-drawn box; a box drawn from a press description missed by ~800 m (bench2 t04).

## Rural scenes with no text (pueblos, 40 blind rural renders)

Roads, hamlets and village edges with no readable sign. Baseline: 14/40 within 200 km, 31/40 within 750 km, r80 held the spot 32/40 (calibrated); the truth sat in one of the candidate boxes 38/40 times but in the top one only 25/40.

- **Tell the top candidates apart before answering**: `patterns.py contrast <cc> <cc> [<cc>]` lists the designs that would move the leading countries apart (bollards, poles, line colours, sign shapes, plates). Zoom on each one and record only a sighting; not seeing it changes nothing. For candidates in the same country read the in-country sections of `regions/<cc>/clues.md` (biome, crops, architecture) for the same purpose.
- **Place the point in the top candidate and let r80 cover the rest**: moving the point to the middle of several candidates, or re-weighting the candidates with `prior.py` built from the same observations, did not beat this (measured on the 40 photos: same or fewer within 200 km, wider radii).
- **Say what is missing**: name the sighting that would settle the top two (from `contrast`) and what a readable sign or plate would bring (country → state → town).

## Review points by photo type

| Photo | Before the first fine search | Total | Typical decisive test |
|---|---|---|---|
| Text naming the place | 5 min | 20 min | text → POI → street view, 3 invariant features |
| Generic town street | 15 min | 90 min | capture dates + whole-town street-view ranking with a recall probe; cadastre floors pattern (Spain) |
| Town entrance / road with fixtures | 15 min | 90 min | OSM filter of the fixture combination (traffic light + park + fields) by tiles, then ranking |
| Rural road, no text | 20 min | 60 min | season + vegetation zone + infrastructure spec → OSM corridor (power line × narrow road) → sample and rank; usually ends at region level |
| Landscape with relief | 15 min | 60 min | `terrain.py view` / `scan` |

Use these estimates to review progress. The user sets the actual budget. Stop on the conditions in SKILL.md and report the cheapest remaining test if unresolved.
