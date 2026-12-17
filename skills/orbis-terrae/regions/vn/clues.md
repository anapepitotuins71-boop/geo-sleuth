# Vietnam clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues (Vietnamese Latin alphabet with stacked diacritics, driving on the right) belong in `references/clues/global.md`.

## Text and numbers

### Two-digit province code on vehicle and motorbike plates
- Look for: the first two digits (`11`–`99`) before a letter on white (private), yellow (commercial transport, introduced 2020), or blue (government) plates (`29A-123.45`, `51G-12345`, `43C1-234.56`)
- Points to: the province or centrally-run city where the vehicle was **registered** → `clues.py lookup plate <plate> --country vn` or `board.py apply --kind plate --value <plate>`; note that Vietnam merged 63 provincial units into 34 on 1 July 2025 (Resolution 202/2025/QH15), while historical 2-digit codes continue to pinpoint the constituent sub-region
- Strength: medium when several parked motorbikes along a street share one code; weak for a single intercity truck or coach
- Counterexamples: `80` is reserved for central-government agencies nationwide; Hanoi (`29`–`33`, `40`) and Ho Chi Minh City (`41`, `50`–`59`) vehicles are common in neighbouring provinces; migrant workers bring home-province motorbikes to major industrial hubs
- Sources: en.wikipedia "Vehicle registration plates of Vietnam" (code list and colour classes), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Vietnam; National Assembly of Vietnam Resolution No. 202/2025/QH15 (2025 provincial mergers)

### Landline area code on shopfronts and signs (`02x` plan)
- Look for: an 11-digit fixed-line number starting with `024` (Hanoi + 8 digits), `028` (Ho Chi Minh City + 8 digits) or `02xx` (other provinces + 7 digits)
- Points to: the province or municipality of that exchange → `clues.py lookup area-code <number> --country vn`
- Strength: medium (local shops and offices usually display their own landline)
- Counterexamples: 10-digit numbers starting with `03`, `05`, `07`, `08` or `09` are mobile and non-geographic; older faded signs from before the 2017 numbering reform show legacy 2- to 3-digit codes (`04`, `08`, `0511`…) without the `2` prefix; nationwide chains print a `024` or `028` head-office number
- Sources: en.wikipedia "Telephone numbers in Vietnam" (post-2017 `02x` area-code table), https://en.wikipedia.org/wiki/Telephone_numbers_in_Vietnam

### Regional alley and street vocabulary on address plates
- Look for: the word for an alley or lane on blue-and-white street signs and shopfront addresses: `Ngõ` (and sub-alley `Ngách`), `Kiệt`, or `Hẻm`
- Points to: broad north–central–south region — `Ngõ` / `Ngách` → Northern Vietnam (Hanoi, Red River Delta, northern provinces); `Kiệt` → Central Vietnam (especially Huế and Quảng Trị/Đà Nẵng); `Hẻm` → Southern Vietnam (Ho Chi Minh City and Mekong Delta)
- Strength: medium (single source; reliable separator between North, Central and South)
- Counterexamples: main streets (`Đường` / `Phố`) do not carry alley prefixes; `Phố` is common in northern cities while `Đường` is used nationwide
- Sources: en.wikipedia "Vietnamese language" (regional vocabulary), https://en.wikipedia.org/wiki/Vietnamese_language

## Roads

### National Highway (`QL`) route markers and kilometre stones
- Look for: white-and-red or yellow-and-black roadside kilometre posts and directional signs labelled `QL` + number (e.g. `QL1A`, `QL5`, `QL14`, `QL20`)
- Points to: the numbered National Highway (*Quốc lộ*) corridor → `osm.py route --kind road --ref QL<number>`
- Strength: medium (single source; narrows to a single highway corridor, and kilometre posts give distance along it)
- Counterexamples: `QL1A` runs almost the entire length of the country from Lạng Sơn to Cà Mau, so it needs a second clue (km value, town name or plate) to narrow down; provincial roads use `ĐT` (*Đường tỉnh*) or `TL` (*Tỉnh lộ*) with numbers that repeat across different provinces
- Sources: en.wikipedia "National Routes (Vietnam)", https://en.wikipedia.org/wiki/National_Routes_(Vietnam)
