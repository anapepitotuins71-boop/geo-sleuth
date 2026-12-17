# Philippines clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues (driving on the right, English and Filipino signage) belong in `references/clues/global.md`.

## Text and numbers

### First letter of an LTO vehicle number plate
- Look for: three Latin letters followed by three or four digits on a white (private) or yellow (public utility) plate (`NBC 1234`, `GAC 123`, `CAE 5678`); newer 2018+ plates also print the region name in small text along the bottom
- Points to: the LTO region where the vehicle was **registered** → `clues.py lookup plate <plate> --country ph` or `board.py apply --kind plate --value <plate>`
- Strength: weak for a single vehicle (especially `N`/`P`/`T`/`U`/`W`/`X` NCR plates, which are driven across Luzon); medium when several parked cars share a provincial prefix letter
- Counterexamples: `S`-prefixed plates are government vehicles nationwide; vehicles bought in Metro Manila carry NCR letters even when driven in Calabarzon or Central Luzon; temporary conduction-sticker plates do not follow the LTO regional letter table
- Sources: en.wikipedia "Vehicle registration plates of the Philippines" (regional prefix letter allocation and 2018 series), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_Philippines

### Landline area code on shopfronts and tarpaulins
- Look for: a fixed-line number with a leading `0` or `+63`: `(02)` followed by 8 digits (Metro Manila and Rizal, migrated from 7 digits in October 2019), or `(03x)`–`(08x)` followed by 7 digits (`(032) 234-5678`, `(082) 221-1234`)
- Points to: the province or group of provinces served by that exchange → `clues.py lookup area-code <number> --country ph`
- Strength: medium (local businesses and clinics normally print their own provincial landline)
- Counterexamples: 11-digit numbers starting with `09xx` are mobile and non-geographic; older signs from before October 2019 show 7-digit `(02)` numbers; national chains and banks print a Metro Manila `(02)` hotline anywhere in the country
- Sources: en.wikipedia "Telephone numbers in the Philippines" (area-code table and 2019 8-digit migration), https://en.wikipedia.org/wiki/Telephone_numbers_in_the_Philippines

### Barangay, municipality and province names on civic infrastructure
- Look for: painted text on barangay halls, covered basketball courts, waiting sheds, welcome arches, and public-school gates: `Brgy. <name>`, `<Municipality / City>`, `<Province>`
- Points to: the exact barangay, city/municipality and province → `clues.py lookup admin <province> --country ph` and `poi.py` on the barangay name
- Strength: medium to strong (physical civic signage is fixed in place; single source)
- Counterexamples: many barangay names repeat across the country (San Isidro, Poblacion, San Jose, Santa Cruz), so always pair the barangay name with the municipality or province
- Sources: en.wikipedia "Barangay" (civic administrative naming), https://en.wikipedia.org/wiki/Barangay

### Regional languages on local signs and public notices
- Look for: non-English/non-Tagalog vocabulary on shop signs, political tarpaulins, or local ordinances — e.g. Cebuano/Bisaya (`Dili`, `Bawal mag-ihi dinhi`, `Palit`), Ilocano (`Awan`, `Ag-`), Hiligaynon/Ilonggo (`Indi`, `Diin`), Kapampangan (`Ali`, `Bawal ing`), Bikol (`Dai`, `Marhay`)
- Points to: the corresponding island/linguistic region — Cebuano/Bisaya → Central Visayas, eastern Negros, western Leyte, and much of Mindanao; Ilocano → Ilocos Region, Cordillera, Cagayan Valley; Hiligaynon → Western Visayas and Negros Occidental; Kapampangan → Pampanga and southern Tarlac; Bikol → Bicol Region
- Strength: medium (single source; narrows immediately between Luzon, Visayas and Mindanao)
- Counterexamples: English and Filipino (Tagalog) are used on official and commercial signs nationwide; migrant communities in Metro Manila and Mindanao use regional languages on restaurants and shops
- Sources: en.wikipedia "Languages of the Philippines" (geographic distribution of major regional languages), https://en.wikipedia.org/wiki/Languages_of_the_Philippines

## Roads and transport

### DPWH national highway shields and yellow kilometre posts
- Look for: white pentagon-shaped shields with `N` + 1–3 digits (`N1` Pan-Philippine / Maharlika Highway, `N2` MacArthur Highway, `N8` Cebu North/South Road) and yellow-and-black roadside kilometre posts showing distance from the regional zero-kilometre marker (`KM 0` Luneta/Rizal Park in Luzon)
- Points to: the national highway corridor → `osm.py route --kind road --ref N<number>`
- Strength: medium (single source; narrows to a single numbered route)
- Counterexamples: older signs omit the `N` prefix or use the highway's local name instead of its DPWH route number; Visayas and Mindanao islands use their own island zero-kilometre markers rather than Manila
- Sources: en.wikipedia "Philippine highway network" (N-route numbering and kilometre-zero system), https://en.wikipedia.org/wiki/Philippine_highway_network
