# Romania clues

Entries use the shared format (`references/clues/README.md`). All facts below were read from the cited pages on 2026-12-12. Most entries rest on a single source, so none is marked strong.

Omitted on purpose: **landline area-code table**. The only source found is Wikipedia's "Telephone numbers in Romania", which carries an out-of-date banner and still describes number portability as "planned after October 21, 2008", so I could not show that the 02xx / 03xx codes still tie a number to a place; mobile (07x) numbers are not geographic. **Postal-code table**: the first two digits of the six-digit code name a county (https://en.wikipedia.org/wiki/Postal_codes_in_Romania), but a bare six-digit value collides with other countries' six-digit postcodes (the lookup would return false claimants), so only the clue below is given.

## Plates

### Plate format and county code
- Look for: white plate, black characters, blue EU strip with `RO` on the left, format `CJ 12 ABC` (two-letter county code, two digits, three letters); Bucharest uses `B 12 ABC` or `B 123 ABC`. The letter group never contains `Q` and does not start with `I` or `O`
- Points to: Romania and the county of registration (e.g. AB Alba, BV Brașov, CJ Cluj, CT Constanța, IS Iași, TM Timiș; IF Ilfov, which surrounds Bucharest) → `clues.py lookup plate <value> --country ro`
- Strength: medium (single source) for the country; weak for the photo location
- Counterexamples: the new buyer may ask to keep an old plate, so code and location can differ; the UK's `AB12 CDE` format has the same shape; letter groups such as POL, SRI, GUV are reserved for institutions; some companies with large fleets use one letter group on all cars
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Romania (format, assignment rules, county codes)

### Special plate types
- Look for: red characters (short-term temporary, county code + 0xxxxx digits); green characters (electric vehicles); blue characters on `CD`, `TC` or `CO` + six digits (diplomatic, consular); `A` plus digits (army); `MAI` (interior ministry vehicles, including some ambulances); yellow plates with a coat of arms or initials (local-administration vehicles such as municipal utility vehicles or small farm machines)
- Points to: a yellow plate means a vehicle registered by a town hall or commune and normally limited to its jurisdiction (a weak locator); the other types only say vehicle category
- Strength: weak (single source)
- Counterexamples: yellow plates are not standardised and some towns use white ones (the source names a case with fixed letters); rental scooters and vehicles being towed can cross borders
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Romania (other formats)

### Round inspection label on the front plate
- Look for: a round sticker on or beside the front plate showing the month and year the technical inspection is due; its background colour changes with the year
- Points to: Romania (as a layout detail, together with the plate format)
- Strength: weak (single source; not a place clue)
- Counterexamples: stickers can be absent or placed elsewhere; other countries use inspection stickers too
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Romania

## Roads

### Road-number colours by class
- Look for: route-number designations on signs and maps: `A` motorway (green), `DEx` expressway and `DN` national road (red), `DJ` county road (blue, three digits, numbers unique per county), `DC` local road (yellow)
- Points to: Romania; a `DJ` or `DC` number only fits one county, so combine with other clues (county-wide numbering means the same number repeats in different counties)
- Strength: medium (single source)
- Counterexamples: colour conventions are not unique to Romania; a number alone does not name the county
- Sources: https://en.wikipedia.org/wiki/Roads_in_Romania (classification)

### Rovinieta vignette
- Look for: no windscreen sticker is required; the road-use vignette (rovinieta) for motorways (A) and national roads (DN) is bought at petrol stations or post offices, with tolls at only a few bridges
- Points to: Romania (as a rule, not a visible feature)
- Strength: weak (single source; rules change, and this is not visible in an image)
- Counterexamples: the system may have changed since the source was written; most roads in the photo may be county or local roads
- Sources: https://en.wikipedia.org/wiki/Roads_in_Romania (motorways)

## Text and language

### Romanian letters ă â î ș ț
- Look for: `ă`, `â`, `î`, `ș` (s with comma below), `ț` (t with comma below) on shop signs, street names and notices (`strada`, `bulevardul`, `piața`)
- Points to: Romanian language, so Romania
- Strength: medium (single source for the alphabet)
- Counterexamples: older signs often use the cedilla forms `ş`, `ţ` instead of comma-below; one letter alone is weak because other languages share ă, â, î
- Sources: https://en.wikipedia.org/wiki/Romanian_alphabet

### Hungarian text in the Székely Land
- Look for: Hungarian words next to or instead of Romanian on shops, village signs and notices (e.g. `utca`, `tér`, Hungarian place-name forms)
- Points to: south-east Transylvania, around Harghita, Covasna and Mureș counties (Székely Land), where Hungarians form the majority of the population; Hungarians make up about 6% of Romania
- Strength: medium (single source)
- Counterexamples: Hungarian-language signs also occur in other Transylvanian towns with large Hungarian shares, and the law lets minorities use their language with local authorities where they exceed 20% of the population; Hungary itself is another candidate
- Sources: https://en.wikipedia.org/wiki/Hungarians_in_Romania

### Phone numbers written 0xxx xxx xxx
- Look for: ten-digit numbers starting with 0 (`+40` from abroad); mobile numbers start `07`
- Points to: Romania
- Strength: weak (single source; the source is dated and not used for a table)
- Counterexamples: area codes are not a reliable place clue (see omitted table above); numbers on signs can be a company head office
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Romania

## Architecture

### Fortified churches in villages of south-east Transylvania
- Look for: a village church enclosed by defensive walls and towers, built from the 13th to 16th centuries
- Points to: south-east Transylvania (Romania); more than 150 villages there have such churches, seven of them listed together by UNESCO
- Strength: medium (single source)
- Counterexamples: fortified churches also exist in other countries (the source names France, Philippines and others); a single wall is not enough, since many churches elsewhere have enclosure walls
- Sources: https://en.wikipedia.org/wiki/Fortified_church
