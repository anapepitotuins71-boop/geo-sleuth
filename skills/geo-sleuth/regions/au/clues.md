# Australia clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues (driving on the left, yellow diamond warning signs, eucalyptus trees) belong in `references/clues/global.md`.

## Text and numbers

### State and territory license plate colours
- Look for: the background and text colour of standard passenger-car plates — yellow background with black text → New South Wales; white with maroon text → Queensland; white with blue text and a blue stripe across the top → Western Australia; white with ochre/orange text → Northern Territory; white with dark-blue text (often `VIC`) → Victoria; white with black text (`SA`) → South Australia; white with blue text (`TAS` / `ACT`) → Tasmania or Australian Capital Territory
- Points to: the state or territory where the vehicle was **registered**
- Strength: medium when several parked cars in a residential street share one state's plate colour; weak for a single vehicle on an interstate highway
- Counterexamples: NSW also issues white-background slimline and custom plates; every state sells vanity and commemorative plates in non-standard colours; interstate travellers, rentals and freight vehicles are common along major highways and border cities
- Sources: en.wikipedia "Vehicle registration plates of Australia" (standard plate colour schemes per state/territory), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Australia

### Four-digit postal codes
- Look for: a 4-digit postcode on shop signs, real-estate boards, council bins, or delivery vans (`2000`, `2601`, `3000`, `4000`, `5000`, `6000`, `7000`, `0800`)
- Points to: the state or territory → `clues.py lookup postal-code <code4> --country au`
- Strength: medium (local businesses and real-estate signs almost always show the local postcode)
- Counterexamples: a few border towns are served by a post office in the neighbouring state (e.g. some NSW towns near the Victorian or Queensland border); national firms may display a Sydney `2000` or Melbourne `3000` head-office address
- Sources: en.wikipedia "Postcodes in Australia" (state and territory postcode ranges), https://en.wikipedia.org/wiki/Postcodes_in_Australia

### Landline area codes (`02`, `03`, `07`, `08`)
- Look for: a 10-digit fixed-line number starting with `02`, `03`, `07` or `08` (or `+61 2/3/7/8`) on shopfronts, tradie vans or real-estate boards
- Points to: one of the four geographic numbering regions → `clues.py lookup area-code <number> --country au`
- Strength: medium for excluding the other three regions (each code except `07` spans 2–3 states/territories)
- Counterexamples: `04xx` numbers are mobile and non-geographic; `13`, `1300` and `1800` numbers are nationwide; border towns can carry the neighbouring state's code (Broken Hill NSW uses `08`, Wodonga VIC uses `02`, some Murray River towns in NSW use `03`)
- Sources: en.wikipedia "Telephone numbers in Australia" (geographic area-code regions and border exceptions), https://en.wikipedia.org/wiki/Telephone_numbers_in_Australia

## Infrastructure

### Stobie poles (steel-and-concrete utility poles)
- Look for: flat-sided utility poles made of two galvanised steel I-beams bolted together with a concrete core in between, often with evenly spaced bolt holes visible along the narrow steel edges
- Points to: South Australia (invented in Adelaide in 1924 due to a shortage of termite-resistant timber and used across almost the entire state)
- Strength: medium to strong (single source; virtually unique to South Australia across Australian streetscapes)
- Counterexamples: very small numbers exist in border towns just outside South Australia (e.g. Broken Hill in far-western NSW) or in specialised industrial yards; newer suburban subdivisions in Adelaide use underground power
- Sources: en.wikipedia "Stobie pole" (design, history, and South Australian distribution), https://en.wikipedia.org/wiki/Stobie_pole

### Roadside guide posts (white bollards with reflectors)
- Look for: white roadside guide posts along rural highways and their reflector shapes/colours (facing traffic on the left side of the road: red reflector; on the right side: white reflector) — Western Australia posts have a single-sided or distinctive narrow reflector band and yellow-topped variants in some shires; New South Wales posts often carry a red rectangle on the left and a black-capped top on some stretches; Tasmania uses distinctive thin white posts with small reflectors and frequent wildlife-crossing zones; South Australia pairs white posts with Stobie poles
- Points to: narrows between states when combined with soil colour, vegetation, and road-sign typography
- Strength: weak on its own (single source; designs overlap and change after road upgrades); useful as a corroborating clue alongside plates, poles or signage
- Counterexamples: national highway upgrades replace older state-specific guide posts with generic flexible plastic posts; reflector placement is standard nationwide (red left, white right)
- Sources: en.wikipedia "Road signs in Australia" (guide posts and state road-furniture conventions), https://en.wikipedia.org/wiki/Road_signs_in_Australia
