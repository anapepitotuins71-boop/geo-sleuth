# Malaysia clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Malaysia apart from its neighbours (left-hand traffic, Malay in Latin script, blue and green road signs) belong in `references/clues/global.md`.

Data not turned into lookups on purpose: **number plates** (state registration has been borderless since 1 May 2014, so a plate letter no longer tells where a vehicle is), **mobile numbers** (01x prefixes are tied to operators, and the Wikipedia page itself notes that mobile number portability breaks the link between prefix and operator), and the codes `02`, `080`, `081` (not geographic). Landline area codes are in `data/area_codes.json`: `clues.py lookup area-code <number> --country my`.

## Text and numbers

### Landline area code on shop signs and vehicles
- Look for: a fixed-line number `03-xxxx xxxx` (10 digits) or `0x-xxx xxxx` / `08x-xx xxxx` (9 digits) on a shop sign, delivery van or notice board
- Points to: `03` Selangor, Kuala Lumpur, Putrajaya; `04` Perlis, Kedah, Penang; `05` Perak; `06` Negeri Sembilan, Malacca and north-west Johor; `07` Johor; `09` Pahang, Terengganu, Kelantan; `082`-`086` Sarawak divisions; `087` Labuan and Sabah Interior; `088` Kota Kinabalu and Kudat; `089` Lahad Datu, Sandakan, Tawau -> `clues.py lookup area-code <number> --country my`
- Strength: medium (single source; peninsular codes cover several states, East Malaysian codes narrow it to a division or town)
- Counterexamples: `01x` numbers are mobile and nationwide; chain stores and head offices print a Kuala Lumpur `03` number anywhere (own reasoning); a few places are served from the neighbouring code (Genting Highlands uses `03`, Cameron Highlands `05`, Pengkalan Hulu `04`, Gemas `07`); `02` was the dialling code for Singapore until 2017, so an old sign with `02` is not a Malaysian landline
- Sources: https://en.wikipedia.org/wiki/Telephone_numbers_in_Malaysia

### Five-digit postcode on an address
- Look for: a five-digit postcode on a sign, parcel, shop front or business card (e.g. `42000 Port Klang`)
- Points to: the first two digits give the state or federal territory (Kuala Lumpur 50-60, Putrajaya 62, Labuan 87, Sabah 88-91, Sarawak 93-98, Johor 79-86, Selangor 40-48 among others)
- Strength: medium (single source)
- Counterexamples: postcode areas follow post offices, so places near a state border can carry the neighbouring state's code; Kuala Lumpur's range includes a few areas physically in Selangor; Selangor also uses 63xxx; Pahang uses 390xx as well as 25-28
- Sources: https://en.wikipedia.org/wiki/Postal_codes_in_Malaysia

### State letter on state-road route signs
- Look for: a state road shield or distance sign with a letter plus three digits, e.g. `J###`, `B###`, `K###`, `SA###`, `Q###`
- Points to: the state that owns the road: J Johor, B Selangor, N Negeri Sembilan, A Perak, C Pahang, D Kelantan, K Kedah, M Malacca, P Penang, T Terengganu, R Perlis, SA Sabah, Q Sarawak
- Strength: medium (single source, but the letters are an official numbering system)
- Counterexamples: federal roads carry only numbers (`FT` prefix in police and JKR usage), so a plain number gives no state; a state road continuing across a border changes letter; Selangor's letter matches the old plate letter `B` while Kuala Lumpur and Putrajaya have no state-road letter (own reasoning)
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Malaysia (section Route Number)

### East Malaysian and Labuan federal route numbers
- Look for: a federal route shield with a hyphenated number (`1-1`, `4-1`), a four-digit number `1000`-`9999`, or a number `700`-`799`
- Points to: hyphenated and four-digit federal numbers: Sabah and Sarawak; `700`-`799`: Labuan. Peninsular federal roads use `001`-`249` for main routes
- Strength: medium (single source)
- Counterexamples: four-digit numbers are also used for FELDA/FELCRA (`1000`-`2999`) and industrial (`3000`-`3999`) federal roads, so a four-digit number alone does not prove Borneo; Sabah's federal codes have historically begun with `A` (a source note), so older signs differ
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Malaysia; https://en.wikipedia.org/wiki/Malaysian_Federal_Roads_System

### Expressway route and exit numbers
- Look for: a green sign with a shield `E##` (E01-E99) and exit numbers in the 200s (`201`-`299`) or 1100s (`1101`-`1199`) or four-digit exits that begin with the expressway number
- Points to: a toll expressway, not a municipal or federal road; the exit-number block tells which expressway family
- Strength: weak (single source; identifies road type, not place)
- Counterexamples: green signs are used only on tolled expressways, so most roads are blue; federal-road exit numbers use `EXIT 1`-`EXIT 99`
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Malaysia

### Jawi script on shop signs
- Look for: Arabic-script (Jawi) lettering beside Latin Malay on shop names, billboards and government signs
- Points to: east-coast states, where it is mandated for business signage: Kelantan, Terengganu, Pahang
- Strength: weak (single source; Jawi also appears in religious and cultural settings elsewhere)
- Counterexamples: mosques, religious schools and state-government buildings show Jawi in other states; Rumi (Latin) is the legally prescribed script for Malaysian Malay; Brunei also uses Jawi (outside this pack)
- Sources: https://en.wikipedia.org/wiki/Jawi_script; https://en.wikipedia.org/wiki/Malaysian_Malay

### Multilingual road signs
- Look for: road signs in Malay and English, or also Chinese and Tamil
- Points to: ordinary road signs are Malay only, with English at tourist places, airports, stations and immigration points; four-language signs are known on the Pengerang Highway (Federal Route 92, Johor) and the Genting Sempah-Genting Highlands road (Pahang/Selangor border area)
- Strength: weak (single source)
- Counterexamples: private signage (shops, developments) is multilingual everywhere; a new sign may be repainted or replaced
- Sources: https://en.wikipedia.org/wiki/Road_signs_in_Malaysia

### State and territory letter on plates, after borderless registration
- Look for: the first letters of a standard plate (`B`, `W`, `J`, `P`, `S?`, `Q?`) on a car or motorcycle
- Points to: the place of registration only until 2014; since 1 May 2014 registration is borderless, so the letter says almost nothing about where the photo was taken
- Strength: weak (single source)
- Counterexamples: the page itself records Kelantan `D` plates being issued more in the west coast than in some western states, Perlis `R` plates registered in Kuala Lumpur, Sabah and Sarawak plates popular in Johor because they resemble Singapore plates, and Selangor and Kedah plates popular in Miri because they resemble Brunei plates
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Malaysia (section on border-less registration)

### Sabah, Sarawak and Langkawi plate prefixes
- Look for: plates beginning with `S` + letter (Sabah), `Q` + letter (Sarawak), `L` (Labuan), `KV` (Langkawi), `F` (Putrajaya)
- Points to: registration in that East Malaysian state or territory (Sabah `S`, Sarawak `Q`, Labuan `L`, Langkawi `KV`, Putrajaya `F`), still a hint for a Borneo or island setting
- Strength: weak (single source; the borderless system lets owners register anywhere)
- Counterexamples: Sabah and Sarawak plates are popular in Johor (see above); old Sarawak plates used a different `nDx` format before 1991; a Sabah-registered car may be seen anywhere
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Malaysia

### Plate colours by vehicle type
- Look for: white characters on black plates for most vehicles; taxi plates in black on white with an `H` prefix; military plates with `Z`; foreign missions in the `12-34-DC` pattern
- Points to: the type of vehicle (private or commercial, taxi, military, diplomatic) inside Malaysia
- Strength: medium (single source)
- Counterexamples: many Malaysian plates are custom or in non-standard fonts and sizes, grey imports and aftermarket plates differ, and from September 2024 new electric cars get a white European-style plate with a green stripe (JPJePlate), which also dates a photo to 2024 or later
- Sources: https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Malaysia

### Monsoon season
- Look for: heavy rain, flooded streets, or dry coastal weather in a photo, with a month if known
- Points to: the northeast monsoon (October to March) brings the most rain, the southwest monsoon (late May to September) less, March and October transitions; useful for dating more than placing
- Strength: weak (single source; without a month, vegetation and weather are always weak)
- Counterexamples: highlands, lowlands and coasts differ in climate; afternoon storms occur year-round (own reasoning)
- Sources: https://en.wikipedia.org/wiki/Geography_of_Malaysia (section Climate)
