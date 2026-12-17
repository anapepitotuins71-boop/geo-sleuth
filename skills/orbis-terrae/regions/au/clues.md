# Australia clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Australia apart from other countries (left-hand traffic, kangaroo signs, yellow diamond warning signs) belong in `references/clues/global.md`. Australian plates carry no location code, so this pack has no plate lookup: plate colour and slogan are clues to the state, listed below. Lookups cover postcodes and landline area codes.

## Text and numbers

### Postcode on shop signs, vans and addresses
- Look for: a four-digit number after the suburb and state abbreviation on a sign, van, letterbox or advert (`BLACKTOWN NSW 2148`)
- Points to: the first digit names the state or territory: 0 NT (08xx; 09xx are PO boxes), 1 NSW (PO boxes), 2 NSW (and the ACT for 2600–2618 and 2900–2920), 3 VIC, 4 QLD, 5 SA, 6 WA, 7 TAS, 8 VIC (PO boxes), 9 QLD (PO boxes); the capitals end in `00` (Sydney 2000, Melbourne 3000, Brisbane 4000, Adelaide 5000, Perth 6000, Hobart 7000, Canberra 2600, Darwin 0800) → `clues.py lookup postal-code <number> --country au`
- Strength: medium (names where the business is; the first digit is a state, the rest is a mail-sorting area)
- Counterexamples: postcodes are sorting information, not borders: Barooga and Lalalty (NSW) use Victoria's 3644, Hume and Tharwa (ACT) use 2620, Mungindi straddles NSW and Queensland (2406), and 0872 serves places in NT, SA and WA; Norfolk Island is 2899, Christmas Island 6798, Cocos 6799; 8xxx and 9xxx are PO-box ranges, not places; a chain's van may show a head office
- Sources: en.wikipedia "Postcodes in Australia" (state ranges, border and external-territory exceptions, capital-city endings), https://en.wikipedia.org/wiki/Postcodes_in_Australia; Australia Post postcode finder (named by the article as the authority), https://auspost.com.au/postcode

### Landline area code and local-number prefix
- Look for: a ten-digit landline written `02 9xxx xxxx`, `(03) 9xxx xxxx`, `07 3xxx xxxx`, `08 8xxx xxxx` or `+61 8 …` on a van, sign or banner
- Points to: four areas only: 02 NSW and the ACT, 03 Victoria and Tasmania, 07 Queensland, 08 South Australia, Western Australia and the Northern Territory; the first digits of the eight-digit local number narrow it to a zone (02 9, 02 8 and 02 7 Sydney; 03 9, 03 8, 03 7 Melbourne; 07 3 and 07 2 Brisbane; 08 82–84 Adelaide; 08 92–94 Perth; 02 6x Canberra and the south-west of NSW; 03 6x Hobart, Launceston and the north-west of Tasmania) → `clues.py lookup area-code <number> --country au`
- Strength: medium (official numbering plan; a trader's landline is usually local; broad zones)
- Counterexamples: area codes ignore state borders: Broken Hill in NSW uses 08, Wodonga (VIC) uses 02, Tweed Heads (NSW) uses 07 (Gold Coast), Mildura (VIC) shares zones with Balranald (NSW); 04 and 05 are mobile numbers with no place, 13/1300/1800 are non-geographic; a number with an unknown zone falls back to the region and not the state
- Sources: en.wikipedia "Telephone numbers in Australia", Geographic numbers sections (four regions, zones by first digits, Broken Hill note, new zones in 2025), https://en.wikipedia.org/wiki/Telephone_numbers_in_Australia; ACMA numbering information, https://www.acma.gov.au/telephone-numbering

### State plate colour and slogan
- Look for: the plate's background colour, text colour and bottom slogan on a standard-issue plate: NSW black on yellow `NEW SOUTH WALES`; Victoria blue on white `VICTORIA – THE EDUCATION STATE`; Queensland maroon on white `QUEENSLAND – SUNSHINE STATE`; South Australia black on white `SOUTH AUSTRALIA`; Western Australia blue on white with a skyline and sun motif at the top; Tasmania blue on white `Tasmania – Explore the possibilities` with a thylacine logo; Northern Territory ochre on white `N.T OUTBACK AUSTRALIA`; ACT blue on white `CANBERRA – THE NATION'S CAPITAL`, serial starting with Y; Jervis Bay Territory blue on white
- Points to: the state or territory where the vehicle was registered; this is a clue, not a lookup (no location code in the number)
- Strength: medium (single source for the exact slogans; the colour and format differ by state and are easy to read at close range)
- Counterexamples: personalised and heritage plate designs exist in every state; slogans and styles change over time; interstate-registered cars and heavy vehicles are common on highways and in tourist areas; some states use premium or slimline plates without a slogan; plates are registered where the vehicle is based, not where it is photographed
- Sources: en.wikipedia "Vehicle registration plates of Australia", Standard issue table (colour, serial format, slogan, notes per state), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Australia

### Plate series as a rough date
- Look for: serial formats that changed at known times: Queensland's new series began in September 2020 (`000·AA2`, no 0 or 1 in the suffix); some NSW plates have an embossed EV symbol in place of the dot from September 2025; the NSW current prefix is D, the ACT's first letter is always Y
- Points to: a lower bound on the date of a photo: a plate from the new Queensland series cannot be older than September 2020; an NSW plate with an EV symbol cannot be older than September 2025
- Strength: weak (single source; plates stay in use for decades and the lower bound only applies to the plate in view)
- Counterexamples: old series are still on the road and are re-issued; a photo of a retained heritage plate says nothing of the date of the photo; personalised plates can look new or old
- Sources: en.wikipedia "Vehicle registration plates of Australia", Standard issue notes (Queensland new series September 2020; NSW EV symbols September 2025), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Australia

## Roads and route markers

### Route marker style: alphanumeric versus numeric, green and gold
- Look for: the shield on direction signs and posts: a blue, green or white alphanumeric shield (`A1`, `M31`, `B20`) or an older numeric shield (National Route, State Route, National Highway in green and gold)
- Points to: the state's route policy and a rough era: Tasmania introduced alphanumeric routes in 1979 and kept green-and-gold National Highway 1 signs, Queensland has been phasing out National Highway markers since September 2013 in favour of standard routes, Victoria's numeric State Routes now survive only in Greater Melbourne, and National Alternative Route 1 signs are kept in Melbourne → `osm.py route --kind road --ref <ID>`
- Strength: weak (the signing rules differ by state but change as signs are replaced; most roads show a mix of styles)
- Counterexamples: signs are replaced piecemeal, so old and new styles stand side by side in the same state; signage retained on specific routes (National Alternative Route 1 in Melbourne); a numeric shield alone does not give the state
- Sources: en.wikipedia "Highways in Australia", Route types table and notes (alphanumeric from 1979 in Tasmania, National Highway phase-out in Queensland from 2013, State Routes limited to Greater Melbourne in Victoria), https://en.wikipedia.org/wiki/Highways_in_Australia

### State-specific animal warning signs
- Look for: a yellow diamond with an animal: a cassowary (Queensland), koalas (Queensland and New South Wales), wombats (Victoria), camels, emus, kangaroos (nationwide)
- Points to: Queensland for the cassowary sign (wet tropics of the north), NSW and Queensland for koalas, Victoria for the wombat variant; camels and emus point to the arid interior
- Strength: weak (the sign says where the animal is expected, not the state boundary; single source for the state assignments)
- Counterexamples: koala and wombat signs are national designs used in several states; nationwide kangaroo signs say nothing about the state; zoos and car parks sometimes use animal signs; a sign photographed in a shop is not a road clue
- Sources: en.wikipedia "Road signs in Australia", Warning signs list (cassowary used in Queensland, koalas used in NSW and Queensland, wombats used in Victoria; camels and emus crossing), https://en.wikipedia.org/wiki/Road_signs_in_Australia

### Hook-turn signs in Melbourne
- Look for: a sign `Right turn from left lane only` or a hook-turn diagram at a city intersection with tram tracks
- Points to: Melbourne's CBD and other Victoria tram corridors, where drivers turning right wait in the left lane to keep the centre free for trams
- Strength: medium (the manoeuvre is notably Melbourne's; several sources)
- Counterexamples: hook turns were originally the standard right turn across Australia and were phased out in Sydney and Newcastle in 1939 and in South Australia in 1950; they exist in some other jurisdictions and for cyclists; the sign wording varies
- Sources: en.wikipedia "Hook turn" (notably Melbourne; phase-out in Sydney 1939, South Australia 1950), https://en.wikipedia.org/wiki/Hook_turn; en.wikipedia "Trams in Melbourne", https://en.wikipedia.org/wiki/Trams_in_Melbourne

### Road trains in the outback
- Look for: trucks pulling two or three long trailers on a single-carriageway highway
- Points to: the outback and remote highways: triple road trains operate in western New South Wales, western Queensland, South Australia, Western Australia and the Northern Territory; the last three also allow longer combinations
- Strength: weak (two or three states per region; the heavy trucks also appear near ports and industrial areas)
- Counterexamples: double combinations are allowed on some roads in most states, including approaches to Adelaide and Perth; a parked prime mover with trailers in a depot says nothing
- Sources: en.wikipedia "Road train", Australia section (doubles in most states, triples in western NSW and Queensland, SA, WA and NT), https://en.wikipedia.org/wiki/Road_train

## Street furniture and vehicles

### Stobie poles in South Australia
- Look for: power-line poles made of two steel I-beams held apart by a concrete slab, often painted or decorated
- Points to: South Australia, in particular Adelaide, where they have been used since 1924
- Strength: medium (distinctive, documented; a few poles exist in other places)
- Counterexamples: a few Stobie poles exist outside South Australia; many Adelaide poles are standard timber or concrete; concrete poles in other states look similar from a distance
- Sources: en.wikipedia "Stobie pole" (two steel I-beams and concrete, invented in Adelaide, used in the state ever since, some elsewhere in Australia), https://en.wikipedia.org/wiki/Stobie_pole

### Melbourne trams
- Look for: street-running trams on tracks in the road with overhead wires in a city street, in a network of many routes
- Points to: Melbourne, Victoria: about 1,700 stops on 24 routes, the largest operational urban tram network in the world
- Strength: medium (documented scale; a street tram elsewhere in Australia is a single line)
- Counterexamples: heritage and tourist trams exist in other cities; Sydney and Canberra have newer light rail lines; Adelaide has a short tram line (Glenelg)
- Sources: en.wikipedia "Trams in Melbourne" (network centred on the CBD with about 1,700 stops, continuous operation since 1885), https://en.wikipedia.org/wiki/Trams_in_Melbourne

## Architecture and urban form

### Queenslander houses on stumps
- Look for: a timber house raised on stumps with a corrugated iron roof, a veranda along the sides and an exterior staircase, usually a single detached house on its own block
- Points to: Queensland (and northern New South Wales, where the style is also found); the raised floor and veranda are responses to the climate
- Strength: medium (distinctive and documented; the style is also found beyond Queensland)
- Counterexamples: modern houses in Queensland are brick or slab-on-ground; Federation-style houses in Sydney or Hobart are on low brick foundations
- Sources: en.wikipedia "Queenslander (architecture)" (timber on stumps, corrugated iron roof, veranda, developed from the 1840s), https://en.wikipedia.org/wiki/Queenslander_(architecture)

## Vegetation, climate and terrain

### Magnetic termite mounds in the north
- Look for: large earth termite mounds ('ant hills') standing in open savanna or woodland
- Points to: northern Australia (Northern Territory, north Queensland, the Kimberley); mound-building termites occur in all mainland states, but large mounds are characteristic of the tropical north
- Strength: weak (mounds exist in all states and a mound alone cannot separate them; single source for the magnetic species)
- Counterexamples: a mound in Mount Irvine, New South Wales is shown on the same page; termite mounds also occur in Africa and South America; smaller mounds appear in the southern woodland
- Sources: en.wikipedia "Mound-building termites" (Africa, Australia, South America; magnetic mounds of northern Australia, *Amitermes meridionalis*), https://en.wikipedia.org/wiki/Mound-building_termites

### Boab trees in the north-west
- Look for: a tree with a bulging bottle-shaped trunk and sparse crown on dry open ground
- Points to: the north of Western Australia and the Northern Territory (the boab *Adansonia gregorii* is endemic to the northern regions of both)
- Strength: medium (endemic range given in the species account)
- Counterexamples: boabs are planted in towns and gardens elsewhere; baobab relatives grow in Africa and Madagascar; other bottle-shaped trees look similar from a distance
- Sources: en.wikipedia "Adansonia gregorii" (endemic to northern Western Australia and the Northern Territory), https://en.wikipedia.org/wiki/Adansonia_gregorii
