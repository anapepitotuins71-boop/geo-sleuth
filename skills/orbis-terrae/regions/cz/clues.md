# Czechia clues

Entries use the shared format (`references/clues/README.md`). All facts below were read from the cited pages on 2026-12-12. Most entries rest on a single source, so none is marked strong.

Omitted on purpose: **landline area codes**. Czechia moved to a closed nine-digit numbering plan on 22 September 2002 with no trunk code and no geographic prefix, and the source says mobile prefixes only show the original operator because of number portability, so a phone number gives no place (https://en.wikipedia.org/wiki/Telephone_numbers_in_the_Czech_Republic). **Postal-code table**: the first digit is only a coarse zone (see the entry below), so no table is shipped.

## Plates

### Plate format and region letter
- Look for: white plate, black characters, blue EU strip with `CZ` on the left (strip since 2004), format `1A2 3456`: a digit, then one letter, then one more character, then four digits. Motorcycles use two lines, `1A` over `0001`. The letter is the region: A Prague, B South Moravia, C South Bohemia, E Pardubice, H Hradec Králové, J Vysočina, K Karlovy Vary, L Liberec, M Olomouc, P Plzeň, S Central Bohemia, T Moravia-Silesia, U Ústí nad Labem, Z Zlín
- Points to: country (Czechia) and the region where the vehicle was first registered → `clues.py lookup plate <value> --country cz`
- Strength: medium (single source) for the country; weak for the photo location
- Counterexamples: since 1 January 2015 a plate is not changed when the owner moves or the car is resold across regions, so older vehicles carry the code of an earlier owner's region; custom plates (since 2017) have an extra character and do not follow the pattern; historic vehicles use `NNV XXXX`; plates from 1992-2001 used district letters (`XX NN-NN`) and some remain on the road; Prague's serial format changed in mid-2023
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_Czech_Republic (format, letters table, 2015 rule)

### Old district plates (1960-2001)
- Look for: older plates with two or three letters then digits (`XX NN-NN`, from 1984 `XX NN-NN` with a space); the letters name the okres (district). Prague is a single `A`. Yellow background marked heavy goods vehicles and blue background with yellow letters marked foreign-owned vehicles in that era
- Points to: Czech (or former Czechoslovak) registration; the district code of the original registration
- Strength: weak (single source; the page lists districts but no table is shipped here)
- Counterexamples: Slovakia introduced its own plate system in 1997, while Czechia kept issuing the old one until 2001, so late-1990s Czechoslovak-style plates can be Slovak or Czech; old plates are valid only until replaced, so they are increasingly rare
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_Czech_Republic (History 1954-2001)

## Roads and signs

### Road-number shields by class
- Look for: a red rectangular shield with `D` plus number (e.g. `D1`) on or beside a motorway; blue rectangular shields with a one- or two-digit number (first-class road) or a three-digit number (second-class road) on other roads
- Points to: Czechia (the red `D` shield with white-on-green motorway signs)
- Strength: medium (single source)
- Counterexamples: other countries also use blue or red shields; on roads of a road-for-motorcars type blue signs appear outside towns and white signs inside; third-class road numbers (four or five digits) are mostly not signed
- Sources: https://en.wikipedia.org/wiki/Highways_in_the_Czech_Republic (Road categories)

### Second-class road first digit
- Look for: a three-digit road number on a blue shield. First digit: 1 south Bohemia, 2 north Bohemia, 3 east Bohemia and Vysočina, 4 Moravia and Silesia, 6 former first-class roads replaced by a motorway
- Points to: a broad part of the country (west/south, north, east, Moravia)
- Strength: medium (single source)
- Counterexamples: roads cross region borders; the first digit marks the general location of the route, not every point on it; 5xx and 7xx-9xx are not described by the source
- Sources: https://en.wikipedia.org/wiki/Highways_in_the_Czech_Republic (Second class roads)

### Pedestrian silhouettes on road signs
- Look for: warning and information signs (pedestrians, children) whose people are drawn as realistic silhouettes, not simplified pictograms; texts on signs are in Czech
- Points to: Czechia (and, by similarity, former Czechoslovakia)
- Strength: weak (single source)
- Counterexamples: the signs follow the Vienna Convention, so most other European signs look alike; the source links the Czechoslovak and Slovak road-sign pages as related
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_the_Czech_Republic

### Speed-limit and vignette context
- Look for: a dual-carriageway road signposted with a blue "road for motorcars" sign (limit 110 km/h), motorway signs (130 km/h), plain roads (90 km/h); no vignette sticker on the windscreen because the motorway vignette is electronic
- Points to: Czechia (national limits and electronic vignette)
- Strength: weak (single source; limits are not visible in a photo unless a sign shows them)
- Counterexamples: lower local limits are common; vignette rules can change
- Sources: https://en.wikipedia.org/wiki/Highways_in_the_Czech_Republic

## Text and language

### Czech letters ř, ů, ě and háčky
- Look for: caron (háček) letters on signs, shops and notices: `č ř š ž ě ň ď ť`, acute accents on long vowels, and `ů` (u with a ring), which only occurs inside or at the end of words
- Points to: Czech language, so Czechia (or Czech minority areas)
- Strength: medium (single source for the alphabet; `ř` and `ů` are distinctive letters of the alphabet listed there)
- Counterexamples: other languages share some letters (Slovak, Croatian and Slovene use the caron; the source calls Slovak orthography a direct descendant); a single `č` is not enough, `ř` or `ů` narrows it down
- Sources: https://en.wikipedia.org/wiki/Czech_orthography

### Phone numbers written 3-3-3 with +420
- Look for: nine-digit numbers written `xxx xxx xxx`, with `+420` from abroad; no leading zero and no area code
- Points to: Czechia
- Strength: weak (single source; Slovakia uses +421 and a different format)
- Counterexamples: mobile prefixes (e.g. 60x, 7xx) say nothing about place because of number portability; a number on a sign may belong to a head office
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_the_Czech_Republic

### Postal code PSČ, five digits "XXX XX"
- Look for: a five-digit code with a space after the third digit, in front of the town name (`115 03  Praha 1`)
- Points to: Czechia if the first digit is 1-7 (1 Prague, 2 central Bohemia, 3 west/south Bohemia, 4 north Bohemia, 5 east Bohemia/west Moravia, 6 south Moravia, 7 east/north Moravia); the same format starting with 0, 8 or 9 is Slovak
- Strength: weak (single source; the zones follow the 1973 divisions, not today's regions)
- Counterexamples: large customers have own codes; 200 00-249 99 are reserved for postal system use
- Sources: https://en.wikipedia.org/wiki/Postal_codes_in_the_Czech_Republic
