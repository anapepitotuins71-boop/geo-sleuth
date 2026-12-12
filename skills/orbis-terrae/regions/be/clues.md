# Belgium clues

Entries use the shared format (`references/clues/README.md`). All facts below were read from the cited Wikipedia pages on 2026-12-12; every entry therefore rests on one source family and is marked "(single source)" unless stated. Cross-country clues that lead here are in `references/clues/global.md`.

Omitted on purpose: a postal-code lookup table (a bare 4-digit value collides with Austria, Switzerland, Denmark and others, and the first digit is shared by several provinces: 1xxx, 3xxx and 6xxx), a plate-prefix table (Belgian plates carry no geography), and mobile number prefixes (04xx numbers are not tied to a place).

## Text and plates

### Red-on-white plate, 1-ABC-123 format
- Look for: a European-size plate with red (ruby red) characters on a white background, three letters and three digits preceded by a digit (e.g. `1-ABC-123`); plates issued from 2021 begin with a 2. Older plates from 1973-2008 are letters-first-digit-last, still legal
- Points to: Belgium (country level only)
- Strength: medium (single source)
- Counterexamples: plates follow the owner and can be moved to a new car, so old or dirty plates sit on new cars; foreign cars and company/EU vehicles are common near borders and in Brussels
- Sources: Wikipedia "Vehicle registration plates of Belgium", https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Belgium

### Belgian plates carry no region code
- Look for: any Belgian plate; the letters and digits do not encode a province or town
- Points to: nothing inside the country; use it to stop searching for a regional code
- Strength: medium (single source; negative clue)
- Counterexamples: special prefixes exist (see next entry); a plate only tells when a combination was issued, not where
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Belgium ("The combination on the plate does not give any information about the geographical location")

### Special plate types: CD, T, international bodies, military
- Look for: first letter(s) with a meaning: CD diplomats, G agricultural, M or W motorcycles, O vintage cars, S scooters, T/TX taxis, Q/U trailers, Z dealers; a plate for staff of international bodies (possibly time-limited, shown inside the star circle); military vehicles with white plates, black characters and a Belgian flag
- Points to: vehicle type; diplomatic and international-body plates weakly suggest the Brussels area where those bodies sit
- Strength: weak (single source)
- Counterexamples: the same plates drive around the whole country and abroad
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Belgium

## Language and signs

### Dutch, French or German street and place names
- Look for: language of street signs, shop signs and official notices: Dutch in Flanders, French in Wallonia, both in the Brussels-Capital Region (bilingual street signs), German in the small German-speaking community in the east. Two names for one town (e.g. Liège / Luik, Mons / Bergen, Ypres / Ieper) point to a bilingual context
- Points to: the language area; Dutch = Flanders, French = Wallonia, both = Brussels, German = eastern German-speaking community
- Strength: medium (single source; municipalities with language facilities are an exception)
- Counterexamples: a large French-speaking population lives in Flemish municipalities around Brussels; official communication is in the region's language, but a few municipalities have language facilities; shop and brand names are often in English or the other language
- Sources: Wikipedia "Languages of Belgium", https://en.wikipedia.org/wiki/Languages_of_Belgium

### Dutch dialect vocabulary: "Flemish"
- Look for: Dutch spoken or written with local features; the main Belgian Dutch dialects are Brabantian, West Flemish, East Flemish and Limburgish (all also spoken across the border in the Netherlands)
- Points to: Flanders (and Brussels periphery); West Flemish also points toward the west
- Strength: weak (single source; dialect assignment from text alone is hard)
- Counterexamples: standard Belgian Dutch is almost identical to Dutch in the Netherlands, and the dialects continue over the border
- Sources: https://en.wikipedia.org/wiki/Languages_of_Belgium

### Regional road agencies on roadworks and sign manuals
- Look for: roadworks boards, signs or sign designs credited to or maintained by a regional agency: Agentschap Wegen en Verkeer (Flanders), Service Public de Wallonie (Wallonia), Brussels Mobility (Brussels). Road-sign competence was devolved to these three agencies after the 1980s state reforms
- Points to: the region (Flanders / Wallonia / Brussels) responsible for the road
- Strength: weak (single source)
- Counterexamples: federal motorway and municipal roads may carry other bodies' names; the article describes recent regional manual updates, so older signs differ
- Sources: Wikipedia "Road signs in Belgium", https://en.wikipedia.org/wiki/Road_signs_in_Belgium

### Road-sign typeface SNV
- Look for: direction and information signs lettered in SNV; tourist, point-of-interest and public-institution signs in Helvetica Medium Italic
- Points to: Belgium (country level)
- Strength: weak (single source)
- Counterexamples: other typefaces on private signs and on signs being replaced; neighbouring countries have their own national fonts that look similar to a casual viewer
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Belgium

## Phone numbers and addresses

### Landline phone number format and area code
- Look for: a number written `0x xxx xx xx` (one-digit code: 02 Brussels, 03 Antwerp, 04 Liège, 09 Ghent) or `0xx xx xx xx` (two-digit code, e.g. 056 Kortrijk), area code often set off with a slash; mobiles are `04xx xx xx xx`. Run `clues.py lookup area-code <number> --country be`
- Points to: the town the code is named after and its surroundings (e.g. 04 covers Liège and Voeren, 056 reaches Kortrijk, Comines-Warneton and Mouscron)
- Strength: medium (single source; a shop's own landline is usually local)
- Counterexamples: Wikipedia states number portability exists for landlines and mobiles, so a code may no longer match a local switch; company head offices print a head-office number; 04xx numbers are mobile (all over the country); a Liège landline never starts 046-049
- Sources: Wikipedia "Telephone numbers in Belgium", https://en.wikipedia.org/wiki/Telephone_numbers_in_Belgium

### Postal code before the town, first digit by province
- Look for: a four-digit code before the municipality on address plates, shop invoices, mail ("8500 Kortrijk"); bpost advises against writing "B-" in front. The first digit roughly indicates the province; more zeros mean a larger town in that province (Bruges 8000, Kortrijk 8500)
- Points to: province or town (first digit); Brussels Capital Region, western Flemish Brabant and Walloon Brabant all share 1xxx, eastern Flemish Brabant and Limburg share 3xxx, Hainaut and Luxembourg share 6xxx
- Strength: weak (single source; no lookup table because a bare 4-digit value collides with other countries)
- Counterexamples: reserved special numbers exist for EU institutions, NATO, broadcasters and parliaments; foreign 4-digit codes (Austria, Switzerland, the Netherlands uses letters too) look similar
- Sources: Wikipedia "Postal codes in Belgium", https://en.wikipedia.org/wiki/Postal_codes_in_Belgium
