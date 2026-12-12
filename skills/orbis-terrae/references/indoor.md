# Indoor photos and window views

Photos taken inside a house, apartment, room or shop, and views out of a window. The goal: **at least the city, or the neighbourhood when the room looks out on a street or skyline you can match**. When that is not reachable, say so and give the country or region and what is missing.

## 0. Privacy limit (enforced by `board.py`)

For a private interior (home, apartment, room, hotel room) and for a window view out of one:

- The answer stops at **city or neighbourhood** (a district-sized area, ±1–3 km).
- Never give a street address, building, floor or flat. Never identify the people who live there.
- `board.py indoor --mode private|window` records the mode. From then on the board refuses candidates finer than a district, `report` takes the main answer from the neighbourhood level or coarser, rounds `lat/lon` to two decimals and sets the radius to at least 800 m in the merged `result.json`, and prints and writes this line, which stays in the final answer:

> PRIVACY: private interior or window view. The result stops at city or neighbourhood level. No home address, building, floor or flat is given, and no resident is identified.

- Unknown space = private. A shop, café, station or church is `public`: a public venue can be named. Leaving a private mode needs `--confirm-public`; use it only when the photo really shows a public place.

## 1. Which mode?

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/indoor.py classify --space home --outside window      # → window
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py indoor --mode window
```

| Mode | The photo shows | Result may reach |
|---|---|---|
| `private` | the inside of a home or room, nothing useful outside | country → city (usually only country) |
| `window` | a window, balcony or open door with a view out | city, or neighbourhood when the view can be matched |
| `public` | a shop, station, café, church, museum | as fine as the evidence allows (a public venue) |
| `street` | outdoors | normal flow |

## 2. Collect the clues

`indoor.py checklist` lists about 90 clues in 11 categories; `search`, `show <id>`, `country <cc>` and `match <ids>` work as in `patterns.py`.

- **electrical**: socket type (A–N), faceplate shape, switch style and direction, GFCI buttons, multi-hole Chinese 86 mm plates
- **lighting**: bayonet (B22) or screw (E26/E27) bulbs
- **regulation**: marks on labels (UKCA, CCC, PSE, RCM, UL/cUL, INMETRO, EAC, BIS, KC, CE), voltage and frequency ratings (100 V, 120 V 60 Hz, 230 V 50 Hz), nutrition-label layout, barcode prefix (company registration country only)
- **language-paper**: Letter vs A4, calendars with another era, emergency numbers on stickers
- **heating**: radiators, ducted air, tiled stoves, kotatsu/ondol, split ACs, window ACs, ceiling fans, roof tanks and solar heaters
- **window-door**: sash, tilt-and-turn, roller shutters, louvres, security grilles, genkan, armoured doors, letter slots
- **building / floor-wall**: loggias, laundry lines, awnings, concrete frames, terrazzo, parquet, carpet, tatami, Soviet wall units, popcorn ceilings
- **bathroom-kitchen**: bidets and hose sprays, squat toilets, washlets, washing machine location, LPG cylinders, rice cookers, samovars, dish cabinets
- **brands**: appliance badges, store brands, everyday products
- **view**: overhead wires, roofs, AC condensers, skyline density (for poles, plates, bollards, signs use `patterns.py`)

Record only what you clearly see, one crop each: `board.py indoor <id> [<id> ...] --file crop.png`. Text on labels and packaging is **read text**: run `ocr.py` / `intake.py` on the crop and use `board.py ingest` and `board.py apply` (calling codes, domains, postal prefixes), which can move the score far more than any indoor clue.

### How they are scored

| | |
|---|---|
| one clue | ×1.3 weak, ×1.8 medium, ×2.5 strong for the listed countries; the square root for `also`; the inverse square root for `against` |
| one category (e.g. sockets + switches) | at most ×3 per country |
| all indoor clues | at most ×4 per country, never below ÷3 |
| status | observed: can rank, can't exclude (`exclude` still needs a computed file) |

Honest reading: one socket shape narrows a continent; three clues of different categories that agree narrow a country; none of them is a result by itself. Most plugs and switches are shared by 20–50 countries, and a room can be furnished with imported goods, rented by a traveller or staged: treat conflicts as "unknown", not as "excluded".

## 3. Country → city

1. Country from the indoor clues, read text, the view outside, metadata (`board.py ingest`, `board.py pattern`). Set it with `board.py country <cc>` when it is probable.
2. `board.py children <country or province>` puts every city on the board; rank them with what is outside: sea, river, ridge, a nameable tower or stadium, climate and vegetation, and the sun.
3. If nothing outside the room helps, **stop at the country or region**, list two or three cities with what would separate them, and say what is missing (a window photo, a label, a receipt).

## 4. City → neighbourhood (window views only)

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/indoor.py window-plan
```

prints the workflow. In short:

1. **Which way the window faces**: `sun.py facing` (lit and shaded walls → heading range), `sun.py compass` (sun in the frame), `sun.py street` (shadow angle → street orientation); `sun.py pos` / `locate` with the capture time give a latitude band when a shadow can be measured.
2. **Which floor**: estimate the camera height from the view (rooftops below or above you, the horizon, `geo.py range` on known-size objects) and check it with `pose.py project` before you use it.
3. **Skyline**: `terrain.py ridge` and `terrain.py fit` when there are hills (`references/skyline-fallback.md` when the ridge misses); for buildings, `osm.py geom` outlines and `geo.py bearings` from candidate areas (bearing, angular width, distance) with `geo.py frame` before excluding anything.
4. **Candidate areas**: tall residential districts of each candidate city (`tiles.py fetch`, `osm.py`); compare roof types, tree species, street layout and the density of AC units.
5. **Ground-level check**: `match.py` and `gsv.py` street-view sheets for the best 1–3 areas.
6. **Stop** at the neighbourhood. The neighbourhood is "this part of town", not a building: don't narrow further, and say that the ceiling is deliberate.

## 5. Confidence

- Country from indoor clues alone: **low**. Two or more categories agreeing plus a read label or the outside view: **medium**.
- City: **medium** only with a named landmark, a matched skyline or read text; otherwise a short list of cities.
- Neighbourhood: lower than the city; it needs two independent constraints (window direction + skyline, or landmark + street layout).
- Fixtures belong to the building, not the person: a clue about the room says where the room is, never who is in it.
