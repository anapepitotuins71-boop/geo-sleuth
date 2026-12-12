# Uruguay clues

Entries use the shared format (`references/clues/README.md`). Only facts from pages fetched on 2026-12-12 (English Wikipedia raw wikitext). Cross-country clues that lead here are in `references/clues/global.md`.

Not included, on purpose: a phone area-code table (Uruguay abolished national long-distance dialling and area codes on 29 August 2010, so numbers carry no geography; the old codes only survive inside the 8-digit numbers, see the phone entry below) and any plate lookup beyond the first-letter department table.

## Text and plates

### Mercosur plate format
- Look for: white plate, black characters in FE-Schrift, a blue band across the top with the country name, flag and Mercosur logo; serial `ABC 1234` (motorcycles `ABC` over `123`)
- Points to: Uruguay (or another Mercosur member; the standard is shared)
- Strength: weak for the country alone (shared design); medium in combination with the department letter and the Uruguayan name in the band (single source)
- Counterexamples: the same plate design is used across Mercosur countries; older pre-2016 plates and Salto's earlier 3-letter/3-digit format differ
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Uruguay

### First letter of the plate = department of registration
- Look for: the first letter of an `ABC 1234` plate. A Artigas is G, Canelones A, Cerro Largo E, Colonia L, Durazno Q, Flores N, Florida O, Lavalleja P, Maldonado B, Montevideo S, Paysandú I, Río Negro J, Rivera F, Rocha C, Salto H, San José M, Soriano K, Tacuarembó R, Treinta y Tres D → `clues.py lookup plate <plate> --country uy`
- Points to: the department where the vehicle was registered (19 letters A-S)
- Strength: weak to medium for the photo location (registration place only; a single source)
- Counterexamples: S is also used on government and other centrally issued plates (diplomatic, official, NGO), so an S plate does not prove Montevideo; vehicles travel and resell; Maldonado kept its old format until 2019 and Salto used 3 letters + 3 digits
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Uruguay

### Departmental and municipal badge on the plate
- Look for: a small department emblem between the letters and digits and a second small municipality emblem at the lower right; in Maldonado a municipality badge below the plate
- Points to: department and municipality of registration
- Strength: weak (registration place; single source)
- Counterexamples: badges are small and often unreadable; owners move
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Uruguay

### Special-purpose plate colours and legends
- Look for: yellow plates with TAXI, REMISE, ESCOLAR, TURISMO; white-on-blue EDIL or REPRESENTANTE NACIONAL; OFICIAL on blue; ambulance/doctor plates in green with an embossed cross
- Points to: Uruguay (type of vehicle, not a place)
- Strength: weak (confirms the country once the Spanish legend is read; single source)
- Counterexamples: the legends are generic words; the source does not say they are exclusive to Uruguay
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Uruguay

### Eight-digit phone numbers starting 2 or 4
- Look for: a number on a sign or vehicle written `2xxx xxxx` or `4xxx xxxx`, with +598
- Points to: 2 means Montevideo metropolitan area; 4 means the rest of the country, where the next digits are the former area code (e.g. 42 Maldonado, 52 Colonia, 73 Salto, 72 Paysandú, 64 Melo area, 62 Rivera, 77 Artigas, 47 Rocha)
- Strength: medium for department of a landline (single source; Maldonado is the exception where the number starts directly with 42)
- Counterexamples: business head offices and chains show Montevideo numbers anywhere; mobile numbers are not geographic; the former-code mapping is for the main city of each department
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Uruguay

## Language and culture

### Rioplatense Spanish: voseo and sh-sounding "ll/y"
- Look for: "vos" instead of "tú" with its own verb forms in signs, ads and graffiti; people pronouncing ll/y as "sh" or "zh"
- Points to: Rio de la Plata region (Uruguay and Argentina, not Uruguay alone)
- Strength: medium for the region, weak for telling Uruguay from Argentina (two sources: Rioplatense Spanish page and Uruguay page context)
- Counterexamples: voseo also exists elsewhere in Latin America but is non-standard there; Buenos Aires text looks alike
- Sources: https://en.wikipedia.org/wiki/Rioplatense_Spanish

### Mate and thermos carried in public
- Look for: people walking with a gourd and a thermos of hot water, stalls and kiosks selling hot water and yerba
- Points to: Uruguay, Argentina, Paraguay (southern South America); the source says in Uruguay people commonly walk around the streets toting a mate gourd and a thermos
- Strength: medium for the region, weak between Uruguay and Argentina (two sources)
- Counterexamples: also consumed in southern Brazil and parts of Chile
- Sources: https://en.wikipedia.org/wiki/Mate_(drink)

## Landscape and climate

### Rolling grassland with low hills, no mountains
- Look for: gently rolling plain or plateau, low ridges (cuchillas), no peak above about 513 m, sandy flat Atlantic coast, flat Río de la Plata shore
- Points to: Uruguay (or neighbouring pampas of Argentina and southern Brazil highlands)
- Strength: medium (two sources: geography and climate pages)
- Counterexamples: the page describes the country as a transition from the Argentine pampas to southern Brazil's uplands, so those areas look similar; hills are more prominent in the north
- Sources: https://en.wikipedia.org/wiki/Geography_of_Uruguay; https://en.wikipedia.org/wiki/Climate_of_Uruguay

### Livestock pasture dominates land use
- Look for: cattle and sheep on open pasture, fenced paddocks, few crops visible
- Points to: Uruguay interior (the Agriculture and Livestock Ministry figure cited: meat and sheep farming occupies 59.6% of the land)
- Strength: weak (also true of neighbouring grasslands; single source)
- Counterexamples: coast and Montevideo area are urban; 82.4% figure includes mixed farming such as dairy and forage
- Sources: https://en.wikipedia.org/wiki/Uruguay

### Humid subtropical, fairly uniform nationwide
- Look for: green vegetation year round, damp spring, warm summer, mild winters, frequent fog and humidity, no snow-capped terrain
- Points to: Uruguay is almost entirely Köppen Cfa; climate varies little between departments, so it excludes more than it locates
- Strength: weak (climate alone; a single page)
- Counterexamples: vegetation without a month is weak; the page says extremes are rare, so little separates regions
- Sources: https://en.wikipedia.org/wiki/Climate_of_Uruguay
