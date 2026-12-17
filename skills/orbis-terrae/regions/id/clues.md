# Indonesia clues

Entries use the shared format (`references/clues/README.md`). Clues that tell Indonesia apart from other countries (left-hand traffic, Indonesian-language signs, green direction signs) belong in `references/clues/global.md`. "Points to" here stays inside Indonesia. Lookups: `clues.py lookup plate|area-code|postal-code <value> --country id`. Provinces use the names OSM spells (`Jawa Barat`, `Sumatera Utara`); Papua was split into four more provinces in 2022 (Papua Selatan, Papua Tengah, Papua Pegunungan; Papua Barat Daya from Papua Barat).

## Text and numbers

### Plate prefix letters: the police registration area
- Look for: the 1-2 letters at the start of a plate (`B 1234 ABC`, `AB 1234 CD`, `DK 1234 A`); the last 1-3 letters are a series and carry no place
- Points to: the area where the vehicle was first registered, following the old Dutch residencies: B Jakarta plus Depok, Bekasi and Tangerang; D Bandung; F Bogor/Sukabumi/Cianjur; E Cirebon; Z Garut/Tasikmalaya; H Semarang; AB Yogyakarta; AD Surakarta; L Surabaya; N Malang; DK Bali; DR Lombok; BK Medan; BA West Sumatra; DD Makassar → `clues.py lookup plate <value> --country id`
- Strength: medium (on local buses, angkot and delivery vehicles it is strong; Jakarta B plates are seen all over Java and Sumatra)
- Counterexamples: cars move with owners and rental fleets; one province has several prefixes (West Java F/T/E/D/Z, East Java AE/AG/S/W/L/M/N/P, South Sulawesi DP/DW/DD) and the prefix B spans three provinces; the 2022-2024 Papua splits created PG, PS, PT and PY, while PA and PB stay on older cars
- Sources: en.wikipedia "Vehicle registration plates of Indonesia" (area-code table, residency borders, Papua prefixes), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Indonesia; samsatkeliling.info "54 Daftar Resmi Kode Plat Nomor Polisi" (cited by the Wikipedia article; not opened directly), https://www.samsatkeliling.info/kode-plat-nomor-kendaraan-yang-berlaku-di-indonesia.html

### Plate design generation and expiry date (chronolocation)
- Look for: small digits `MM.YY` under the main number (expiry month and year) on older plates; plate proportions and letter shapes; black text on white plate (since June 2022) versus white text on black plate (to 2022); FE-Schrift typeface on four-wheel plates (since November 2022)
- Points to: the date the plate was issued or renewed: tax is paid every five years and the printed expiry date is a lower bound for the photo (a plate showing 06.31 was issued or renewed about five years earlier, around 2026); the post-2022 white plate with FE-Schrift dates the photo to mid-2022 or later in most cases
- Strength: weak (expiry dates give a bound only; plates stay on old cars)
- Counterexamples: owners keep old black plates after 2022; the 5-year renewal date resets, so a recent date on an old car is a renewal; the expiry line is missing on some modern designs and some plates are unreadable at distance
- Sources: en.wikipedia "Vehicle registration plates of Indonesia" (expiry date under the number since the 1980s, five-year renewal, April 2011 redesign, June 2022 white plates, FE-Schrift November 2022), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Indonesia

### Plate colour: vehicle category
- Look for: plate background: black on white private (since 2022; before it, white on black); black on yellow public transport (angkot, taxis, buses, trucks for hire, auto-rickshaws); white on red government; black on green for free-trade-zone vehicles (Batam); `CD`/`CC` prefix for diplomatic and consular
- Points to: category: yellow plate = public transport or commercial; a green plate points to the Batam free-trade zone (Kepulauan Riau)
- Strength: weak (the green plate is the only place-specific case; the rest is category)
- Counterexamples: private cars used as taxis; green-plate vehicles are meant for use inside the zone
- Sources: en.wikipedia "Vehicle registration plates of Indonesia" (colour scheme table, free-trade zones, diplomatic CD/CC), https://en.wikipedia.org/wiki/Vehicle_registration_plates_of_Indonesia

### Landline area code on shop boards and vans
- Look for: numbers written `(021) 5551234`, `0361-123456`, `+62 274 123456`: the digits after the 0 are the area code; mobile numbers start 08xx and carry none
- Points to: 21 Jakarta (also Tangerang, Bekasi, Depok), 22 Bandung, 24 Semarang, 31 Surabaya (with Gresik, Sidoarjo), 274 Yogyakarta, 251 Bogor, 361 Denpasar, 370 Mataram, 411 Makassar; the 3-digit codes name a regency or city (e.g. 0911 Ambon, 0967 Jayapura) → `clues.py lookup area-code <value> --country id`
- Strength: medium (names where the line was issued, usually the business; this pack carries 300+ codes)
- Counterexamples: Jakarta's 021 covers parts of Banten and West Java; chains print head-office numbers; call-forwarding and VoIP lines keep the issuing code
- Sources: en.wikipedia "Telephone numbers in Indonesia" (area codes by region: Jakarta, Java, Sumatra, Kalimantan, Sulawesi, Nusa Tenggara, Maluku, Papua), https://en.wikipedia.org/wiki/Telephone_numbers_in_Indonesia

### Postal code (kode pos) on signs and parcels
- Look for: a 5-digit number after a town name (`Kode Pos 80361`, `Jakarta 10110`) on letterheads, shops and parcel labels
- Points to: the first digit gives the zone: 1 Jakarta metropolitan area (incl. Bekasi, Bogor, Depok, Tangerang), 2 northern Sumatra (Aceh, North Sumatra, West Sumatra, Riau, Riau Islands), 3 southern Sumatra, 4 Banten and West Java, 5 Central Java and Yogyakarta, 6 East Java, 7 Kalimantan, 8 Bali, West and East Nusa Tenggara, 9 Sulawesi, Maluku and Papua → `clues.py lookup postal-code <value> --country id`
- Strength: medium (a zone, not a province, except 5-digit codes you can check against the town)
- Counterexamples: head-office addresses on branch signs; the second and third digits (regency) are not in this pack, so use the town name
- Sources: en.wikipedia "Postal codes in Indonesia" (zones 1-9; Jakarta exception), https://en.wikipedia.org/wiki/Postal_codes_in_Indonesia

## Language and script

### Regional scripts next to Latin on signs
- Look for: street or temple signs with Balinese letters under the Latin name (Bali), Javanese script (aksara Jawa, Central and East Java, Yogyakarta) or Lontara (South Sulawesi and West Sulawesi: Bugis, Makassar, Mandar)
- Points to: Balinese script → Bali (official and temple signs; the Balinese script is today mainly used for religious texts and ceremonies); Javanese script → Java; Lontara → South and West Sulawesi
- Strength: weak (decorative bilingual signs; many sign programmes use Latin only)
- Counterexamples: Balinese-script signs occur at Bali-origin temples in Java and Lombok; Javanese script also appears at tourist shops outside Java; Lontara signs are rare outside Makassar and Bugis towns
- Sources: en.wikipedia "Balinese script" (use today; gallery with Latin-and-Balinese street sign in Singaraja), https://en.wikipedia.org/wiki/Balinese_script; en.wikipedia "Javanese script" (used in Java, 15th to mid-20th century), https://en.wikipedia.org/wiki/Javanese_script; en.wikipedia "Lontara script" (Bugis, Makassar, Mandar), https://en.wikipedia.org/wiki/Lontara_script

### Bilingual road signs: tourist areas
- Look for: road and sights signs in Indonesian plus English (or other languages) on tourism routes
- Points to: Bali and other tourist hubs (Yogyakarta, Lombok, Labuan Bajo, Batam-Bintan, big airports); plain Indonesian-only signs elsewhere
- Strength: weak (confirms a tourist area)
- Counterexamples: airports and big cities everywhere carry English; remote tourist sites may have Indonesian only
- Sources: en.wikipedia "Road signs in Indonesia" (Indonesian official, English at important places, bilingual signs in Bali), https://en.wikipedia.org/wiki/Road_signs_in_Indonesia

## Roads

### Toll road corridors
- Look for: toll gates and signs for `Tol Trans Jawa` and `Tol Trans Sumatera`; green direction signs naming `Cikampek`, `Palimanan` and similar
- Points to: Java (Jakarta-Surabaya toll road completed 2018; the Cikopo-Palimanan (Cipali) toll road runs through Majalengka, West Java) and Sumatra (Trans-Sumatra Toll Road, a 2,818 km network in several stages) → `osm.py route --kind road --ref <ID>` for corridor lookups
- Strength: weak (a long corridor; pair with a town name or interchange)
- Counterexamples: other toll roads exist around Jakarta, Bali (Mandara), Makassar and Surabaya; a toll road is a poor discriminator inside Java
- Sources: en.wikipedia "Transport in Indonesia" (Trans-Java highway Jakarta-Surabaya 2018, Cipali toll road), https://en.wikipedia.org/wiki/Transport_in_Indonesia; en.wikipedia "Trans-Sumatra Toll Road" (network, length), https://en.wikipedia.org/wiki/Trans-Sumatra_Toll_Road

## Street furniture and decoration

### Red-white bunting and flags: August
- Look for: red and white `umbul-umbul` pennants, banners and street decorations along alleys and roads, painted gates and kerbs, flags in front of houses
- Points to: the weeks around 17 August (Independence Day): the law obliges every citizen to fly the flag, and communities decorate streets in red and white in August; community competitions follow the ceremonies
- Strength: medium for date (not for place): this is a month marker across the whole country
- Counterexamples: flags and red-white decoration also appear for sports events and other national occasions; some neighbourhoods leave decorations up for weeks
- Sources: en.wikipedia "Independence Day (Indonesia)" (flag obligation, umbul-umbul and decoration in August, community competitions), https://en.wikipedia.org/wiki/Independence_Day_(Indonesia)

### Split gates and penjor
- Look for: a candi bentar (a tall gate split in two, stepped profile, plain inner faces) at a temple or palace entrance; tall curved bamboo poles with offerings (penjor) along lanes
- Points to: Bali (Balinese temple gates, penjor at festival time) and Hindu-Javanese sites in Java (Trowulan's split gate)
- Strength: medium for a Balinese or Hindu-Javanese setting
- Counterexamples: Balinese-style gates are copied in hotels and Hindu communities in Java and Lombok; penjor are festival decorations, not always up
- Sources: en.wikipedia "Candi bentar" (split gateway, classical Javanese and Balinese, Pura Lempuyang Luhur, Trowulan), https://en.wikipedia.org/wiki/Candi_bentar; en.wikipedia "Penjor" (Balinese Hindu religious symbol, Besakih), https://en.wikipedia.org/wiki/Penjor

## Vehicles and liveries

### Horse carts and three-wheelers by region
- Look for: a single-horse cart: dokar (mostly Bali), cidomo (Lombok, pneumatic tyres), delman (Jakarta area), andong (Yogyakarta and Central Java); becak (cycle rickshaw) and bajaj (auto-rickshaw) in cities
- Points to: the local name and design hint at the island: cidomo → Lombok, dokar → Bali, andong → Yogyakarta, delman → Jakarta
- Strength: weak (the same cart may be called differently by locals and tourists)
- Counterexamples: all of these exist on several islands; the names overlap
- Sources: en.wikipedia "Cidomo" (regional names Dokar, Cidomo, Delman, Andong and their regions), https://en.wikipedia.org/wiki/Cidomo; en.wikipedia "Transport in Indonesia" (bajaj, becak, ojek, angkot), https://en.wikipedia.org/wiki/Transport_in_Indonesia

### City bus brands and angkot colours
- Look for: BRT buses with line-coloured maps and a brand (Transjakarta in Jakarta; each city's own Trans- brand) and minibus angkot painted in city-specific colours with route numbers or letters
- Points to: Transjakarta buses → Jakarta and its edges (Bekasi, Tangerang, Depok); angkot colour and route-number schemes vary by city and are a standard way to pick a city on a contact sheet
- Strength: weak (a shortlist: colour schemes are rarely documented and change over time)
- Counterexamples: Gojek and Grab (ride-hail) are everywhere and carry the same green, so they do not discriminate; used buses are resold across islands
- Sources: en.wikipedia "Transjakarta" (BRT, corridors), https://en.wikipedia.org/wiki/Transjakarta; en.wikipedia "Transport in Indonesia" (angkot minibus share-taxis, Gojek, Maxim, Grab), https://en.wikipedia.org/wiki/Transport_in_Indonesia

## Architecture and religion

### Rumah adat roofs: Minangkabau, Toraja, Javanese, Papuan
- Look for: Rumah Gadang / Rumah Bagonjong (spired, curved-gable roofs, West Sumatra); Tongkonan (boat-shaped saddleback roof on piles, Toraja, South Sulawesi); Joglo (tiered roof with central pitched section, Central and East Java and Yogyakarta); Honai (round thatched dome with small door and no windows, Central and Highland Papua)
- Points to: West Sumatra (Minangkabau, including in modern government buildings), Tana Toraja area, Java, the Papuan highlands (Dani people) respectively
- Strength: medium (strong when the building is old and in use; modern copies on hotels and civic buildings are everywhere)
- Counterexamples: Minangkabau-style gables are used on public buildings throughout West Sumatra; Tongkonan-style roofs decorate Toraja-owned restaurants outside the region; Honai appear in tourist villages
- Sources: en.wikipedia "Rumah Gadang" (Rumah Bagonjong, West Sumatra, modern public buildings), https://en.wikipedia.org/wiki/Rumah_Gadang; en.wikipedia "Tongkonan" (boat-shaped saddleback roof, Tana Toraja), https://en.wikipedia.org/wiki/Tongkonan; en.wikipedia "Joglo" (Central Java, East Java, Yogyakarta), https://en.wikipedia.org/wiki/Joglo; en.wikipedia "Honai" (Dani, Central and Highland Papua), https://en.wikipedia.org/wiki/Honai

### Religious buildings: Hindu Bali and Christian provinces
- Look for: Hindu temples (pura with split gates) and ceremonial offerings, versus mosques with domes and minarets (Islam is the majority religion nearly everywhere), versus many churches
- Points to: Hinduism is practised by roughly 87% of Bali's population and the island holds most of Indonesia's Hindus; six provinces have Protestant majorities (Papua Barat Daya, Papua Barat, Papua Tengah, Papua, Papua Pegunungan, Sulawesi Utara); Tana Toraja has a large Protestant presence; Aceh's Baiturrahman Grand Mosque shows Islam's prominence there
- Strength: medium (a mix of building types separates Bali, Papua, North Sulawesi and Toraja from the Muslim-majority regions)
- Counterexamples: minorities of every religion live in every big city; Chinese temples and churches occur in Jakarta, North Sumatra and West Kalimantan
- Sources: en.wikipedia "Hinduism in Indonesia" (about 87% of Bali's population), https://en.wikipedia.org/wiki/Hinduism_in_Indonesia; en.wikipedia "Religion in Indonesia" (Protestant-majority provinces, Toraja, Baiturrahman Mosque), https://en.wikipedia.org/wiki/Religion_in_Indonesia

## Vegetation, climate and terrain

### Wet west, dry east: rainfall and vegetation
- Look for: dense, wet rainforest and constant green (Sumatra, Kalimantan, western Java, Papua interior) versus drier savanna landscapes with dry-season brown grass (Nusa Tenggara, eastern tip of Java)
- Points to: the islands closest to Australia (Nusa Tenggara, eastern Java) are the driest; western Sumatra, Java, Bali and the interiors of Kalimantan, Sulawesi and Papua are the most predictably damp (over 2,000 mm a year); the dry season runs April to September and the rainy season October to March
- Strength: weak (use it to exclude regions, and with the month: a brown savanna photo in the rainy season is surprising)
- Counterexamples: rain shadows inside islands (leeward valleys and Madura are drier); irrigated rice stays green in the dry season everywhere
- Sources: en.wikipedia "Climate of Indonesia" (rainfall pattern, dry and rainy season, Nusa Tenggara drier), https://en.wikipedia.org/wiki/Climate_of_Indonesia

### Wallace Line: Asian vs Wallacea fauna and flora
- Look for: wildlife in view: Asian species west of the line (Sumatra, Java, Borneo, Bali), a mixture of Asian and Australian species east of it (Sulawesi, Lombok onwards)
- Points to: the Lombok Strait between Bali and Lombok marks the line; the line runs through the Lombok Strait
- Strength: weak (a rough east-west test, almost never visible in a street photo)
- Counterexamples: introduced species and zoo/tourist animals; many Wallacea species are shy and rarely seen
- Sources: en.wikipedia "Wallace Line" (boundary between Asian and Australian fauna, Lombok Strait), https://en.wikipedia.org/wiki/Wallace_Line
