# Canada clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues that lead here (driving side, plate shape, script) are in `references/clues/global.md`. The admin1 level of this pack is the province or territory. Tables for postal codes and area codes: `clues.py lookup postal-code|area-code <value> --country ca`. There is no plate table: Canadian plate numbers carry no province code, the province is read from the plate's design and slogan.

## Text and numbers

### Postal code on shop signs, vans and ads
- Look for: a code of the form letter-digit-letter, space, digit-letter-digit (`K1A 0B1`, `M5V 3L9`) on a storefront, van, flyer or street sign; only the first letter (province) or the first three characters (FSA, a mail district) matter here
- Points to: the first letter names a province or territory (A Newfoundland and Labrador, B Nova Scotia, C Prince Edward Island, E New Brunswick, G/H/J Québec, K/L/M/N/P Ontario, R Manitoba, S Saskatchewan, T Alberta, V British Columbia, X Northwest Territories and Nunavut, Y Yukon); the FSA names a mail district, all M codes are in the City of Toronto and the H codes the Montréal region → `clues.py lookup postal-code <value> --country ca`; a 0 as second character means a rural district
- Strength: strong (an official structure, 1,652 FSAs in the table, two sources agree on the letters)
- Counterexamples: a chain's van or a mail-order box shows its head office; the X letter is shared by the Northwest Territories and Nunavut, and only the FSA (X0A-X0C Nunavut, X0E, X0G, X1A Northwest Territories) separates them; a postal code written without the space or with lookalike letters (O for 0) is easy to misread; D, F, I, O, Q, U, W and Z are never used as a first letter, so a code starting with one is another country's or a misread
- Sources: https://github.com/zauberware/postal-codes-json-xml-csv (GeoNames FSA list, CC BY 4.0); https://en.wikipedia.org/wiki/Postal_codes_in_Canada

### Area code on a van, shopfront or billboard
- Look for: a phone number with a three-digit area code (`416-555-0100`, `(604) …`) on a van, awning, billboard or sign
- Points to: a province, and sometimes a city: 416, 647, 437 and 942 Toronto; 514, 438 and 263 Montréal; 604, 778, 236, 672 and 257 British Columbia; Alberta (403, 780, 587, 825, 368); 867 is shared by Yukon, the Northwest Territories and Nunavut; 902 and 782 by Nova Scotia and Prince Edward Island → `clues.py lookup area-code <value> --country ca`
- Strength: medium (the code names where the line was set up; a local business is usually local)
- Counterexamples: mobile numbers keep their code after a move; 600, 622 and 633 are non-geographic, 800/833/844/855/866/877/888 toll-free; the same +1 serves the US and the Caribbean, so a code missing from this table may belong to a US state; overlays share a region and say nothing more than the original code
- Sources: https://github.com/google/libphonenumber (geocoding data, Apache-2.0); https://en.wikipedia.org/wiki/List_of_North_American_Numbering_Plan_area_codes

### Provincial plates: slogans and designs
- Look for: the slogan or emblem on the plate: `Beautiful British Columbia`, `Wild Rose Country` (Alberta), `Land of Living Skies` (Saskatchewan), `Friendly Manitoba`, `Yours to Discover` and a trillium (Ontario), `Je me souviens` (Québec), `Canada's Ocean Playground` (Nova Scotia), `Birthplace of Confederation` (Prince Edward Island), `Larger than Life` (Yukon), a bear-shaped plate (Northwest Territories)
- Points to: the province or territory of registration
- Strength: medium (slogans are long-lived and printed by the province, but each is recalled from general references and plates are re-designed from time to time)
- Counterexamples: slogans are dropped and added (several provinces issue slogan-free plates now); every province has many specialty plates; out-of-province cars are common near borders and in tourist areas
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Canada (not re-fetched); case

### British Columbia, Canada plates
- Look for: blue characters on white, "two letters, one digit + small provincial flag in the middle + two digits, one letter"
- Points to: BC
- Strength: strong (when both the format and the provincial flag are clearly visible)
- Counterexamples: out-of-province cars are common in Vancouver; older formats differ
- Sources: v009

### Bilingual signs, French-only and French-first
- Look for: road and shop signs in French only (`ARRÊT` on the stop sign, `Rue`, `Boulevard`, `Pharmaprix`, `Caisse Desjardins`), signs in French and English with French first (New Brunswick), or federal facilities and bilingual signs in Ottawa and the French-service areas of Ontario (Sudbury, the Northeast, Eastern Ontario)
- Points to: French only on the stop sign and street name is Québec (including the Montréal suburbs), with English on private shop signs only where the language rules allow; two-language municipal signs everywhere are New Brunswick (the only officially bilingual province), Ottawa and parts of eastern and northeastern Ontario;
- Strength: medium (language rules differ by province; a sign is strong for Québec, weaker elsewhere)
- Counterexamples: French appears on federal signs and parks in every province, on packaging everywhere and on English-province signs in Acadian pockets (Nova Scotia, PEI, Newfoundland); English-only shop and street signs exist in some Québec municipalities and at federal sites
- Sources: https://en.wikipedia.org/wiki/Charter_of_the_French_Language (not re-fetched); https://en.wikipedia.org/wiki/Official_bilingualism_in_Canada (not re-fetched); case

## Roads

### Provincial route shields and the Trans-Canada marker
- Look for: the Trans-Canada Highway shield (white maple leaf on green, with the route number below) on any road; a crown above the number on a white shield (Ontario King's Highway, e.g. `401`); a fleur-de-lis on the route marker (Québec, where freeways are `Autoroute` with an A-prefixed number)
- Points to: the Trans-Canada shield names the road but not the province; Ontario and Québec shields name the province; Ontario's 400-series are freeways (`401`, `400`, `427`), Québec's are autoroutes (`A-20`, `A-40`)
- Strength: medium (the Ontario crown and the Québec fleur-de-lis are fixed standards; other provinces were not checked)
- Counterexamples: the Trans-Canada shield is the same in every province; shields are re-designed; an Ontario highway number is a county or regional road number in another province; a US Interstate shield across the border is red-white-and-blue, not a Canadian one
- Sources: https://en.wikipedia.org/wiki/Trans-Canada_Highway (not re-fetched); https://en.wikipedia.org/wiki/List_of_numbered_highways_in_Canada (not re-fetched); case

### Kilometre markers and exit numbers
- Look for: small green posts with white numerals (`KM`/`km` in bilingual form) or exit signs on freeways; exit numbers on Ontario's 401 and other 400-series roads equal the kilometre from the western or southern start of the highway in the province, and Québec autoroute exits follow the same rule
- Points to: a position along a known road once the highway and province are fixed; a high exit number on the 401 (e.g. 700s) points toward the eastern end of the road, a low number the Windsor end
- Strength: medium
- Counterexamples: not every province numbers its exits (older freeways and rural highways have none); kilometres separate Canada from the US (no `MILE`), but Mexico and Europe also use them; numbering resets at provincial borders and changes after route renumbering
- Sources: https://en.wikipedia.org/wiki/Exit_number (not re-fetched); case

### Township and Range Road signs
- Look for: small green or white signs on rural roads reading `Twp Rd 504` or `Rge Rd 223` (Alberta), `Township Road` or `Range Road` pairs at grid intersections, and gravel roads running along a perfect one-mile (1.6 km) grid
- Points to: Alberta first (the system is the Dominion Land Survey grid with signed numbering), then Saskatchewan and Manitoba where the grid is used but signs vary
- Strength: medium (the signs are an Alberta feature; the grid itself belongs to the whole prairie)
- Counterexamples: Saskatchewan and Manitoba roads follow the grid and some are signed by number; an Alberta photo can be located along the grid when the numbers are legible (every number is a position)
- Sources: https://en.wikipedia.org/wiki/Dominion_Land_Survey (not re-fetched); case

## Infrastructure and commerce

### Hydro and utility names on poles
- Look for: a utility name on a pole tag, transformer or truck: Hydro One and Toronto Hydro (Ontario), Hydro-Québec, BC Hydro and FortisBC (British Columbia), Manitoba Hydro, SaskPower, ENMAX (Calgary), EPCOR (Edmonton), NB Power, Nova Scotia Power, Newfoundland Power
- Points to: the province, nearly always, and sometimes the city (ENMAX Calgary, EPCOR Edmonton, Toronto Hydro Toronto)
- Strength: medium (provincial utilities are monopolies and map to provinces; the visible tag may belong to a telecom)
- Counterexamples: poles are shared with telephone and cable companies (Bell, Telus, Rogers, Shaw); municipal and co-operative utilities have small territories; a few Ontario hydro utilities cover several towns
- Sources: case

### Retail and fuel chains with regional roots
- Look for: Pharmaprix, IGA, Metro, Provigo, Caisse Desjardins and Ultramar (Québec); Irving Oil and Sobeys (the Atlantic provinces); Co-op gas bars and grocery stores and Safeway (the Prairies); Save-On-Foods and London Drugs (the West)
- Points to: a province or region where the chain is strong
- Strength: weak (chains expand and the strong ones also own stores elsewhere)
- Counterexamples: Tim Hortons, Canadian Tire, Shoppers Drug Mart and Petro-Canada are national; Irving Oil also sells in Québec and New England; Sobeys and Safeway banners overlap; a store sign can be the franchise name only
- Sources: case

### Block heater plugs and other cold-climate details
- Look for: electrical outlets on posts at parking stalls or short cords in front grilles (block heaters), bank-style pole outlets, `plug-in` signs, snow-route and winter-parking signs, tall snow poles at the road edge, heavy steel snow fences
- Points to: the Prairies and the north (Alberta, Saskatchewan, Manitoba, Yukon, the Northwest Territories, northern Ontario), with outlets also in Ottawa and Québec
- Strength: weak
- Counterexamples: block heaters and outlets also appear in Ontario, Québec and the upper US Midwest; winter signs say nothing about the date of the photo; mountains and the Atlantic provinces use different snow equipment
- Sources: case

### Residential streets with dark green streetlight poles + a grass strip outside the sidewalk
- Look for: on residential streets, streetlight poles painted dark green with curved-arm lamp heads; a grass strip separating sidewalk and roadway; shallow gutters
- Points to: residential areas of Vancouver and Metro Vancouver (use together with plates)
- Strength: weak
- Counterexamples: residential areas in the US Northwest (around Seattle and Portland) look very similar; grass strips are very common in North American suburbs
- Sources: v009

### Community mailboxes and Canada Post boxes
- Look for: a grey or silver cluster of locked compartments on a post or pad at a corner (Canada Post community mailbox), a red pillar-style `Canada Post` collection box
- Points to: suburbs built since the 1980s; a red Canada Post box is a Canada-wide sign, so it separates Canada from the US blue USPS box (see global)
- Strength: weak
- Counterexamples: older central areas keep door delivery; community mailboxes also serve rural routes
- Sources: https://en.wikipedia.org/wiki/Canada_Post (not re-fetched); case
