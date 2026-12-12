# Sweden clues

Entries use the shared format (`references/clues/README.md`). All facts below were read from the cited Wikipedia pages on 2026-12-12; every entry therefore rests on one source family and is marked "(single source)" unless stated. Cross-country clues that lead here are in `references/clues/global.md`.

Omitted on purpose: a plate-prefix table (Swedish plates are random and carry no place), a postal-code lookup table (a bare 5-digit value collides with German, French, US and other codes and the table shape cannot require the "123 45" space), and mobile number prefixes (07x numbers are not tied to a place).

## Text and plates

### Plate format ABC 123 or ABC 12A, no region code
- Look for: black characters on white, three letters, a space, two digits and a final digit or letter (letter from 2019); EU stripe on all newly made plates since 2014. Letters I, Q, V, Å, Ä, Ö are never used (O is also excluded as the last character)
- Points to: Sweden (country level only). The combination has no connection with a geographic location
- Strength: medium (single source)
- Counterexamples: personal plates of up to seven characters exist; police, fire and bus vehicles use the same plate as private cars; plates of scrapped or exported cars are reused after a quarantine; small "American" 30x11 cm plates exist
- Sources: Wikipedia "Vehicle registration plates of Sweden", https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Sweden

### Last plate digit: month of vehicle tax
- Look for: the last character of an ABC 123 plate; it shows the month the vehicle tax is due (before 2018 also the inspection month). A tax sticker between the letters and digits was used until 1 January 2010 (older plates have a wider gap)
- Points to: an approximate date window for the photo or vehicle: a gap for a sticker implies the plate was made before 2010
- Strength: weak (single source; says nothing about place)
- Counterexamples: plates stay on a car for its whole life, so old plate styles persist
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Sweden

## Road signs

### Yellow background on warning and prohibition signs
- Look for: triangular warning signs and round prohibition signs with a yellow (yellow/orange) background and red border instead of white; the no-parking and no-standing signs are blue
- Points to: Sweden (Finland and Iceland have similar signs per the source)
- Strength: medium (single source)
- Counterexamples: Finland and Iceland use similar signs; Norway and others use white; old signs and signs on private areas vary
- Sources: Wikipedia "Road signs in Sweden", https://en.wikipedia.org/wiki/Road_signs_in_Sweden

### Wide range of animal warning signs (moose, reindeer)
- Look for: warning triangles for moose, deer, wild boar, reindeer, sheep, horse and cow; the moose sign is the most typical
- Points to: Sweden (rural and forested roads); reindeer signs weakly suggest the north
- Strength: weak (single source; animal signs exist in many northern countries)
- Counterexamples: Finland and Norway have similar animal signs; the "more types than most European countries" comparison is the source's wording
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Sweden

### STOP in English, realistic silhouettes, Tratex type
- Look for: an octagonal stop sign reading "STOP" (not a Swedish word); people on signs drawn as realistic silhouettes rather than stylised icons; lettering in Tratex
- Points to: Sweden
- Strength: weak (single source)
- Counterexamples: many countries use English STOP; silhouettes and fonts are hard to judge in low-resolution images
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Sweden

### Direction sign colours: green motorway, blue ordinary, yellow private road
- Look for: green direction signs on motorways and medium-blue on ordinary roads (colour split introduced around 1978); a yellow background on signs marking a private (enskild) road, white for roads to companies
- Points to: Sweden; a yellow direction sign suggests a private road, usually of poorer quality
- Strength: weak (single source)
- Counterexamples: colour rules vary between countries and old dark-blue signs from the 1960 reform may remain
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Sweden

## Phone numbers, addresses and buildings

### Landline phone number and area code
- Look for: a number starting 0 plus a 1-3 digit code: 08 Stockholm; shorter codes are bigger towns (e.g. 013 Linköping, 018 Uppsala, 021 Västerås). Run `clues.py lookup area-code <number> --country se`
- Points to: the town the code is named after; hyphenated sources list several towns for one code and the lookup returns all
- Strength: medium (single source; table is a 2018 snapshot)
- Counterexamples: 010, 020, 077 are not geographic; 07x numbers are mobile; companies print a head-office number; portability is not covered by the source
- Sources: Wikipedia "Telephone numbers in Sweden", https://en.wikipedia.org/wiki/Telephone_numbers_in_Sweden

### Postal code: lower number further south
- Look for: a five-digit code written "123 45" before the town; the first digit grows northward (1 Stockholm County, 2 Skåne and parts of Kronoberg/Blekinge, 4 Gothenburg area, 8 northern Uppsala to Jämtland); the space comes after the third digit
- Points to: broad region (south to north gradient); first digits 10-19 are Stockholm
- Strength: weak (single source; no lookup table because a bare 5-digit value collides with other countries)
- Counterexamples: first digit 1 breaks the north-south order; mailbox and street codes of big cities use different series
- Sources: Wikipedia "Postal codes in Sweden", https://en.wikipedia.org/wiki/Postal_codes_in_Sweden

### Falu red timber buildings
- Look for: wooden buildings (houses, barns, churches) painted a deep red with white trim; Falu red is a pigment from the Falun copper mine, traditionally used in flour-based paint on wooden exteriors
- Points to: Sweden, Finland or Norway (country-level, rural areas)
- Strength: weak (single source)
- Counterexamples: the paint is also used in Finland and Norway; red wooden houses exist elsewhere in Scandinavia
- Sources: Wikipedia "Falun red", https://en.wikipedia.org/wiki/Falun_red

### Driving side: right, since 3 September 1967
- Look for: traffic on the right-hand side
- Points to: excludes the left-driving countries; no inside-country information
- Strength: weak (single source; negative clue)
- Counterexamples: nearly all neighbours also drive on the right
- Sources: Wikipedia "Dagen H", https://en.wikipedia.org/wiki/Dagen_H
