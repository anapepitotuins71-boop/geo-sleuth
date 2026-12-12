# Kenya clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Kenya apart from other countries belong in `references/clues/global.md`. All facts below were read from the cited English Wikipedia pages on 2026-12-12; most rest on one page, so none is rated strong.

## Text and plates

### Plate format KAA 123A, series dates the vehicle
- Look for: a plate in the layout three letters, three digits, one letter (`KDA 001A`), white with black characters at the front (older rear plates yellow), since 2022 a design with flag, hologram and the FE-Schrift font
- Points to: Kenya; the leading series dates when the vehicle was registered: KAA 1989, KBA mid-2007, KCA 2014, KDA early 2020; a "KE" series was announced in August 2026. The plate does not say where the vehicle is
- Strength: medium for date, weak for place (single source)
- Counterexamples: before the 1980 centralisation the plates were regional (K plus a region letter, e.g. Nairobi, Mombasa, Nakuru, Kisumu series), a vehicle keeps its plate for life, and plates are re-issued; the series dates are only registration times
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Kenya (1920-1989, 1989-2007, 2007-2014, 2014-2020, 2020-2026 sections)

### Special plates: government, county, NGO, EV
- Look for: `GK` (national government), `CG` preceded by a county number (the page gives `47 CG` for Nairobi County), `KX` red plates with white characters (NGO), parastatals on blue, dealers `KD` and assemblers `KG` on green, electric vehicles white on green starting `EV` (motorcycles `EMA`), diplomatic `1 CD` style red plates, motorcycles `KMC`, tricycles `KTWC`
- Points to: Kenya; vehicle class; for `CG` plates the number before CG is the county code
- Strength: weak for location (single source; `CG` with county number gives the owner county)
- Counterexamples: a county government vehicle may be driven outside its county; only one county code example is given on the page
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Kenya (Other plates, Governmental plates, Diplomatic sections)

## Phone numbers

### Landline codes 020 and 04x-06x
- Look for: fixed-line numbers on signs in the form `020 xxxxxxx` (Nairobi), `041` Mombasa, `057` Kisumu, `051` Nakuru, `053` Eldoret, `061` Nyeri → `clues.py lookup area-code <number> --country ke`
- Points to: the town that the code is named after, and its county
- Strength: medium (two Wikipedia pages plus the list citing CA plans; one town per code, `046` shared by Garissa, Wajir and Mandera)
- Counterexamples: the Wikipedia list is internally inconsistent (it gives Mandera "20" and has no Nairobi row), so such rows are kept out of the table; business head-office numbers; mobile numbers are not tied to place
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Kenya (list of area codes); https://en.wikipedia.org/wiki/Nairobi (area code 020); https://en.wikipedia.org/wiki/Mandera (046, cites CA numbering plan October 2024)

### Mobile numbers 07x and 01x, 0800 free
- Look for: `+254 7xx xxxxxx` or `07xx xxxxxx`, since May 2019 also `01x` prefixes, and `0800` free numbers; nine digits after the country code
- Points to: Kenya (country level)
- Strength: weak (single source)
- Counterexamples: mobile number portability since April 2011 means the prefix does not give the operator; the same national format is used in Uganda and Tanzania with different country codes (+256, +255)
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Kenya (mobile operators, non-geographic numbers)

## Vehicles and roads

### Left-hand traffic
- Look for: traffic on the left, driver's seat on the right
- Points to: Kenya (left-hand traffic; the page notes Uganda also, and Tanzania, share the left)
- Strength: weak inside East Africa (it separates Kenya from Nigeria and from Sudan, Ethiopia, Somalia); not within Kenya
- Counterexamples: Uganda and Tanzania also drive on the left; imported left-hand-drive vehicles occur
- Sources: https://en.wikipedia.org/wiki/Left-_and_right-hand_traffic (Kenya LHT, British East Africa Protectorate; Nigeria RHT)

### Matatu minibuses with murals
- Look for: privately owned minibuses used as share taxis, often decorated with portraits, slogans and murals; the most elaborate ("nganya") also have LED lights and screens
- Points to: Kenya (matatu is the Kenyan name; the page says the word may also be used in parts of Nigeria)
- Strength: weak (single source)
- Counterexamples: share-taxi minibuses exist in many countries under other names, and the decoration was legally restricted before 2015; many matatus today are plain, bus-sized vehicles
- Sources: https://en.wikipedia.org/wiki/Matatu (art and culture; regulation sections)

### Boda-boda motorcycle taxis
- Look for: motorcycle (or bicycle) taxis with a rider and passenger, often marked with "boda boda"
- Points to: East Africa; the page says the term is specific to East Africa, and names Kampala and Nairobi as places with many
- Strength: weak (single source; East Africa, not Kenya alone)
- Counterexamples: motorcycle taxis exist across Africa and beyond under other names; Uganda and Tanzania also use the term
- Sources: https://en.wikipedia.org/wiki/Boda_boda

### Trunk road classes A and B
- Look for: road numbers with a class letter; KeNHA treats international trunk roads as Class A and national trunk roads as Class B
- Points to: Kenya
- Strength: weak (single source; no check here of how the letters appear on signs)
- Counterexamples: other countries use letter-number road names; the page's list of "national roads" is a planning list, not a sign inventory
- Sources: https://en.wikipedia.org/wiki/List_of_roads_in_Kenya

## Language

### Swahili and English signs
- Look for: signs and slogans in Swahili, English, or both (Kenya has both as official languages)
- Points to: Kenya (also Tanzania and others for Swahili)
- Strength: weak (single source)
- Counterexamples: Swahili is also an official or widely used language outside Kenya; local languages appear on local business signs
- Sources: https://en.wikipedia.org/wiki/Kenya (infobox: official languages Swahili and English)

## Omitted on purpose

- Mobile-prefix table: number portability since April 2011, so prefixes do not tie a number to an operator or a place.
- Plate lookup: current plates are issued in a national sequence with no geographic meaning (regional series ended in 1980), so no table is included.
