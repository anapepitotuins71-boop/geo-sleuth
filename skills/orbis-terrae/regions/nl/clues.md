# Netherlands clues

Entries use the shared format (`references/clues/README.md`). Only facts from pages fetched on 2026-12-12 (English Wikipedia raw wikitext). Cross-country clues that lead here are in `references/clues/global.md`.

Not included, on purpose: a plate table (Dutch plates are issued in strict time order and carry no geography, the page says the numbering bears no relation to place of registration or ownership; pre-1951 province codes are obsolete) and a postcode table (the source has no table). The area-code table is a coarse hint only, see the notes in `data/area_codes.json`.

## Text and plates

### Yellow plates, no regional code
- Look for: black characters on a reflective yellow plate with a blue European band and NL at the left; formats such as `GB-001-B`, `01-ABC-1`, `1-KBB-00`
- Points to: Netherlands; a plate gives age of registration, not place (letters avoid vowels, C, Q, M, W)
- Strength: medium (single source)
- Counterexamples: Dutch plates say nothing about where the car is from; old-timers may carry dark-blue plates
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_Netherlands

### Special plate colours
- Look for: light-blue plates on taxis; dark-blue plates with white characters on vehicles registered before 1 January 1978; green trade plates
- Points to: Netherlands (type of vehicle)
- Strength: weak to medium for the country (single source)
- Counterexamples: old-timer plates only on cars built before 1977; other countries use blue for other purposes
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_Netherlands

### Postcode: four digits and two letters
- Look for: an address such as `1234 AB` on a sign, parcel, shop door
- Points to: Netherlands; the first two digits indicate a city and region; letters F, I, O, Q, U, Y were originally unused and SS, SD, SA are never used
- Strength: medium (single source)
- Counterexamples: the first two digits give only a city and region, and a village on a municipal border can have several postcodes
- Sources: https://en.wikipedia.org/wiki/Postal_codes_in_the_Netherlands

### Phone number formats
- Look for: `020 123 4567`, `0118-123456` (landline, 10 digits including 0), `06 12345678` (mobile), 0800 free numbers
- Points to: Netherlands; two-digit area codes for big cities (010 Rotterdam, 020 Amsterdam, 030 Utrecht, 070 The Hague), three-digit codes for smaller areas → `clues.py lookup area-code <number> --country nl`
- Strength: medium for the area (a code may cover several towns; single source)
- Counterexamples: numbers move between providers and VoIP lines are location independent; chain offices show one number everywhere
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_the_Netherlands

## Roads and urban form

### Dedicated cycle paths and cycle streets
- Look for: continuous signposted separate cycle paths, protected intersections, dense bicycle parking, "fietsstraat" streets where cars are guests
- Points to: Netherlands (cycling is 27% of all trips; 36% name the bicycle as their most frequent mode)
- Strength: medium (single source)
- Counterexamples: the source only describes the Netherlands, so other countries with comparable networks are not excluded; bicycle share is lower outside cities
- Sources: https://en.wikipedia.org/wiki/Cycling_in_the_Netherlands

### Numbered cycle-network junction signs
- Look for: small signs with numbers at path junctions marking numbered-junction cycling routes
- Points to: Netherlands (the source describes a national network and a newer numbered-junction signage system)
- Strength: weak (single source)
- Counterexamples: the source does not say whether other countries use it
- Sources: https://en.wikipedia.org/wiki/Cycling_in_the_Netherlands

### Frisian-Dutch bilingual signs
- Look for: place-name or traffic signs with two names in Dutch and Frisian (a rollout on provincial roads in Friesland was scheduled from 2026)
- Points to: Friesland province
- Strength: medium (single source; older signs often only bilingual place names)
- Counterexamples: rollout is new and gradual; not every sign is bilingual
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_the_Netherlands

## Landscape and climate

### Polders, dikes and below-sea-level flat land
- Look for: ruler-straight drainage ditches, fields enclosed by embankments, the land lower than nearby water, windmills of the Kinderdijk type
- Points to: west and north Netherlands; about half the country is less than a few metres above sea level or below it
- Strength: medium for the country and its western/northern half (two sources: polder and geography pages)
- Counterexamples: the polder page lists polders in other countries too (e.g. Japan, Lithuania; marshes called koogs in Germany)
- Sources: https://en.wikipedia.org/wiki/Polder; https://en.wikipedia.org/wiki/Geography_of_the_Netherlands

### Hills only in the east and extreme south
- Look for: any real relief or hills
- Points to: east and south (highest mainland point is the Vaalserberg in the extreme south)
- Strength: medium (excludes the west and north)
- Counterexamples: dunes and man-made mounds exist along the coast
- Sources: https://en.wikipedia.org/wiki/Geography_of_the_Netherlands

### Mild maritime climate
- Look for: overcast, damp mild weather; rain spread through the year; green year round; smaller temperature range near the coast
- Points to: Netherlands (coast milder than the south-east)
- Strength: weak (shared with north-west Europe)
- Counterexamples: other mild maritime north-west European areas look the same; the south-east has a wider temperature range
- Sources: https://en.wikipedia.org/wiki/Geography_of_the_Netherlands

### Low Saxon dialects in the north-east
- Look for: local dialect words and spellings on signs or shop fronts that differ from standard Dutch
- Points to: Groningen, Drenthe, Overijssel and parts of Gelderland, Flevoland, Friesland, Utrecht
- Strength: weak (needs language skills; single source)
- Counterexamples: standard Dutch dominates signs
- Sources: https://en.wikipedia.org/wiki/Dutch_language
