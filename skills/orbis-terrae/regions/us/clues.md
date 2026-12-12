# United States clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues that lead here (driving side, plate shape, script) are in `references/clues/global.md`. The admin1 level of this pack is the state (plus DC and the territories). Tables for ZIP and area codes: `clues.py lookup postal-code|area-code <value> --country us`. There is no plate table: a US plate number carries no state code, the state is read from the plate itself (see "State name, slogan and design on a plate").

## Text and numbers

### ZIP code on shop signs, vans and mail
- Look for: a five-digit ZIP (`90210`, sometimes ZIP+4 `90210-1234`) on a storefront, delivery van, invoice, utility bill or address line; only the first three digits matter here
- Points to: the state, because the first three digits name a USPS sectional center that follows state lines closely → `clues.py lookup postal-code <value> --country us`; the first digit alone is a region counted from the north-east (0 New England/NJ, 1 NY/PA/DE, 2 DC/VA/MD/WV/NC/SC, 3 the south-east, 4 KY/OH/IN/MI, 5 the upper Midwest, 6 IL/MO/KS/NE, 7 the south-central states, 8 the Mountain West, 9 the Pacific states)
- Strength: strong (the table is built from the full ZIP list and agrees with an independent range list; it names where the business is, not where the photo was taken)
- Counterexamples: a chain's van, an online-shop box or a mail-order return address shows the head office; 063 (Connecticut plus Fishers Island, NY), 834 (Idaho plus Alta, WY) and 739 (Oklahoma plus Texhoma, TX) cross a state line; military ZIPs (090-099 AE, 340 AA, 962-966 AP) name a unit, not a place; Mexican, French, Spanish and German codes are also five digits, so use `--country us` only when something else points to the US
- Sources: https://github.com/zauberware/postal-codes-json-xml-csv (GeoNames ZIP list, CC BY 4.0); https://www.angloinfo.com/blog/us-zip-code-prefixes-by-state-and-territory (state ranges); https://about.usps.com/postal-bulletin/2026/pb22700/html/apo.htm (military blocks); https://en.wikipedia.org/wiki/ZIP_Code

### Area code on a van, shopfront or billboard
- Look for: a phone number with a three-digit area code (`(212) 555-0100`, `1-310-…`) on a van, awning, billboard, bench ad or sign; local trades print the local code
- Points to: a state, and sometimes a city (212 and 718 New York, 312 Chicago, 213 Los Angeles) → `clues.py lookup area-code <value> --country us`; the table holds the geographic codes of the states, DC and the territories; Canadian codes are in the CA pack
- Strength: medium (the code names where the line was set up; a local business is usually local)
- Counterexamples: mobile numbers keep their code after a move; toll-free 800/833/844/855/866/877/888, 900 and 5xx codes carry no place; overlays (212/646/332, 213/323/738) share an area, so a new overlay adds nothing; a chain's national number; the newest overlays (2024-2026, e.g. 621, 679, 729) were checked on 2026-12-12 against the state regulators' announcements (each row cites them), and a code newer than the table misses
- Sources: https://github.com/google/libphonenumber (geocoding data, Apache-2.0); https://en.wikipedia.org/wiki/List_of_North_American_Numbering_Plan_area_codes

### State name, slogan and design on a plate
- Look for: the state name printed in large letters at the top or bottom of the plate (every state prints it), then the slogan and background graphic when the name is unreadable: `Land of Enchantment` and a yellow Zia sun on red (New Mexico), `Live Free or Die` (New Hampshire), `Pure Michigan`, `Famous Potatoes`-style slogans on older Idaho plates, `Big Sky Country` (Montana), a bucking horse and rider (Wyoming), `The Last Frontier` (Alaska), a rainbow (Hawaii), `Vacationland` (Maine), `Greatest Snow on Earth` with a ski/arch graphic (Utah), mountains on white with green characters (Colorado)
- Points to: the state of registration, exactly when the name is legible; slogans and graphics narrow to a few states
- Strength: medium (the state name is strong, but a registration state is not a photo location; slogans and designs are single-source memory and change often)
- Counterexamples: every state offers dozens of specialty plates (university, military, charity, retired designs) that hide the standard design; slogans are replaced every few years and old plates stay on the road for decades; out-of-state cars, rental cars, dealer plates and temporary tags are common near borders, in tourist areas and at airports; Canadian plates in the north and Mexican plates on the border are not US plates
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_United_States (state-by-state design history, not re-fetched); case

### Only a rear plate on the car
- Look for: a street scene where cars have a plate at the back and none on the front bumper, or a bumper with a bracket and no plate
- Points to: one of the states that issue a single plate per car (e.g. Florida, Pennsylvania, Arizona, Michigan, Georgia, New Mexico) rather than the states that require two
- Strength: weak (it boosts a state list, never fixes one)
- Counterexamples: front-plate states still show cars without plates (new cars, owners who ignore the law, dealers); cars from other states; bumper stickers and brackets hide the question; the list of single-plate states changes and the examples here were not re-verified state by state
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_the_United_States (single-plate states, not re-fetched); case

## Roads

### US Interstate shields
- Look for: the number on red-and-blue shield-shaped road signs
- Points to: one specific Interstate; add a skyline landmark or an exit number to fix the segment and direction
- Strength: strong (to one road)
- Counterexamples: a highway with the same number runs through several states or areas; the sign is small and easy to miss (in v010-4 the human didn't see it, the AI did)
- Sources: v010-4

### Interstate numbering grid and 3-digit spurs
- Look for: an Interstate number on a shield or overhead sign: 1-2 digits is a main route, three digits is a spur or beltway of the route named by its last two digits (I-285 around Atlanta is a beltway tied to I-85, I-495 around Washington to I-95)
- Points to: a position in the grid: odd numbers run north-south and increase from west (I-5 on the Pacific coast) to east (I-95 on the Atlantic coast); even numbers run east-west and increase from south (I-10 along the Gulf and southern border) to north (I-90 along the Canadian border); numbers ending in 5 and 0 are the long cross-country routes; a 3-digit number with an even first digit is a beltway or bypass that returns to its parent, an odd first digit is a spur ending in a city
- Strength: medium (the rule is national and official; it narrows to a band of latitude or longitude and then a state with other clues)
- Counterexamples: the grid has exceptions (I-99 in Pennsylvania, I-35 splits into E and W in Texas, Hawaii's H-1, H-2, H-3 and Alaska's A-1 are Interstates that connect to nothing); numbers are duplicated across states for spurs (many states have an I-195, I-295, I-495); a business loop `Bus.` sign sits on a US route, not an Interstate
- Sources: https://en.wikipedia.org/wiki/Interstate_Highway_System (numbering scheme, not re-fetched); case

### US Route shield and state route markers
- Look for: a white shield with black numerals and a state name/outline (US Route), or the state's own shape for its numbered highways: a gold-and-black miner's spade (California), a keystone (Pennsylvania), an outline of George Washington's head (Washington State), the Zia sun symbol (New Mexico), `M-` plus a number on a white rectangle (Michigan trunklines), `FM` and `RM` farm/ranch-to-market numbers (Texas); county routes in California are a blue pentagon with a letter and number (`G1`, `S22`)
- Points to: the state, exactly when the marker is one of these state-specific shapes; US Routes (white shield) alone only give a road
- Strength: medium (marker shapes are fixed by state standards; checked against one reference per state)
- Counterexamples: many states use a plain white circle, square or shield with the state name, so shape alone proves nothing; markers are re-designed (several states changed theirs) and a small or blurry sign may be misread; a border town can show a neighbour state's marker; US and Interstate shields are shared across states
- Sources: https://en.wikipedia.org/wiki/U.S._Route_numbering_system (shield design, not re-fetched); https://en.wikipedia.org/wiki/Manual_on_Uniform_Traffic_Control_Devices; case

### Mile markers and exit numbers
- Look for: small green posts with white numerals at the roadside (one per mile, `MILE 214`) or an exit sign `EXIT 214`; in most states the exit number equals the mile marker where the exit sits
- Points to: a position along a known road: mile numbers start at the south or west state line and reset at each border, so `I-80 mile 214` names a point in one state; the exit gap from the previous exit measures distance; combine with the road, direction and state to pin a segment
- Strength: strong for position along a road once the road and state are known; weak for the state alone
- Counterexamples: some states number exits sequentially (the New Jersey Turnpike, the Pennsylvania Turnpike, many New York roads) or converted late (Massachusetts renumbered by mile in 2021 and Connecticut earlier); toll roads sometimes use their own mileposts; posts are missing in cities, and markers on a highway with the same number in two states repeat the same digits
- Sources: https://en.wikipedia.org/wiki/Exit_number (not re-fetched); https://en.wikipedia.org/wiki/Interstate_Highway_System; case

### Pavement markers: Botts' dots and snowplow-safe reflectors
- Look for: round non-reflective ceramic dots in white or yellow between painted lines (Botts' dots) or small reflective lenses set in a recess in the pavement (snowplowable markers); raised blue reflectors beside the line mark a fire hydrant
- Points to: Botts' dots are a California signature (Caltrans introduced them; they are being replaced by paint and reflectors and also appear in the Southwest and Texas), recessed reflectors are the snow-belt (New England, upstate New York, Pennsylvania, the Midwest and Mountain states), plain raised reflectors the Sun Belt
- Strength: weak (it separates large climate zones only)
- Counterexamples: Botts' dots are removed in many places and the Caltrans phase-out leaves mixed segments; border states use both; fresh paint hides recessed lenses; a hydrant marker is the same blue everywhere
- Sources: https://en.wikipedia.org/wiki/Raised_pavement_marker (not re-fetched); case

### Street-name blades that carry a block number
- Look for: street-name signs that show a hundred-block number as well (`W 18th St  1800 W`), usually on the same blade as the name; in Chicago they appear above every cross street
- Points to: Chicago, and a grid-numbered city whose address system the sign repeats; the block number gives the address range of the next block
- Strength: medium (single source for the exact design, though the practice is well documented)
- Counterexamples: other cities add block numbers and some towns copy Chicago's design; the numbers appear only at intersections
- Sources: case

## Infrastructure

### Utility name on poles and meters
- Look for: a metal tag or brand on a wooden pole or an enclosure naming a utility or a service company: PG&E (northern and central California), Southern California Edison, Duke Energy (the Carolinas, Florida, the Midwest), Con Edison (New York City and Westchester), Oncor and CenterPoint (Texas), Xcel Energy (the upper Midwest and Colorado), Dominion Energy (Virginia and the Carolinas), Eversource (New England), PSE&G (New Jersey), APS (Arizona), ComEd (northern Illinois)
- Points to: the utility's service territory, normally one state or part of one
- Strength: medium (the name fixes a territory; territories are not state-shaped)
- Counterexamples: poles are shared with telephone and cable companies (AT&T, Comcast, Verizon), so a visible tag may not be the electric utility; territories overlap at borders and a pole may be owned by a joint-use partner; co-ops and municipal utilities have thousands of names
- Sources: case

### Pole species and treatment brand
- Look for: the brand burned into a wooden pole at head height: a species code (`DF` Douglas fir, `SP` southern pine, `WRC` western red cedar, `LP` lodgepole pine as used in pole-brand guides, not re-verified), a plant code and a treatment year
- Points to: Douglas fir, cedar and lodgepole point to the Pacific Northwest and the Rockies; southern yellow pine to the South and the Atlantic coast; the year gives a pole's installation date
- Strength: weak (a wood species follows supply chains, not state lines)
- Counterexamples: poles are trucked across the country; steel and concrete poles are common in hurricane areas, deserts and some cities; the brand is on the pole's flank and often facing the road away from the camera
- Sources: case

### Concrete and steel poles, transformers and overhead layout
- Look for: lines on concrete poles (Florida and Gulf hurricane belts), steel lattice towers, pad-mounted transformers (green boxes) in newer subdivisions vs pole-mounted cans, and whether electric and telephone lines hang on one pole
- Points to: climate zone and the age of the neighbourhood: pad-mounted transformers show underground distribution (post-1970s suburbs), pole-mounted cans show older or rural areas
- Strength: weak
- Counterexamples: undergrounding programmes replace poles in historic areas everywhere; rural areas are overhead in every state
- Sources: case

### Cluster mailboxes, curbside boxes and blue 911 address signs
- Look for: rows of locked cluster boxes (NDCBU) at the entrance to a subdivision, a rural mailbox on a post with a red or orange flag at the roadside, a reflective blue sign with white house numbers on a post (rural 911 address), `RR 2 BOX 14`-style numbers painted on a box
- Points to: suburban areas built after the 1980s (cluster boxes), rural counties (roadside box and the blue 911 sign, widespread in the South and Midwest), and a rural-route address in places that predate street addressing
- Strength: weak (it separates urban from rural, not states)
- Counterexamples: cluster boxes are everywhere new housing is; big cities have door slots; the blue 911 sign colour varies by county, and some counties use green or white
- Sources: case

## Local authorities

### County sheriff decals and police livery
- Look for: a patrol car or truck door with a county name (`XYZ COUNTY SHERIFF`) or a city police shield; a star badge on the door; the livery of a state patrol (state name and trooper/highway patrol)
- Points to: the county (sheriff) or city (police) in the car's jurisdiction, and the state through the state patrol's name; state patrol designs are distinctive (California Highway Patrol black-and-white, Texas Highway Patrol, Florida Highway Patrol green-and-black)
- Strength: medium (names are explicit; the car may be out of its area)
- Counterexamples: a sheriff's car can drive a prisoner to another county; mutual-aid operations and conventions bring cars from other states; retired police cars are bought and re-sold with decals removed or left on
- Sources: case
