# India clues

Entries use the shared format (`references/clues/README.md`). Clues that tell India apart from other countries (left-hand traffic, multi-script signs, auto-rickshaws) belong in `references/clues/global.md`. "Points to" here stays inside India. Lookups: `clues.py lookup plate|area-code|postal-code <value> --country in`.

## Text and numbers

### PIN code on shop boards, courier slips and hoardings
- Look for: a 6-digit number after a town name (`Pune 411001`, `Bengaluru - 560 001`, `PIN: 600028`), on a shop sign, letterhead, bus ticket, courier label or advertisement
- Points to: the first two digits give the state or postal circle (11 Delhi, 12-13 Haryana, 14-15 Punjab, 17 Himachal, 20-28 Uttar Pradesh/Uttarakhand, 30-34 Rajasthan, 36-39 Gujarat, 40-44 Maharashtra, 45-48 Madhya Pradesh, 56-59 Karnataka, 60-66 Tamil Nadu, 67-69 Kerala, 70-74 West Bengal, 75-77 Odisha, 78 Assam, 80-85 Bihar/Jharkhand); 3-digit exceptions inside a circle (396193 and 396210-396240 are Dadra and Nagar Haveli and Daman and Diu; the rest of 396, e.g. 396001 Valsad, is Gujarat): 403 Goa, 605 Puducherry, 682551-682559 Lakshadweep (the rest of 682 is Kerala, e.g. 682001 Kochi), 737 Sikkim, 744 Andaman and Nicobar, 790-799 north-east states → `clues.py lookup postal-code <value> --country in`
- Strength: medium (names where the business or post office is; pair it with the script or a town name to pick between shared prefixes)
- Counterexamples: a chain's head-office address printed on branch signs; shared circles (18-19 Jammu and Kashmir/Ladakh, 20-28 Uttar Pradesh/Uttarakhand, 80-85 Bihar/Jharkhand); enclaves such as Mahe and Yanam use the neighbouring circle's PIN; the first digit 9 is Army Postal Service, not a place
- Sources: en.wikipedia "Postal Index Number" (zones, sorting districts, exceptions 396/403/605/682/737/744/79x; the 396 and 682 exceptions cover only the small territories' own ranges), https://en.wikipedia.org/wiki/Postal_Index_Number

### Landline STD code on shop boards, vans and hoardings
- Look for: a phone number written `011-2345 6789`, `(022) 2345 6789`, `0471 233 1234` or `+91 80 ...`: the digits after the leading 0 are the STD (trunk) code; mobile numbers (10 digits starting 6-9) have none
- Points to: 2-digit codes are the big metros (11 Delhi, 20 Pune, 22 Mumbai, 33 Kolkata, 40 Hyderabad, 44 Chennai, 79 Ahmedabad, 80 Bengaluru); 3-digit codes name second-tier cities (e.g. 120 Ghaziabad and Noida, 124 Gurugram, 141 Jaipur, 161 Ludhiana, 261 Surat, 422 Coimbatore, 471 Thiruvananthapuram, 484 Kochi, 522 Lucknow, 712 Nagpur) → `clues.py lookup area-code <value> --country in`
- Strength: medium (this pack carries about 80 codes; a miss is not evidence of anything)
- Counterexamples: a head office's number on a branch's board; call-forwarding and cloud numbers keep the issuing city's code; 172 covers Chandigarh, Mohali and Panchkula (three states/UTs); 1800 toll-free numbers carry no place
- Sources: en.wikipedia "Telephone numbers in India" (STD code lengths and list), https://en.wikipedia.org/wiki/Telephone_numbers_in_India

### State and RTO code on a number plate
- Look for: the first two letters of a plate (`MH 12 AB 1234`: state MH Maharashtra, RTO 12 Pune), usually followed by two digits, 1-3 series letters and a number of up to 4 digits; Delhi uses 1-13 without a leading zero (`DL 1C`)
- Points to: the state or union territory where the vehicle was first registered; the RTO digits narrow it to an office (MH01-03 Mumbai, KA01-05 Bengaluru, TN01 Chennai, DL1-13 Delhi districts) → `clues.py lookup plate <value> --country in`. Andhra Pradesh registers new vehicles under one code (AP-39, AP-40) since 2019 and Telangana moved from TS to TG in 2024, so within those states the digits say nothing about the district
- Strength: medium (names the home of the car; on a parked car in a metro it is weak, on a local bus or municipal vehicle it is strong)
- Counterexamples: cars move with their owners (Bengaluru and Delhi plates all over the country); rental and trade plates; BH-series plates carry no state; some RTO numbers are reserved by vehicle category (HR12 private and HR46 commercial in Rohtak)
- Sources: en.wikipedia "Vehicle registration plates of India" (format since 1 July 1989, state codes, BH series), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India; en.wikipedia "List of Regional Transport Office districts in India" (RTO offices, AP-39/AP-40, DL-1 to DL-13), https://en.wikipedia.org/wiki/List_of_Regional_Transport_Office_districts_in_India

### Plate code generation as a date bound (chronolocation)
- Look for: an obsolete or new state code on a plate: `UA` (Uttaranchal, before UK), `OR` (Orissa, before OD), `DN` (Dadra and Nagar Haveli, now DD), `TS` (Telangana 2014-2024, now TG), `AP-39`/`AP-40` (Andhra Pradesh, from 2019 and 2023), `BH` (Bharat series, 2021 notification), `UP-1` to `UP-10` (defunct, old Uttarakhand districts)
- Points to: a plate with a retired code was issued before the change, and TG, DD, AP-39 and BH plates after it; a new-series plate on an old-looking car is a re-registration. HSRP plates (hologram, chromium sticker) were introduced by an amendment dated 1 June 2005, and the four-part state/RTO/series/number format dates from 1 July 1989 (earlier formats had three letters)
- Strength: weak (a car outlives its code; the code gives a lower or upper bound for the registration, not for the photo)
- Counterexamples: the owner may re-register; government vehicles and old plates stay in use for decades; TS and TG plates coexist in Telangana
- Sources: en.wikipedia "Vehicle registration plates of India" (obsolete codes UA, OR, DN, TS; HSRP 2005; BH series; 1989 format), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India; en.wikipedia "List of Regional Transport Office districts in India" (DN-09 merged into DD, UP-1 to UP-10 defunct, AP-39 since February 2019), https://en.wikipedia.org/wiki/List_of_Regional_Transport_Office_districts_in_India

### Plate colour: vehicle category, not place
- Look for: plate background and text: white/black private; yellow/black commercial transport (taxis, trucks, goods carriers); black/yellow rental self-drive; green/white private electric, green/yellow commercial electric; black plate with white arrow-up numbers for military, blue plate with yellow numbers for diplomatic
- Points to: the vehicle's use (a yellow plate on a small car is a taxi), which helps pick a taxi livery or a transport-corporation bus; it never narrows the state
- Strength: weak (use classification only; no place)
- Counterexamples: private cars used as taxis with white plates; colours are national, not state-specific
- Sources: en.wikipedia "Vehicle registration plates of India" (colour table: private, commercial, rental, electric, military), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_India

## Language, script and toponyms

### Script on shop boards and signs: Indian states by writing system
- Look for: the non-Latin script on shop boards, bus destination boards and road signs: Devanagari (Hindi, Marathi, Nepali), Tamil, Telugu, Kannada, Malayalam, Bengali-Assamese, Gujarati, Gurmukhi (Punjabi), Odia, Urdu/Perso-Arabic
- Points to: Tamil script → Tamil Nadu and Puducherry; Malayalam → Kerala (also Lakshadweep, Mahe); Kannada → Karnataka; Telugu → Andhra Pradesh and Telangana; Bengali → West Bengal and Tripura; Gujarati → Gujarat; Gurmukhi → Punjab; Odia → Odisha; Devanagari → the Hindi belt (Delhi, Uttar Pradesh, Madhya Pradesh, Rajasthan, Bihar, Haryana...) and Maharashtra (Marathi) and Goa (Konkani) → shortlist the states, then use `board.py children in` to narrow
- Strength: medium (script names a state group; the three-language mix on one sign narrows further)
- Counterexamples: border areas and migrant neighbourhoods carry the neighbour's script; Urdu appears on mosque and shop signs everywhere, especially in Hyderabad, Lucknow and Old Delhi; the same sign (e.g. a danger sign) can carry eight scripts
- Sources: en.wikipedia "Languages of India" (official languages and scripts; multilingual danger sign with eight scripts), https://en.wikipedia.org/wiki/Languages_of_India; en.wikipedia "Three-language formula" (regional language plus Hindi plus English in non-Hindi states), https://en.wikipedia.org/wiki/Three-language_formula

### Hindi on signs and boards: present or absent
- Look for: Hindi (Devanagari) next to the regional language on a government board, railway station sign or national highway sign
- Points to: national highway signs carry the state language, Hindi and English; state highway and urban road signs carry the state language and English; under the Official Languages Rules 1976 the three-language formula does not apply in Tamil Nadu, so Hindi is least likely on local boards and signs there
- Strength: weak (a hint, not a state selector)
- Counterexamples: railway and central government boards use Hindi everywhere; local usage varies with how recent the board is and who put it up
- Sources: en.wikipedia "Road signs in India" (national highways: state language, Hindi, English; state highways: state language and English), https://en.wikipedia.org/wiki/Road_signs_in_India; en.wikipedia "Three-language formula" (not applicable in Tamil Nadu, Official Languages Rules 1976), https://en.wikipedia.org/wiki/Three-language_formula

### Place-name suffixes (toponyms)
- Look for: the ending of a town or village name on a sign, station board or map: -pur/-pura (Sanskrit "city", all India, very common in the Hindi belt and Assam), -abad (Persian "city": Hyderabad, Nizamabad), -garh (fort), -nagar, -palli/-palle/-palem/-peta/-ooru (Andhra Pradesh and Telangana), -halli/-ooru/-pete (Karnataka), -ur/-kode/-kara/-puzha/-mangalam (Kerala), -pattinam/-kottai (Tamil Nadu coast and interior)
- Points to: -palli, -palem and -peta point to Telugu country, -halli to Karnataka (and the Karnataka-Andhra border), -kode, -kara, -puzha to Kerala; -pur and -nagar alone point to nothing
- Strength: weak (only the Dravidian endings narrow the state; the rest are pan-Indian)
- Counterexamples: -pur occurs from Assam to Tamil Nadu; -ur is common in Tamil Nadu and Kerala alike; renamed places (Prayagraj, Gurugram) changed their suffix
- Sources: en.wikipedia "Place names in India" (suffix meanings; Andhra/Telangana, Karnataka, Kerala sections), https://en.wikipedia.org/wiki/Place_names_in_India

## Roads

### National Highway number: parity gives direction
- Look for: `NH 44`, `NH 48`, `NH 27` on a blue/green sign or a milestone
- Points to: since the April 2010 renumbering, north-south highways have even numbers and east-west highways odd numbers; even numbers rise from east to west starting at NH2, odd numbers rise from north to south starting at NH1 → `osm.py route --kind road --ref <NH>` gives the corridor (e.g. NH44 is the longest, Srinagar to Kanyakumari)
- Strength: medium (a corridor of hundreds of km; pair it with a kilometre marker or town)
- Counterexamples: old three-digit and pre-2010 numbers are still painted on older boards (NH 7, NH 4 and so on mean different roads in the new system); state highways have their own prefixes
- Sources: en.wikipedia "National highways of India" (2010 numbering, odd/even rule; NH44 longest) (single source), https://en.wikipedia.org/wiki/National_highways_of_India

### Highway location marker (milestone)
- Look for: a roadside stone or plate with the highway number, the distance to the next big city and to the last town on the route, in the local script
- Points to: the town named on it and the highway; the script is the state language or Hindi, so it narrows to a state group → read the town name and run `osm.py route --kind road --ref <NH>`
- Strength: medium (names the next big town and the highway)
- Counterexamples: markers are often repainted by contractors, show districts rather than towns, or carry only the next village
- Sources: en.wikipedia "Highway location marker" (Indian marker: highway number, distance to next big city and to last town, Hindi or state language), https://en.wikipedia.org/wiki/Highway_location_marker

### Direction signs: language mix and layout
- Look for: road signs in the Indian Roads Congress style: Transport/Arial lettering, circles with red slash for prohibitions, blue circles for compulsory instructions, triangles with red borders for cautions
- Points to: India in general (UK/Vienna-style signs with imperial markings dropped in 1963); the number of languages on a sign separates national highways (state language + Hindi + English) from state and city roads (state language + English)
- Strength: weak (confirms India and road class, not place)
- Counterexamples: private boards and old signs break the standard; tourist areas add other languages
- Sources: en.wikipedia "Road signs in India" (IRC standards, post-1963 metric signs, language rules), https://en.wikipedia.org/wiki/Road_signs_in_India

## Vehicles and liveries

### Auto-rickshaw livery by city
- Look for: the colour scheme of the three-wheeler: green and yellow CNG autos in Delhi and Agra (earlier black and yellow); in Mumbai the only change for CNG is the "CNG" print on the back or side
- Points to: Delhi/Agra for green-yellow; other cities use their own rules (the number of cities with a mandated colour is not known to this pack) → compare with an image search of `<city> auto rickshaw colour`
- Strength: weak (a city-level candidate, not exclusion)
- Counterexamples: Delhi autos are used in nearby NCR towns; electric autos are painted by operators; colours change by regulation
- Sources: en.wikipedia "Auto rickshaw" (India section: CNG green and yellow livery in Delhi and Agra, Mumbai CNG print), https://en.wikipedia.org/wiki/Auto_rickshaw

### Yellow Ambassador taxis (Kolkata)
- Look for: a yellow metered taxi, usually an Ambassador sedan, in an urban setting; radio taxis are newer
- Points to: Kolkata (almost all of the city's taxis were Hindustan Ambassadors); Ambassador taxi sales were outlawed there from 1 April 2011
- Strength: medium (strong for Kolkata, weaker for other Indian cities that also have yellow taxis, e.g. Mumbai)
- Counterexamples: Ambassadors also served as taxis outside Kolkata (the Goa photo on the Hindustan Ambassador page shows one); yellow and black taxis exist in several cities; Kolkata now has app-cabs and newer yellow models
- Sources: en.wikipedia "Kolkata" (yellow metered taxis, mostly Hindustan Ambassadors), https://en.wikipedia.org/wiki/Kolkata; en.wikipedia "Hindustan Ambassador" (Kolkata taxi service, 2011 sales ban), https://en.wikipedia.org/wiki/Hindustan_Ambassador

## Architecture and urban form

### Temple towers: gopuram vs shikhara
- Look for: the form of a Hindu temple's tower: tall gateway towers covered with sculptured tiers (gopuram) vs curved beehive spires (shikhara of the Nagara style)
- Points to: Dravidian style in the south (Tamil Nadu above all, also Karnataka, Andhra Pradesh and Telangana); Nagara style in the north; Kerala differs (see below)
- Strength: medium
- Counterexamples: Dravidian-style temples were built by diaspora and in other regions; Jain temples reuse regional styles; modern concrete temples copy either
- Sources: en.wikipedia "Architecture of India" (Dravidian vs Nagara styles; Tamil gopuram at Meenakshi Temple), https://en.wikipedia.org/wiki/Architecture_of_India

### Kerala: steep tiered sloping roofs with projecting eaves
- Look for: sloping, multi-tiered tiled roofs with deep eaves and timber gables (mukhappu) on temples, houses and palaces; laterite walls in the interior
- Points to: Kerala (also the adjacent coast of Karnataka and the far south of Tamil Nadu); very large gopuram temples are rare there
- Strength: medium
- Counterexamples: the style is copied on resorts and restaurants outside Kerala; Bengal's roofs are similar in form
- Sources: en.wikipedia "Architecture of Kerala" (sloping roofs with projecting eaves, tiered, mukhappu gable), https://en.wikipedia.org/wiki/Architecture_of_Kerala

### Rajasthan: forts, havelis and Rajput-style palaces
- Look for: sandstone forts on hills, painted havelis with jharokha balconies and carved facades, chhatri pavilions
- Points to: Rajasthan (Jaisalmer, Jaipur, Udaipur), with spill-over in Gujarat and Haryana
- Strength: weak (a style, not a boundary; modern copies are common in hotels everywhere)
- Counterexamples: havelis also stand in Punjab, Gujarat and Uttar Pradesh; Mughal and Rajput styles mix
- Sources: en.wikipedia "Architecture of India" (Rajasthan forts and havelis section), https://en.wikipedia.org/wiki/Architecture_of_India

## Vegetation, climate and terrain

### Monsoon and climate zones by region
- Look for: dry thorn scrub and dunes (arid), lush evergreen palm and rubber cover (wet), alpine and conifer slopes (Himalaya), flooded paddy and humid subtropical forest (north-east)
- Points to: arid Thar Desert in western Rajasthan; tropical wet climate along the Malabar Coast and Western Ghats (Kerala, coastal Karnataka, Konkan); tropical savanna over inland peninsular India; humid subtropical in the north and north-east; montane Himalayas
- Strength: weak (vegetation without a month is always weak; use it to exclude regions)
- Counterexamples: irrigated canals green the desert (Indira Gandhi Canal); planted palms and eucalypts occur across the country; the monsoon season (June to September) greens most of the country, so a dry-season photo and a wet-season photo of the same place differ greatly
- Sources: en.wikipedia "Climate of India" (Thar Desert, Malabar Coast tropical wet, savanna, humid subtropical, montane), https://en.wikipedia.org/wiki/Climate_of_India

### Rain timing: Tamil Nadu's north-east monsoon
- Look for: wet, green, cloudy conditions in October-December on the Coromandel (east) coast, while most of India is dry and cloudless
- Points to: Tamil Nadu (and adjacent Andhra coast, Puducherry) in October-December; the rest of the country has its rain from June to September
- Strength: weak (a month-and-region check; cyclones also bring rain to the Odisha and Andhra coasts)
- Counterexamples: western disturbances bring winter rain to the north-west; a photo's month is rarely certain
- Sources: en.wikipedia "Climate of India" (post-monsoon / north-east monsoon season; Tamil Nadu receives most of its annual rainfall then), https://en.wikipedia.org/wiki/Climate_of_India
