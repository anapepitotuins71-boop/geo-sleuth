# Peru clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues (Spanish text, Quechua names) are in `references/clues/global.md`. Sources were read on 2026-12-12 as raw Wikipedia wikitext; no entry is marked strong because only Wikipedia pages were fetched.

Omitted on purpose: **plate-letter lookup**. Plates issued since 2010 start with a letter for a registration area (e.g. A, B, C, D, F Lima; V Arequipa; T La Libertad), but the Wikipedia table is a 2008 decree snapshot that lists letters "reserved for future use" and groups several regions per letter, so it is not safe for automatic lookups and the letter only says where the vehicle was registered. **Mobile numbers** (nine digits starting 9) are not tied to place since the 2010 Mobile Virtual Area. The only lookup is `area-code` (landlines; table is a 2003 plan snapshot).

## Text and plates

### Plate design since 2010
- Look for: aluminium plate with the Peruvian flag at upper left, "PERU" at top centre, a hologram sticker at top right, formats ABC-123, AB1-234 or A1B-234
- Points to: Peru, vehicles registered after January 2010; the first letter is the registration area (Lima A-F; one letter can cover several regions)
- Strength: medium for the country, weak for place (single source)
- Counterexamples: plates 1995-2009 were black on yellow (ABC-123) then white (AB-1234) and remain in use; vehicles are registered in one area and driven elsewhere
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Peru

### Plate characters repeated on taxi sides
- Look for: a large decal of the plate characters on the side of a taxi; taxi plates (A1B-234 format) end in numbers 600-699
- Points to: Peru; Colombia and Panama taxis have a similar decal practice
- Strength: weak (single source)
- Counterexamples: see the Colombia pack's side-plate entry
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Peru ; https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Colombia

### Motorcycle and mototaxi plates
- Look for: a short two-letter-four-digit plate (AB-1234) on a motorcycle or three-wheeler; numbers 6000-9999 are large motorcycles (the series said to cover mototaxis), 0000-5999 small ones
- Points to: Peru; three-wheelers are called motocar or mototaxi there
- Strength: weak (single source for the plate rule)
- Counterexamples: three-wheeled taxis also run in Colombian towns
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Peru ; https://en.wikipedia.org/wiki/Auto_rickshaw

### Landline numbers: area code
- Look for: a fixed-line number on a shop sign or van: Lima and Callao 01 + 7 digits (also written (01) 234 5678); elsewhere a 2-digit code plus 6 digits, e.g. (084) 123456; mobiles are nine digits starting 9
- Points to: the region of the code: 01 Lima and Callao; 41 Amazonas, 42 San Martín, 43 Ancash, 44 La Libertad, 51 Puno, 52 Tacna, 53 Moquegua, 54 Arequipa, 56 Ica, 61 Ucayali, 62 Huánuco, 63 Pasco, 64 Junín, 65 Loreto, 66 Ayacucho, 67 Huancavelica, 72 Tumbes, 73 Piura, 74 Lambayeque, 76 Cajamarca, 82 Madre de Dios, 83 Apurímac, 84 Cusco. Run `clues.py lookup area-code <number> --country pe`
- Strength: medium (single source; 2003 plan)
- Counterexamples: Lima head-office numbers appear on branches anywhere; old signs before the 2003 plan used other codes; mobile numbers (9XX) have no geography
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Peru

### Emergency numbers on signs
- Look for: 105 (police), 106 (ambulance), 116 (fire) painted or printed on vehicles and posts
- Points to: Peru (911 is also listed as an emergency services number)
- Strength: weak (single source)
- Counterexamples: other countries use 911 and 112
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Peru

## Language

### Andean and Lima coastal Spanish
- Look for: spelling or speech with diminutives -ito/-ita, sentence-final "pues", "pe" or "pue"; the Quechuaism "calato" (naked); Quechua-influenced vowel and intonation patterns
- Points to: Peru; Andean Spanish (slow rhythm, strong s) in the highlands, with Quechua-influenced intonation in Cusco
- Strength: weak (single source)
- Counterexamples: diminutives and "pues" appear across Latin America; Ecuador and Bolivia share Andean features
- Sources: https://en.wikipedia.org/wiki/Peruvian_Spanish

## Geography and vegetation

### Coast, sierra and selva zoning
- Look for: a narrow, arid Pacific plain with cacti and only river-valley greenery; fog-fed lomas vegetation on coastal hills; Andean highlands; flat Amazon rainforest covering about 60 percent of the country
- Points to: Peru; the arid coast points to the Pacific side, rainforest to the east
- Strength: medium (single source)
- Counterexamples: the same desert coast continues into northern Chile; the Amazon continues into neighbouring countries
- Sources: https://en.wikipedia.org/wiki/Peru

### Wax palm outlier
- Look for: very tall slender palms with pale waxed trunks in montane forest
- Points to: Colombia mainly; a disjunct population in the Andes of northern Peru
- Strength: weak (single source)
- Counterexamples: other Ceroxylon species exist in the Andes
- Sources: https://en.wikipedia.org/wiki/Ceroxylon_quindiuense

## Urban transport

### Lima BRT
- Look for: Metropolitano BRT buses and station platforms on a dedicated central lane (service started 28 July 2010)
- Points to: Lima
- Strength: medium (single source)
- Counterexamples: modelled on TransMilenio, so systems look alike; compare colours and logos
- Sources: https://en.wikipedia.org/wiki/Metropolitano_%28Lima%29
