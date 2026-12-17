# South Africa clues

Entries use the shared format (`references/clues/README.md`). Cross-country clues (driving on the left, yellow solid outer shoulder lines with white dashed centreline, green directional road signs) belong in `references/clues/global.md`.

## Text and numbers

### Provincial license plate suffixes and town prefixes
- Look for: the provincial code on white or patterned plates — seven provinces put a code at the **end** of the plate: `GP` Gauteng (blue text on white), `MP` Mpumalanga (black on sunset/rising-sun graphic), `L` Limpopo (green/black on baobab graphic), `NW` North West (black on graphic), `FS` Free State (green/black on cheetah graphic), `EC` Eastern Cape (black on elephant/aloe graphic), `NC` Northern Cape (green/black on gemsbok graphic), plus newer KwaZulu-Natal `ZN` plates; meanwhile Western Cape (`CA` Cape Town, `CY` Bellville, `CL` Stellenbosch, `CJ` Paarl, `CAW` George…) and legacy KwaZulu-Natal (`ND` Durban, `NP` Pietermaritzburg, `NPN` Pinetown, `NUR` Umhlanga…) put a town code at the **start**
- Points to: the province (and for Western Cape / legacy KZN, the town) where the vehicle was **registered** → `clues.py lookup plate <plate> --country za` for `C*`/`N*` prefix plates, or read the suffix directly for the other provinces
- Strength: medium when several parked cars in a residential street share one province or town code; weak for a single vehicle on a national highway
- Counterexamples: `GP` (Gauteng) rental and fleet vehicles are driven nationwide, especially in coastal tourist areas; personalised plates still carry the provincial suffix or logo
- Sources: en.wikipedia "Vehicle registration plates of South Africa" (provincial suffixes, graphics, and Western Cape / KZN town prefixes), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_South_Africa

### Landline area codes (`01x`–`05x`) on shop signs and security boards
- Look for: a 10-digit fixed-line number starting with `01x`–`05x` (or `+27 1x`–`5x`) on shopfronts, real-estate boards, or armed-response security signs on residential walls (`011` / `010` Johannesburg, `012` Pretoria, `021` Cape Town, `031` Durban, `041` Gqeberha, `051` Bloemfontein)
- Points to: the province and metropolitan/regional area of that exchange → `clues.py lookup area-code <number> --country za`
- Strength: medium (local businesses and residential armed-response signs nearly always show the local area code)
- Counterexamples: `06x`, `07x`, `081`–`084` are mobile and non-geographic; `087` is non-geographic VoIP; `080` and `086` are toll-free/shared-cost; national franchises may print a `011` Johannesburg head-office number
- Sources: en.wikipedia "Telephone numbers in South Africa" (10-digit closed plan and geographic area-code list), https://en.wikipedia.org/wiki/Telephone_numbers_in_South_Africa

### Four-digit postal codes
- Look for: a 4-digit postal code on business signs, official notices or municipal boards (`0002`, `2001`, `4001`, `8001`, `9301`)
- Points to: the province and sub-region → `clues.py lookup postal-code <code4> --country za`
- Strength: medium (single source; narrows to one province and often a specific city or corridor)
- Counterexamples: `47xx` straddles KwaZulu-Natal (`4700–4730`) and Eastern Cape (`4731–4799`), and `81xx`–`82xx` sit along the Western Cape / Northern Cape border; `9000–9299` are unassigned (formerly Namibia)
- Sources: en.wikipedia "Postal codes in South Africa" (regional 4-digit code ranges), https://en.wikipedia.org/wiki/Postal_codes_in_South_Africa

## Roads and landscape

### National (`N`), Regional (`R`) and Metropolitan (`M`) route shields
- Look for: white pentagon `N` shields (`N1` Cape Town–Beitbridge, `N2` Cape Town–Ermelo via coast, `N3` Johannesburg–Durban), white/yellow `R` shields (`R21`, `R44`, `R62`), and `M` metropolitan route shields on green directional gantries
- Points to: the specific highway corridor → `osm.py route --kind road --ref <ID>`; `M` route numbers repeat across different metropolitan areas (Cape Town, Johannesburg, Pretoria, Durban, Gqeberha, Bloemfontein), so pair an `M` route with a second clue
- Strength: medium (single source; `N` and `R` numbers are unique nationwide)
- Counterexamples: `M` numbers are city-specific and repeat across South Africa's metros; long national routes like `N1` and `N2` span over 1,900 km across multiple provinces
- Sources: en.wikipedia "Numbered routes in South Africa" (N, R and M numbering hierarchy), https://en.wikipedia.org/wiki/Numbered_routes_in_South_Africa
