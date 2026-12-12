# Norway clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Norway apart from its neighbours belong in `references/clues/global.md`.

**Omitted on purpose:** no phone-prefix lookup. Norwegian geographic landline numbers were abolished in January 2020 and the copper network was switched off at the end of 2022, so an 8-digit number's leading digits no longer tie to a place (source: https://en.wikipedia.org/wiki/Telephone_numbers_in_Norway, section "Landline numbers (as of 2020)"). No postal-code lookup: the source's list of 2-digit ranges overlaps (e.g. Akershus, Buskerud and Vestland each appear in several ranges) and is marked incomplete.

## Text and plates

### Plate format and nationality stripe
- Look for: ordinary plates are white with black characters, two letters then four or five digits (`AB 12345`), with a blue stripe on the left carrying the flag and `N` (stripes on plates made after 1 November 2006; some owners cover it with a label)
- Points to: Norway
- Strength: medium (single source)
- Counterexamples: Denmark also uses two letters and five digits; plates made before 2006 have no stripe; Sweden and Finland use three letters
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Norway (sections on plate types and "Nationality stripe")

### Plate colours: green, blue, black, red
- Look for: green plate with black characters (vans and small trucks with one row of seats, a tax category); blue plate with yellow characters starting `CD` (diplomatic); red plate with white characters (dealer plates); white plate with red side borders and digits only (export or tourist)
- Points to: Norway; the colour gives the vehicle category, not a place
- Strength: medium (single source)
- Counterexamples: other countries also use coloured plates for other classes; colour alone does not identify a region
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Norway (sections A to J)

### Two-letter prefix = first registration area
- Look for: the two letters before the digits on an ordinary plate, e.g. `DP`, `SN`, `NA` (`clues.py lookup plate <plate> --country no`)
- Points to: the area (and county) where the vehicle was first registered; Oslo series run DA to DZ, with a year-order ladder in Oslo (DA in 1971, later letters for later years)
- Strength: weak (single source; the registration area is fixed for the life of the plate and does not change when the car is sold or moved)
- Counterexamples: car dealers register shipments in one area; used cars move across the country; plates are reissued if stolen; electric vehicles use E-prefixed series, personalised plates have any letters
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Norway (section on prefixes and registration areas)

## Roads and signs

### Yellow direction signs
- Look for: rectangular direction signs with yellow background and black text for geographic destinations (blue on motorways), white fields for local destinations, brown for tourism
- Points to: Norway (most European countries use blue or green for non-motorway destinations)
- Strength: medium (single source)
- Counterexamples: Finland uses yellow warning and prohibition signs but not this direction-sign scheme; confirm with other cues
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Norway

### County road numbers on white signs
- Look for: a small white sign with a black road number; secondary county roads (four-digit numbers since the 2019 renumbering) are mostly not signposted
- Points to: Norway; a white number sign means a county road (fylkesvei), not an E-road or national road
- Strength: weak (single source)
- Counterexamples: national roads and E-roads use different shields; the number does not give the county
- Sources: https://en.wikipedia.org/wiki/Norwegian_county_road

### Sami and Finnish text on signs
- Look for: municipal and information signs with Norwegian and Sami names, in the north; Finnish village names near the Finnish border and in municipalities with a significant Norwegian Finnish population; Latin and Cyrillic text near the Russian border
- Points to: northern Norway (Sami), the Finnish border area (Finnish), the Russian border area (Cyrillic)
- Strength: medium (single source)
- Counterexamples: Finland has Northern Sami signs in Lapland too, so Sami alone does not separate Norway from Finland
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Norway

### Polar bear warning sign
- Look for: warning sign with a black background and white symbol of a polar bear
- Points to: Svalbard
- Strength: medium (single source)
- Counterexamples: any copy or souvenir sign elsewhere
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Norway

## Language, buildings and driving

### Nynorsk versus Bokmål on signs
- Look for: place names and text in Nynorsk (New Norwegian) endings versus Bokmål; Nynorsk is strongest in western Norway and the mountain valleys, Bokmål in the more populous areas
- Points to: western Norway and mountain valleys for Nynorsk; weak elsewhere
- Strength: weak (single source; some 15 % use Nynorsk, municipalities choose a form)
- Counterexamples: municipalities in the west can still use Bokmål; Oslo and the east use Bokmål almost entirely; both are legal everywhere
- Sources: https://en.wikipedia.org/wiki/Languages_of_Norway (sections Bokmål, Nynorsk)

### Rorbu fishing cabins
- Look for: a row of wooden cabins built on land with one end on poles over the water, usually in a fishing village (now often rented to tourists)
- Points to: coast of Western and Northern Norway, most common from Lofoten north to eastern Finnmark
- Strength: medium (single source)
- Counterexamples: tourist-style copies and boathouses exist elsewhere; the style does not identify the village
- Sources: https://en.wikipedia.org/wiki/Rorbu

### Lavvu tent
- Look for: conical tent with a tripod of poles and a circle of straight poles, no centre pole
- Points to: Sami areas of northern Norway (also Sweden, Finland)
- Strength: weak (single source; also used by campers elsewhere)
- Counterexamples: Finnish laavu is a different (lean-to) structure; modern camping lavvus appear across Scandinavia
- Sources: https://en.wikipedia.org/wiki/Lavvu

### Driving side
- Look for: traffic on the right
- Points to: Norway is right-hand traffic like Sweden and Finland; use other clues to separate them
- Strength: weak (single source; only excludes left-hand-traffic countries)
- Counterexamples: Sweden and Finland also drive on the right
- Sources: https://en.wikipedia.org/wiki/Left-_and_right-hand_traffic
