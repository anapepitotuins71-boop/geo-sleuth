# Nigeria clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Nigeria apart from other countries belong in `references/clues/global.md`. All facts below were read from the cited English Wikipedia pages on 2026-12-12; most rest on one page, so none is rated strong.

## Text and plates

### Plate format ABC-123DE: local government letters first
- Look for: a white plate, black or blue characters, in the layout three letters, three digits, two letters (e.g. `ABC-123DE`), flag or coat of arms top left, state name and slogan top centre, "Federal Republic of Nigeria" at the bottom, North American size (about 300 x 152 mm)
- Points to: Nigeria; the first three letters name the Local Government Area where the vehicle was registered (no table is in this pack: it is the registration area, not the photo location)
- Strength: weak for location (single source)
- Counterexamples: before 2011 the three LGA letters were at the end (`AB123-CDE`), so older plates read the other way round; vehicles are driven and sold across states; plates of other countries with a North American size (Liberia, Somalia) exist
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Nigeria (format, 1992/2011 series, size; cites Vanguard 2013-09-09 and Premium Times 2022-08-04)

### State name and slogan printed on the plate
- Look for: a state name and slogan in capitals across the top of the plate (e.g. a slogan such as "CENTRE OF EXCELLENCE" printed for Lagos, "CENTRE OF COMMERCE" for Kano, "CENTRE OF LEARNING" for Kaduna)
- Points to: the state of registration, a hint to where the car is based
- Strength: weak (single source; registration state, not photo location)
- Counterexamples: the table lists several states with two alternative slogans, so the slogan alone is not reliable; the slogans are readable only when the plate is close and sharp; a plate on a commercial or government vehicle can come from another state
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Nigeria (table of state slogans)

### Plate colours: commercial red, government green, diplomatic
- Look for: commercial vehicle plates with red characters, government plates in green, diplomatic plates purple and green with white characters reading CORPS DIPLOMATIQUE (consular: CC or CORPS CONSULAIRE) instead of a state name
- Points to: Nigeria; vehicle class (not a place)
- Strength: weak (single source)
- Counterexamples: private cars are the default and look the same across the country; colours fade in photos
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Nigeria

## Phone numbers

### Landline area codes start 020 since 2023
- Look for: a fixed-line number on a shop sign or notice: `0201 xxx xxxx` (Lagos), `0202` Ibadan, `0209` Abuja, otherwise `020xx` plus 5 to 7 digits, or `+234 201 ...`
- Points to: the town that the code is named after → `clues.py lookup area-code <number> --country ng`
- Strength: medium (single source; code and town, one town per code; shared codes list every town)
- Counterexamples: the leading `20` was added in 2023 (both formats were accepted until 1 January 2024), so older signs show the code without it and cannot be looked up; businesses keep head-office numbers; mobile numbers (070, 080, 081, 090, 091) are not tied to place because of number portability (2013), so no mobile table is in this pack
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Nigeria (area codes, calling formats, portability; cites ITU communications of 1.XI.2023 and 6.XI.2023)

### National phone format: 11-digit mobile numbers, 0800 toll free
- Look for: mobile numbers of eleven digits starting 070, 080, 081, 090 or 091 (`0803 xxx xxxx`), international form `+234 ...`, toll-free `0800`, emergency `112` (and `767` in Lagos State)
- Points to: Nigeria (country level, not region)
- Strength: weak (single source; Lagos 767 narrows to Lagos State)
- Counterexamples: the Lagos emergency line is only on Lagos State material
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Nigeria

## Vehicles and roads

### Yellow danfo minibuses
- Look for: yellow minibuses (often Volkswagen-based, 14 to 18 seats) with a conductor, running without timetable between parks
- Points to: Lagos (the Wikipedia pages describe them as the Lagos informal minibus system; the bigger "molue" buses were also Lagos)
- Strength: medium (two Wikipedia pages: Lagos and Danfo)
- Counterexamples: Lagos has begun reforms of bus operations and has a separate BRT system, so the fleet is changing; yellow vehicles occur elsewhere (taxis); the Danfo page carries an AI-generated notice, so rely on the Lagos page
- Sources: https://en.wikipedia.org/wiki/Lagos (transport section: yellow Danfo/Faragan, Molue); https://en.wikipedia.org/wiki/Danfo

### Keke Napep tricycles in northern cities
- Look for: three-wheeled motor tricycles as shared city transport
- Points to: Nigeria, especially northern cities (the caption says they are commonplace in many northern cities)
- Strength: weak (single source)
- Counterexamples: tricycles may also run in other cities (the caption only says northern cities have many); auto-rickshaws are common in South and Southeast Asia and in other African countries
- Sources: https://en.wikipedia.org/wiki/Transport_in_Nigeria (image caption, road transport section)

### Right-hand traffic since 1972
- Look for: which side vehicles keep to and where the driver sits
- Points to: right-hand traffic in Nigeria; its neighbours also drive on the right, so the side does not narrow the region; this is the main contrast with left-hand Kenya
- Strength: weak inside Nigeria (it excludes left-hand countries such as Kenya, Uganda, Tanzania)
- Counterexamples: imported right-hand-drive vehicles can occur; the switch happened on 2 April 1972, so very old films may differ
- Sources: https://en.wikipedia.org/wiki/Left-_and_right-hand_traffic (Nigeria: RHT since 2 April 1972; Kenya: LHT)

## Language

### Nigerian Pidgin words
- Look for: signs, shop names, bus slogans or captions with words such as "wetin" (what), "abeg" (please), "wahala" (trouble), "pikin" (small child), "commot" (get out)
- Points to: Nigeria
- Strength: weak (single source)
- Counterexamples: related English-based Pidgins and creoles are spoken in other West African countries and may share words; the page is a descriptive list, not a map
- Sources: https://en.wikipedia.org/wiki/Nigerian_Pidgin (vocabulary examples)

### Hausa in the north
- Look for: Hausa words and place-name patterns on signs and shops
- Points to: northern Nigeria; Hausa is described as dominant throughout the northern region (not in Kwara, Kogi and Benue), with Kano, Kaduna and Katsina named among the Hausa-majority states and cities
- Strength: weak (single source)
- Counterexamples: Hausa is also spoken in southern Niger and as a trade language elsewhere; large Hausa communities exist in southern cities
- Sources: https://en.wikipedia.org/wiki/Hausa_language (geographic distribution in Nigeria)

## Omitted on purpose

- Mobile-prefix table: number portability since 2013 means prefixes do not tie a number to a network or a place.
- Plate lookup table: the source gives no table of local government letter codes (only the rule), so there is no sourced table to include.
