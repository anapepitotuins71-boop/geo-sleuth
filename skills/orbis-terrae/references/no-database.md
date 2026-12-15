# When the photo is in no database

Reverse search finds nothing, the owner says the place is not on the map services, and there is no text. What still works, from cheapest to dearest. Each item says what it narrows and what it can't do.

## 0. Check the claim first

- "It isn't on Google Maps" is a hypothesis. A street-view screenshot with a "© <year> Google" watermark, a compass and zoom buttons was taken on Google Maps: the panorama exists (perhaps as a historical capture, or off the streets your sampling covered). Record the claim as an inferred hint and the watermark as read; the image wins (hard rule 6).
- The watermark year is not proven to be the capture year (it may be the year of the screenshot). Use it only to order `gsv.py sheet --date` tries; confirm with the capture-date card when you can open the panorama.
- A cropped address card (black box at the top left of a Google Maps screenshot) is the cheapest decisive item: ask for the uncropped screenshot before any scan.

## 1. Dates and season (seconds)

- `gsv.py near <lat,lon>` lists `dates_seen` per place: a winter photo (bare deciduous trees, pruned vines) only fits towns with a Nov–Mar capture after the era the vehicles allow. Record it with `--depends` on the observed season clue.
- `season.py check --regime mediterranean` for dry-summer climates: dry straw with green shoots is late autumn–winter there, not summer.

## 2. Measurements (minutes)

- `measure.py camheight` / `height` / `scale`: facade height, number of floors, road width. These are the numbers to filter cadastre and OSM with.
- `measure.py vanishing`: the street axis relative to the camera (a vanishing point off frame on one side means the camera looks across the street, so the "far" view is a side opening, not the street end).

## 3. Official data that isn't a map service

- Spain: Catastro INSPIRE buildings (`wfsBU.aspx`, `BU:BuildingPart`, `numberOfFloorsAboveGround`) give every building's floors; a sequence like "3 floors | 2 floors | 4 floors at a corner" filters a whole town in minutes and is independent of OSM. Facade photos in the same dataset confirm (see `regions/es/search.md`).
- Orthophotos (`tiles.py fetch --source pnoa`) for layouts OSM lacks.

## 4. Infrastructure combinations (OSM, by tiles)

Fixture combinations that co-occur rarely: traffic light + park + fields within 200 m (town entrance), power tower within 300 m of a narrow road with guardrails, roundabout + school. Query them per 0.5°×0.8° tile (`osm.py raw --out`): province-wide queries run out of memory on public Overpass. OSM gaps are not exclusions (`osm.py coverage`).

## 5. Relief, sun, vegetation zones

- `terrain.py view` when anything is on the skyline; a flat horizon is weak but excludes mountain valleys when `geo.py frame` says the range would be in frame.
- `sun.py facing` / lit faces: the camera heading relative to the sun, a falsification condition for any candidate street.
- Vegetation zones (stone pine, cork oak, olive, almond) only narrow to regions; never exclude on a species.

## 6. Street-view ranking, with a recall probe

Sample every street of a candidate town, rank with `match.py rank`, and run `match.py recall` on the same index before reading "no match" as evidence. In the u1 case the recall probe passed 3/3 at rank 1, so the empty result of three towns was real evidence and the owner's town label had to be questioned.

Don't sample from OSM streets: `gsv.py cover --bbox <town> --spacing 25 --out town.index.json` takes every panorama from Google's own coverage layer, so streets OSM lacks are in the set. On La Almunia de Doña Godina (755 panoramas, 3020 views) the recall probe found 5/5 at rank 1, and the u1 photo had 0 inliers in the top 30. That was not the end: u1 was in that town, on a *current* capture (2024-03) ~50 m outside that box; ranking the whole municipality found it at rank 1 (259 inliers). **Cover the whole municipal area, not the old-town core**: the miss was the box, not the panoramas. `cover --history` also adds every panorama's older captures with their dates (La Almunia: 2357 current + 6685 historical), for photos older than the current capture; filtering the index to the photo's season cuts the views to a third.

A plain recall probe re-renders a panorama that is in the index, so it is easy. A real photo is taken between panoramas and often on another date: on Limoges (opus5 t07) the place's panorama, 15–23 m off, ranked 23rd of 528 views with 0 inliers. Run `match.py recall --shift-m 20` as well; read "no match" as evidence only up to the recall that probe gives.

## 7. When it still isn't found

Report the hypothesis table with priors and the evidence applied, the searched extent (towns, streets, capture dates), the recall probe, and the single most informative next test with its cost.
