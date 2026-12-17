# Thailand clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues (Thai script, driving on the left) belong in `references/clues/global.md`.

## Text and numbers

### Province name in Thai on vehicle number plates
- Look for: the bottom line of a rectangular white (private car), yellow (taxi/commercial) or green-text (pickup) plate, which prints the full province name in Thai script (e.g. `กรุงเทพมหานคร` Bangkok, `เชียงใหม่` Chiang Mai, `ภูเก็ต` Phuket, `ชลบุรี` Chon Buri)
- Points to: the province where the vehicle was **registered** → `clues.py lookup admin <thai-name> --country th`
- Strength: weak for a single vehicle on a highway; medium when several parked vehicles in a residential street share one province
- Counterexamples: Bangkok (`กรุงเทพมหานคร`) plates are common nationwide because rental fleets, company cars and many provincial buyers register in Bangkok; temporary red plates (`ป้ายแดง`) are issued by dealers before permanent registration
- Sources: en.wikipedia "Vehicle registration plates of Thailand" (layout, colours, Thai province line), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Thailand

### Landline area code on shop signs and banners
- Look for: a 9-digit fixed-line number starting with `02` (Bangkok metro, `02-xxx-xxxx`) or `03x`, `04x`, `05x`, `07x` (`053-xxx-xxx`, `076-xxx-xxx`)
- Points to: the group of provinces sharing that exchange → `clues.py lookup area-code <number> --country th`
- Strength: medium (a shop's own landline is usually local; each code covers 2–8 neighbouring provinces)
- Counterexamples: 10-digit numbers starting with `06`, `08` or `09` are mobile and non-geographic; national chains and Bangkok-headquartered firms often display a `02` number nationwide
- Sources: en.wikipedia "Telephone numbers in Thailand" (area-code table and 9-digit format), https://en.wikipedia.org/wiki/Telephone_numbers_in_Thailand

### Five-digit postal code (first two digits = province)
- Look for: a 5-digit postal code on shopfronts, official notices, delivery vans or school gates (`10110`, `50200`, `83000`)
- Points to: the province of that address → `clues.py lookup postal-code <code5> --country th`; `10xxx` covers both Bangkok and Samut Prakan, while all other assigned prefixes map to a single province
- Strength: medium (stronger than an area code because it usually pinpoints a single province)
- Counterexamples: a few border subdistricts receive mail from a neighbouring province's post office; national advertisers may print a Bangkok `10xxx` head-office address
- Sources: en.wikipedia "Postal codes in Thailand" (zone and two-digit province table), https://en.wikipedia.org/wiki/Postal_codes_in_Thailand

### Buddhist Era (BE) years on signs and milestones
- Look for: 4-digit years in the `25xx` range (e.g. `พ.ศ. 2568` = 2025 CE) on shopfronts, temples, bridges, or construction boards
- Points to: Thailand (useful for dating a photo: subtract 543 from the BE year to get the Gregorian year)
- Strength: weak (confirms Thailand and gives a date floor, not a specific province)
- Counterexamples: Laos and Cambodia also use the Buddhist Era in formal contexts, though with different scripts; construction dates show when a structure was built, not when the photo was taken
- Sources: en.wikipedia "Thai solar calendar" (BE = CE + 543), https://en.wikipedia.org/wiki/Thai_solar_calendar

## Roads

### National highway numbers: first digit → region
- Look for: white Garuda-topped route shields or kilometre posts with 1- to 4-digit highway numbers (`1`, `2`, `3`, `4`, `11`, `107`, `202`, `304`, `402`)
- Points to: the four trunk highways radiate from Bangkok (`1` Phahonyothin north, `2` Mittraphap northeast, `3` Sukhumvit east, `4` Phet Kasem south); 2-, 3- and 4-digit national highways start with the same regional digit: `1xxx` Northern, `2xxx` Northeastern (Isan), `3xxx` Central and Eastern, `4xxx` Southern → `osm.py route --kind road --ref <number>`
- Strength: medium (single source; narrows immediately to one of the four major regions and often a single corridor)
- Counterexamples: rural roads maintained by the Department of Rural Roads use a provincial Thai-letter prefix plus four digits (e.g. `ชม. 1001` for Chiang Mai) rather than the national 1–4 regional digit; motorway numbers (`M6`, `M7`, `M9`) follow a separate series
- Sources: en.wikipedia "Thai highway network" (regional numbering 1–4 and trunk routes), https://en.wikipedia.org/wiki/Thai_highway_network
