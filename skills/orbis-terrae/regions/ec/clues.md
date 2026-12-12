# Ecuador clues

Entries use the shared format (`references/clues/README.md`). Facts come from English Wikipedia pages fetched on 2026-12-12 (raw wikitext); each entry cites its page.

**Lookups.** `data/plates.json` maps the first plate letter to the issuing province (24 letters, from https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Ecuador). **Phone area codes omitted on purpose**: the numbering plan page on Wikipedia gives the geographic blocks 2 to 8, but its table lists Loja, El Oro and Zamora under block 8 a row that looks inconsistent with the other regional blocks; the official plan it links (Arcotel PDF) and the ITU document could not be fetched to cross-check, and landline portability was not checked, so no automatic evidence is built from it (https://en.wikipedia.org/wiki/Telephone_numbers_in_Ecuador).

## Text and plates

### Province letter on car plates
- Look for: three letters then three or four digits (`PBA-1234`, `ABC-123` older); the first letter is the province of issue (P Pichincha, G Guayas, A Azuay, M Manabí, X Cotopaxi, W Galápagos, …) → `clues.py lookup plate <plate> --country ec`
- Points to: the province where the plate was issued
- Strength: weak for the photo location (single source; registration, not where the car is)
- Counterexamples: vehicles move and are sold across provinces; motorcycle, diplomatic, military and temporary plates have other formats; letters D and F are not used for provinces
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Ecuador

### Second letter and plate colour
- Look for: second letter and colour: A, U, Z commercial (orange; taxis and buses), E government (gold), X official use (gold), M or S municipal/decentralized governments (lime green), W police (white-silver); since 2012 coloured top border, white field
- Points to: vehicle type; Ecuador (format)
- Strength: weak (single source)
- Counterexamples: older single-colour plates remain valid until replaced
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Ecuador

### Plate typography and ECUADOR text
- Look for: plate 404 x 154 mm, ECUADOR in capitals at the top; FE-Schrift for characters; only Guayas plates have a light-blue crest reading COMISION DE TRANSITO DE LA PROVINCIA DEL GUAYAS at top left
- Points to: Ecuador; Guayas for the crest
- Strength: weak (single source; the Guayas crest claim is cited to a hobby site there)
- Counterexamples: the crest may be gone from newer plates
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Ecuador

### Diplomatic, military and motorcycle plates
- Look for: blue plates with two letters (CC, CD, OI, AT); military plates starting with F on black or light blue; motorcycles black on yellow `X·####`
- Points to: Ecuador (type of vehicle only)
- Strength: weak (single source)
- Counterexamples: similar formats elsewhere
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Ecuador

## Road

### E-shield highway numbering
- Look for: US-Interstate-style shields with an E number; odd numbers run north-south (west to east increasing), even numbers east-west; E35 is the Highland Trunk, the Pan-American Highway in Ecuador; E15 Pacific Trunk; E25 Coastal Trunk; E5 on the Galápagos (Baltra to Puerto Ayora)
- Points to: Ecuador; E35 means the Andean Sierra corridor
- Strength: medium (single source)
- Counterexamples: numbers can be reassigned; shields in photos can be partly hidden
- Sources: https://en.wikipedia.org/wiki/Highways_in_Ecuador

### Road signs and kilometre signs
- Look for: yellow diamond warning signs; rectangular regulatory signs except stop and give-way; suffix D/I (derecha/izquierda) in the sign codes; no blue mandatory-sign group; kilometre signs; countdown markers at 300, 200, 100 m; a triangular tram warning sign only on the Cuenca tramway
- Points to: Ecuador (excludes Europe-style blue mandatory signs)
- Strength: weak (single source; shared with much of the Americas)
- Counterexamples: neighbouring Colombia and Peru use yellow diamonds too; Chile does use blue mandatory signs, so the lack of blue signs weakly separates the two
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Ecuador; https://en.wikipedia.org/wiki/Road_signs_in_Chile

## Language and people

### Andean Spanish and Kichwa loanwords
- Look for: text or speech using `ñaño/ñaña` (brother/sister), `choclo` (corn on the cob), `chulla` (a native of Quito), `wambra` (young person); requests such as `Déme mirando`
- Points to: the Ecuadorian Andes (Sierra)
- Strength: medium (single source)
- Counterexamples: some Kichwa-origin words also occur in Peru and Bolivia; coastal Spanish differs
- Sources: https://en.wikipedia.org/wiki/Ecuadorian_Spanish

### Voseo with tú verb forms in the Sierra
- Look for: informal `vos` with forms such as `hablá`, `comé`, `hablás`, or mixed with tú-forms
- Points to: the Ecuadorian Andes in informal speech
- Strength: weak (single source; voseo is widespread in the Americas)
- Counterexamples: also in Argentina, Central America and Chile (verbal voseo with other endings)
- Sources: https://en.wikipedia.org/wiki/Ecuadorian_Spanish

## Infrastructure

### Electrical sockets and voltage
- Look for: type A and B sockets (flat pins, 120 V 60 Hz, 120/208 V)
- Points to: Ecuador in South America (unlike Chile's 220 V type L/C)
- Strength: weak (single source)
- Counterexamples: type A also used in some neighbouring countries and Central America
- Sources: https://en.wikipedia.org/wiki/Mains_electricity_by_country

### Dialling format on signs
- Look for: phone numbers written with a 0 trunk prefix and one digit, `(02) 211-1111` (Pichincha) or `(04)`; mobiles starting 09; toll-free 1-800
- Points to: Ecuador (format); the first digit is a regional block, but see the note above on why no lookup is offered
- Strength: weak (single source)
- Counterexamples: others use similar short formats; mobile numbers are not place-bound
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Ecuador
